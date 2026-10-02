"""
Order lifecycle and the transactional inventory-reservation logic.

Design decisions (documented rather than hidden, per the spec's rule
against fake functionality):

- POST /buyers/orders creates the Order + OrderItems from a freshly
  recomputed match (status="matched"). No inventory is touched yet --
  this just records what the buyer is about to confirm.
- POST /buyers/orders/{id}/confirm is where inventory is actually
  reserved: it locks the relevant Product rows, re-verifies there is
  still enough stock (another buyer may have bought it in the meantime),
  decrements it, computes the route and the authoritative total price,
  and opens a payment intent. This is the transactional boundary that
  prevents overselling under concurrent orders (spec section 11).
- The order status stays "matched" while payment is pending, and only
  becomes "confirmed" once /verify-payment confirms the charge. If the
  payment fails, the reserved inventory is restored rather than left in
  limbo.
- The spec's DB schema has no separate "farmer accepts" flag distinct
  from inventory availability, so a farmer's real-time stock being
  sufficient at confirm time stands in for "farmer confirms availability"
  (spec section 5, step 10).
"""
from datetime import datetime, UTC
from typing import List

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
)
from app.schemas import CreateOrderRequest, RouteStop, VerifyPaymentRequest
from app.services import payment as payment_service
from app.services.farmer_matching import match_farmers_for_demand
from app.services.route_optimizer import compute_route


def _lock_products(db: Session, product_ids: List[int]) -> List[Product]:
    """Row-lock products for update where the DB supports it (Postgres in
    production). SQLite (used in tests) doesn't support row locks the same
    way, so we skip the clause there rather than fail -- the transaction
    boundary (commit/rollback) still applies."""
    query = db.query(Product).filter(Product.id.in_(product_ids))

    if db.bind is not None and db.bind.dialect.name == "postgresql":
        query = query.with_for_update()

    return query.all()


def create_order_from_demand(
    db: Session,
    buyer: Buyer,
    demand: CreateOrderRequest,
) -> Order:
    match = match_farmers_for_demand(db, demand)

    if not match.allocations:
        raise HTTPException(
            status_code=409,
            detail={
                "success": False,
                "error": {
                    "code": "NO_FARMERS_AVAILABLE",
                    "message": (
                        match.message
                        or "No farmers can currently fulfill this request."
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


def get_order_for_buyer(
    db: Session,
    buyer: Buyer,
    order_id: int,
) -> Order:
    order = (
        db.query(Order)
        .options(joinedload(Order.items))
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


def confirm_and_pay(
    db: Session,
    buyer: Buyer,
    order_id: int,
):
    order = get_order_for_buyer(db, buyer, order_id)

    if order.status not in (OrderStatus.matched,):
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_ORDER_STATE",
                    "message": (
                        f"Order is '{order.status.value}' "
                        "and cannot be confirmed"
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
                    "message": "This order has already been paid",
                },
            },
        )

    needs_inventory_reservation = order.payment_status in (
        PaymentStatus.unpaid,
        PaymentStatus.failed,
    )

    if needs_inventory_reservation:
        product_ids = [item.product_id for item in order.items]

        locked_products = {
            p.id: p
            for p in _lock_products(db, product_ids)
        }

        shortfalls = []

        for item in order.items:
            product = locked_products.get(item.product_id)

            if product is None or product.current_quantity < item.quantity:
                shortfalls.append(item.product_id)

        if shortfalls:
            db.rollback()

            raise HTTPException(
                status_code=409,
                detail={
                    "success": False,
                    "error": {
                        "code": "INSUFFICIENT_INVENTORY",
                        "message": (
                            "Stock changed before payment; some items "
                            "are no longer fully available. Please "
                            "submit a new demand."
                        ),
                    },
                },
            )

        for item in order.items:
            locked_products[item.product_id].current_quantity -= item.quantity
            item.status = OrderItemStatus.confirmed

        farmer_ids = list(
            {item.farmer_id for item in order.items}
        )

        farmers = (
            db.query(Farmer)
            .filter(Farmer.id.in_(farmer_ids))
            .all()
        )

        farmer_stops = [
            RouteStop(
                label=f.farm_name,
                latitude=f.latitude,
                longitude=f.longitude,
            )
            for f in farmers
        ]

        route = compute_route(
            farmer_stops,
            order.buyer_latitude,
            order.buyer_longitude,
        )

        order.route_distance_km = route.total_distance_km
        order.route_duration_minutes = route.estimated_duration_minutes
        order.route_is_mock = route.is_mock
        order.delivery_cost = route.delivery_cost

        order.total_price = round(
            (order.product_subtotal or 0) + route.delivery_cost,
            2,
        )

    client_secret, reference, is_mock = (
        payment_service.create_payment_intent(
            amount=order.total_price,
            metadata={"order_id": str(order.id)},
        )
    )

    order.payment_reference = reference
    order.payment_is_mock = is_mock
    order.payment_status = PaymentStatus.pending

    db.commit()
    db.refresh(order)

    return order, client_secret, is_mock


def verify_payment_and_finalize(
    db: Session,
    buyer: Buyer,
    order_id: int,
    payload: VerifyPaymentRequest,
) -> Order:
    order = get_order_for_buyer(db, buyer, order_id)

    if order.payment_status != PaymentStatus.pending:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_PAYMENT_STATE",
                    "message": (
                        f"Payment is '{order.payment_status.value}', "
                        "nothing to verify"
                    ),
                },
            },
        )

    if payload.payment_reference != order.payment_reference:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "PAYMENT_REFERENCE_MISMATCH",
                    "message": (
                        "Payment reference does not match this order"
                    ),
                },
            },
        )

    is_paid, _is_mock = payment_service.verify_payment(
        payload.payment_reference
    )

    if is_paid:
        order.payment_status = PaymentStatus.paid
        order.paid_at = datetime.now(UTC)
        order.status = OrderStatus.confirmed

    else:
        for item in order.items:
            product = (
                db.query(Product)
                .filter(Product.id == item.product_id)
                .first()
            )

            if product:
                product.current_quantity += item.quantity

            item.status = OrderItemStatus.pending

        order.payment_status = PaymentStatus.failed

    db.commit()
    db.refresh(order)

    if not is_paid:
        raise HTTPException(
            status_code=402,
            detail={
                "success": False,
                "error": {
                    "code": "PAYMENT_FAILED",
                    "message": (
                        "Payment was not successful; reserved stock "
                        "has been released. You can try confirming again."
                    ),
                },
            },
        )

    return order


def cancel_order(
    db: Session,
    buyer: Buyer,
    order_id: int,
) -> Order:
    order = get_order_for_buyer(db, buyer, order_id)

    if order.payment_status == PaymentStatus.paid:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "CANNOT_CANCEL_PAID_ORDER",
                    "message": (
                        "This order is already paid; "
                        "cancellation/refunds after payment "
                        "are not implemented yet"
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
                        f"Order is already '{order.status.value}'"
                    ),
                },
            },
        )

    for item in order.items:
        if item.status == OrderItemStatus.confirmed:
            product = (
                db.query(Product)
                .filter(Product.id == item.product_id)
                .first()
            )

            if product:
                product.current_quantity += item.quantity

    order.status = OrderStatus.cancelled

    db.commit()
    db.refresh(order)

    return order


def submit_review(
    db: Session,
    buyer: Buyer,
    order_id: int,
    rating: int,
    comment: str = None,
) -> Order:
    order = get_order_for_buyer(db, buyer, order_id)

    if order.status != OrderStatus.delivered:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "ORDER_NOT_DELIVERED",
                    "message": "Only delivered orders can be reviewed",
                },
            },
        )

    order.rating = rating
    order.review_comment = comment

    db.commit()
    db.refresh(order)

    return order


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
                    "message": "Order item not found",
                },
            },
        )

    valid_transitions = {
        OrderItemStatus.confirmed: {
            OrderItemStatus.shipped
        },
        OrderItemStatus.shipped: {
            OrderItemStatus.delivered
        },
    }

    target = OrderItemStatus(new_status)

    allowed = valid_transitions.get(item.status, set())

    if target not in allowed:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_STATUS_TRANSITION",
                    "message": (
                        f"Cannot move item from '{item.status.value}' "
                        f"to '{new_status}'"
                    ),
                },
            },
        )

    item.status = target
    db.flush()

    order = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.id == item.order_id)
        .first()
    )

    statuses = {i.status for i in order.items}

    if statuses == {OrderItemStatus.delivered}:
        order.status = OrderStatus.delivered
        order.completed_at = datetime.now(UTC)

    elif (
        OrderItemStatus.shipped in statuses
        or OrderItemStatus.delivered in statuses
    ):
        order.status = OrderStatus.in_transit

    db.commit()
    db.refresh(item)

    return item