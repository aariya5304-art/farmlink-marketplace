"""
Order lifecycle and direct-UPI payment service.

Important rules:

1. Order creation recomputes farmer matching.
2. Matching can produce multiple farmer allocations.
3. One Order can therefore contain multiple OrderItems.
4. Inventory is NOT reduced when the order is created.
5. Inventory is locked and reserved when the buyer confirms.
6. No payment gateway is used.
7. Buyer pays farmers directly through UPI.
8. Buyer submits the UTR/reference after payment.
9. Every participating farmer must acknowledge payment.
10. Only after every participating farmer acknowledges does the
    order become paid and confirmed.
"""

from datetime import datetime, UTC
from typing import List, Dict

from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Order,
    OrderItem,
    OrderStatus,
    OrderItemStatus,
    PaymentStatus,
    Product,
    Farmer,
    Buyer,
    PaymentAcknowledgement,
)

from app.schemas import (
    CreateOrderRequest,
    RouteStop,
)

from app.services.farmer_matching import (
    match_farmers_for_demand,
)

from app.services.route_optimizer import (
    compute_route,
)


# ============================================================
# INVENTORY LOCK
# ============================================================

def _lock_products(
    db: Session,
    product_ids: List[int],
) -> List[Product]:
    """
    Lock product rows on PostgreSQL.

    SQLite/test environments do not receive FOR UPDATE because
    SQLite does not implement PostgreSQL-style row locking.
    """

    if not product_ids:
        return []

    query = (
        db.query(Product)
        .filter(Product.id.in_(product_ids))
    )

    if (
        db.bind is not None
        and db.bind.dialect.name == "postgresql"
    ):
        query = query.with_for_update()

    return query.all()


# ============================================================
# ORDER CREATION
# ============================================================

def create_order_from_demand(
    db: Session,
    buyer: Buyer,
    demand: CreateOrderRequest,
) -> Order:
    """
    Recompute matching and create the order.

    Inventory is NOT changed here.

    If 500 kg is requested and the matcher returns:

        Farmer A -> 200 kg
        Farmer B -> 150 kg
        Farmer C -> 100 kg
        Farmer D -> 50 kg

    then four OrderItems are created.
    """

    match = match_farmers_for_demand(
        db,
        demand,
    )

    if not match.allocations:
        raise HTTPException(
            status_code=409,
            detail={
                "success": False,
                "error": {
                    "code": "NO_FARMERS_AVAILABLE",
                    "message": (
                        match.message
                        or "No farmers can currently "
                        "fulfill this request."
                    ),
                },
            },
        )

    if not match.fulfillable:
        raise HTTPException(
            status_code=409,
            detail={
                "success": False,
                "error": {
                    "code": "INSUFFICIENT_INVENTORY",
                    "message": match.message,
                },
            },
        )

    order = Order(
        buyer_id=buyer.id,
        status=OrderStatus.matched,
        delivery_address=demand.delivery_address,
        buyer_latitude=demand.buyer_latitude,
        buyer_longitude=demand.buyer_longitude,
        product_subtotal=match.product_subtotal,
        payment_status=PaymentStatus.unpaid,
        requested_at=datetime.now(UTC),
    )

    db.add(order)
    db.flush()

    for allocation in match.allocations:
        db.add(
            OrderItem(
                order_id=order.id,
                farmer_id=allocation.farmer_id,
                product_id=allocation.product_id,
                quantity=allocation.allocated_quantity,
                price_per_unit=allocation.price_per_unit,
                subtotal=allocation.subtotal,
                status=OrderItemStatus.pending,
            )
        )

    db.commit()
    db.refresh(order)

    return order


# ============================================================
# BUYER ORDER
# ============================================================

def get_order_for_buyer(
    db: Session,
    buyer: Buyer,
    order_id: int,
) -> Order:
    order = (
        db.query(Order)
        .options(
            joinedload(Order.items)
        )
        .filter(
            Order.id == order_id,
            Order.buyer_id == buyer.id,
        )
        .first()
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "error": {
                    "code": "ORDER_NOT_FOUND",
                    "message": "Order not found",
                },
            },
        )

    return order


# ============================================================
# FARMER UPI INFORMATION
# ============================================================

def _get_farmer_upi_information(
    db: Session,
    order: Order,
):
    """
    Return UPI information for every farmer participating
    in the order.

    Each farmer receives the amount attributable to their
    own OrderItems.
    """

    farmer_ids = sorted(
        {
            item.farmer_id
            for item in order.items
            if item.farmer_id is not None
        }
    )

    if not farmer_ids:
        return []

    farmers = (
        db.query(Farmer)
        .filter(
            Farmer.id.in_(farmer_ids)
        )
        .all()
    )

    farmer_by_id: Dict[int, Farmer] = {
        farmer.id: farmer
        for farmer in farmers
    }

    result = []

    missing_upi = []

    for farmer_id in farmer_ids:
        farmer = farmer_by_id.get(farmer_id)

        if farmer is None:
            continue

        if not farmer.upi_id:
            missing_upi.append(
                f"{farmer.farm_name} "
                f"(farmer_id={farmer.id})"
            )
            continue

        farmer_items = [
            item
            for item in order.items
            if item.farmer_id == farmer.id
        ]

        quantity = round(
            sum(
                float(item.quantity)
                for item in farmer_items
            ),
            3,
        )

        amount_due = round(
            sum(
                float(item.subtotal)
                for item in farmer_items
            ),
            2,
        )

        result.append(
            {
                "farmer_id": farmer.id,
                "farm_name": farmer.farm_name,
                "upi_id": farmer.upi_id,
                "quantity": quantity,
                "amount_due": amount_due,
            }
        )

    if missing_upi:
        raise HTTPException(
            status_code=409,
            detail={
                "success": False,
                "error": {
                    "code": "FARMER_UPI_NOT_CONFIGURED",
                    "message": (
                        "The following participating farmer "
                        "accounts have not configured a UPI ID: "
                        + ", ".join(missing_upi)
                    ),
                },
            },
        )

    return result


# ============================================================
# CONFIRM / RESERVE INVENTORY
# ============================================================

def confirm_and_pay(
    db: Session,
    buyer: Buyer,
    order_id: int,
):
    """
    Confirm the order and reserve inventory.

    Despite the historical function name `confirm_and_pay`,
    this function does NOT charge a payment gateway.

    It:

        1. locks products
        2. checks stock again
        3. reserves inventory
        4. computes route
        5. computes final total
        6. verifies farmer UPI IDs
        7. sets payment to pending

    The buyer then pays directly outside FarmLink.
    """

    order = get_order_for_buyer(
        db,
        buyer,
        order_id,
    )

    if order.status != OrderStatus.matched:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_ORDER_STATE",
                    "message": (
                        f"Order is '{order.status.value}' "
                        "and cannot be confirmed."
                    ),
                },
            },
        )

    if order.payment_status == PaymentStatus.paid:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "ALREADY_PAID",
                    "message": (
                        "This order has already been paid."
                    ),
                },
            },
        )

    product_ids = [
        item.product_id
        for item in order.items
    ]

    locked_products = {
        product.id: product
        for product in _lock_products(
            db,
            product_ids,
        )
    }

    # --------------------------------------------------------
    # RECHECK INVENTORY
    # --------------------------------------------------------

    shortfalls = []

    for item in order.items:
        product = locked_products.get(
            item.product_id
        )

        if (
            product is None
            or float(product.current_quantity)
            < float(item.quantity)
        ):
            shortfalls.append(
                {
                    "product_id": item.product_id,
                    "required": item.quantity,
                    "available": (
                        product.current_quantity
                        if product is not None
                        else 0
                    ),
                }
            )

    if shortfalls:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail={
                "success": False,
                "error": {
                    "code": "INSUFFICIENT_INVENTORY",
                    "message": (
                        "Stock changed before confirmation. "
                        "Some farmer products no longer have "
                        "enough quantity. Please submit a new "
                        "demand."
                    ),
                    "shortfalls": shortfalls,
                },
            },
        )

    # --------------------------------------------------------
    # RESERVE INVENTORY
    # --------------------------------------------------------

    for item in order.items:
        product = locked_products[
            item.product_id
        ]

        product.current_quantity -= (
            item.quantity
        )

        item.status = (
            OrderItemStatus.confirmed
        )

    # --------------------------------------------------------
    # GET FARMERS
    # --------------------------------------------------------

    farmer_ids = sorted(
        {
            item.farmer_id
            for item in order.items
        }
    )

    farmers = (
        db.query(Farmer)
        .filter(
            Farmer.id.in_(farmer_ids)
        )
        .all()
    )

    farmer_by_id = {
        farmer.id: farmer
        for farmer in farmers
    }

    # --------------------------------------------------------
    # ROUTE
    # --------------------------------------------------------

    farmer_stops = [
        RouteStop(
            label=farmer.farm_name,
            latitude=farmer.latitude,
            longitude=farmer.longitude,
        )
        for farmer in farmers
    ]

    route = compute_route(
        farmer_stops,
        order.buyer_latitude,
        order.buyer_longitude,
    )

    order.route_distance_km = (
        route.total_distance_km
    )

    order.route_duration_minutes = (
        route.estimated_duration_minutes
    )

    order.route_is_mock = route.is_mock

    order.delivery_cost = (
        route.delivery_cost
    )

    order.total_price = round(
        (order.product_subtotal or 0.0)
        + (route.delivery_cost or 0.0),
        2,
    )

    # --------------------------------------------------------
    # VERIFY FARMER UPI CONFIGURATION
    # --------------------------------------------------------

    try:
        farmer_upi_ids = (
            _get_farmer_upi_information(
                db,
                order,
            )
        )
    except HTTPException:
        db.rollback()
        raise

    # --------------------------------------------------------
    # DIRECT UPI PAYMENT STATE
    # --------------------------------------------------------

    order.payment_status = (
        PaymentStatus.pending
    )

    order.payment_reference = None
    order.payment_is_mock = False

    # Order remains matched until every farmer has
    # acknowledged payment.
    order.status = OrderStatus.matched

    db.commit()
    db.refresh(order)

    return order, farmer_upi_ids


# ============================================================
# BUYER SUBMITS UTR
# ============================================================

def submit_direct_upi_payment(
    db: Session,
    buyer: Buyer,
    order_id: int,
    utr: str,
) -> Order:
    """
    Buyer submits the UPI transaction reference.

    This does NOT mark the payment as paid.

    Farmers must independently acknowledge receipt.
    """

    order = get_order_for_buyer(
        db,
        buyer,
        order_id,
    )

    if order.payment_status == PaymentStatus.paid:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "ALREADY_PAID",
                    "message": (
                        "This order is already marked paid."
                    ),
                },
            },
        )

    if order.payment_status != PaymentStatus.pending:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_PAYMENT_STATE",
                    "message": (
                        f"Payment is "
                        f"'{order.payment_status.value}'. "
                        "The order must be confirmed before "
                        "submitting a UTR."
                    ),
                },
            },
        )

    utr = utr.strip()

    if len(utr) < 4:
        raise HTTPException(
            status_code=422,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_UTR",
                    "message": (
                        "The UPI UTR/reference must contain "
                        "at least 4 characters."
                    ),
                },
            },
        )

    order.payment_reference = utr

    db.commit()
    db.refresh(order)

    return order


# ============================================================
# FARMER PAYMENT ACKNOWLEDGEMENT
# ============================================================

def acknowledge_direct_upi_payment(
    db: Session,
    farmer: Farmer,
    order_id: int,
    utr: str,
    note: str = None,
) -> Order:
    """
    A participating farmer acknowledges a UPI payment.

    Security rules:

    - farmer must own an OrderItem in this order
    - buyer must have submitted a UTR
    - submitted farmer UTR must match the buyer's UTR
    - farmer must have a configured UPI ID
    - same farmer cannot acknowledge twice
    """

    order = (
        db.query(Order)
        .options(
            joinedload(Order.items)
        )
        .filter(
            Order.id == order_id
        )
        .first()
    )

    if not order:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "error": {
                    "code": "ORDER_NOT_FOUND",
                    "message": "Order not found.",
                },
            },
        )

    is_participating = any(
        item.farmer_id == farmer.id
        for item in order.items
    )

    if not is_participating:
        raise HTTPException(
            status_code=403,
            detail={
                "success": False,
                "error": {
                    "code": "FARMER_NOT_ORDER_PARTICIPANT",
                    "message": (
                        "This farmer does not supply any "
                        "product in this order."
                    ),
                },
            },
        )

    if not farmer.upi_id:
        raise HTTPException(
            status_code=409,
            detail={
                "success": False,
                "error": {
                    "code": "FARMER_UPI_NOT_CONFIGURED",
                    "message": (
                        "Your farmer profile does not have "
                        "a UPI ID configured."
                    ),
                },
            },
        )

    if not order.payment_reference:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "BUYER_UTR_NOT_SUBMITTED",
                    "message": (
                        "The buyer has not submitted a UPI "
                        "transaction reference yet."
                    ),
                },
            },
        )

    utr = utr.strip()

    if utr != order.payment_reference:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "UTR_MISMATCH",
                    "message": (
                        "The UTR does not match the transaction "
                        "reference submitted by the buyer."
                    ),
                },
            },
        )

    existing = (
        db.query(PaymentAcknowledgement)
        .filter(
            PaymentAcknowledgement.order_id
            == order.id,
            PaymentAcknowledgement.farmer_id
            == farmer.id,
        )
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "PAYMENT_ALREADY_ACKNOWLEDGED",
                    "message": (
                        "You have already acknowledged "
                        "this payment."
                    ),
                },
            },
        )

    acknowledgement = PaymentAcknowledgement(
        order_id=order.id,
        farmer_id=farmer.id,
        utr=utr,
        note=note,
        acknowledged_at=datetime.now(UTC),
    )

    db.add(acknowledgement)
    db.flush()

    # --------------------------------------------------------
    # CHECK WHETHER EVERY FARMER ACKNOWLEDGED
    # --------------------------------------------------------

    participating_farmer_ids = {
        item.farmer_id
        for item in order.items
    }

    acknowledged_farmer_ids = {
        row.farmer_id
        for row in (
            db.query(
                PaymentAcknowledgement
            )
            .filter(
                PaymentAcknowledgement.order_id
                == order.id
            )
            .all()
        )
    }

    all_acknowledged = (
        participating_farmer_ids
        .issubset(
            acknowledged_farmer_ids
        )
    )

    if all_acknowledged:
        order.payment_status = (
            PaymentStatus.paid
        )

        order.paid_at = datetime.now(UTC)

        order.status = (
            OrderStatus.confirmed
        )

    else:
        order.payment_status = (
            PaymentStatus.pending
        )

    db.commit()
    db.refresh(order)

    return order


# ============================================================
# CANCEL ORDER
# ============================================================

def cancel_order(
    db: Session,
    buyer: Buyer,
    order_id: int,
) -> Order:
    order = get_order_for_buyer(
        db,
        buyer,
        order_id,
    )

    if order.payment_status == PaymentStatus.paid:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "CANNOT_CANCEL_PAID_ORDER",
                    "message": (
                        "This order has already been paid. "
                        "Refund processing is not implemented."
                    ),
                },
            },
        )

    if order.status in (
        OrderStatus.cancelled,
        OrderStatus.delivered,
    ):
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_ORDER_STATE",
                    "message": (
                        f"Order is already "
                        f"'{order.status.value}'."
                    ),
                },
            },
        )

    # Only restore inventory that was actually reserved.
    for item in order.items:
        if item.status == OrderItemStatus.confirmed:
            product = (
                db.query(Product)
                .filter(
                    Product.id == item.product_id
                )
                .first()
            )

            if product:
                product.current_quantity += (
                    item.quantity
                )

            item.status = (
                OrderItemStatus.pending
            )

    order.status = OrderStatus.cancelled

    db.commit()
    db.refresh(order)

    return order


# ============================================================
# REVIEW
# ============================================================

def submit_review(
    db: Session,
    buyer: Buyer,
    order_id: int,
    rating: int,
    comment: str = None,
) -> Order:
    order = get_order_for_buyer(
        db,
        buyer,
        order_id,
    )

    if order.status != OrderStatus.delivered:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "ORDER_NOT_DELIVERED",
                    "message": (
                        "Only delivered orders can be reviewed."
                    ),
                },
            },
        )

    order.rating = rating
    order.review_comment = comment

    db.commit()
    db.refresh(order)

    return order


# ============================================================
# FARMER ORDER ITEM STATUS
# ============================================================

def update_order_item_status(
    db: Session,
    farmer: Farmer,
    order_item_id: int,
    new_status: str,
) -> OrderItem:
    item = (
        db.query(OrderItem)
        .filter(
            OrderItem.id == order_item_id,
            OrderItem.farmer_id == farmer.id,
        )
        .first()
    )

    if not item:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "error": {
                    "code": "ORDER_ITEM_NOT_FOUND",
                    "message": "Order item not found.",
                },
            },
        )

    valid_transitions = {
        OrderItemStatus.confirmed: {
            OrderItemStatus.shipped,
        },
        OrderItemStatus.shipped: {
            OrderItemStatus.delivered,
        },
    }

    try:
        target = OrderItemStatus(
            new_status
        )
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_ORDER_ITEM_STATUS",
                    "message": (
                        f"Invalid order item status "
                        f"'{new_status}'."
                    ),
                },
            },
        )

    allowed = valid_transitions.get(
        item.status,
        set(),
    )

    if target not in allowed:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_STATUS_TRANSITION",
                    "message": (
                        f"Cannot move item from "
                        f"'{item.status.value}' "
                        f"to '{new_status}'."
                    ),
                },
            },
        )

    item.status = target

    db.flush()

    order = (
        db.query(Order)
        .options(
            joinedload(Order.items)
        )
        .filter(
            Order.id == item.order_id
        )
        .first()
    )

    statuses = {
        order_item.status
        for order_item in order.items
    }

    if statuses == {
        OrderItemStatus.delivered
    }:
        order.status = (
            OrderStatus.delivered
        )

        order.completed_at = (
            datetime.now(UTC)
        )

    elif (
        OrderItemStatus.shipped in statuses
        or OrderItemStatus.delivered in statuses
    ):
        order.status = (
            OrderStatus.in_transit
        )

    db.commit()
    db.refresh(item)

    return item