"""
Order endpoints for buyers and farmers.

Payment is direct UPI.

Buyer flow:

    create order
        ↓
    confirm/reserve inventory
        ↓
    receive farmer UPI IDs
        ↓
    pay farmers directly
        ↓
    submit UTR
        ↓
    farmers acknowledge payment
        ↓
    all farmers acknowledge
        ↓
    order becomes paid/confirmed
"""

from typing import List

from fastapi import (
    APIRouter,
    Depends,
)

from sqlalchemy.orm import (
    Session,
    joinedload,
)

from app.database import get_db

from app.dependencies import (
    get_owned_buyer,
    get_owned_farmer,
)

from app.models import (
    Buyer,
    Farmer,
    Order,
    OrderItem,
    PaymentStatus,
)

from app.schemas import (
    CreateOrderRequest,
    OrderOut,
    ConfirmOrderResponse,
    SubmitPaymentRequest,
    AcknowledgePaymentRequest,
    ReviewIn,
    OrderItemStatusUpdate,
    OrderItemOut,
)

from app.services import order_service


router = APIRouter(
    tags=["orders"]
)


# ============================================================
# ORDER SERIALIZATION
# ============================================================

def _order_out(
    order: Order,
) -> OrderOut:
    return OrderOut(
        id=order.id,
        buyer_id=order.buyer_id,

        status=order.status.value,

        total_price=order.total_price,
        product_subtotal=order.product_subtotal,
        delivery_cost=order.delivery_cost,

        route_distance_km=(
            order.route_distance_km
        ),

        route_duration_minutes=(
            order.route_duration_minutes
        ),

        route_is_mock=(
            order.route_is_mock
        ),

        payment_status=(
            order.payment_status.value
        ),

        payment_reference=(
            order.payment_reference
        ),

        payment_is_mock=(
            order.payment_is_mock
        ),

        delivery_address=(
            order.delivery_address
        ),

        requested_at=(
            order.requested_at
        ),

        completed_at=(
            order.completed_at
        ),

        rating=order.rating,

        review_comment=(
            order.review_comment
        ),

        items=[
            OrderItemOut(
                id=item.id,
                farmer_id=item.farmer_id,
                product_id=item.product_id,
                quantity=item.quantity,
                price_per_unit=(
                    item.price_per_unit
                ),
                subtotal=item.subtotal,
                status=item.status.value,
            )
            for item in order.items
        ],
    )


# ============================================================
# BUYER
# ============================================================

@router.post(
    "/buyers/orders",
    response_model=OrderOut,
    status_code=201,
)
def create_order(
    payload: CreateOrderRequest,
    db: Session = Depends(get_db),
    buyer: Buyer = Depends(
        get_owned_buyer
    ),
):
    """
    Create an order from buyer demand.

    Matching may allocate the demand across multiple farmers.
    """

    order = (
        order_service.create_order_from_demand(
            db,
            buyer,
            payload,
        )
    )

    return _order_out(order)


@router.get(
    "/buyers/orders",
    response_model=List[OrderOut],
)
def list_buyer_orders(
    db: Session = Depends(get_db),
    buyer: Buyer = Depends(
        get_owned_buyer
    ),
):
    orders = (
        db.query(Order)
        .options(
            joinedload(Order.items)
        )
        .filter(
            Order.buyer_id == buyer.id
        )
        .order_by(
            Order.requested_at.desc()
        )
        .all()
    )

    return [
        _order_out(order)
        for order in orders
    ]


@router.get(
    "/buyers/orders/{order_id}",
    response_model=OrderOut,
)
def get_buyer_order(
    order_id: int,
    db: Session = Depends(get_db),
    buyer: Buyer = Depends(
        get_owned_buyer
    ),
):
    order = (
        order_service.get_order_for_buyer(
            db,
            buyer,
            order_id,
        )
    )

    return _order_out(order)


# ============================================================
# CONFIRM / RESERVE
# ============================================================

@router.post(
    "/buyers/orders/{order_id}/confirm",
    response_model=ConfirmOrderResponse,
)
def confirm_order(
    order_id: int,
    db: Session = Depends(get_db),
    buyer: Buyer = Depends(
        get_owned_buyer
    ),
):
    """
    Reserve inventory and return every participating
    farmer's UPI information.

    No payment gateway is called.
    """

    (
        order,
        farmer_upi_ids,
    ) = order_service.confirm_and_pay(
        db,
        buyer,
        order_id,
    )

    return ConfirmOrderResponse(
        order=_order_out(order),

        payment_method="upi_direct",

        farmer_upi_ids=farmer_upi_ids,

        payment_is_mock=False,

        message=(
            "Pay each displayed farmer directly "
            "through UPI. After completing the "
            "payments, submit the UPI UTR/reference. "
            "Every participating farmer must verify "
            "and acknowledge the payment before the "
            "order becomes paid."
        ),
    )


# ============================================================
# BUYER SUBMITS UTR
# ============================================================

@router.post(
    "/buyers/orders/{order_id}/submit-payment",
    response_model=OrderOut,
)
def submit_payment(
    order_id: int,
    payload: SubmitPaymentRequest,
    db: Session = Depends(get_db),
    buyer: Buyer = Depends(
        get_owned_buyer
    ),
):
    """
    Store the buyer's UPI UTR/reference.

    This does NOT mark the order paid.
    """

    order = (
        order_service.submit_direct_upi_payment(
            db,
            buyer,
            order_id,
            payload.utr,
        )
    )

    return _order_out(order)


# ============================================================
# CANCEL
# ============================================================

@router.post(
    "/buyers/orders/{order_id}/cancel",
    response_model=OrderOut,
)
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    buyer: Buyer = Depends(
        get_owned_buyer
    ),
):
    order = (
        order_service.cancel_order(
            db,
            buyer,
            order_id,
        )
    )

    return _order_out(order)


# ============================================================
# REVIEW
# ============================================================

@router.post(
    "/buyers/orders/{order_id}/review",
    response_model=OrderOut,
)
def review_order(
    order_id: int,
    payload: ReviewIn,
    db: Session = Depends(get_db),
    buyer: Buyer = Depends(
        get_owned_buyer
    ),
):
    order = (
        order_service.submit_review(
            db,
            buyer,
            order_id,
            payload.rating,
            payload.comment,
        )
    )

    return _order_out(order)


# ============================================================
# FARMER ORDERS
# ============================================================

@router.get(
    "/farmers/orders",
    response_model=List[OrderOut],
)
def list_farmer_orders(
    db: Session = Depends(get_db),
    farmer: Farmer = Depends(
        get_owned_farmer
    ),
):
    order_ids = [
        row[0]
        for row in (
            db.query(
                OrderItem.order_id
            )
            .filter(
                OrderItem.farmer_id
                == farmer.id
            )
            .distinct()
            .all()
        )
    ]

    if not order_ids:
        return []

    orders = (
        db.query(Order)
        .options(
            joinedload(Order.items)
        )
        .filter(
            Order.id.in_(order_ids)
        )
        .order_by(
            Order.requested_at.desc()
        )
        .all()
    )

    return [
        _order_out(order)
        for order in orders
    ]


# ============================================================
# FARMER PAYMENT ACKNOWLEDGEMENT
# ============================================================

@router.post(
    "/farmers/orders/{order_id}/acknowledge-payment",
    response_model=OrderOut,
)
def acknowledge_payment(
    order_id: int,
    payload: AcknowledgePaymentRequest,
    db: Session = Depends(get_db),
    farmer: Farmer = Depends(
        get_owned_farmer
    ),
):
    """
    Farmer verifies the UPI transaction in their own
    bank/UPI app and acknowledges it.

    The farmer can only acknowledge orders containing
    their own OrderItem.
    """

    order = (
        order_service.acknowledge_direct_upi_payment(
            db,
            farmer,
            order_id,
            payload.utr,
            payload.note,
        )
    )

    return _order_out(order)


# ============================================================
# FARMER ITEM STATUS
# ============================================================

@router.put(
    "/farmers/order-items/{item_id}/status",
    response_model=OrderItemOut,
)
def update_order_item_status(
    item_id: int,
    payload: OrderItemStatusUpdate,
    db: Session = Depends(get_db),
    farmer: Farmer = Depends(
        get_owned_farmer
    ),
):
    item = (
        order_service.update_order_item_status(
            db,
            farmer,
            item_id,
            payload.status,
        )
    )

    return OrderItemOut(
        id=item.id,
        farmer_id=item.farmer_id,
        product_id=item.product_id,
        quantity=item.quantity,
        price_per_unit=(
            item.price_per_unit
        ),
        subtotal=item.subtotal,
        status=item.status.value,
    )


# ============================================================
# FARMER EARNINGS
# ============================================================

@router.get(
    "/farmers/earnings"
)
def get_earnings(
    db: Session = Depends(get_db),
    farmer: Farmer = Depends(
        get_owned_farmer
    ),
):
    """
    Earnings are calculated only from paid orders.
    """

    rows = (
        db.query(OrderItem)
        .join(
            Order,
            OrderItem.order_id == Order.id,
        )
        .filter(
            OrderItem.farmer_id == farmer.id,
            Order.payment_status
            == PaymentStatus.paid,
        )
        .all()
    )

    total_earned = round(
        sum(
            row.subtotal
            for row in rows
        ),
        2,
    )

    delivered = [
        row
        for row in rows
        if row.status.value
        == "delivered"
    ]

    in_progress = [
        row
        for row in rows
        if row.status.value
        != "delivered"
    ]

    return {
        "total_earned": total_earned,

        "delivered_value": round(
            sum(
                row.subtotal
                for row in delivered
            ),
            2,
        ),

        "in_progress_value": round(
            sum(
                row.subtotal
                for row in in_progress
            ),
            2,
        ),

        "paid_order_items_count": len(
            rows
        ),
    }