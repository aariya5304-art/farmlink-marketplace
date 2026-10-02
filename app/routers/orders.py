"""
Order endpoints for both buyers and farmers. Kept as one router (rather
than split across farmers.py/buyers.py) since order_service.py is the
single source of truth for the whole lifecycle, and the two sides'
endpoints share that logic closely. URLs match the spec's /buyers/... and
/farmers/... paths exactly (sections 8-9); this file just isn't restricted
to a single path prefix.
"""
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import get_owned_buyer, get_owned_farmer
from app.models import Buyer, Farmer, Order, OrderItem, PaymentStatus
from app.schemas import (
    CreateOrderRequest, OrderOut, ConfirmOrderResponse, VerifyPaymentRequest,
    ReviewIn, OrderItemStatusUpdate, OrderItemOut,
)
from app.services import order_service

router = APIRouter(tags=["orders"])


def _order_out(order: Order) -> OrderOut:
    return OrderOut(
        id=order.id,
        buyer_id=order.buyer_id,
        status=order.status.value,
        total_price=order.total_price,
        product_subtotal=order.product_subtotal,
        delivery_cost=order.delivery_cost,
        route_distance_km=order.route_distance_km,
        route_duration_minutes=order.route_duration_minutes,
        route_is_mock=order.route_is_mock,
        payment_status=order.payment_status.value,
        payment_reference=order.payment_reference,
        payment_is_mock=order.payment_is_mock,
        delivery_address=order.delivery_address,
        requested_at=order.requested_at,
        completed_at=order.completed_at,
        rating=order.rating,
        review_comment=order.review_comment,
        items=[
            OrderItemOut(
                id=i.id, farmer_id=i.farmer_id, product_id=i.product_id,
                quantity=i.quantity, price_per_unit=i.price_per_unit,
                subtotal=i.subtotal, status=i.status.value,
            ) for i in order.items
        ],
    )


# ---------------- Buyer-side ----------------

@router.post("/buyers/orders", response_model=OrderOut, status_code=201)
def create_order(payload: CreateOrderRequest, db: Session = Depends(get_db), buyer: Buyer = Depends(get_owned_buyer)):
    order = order_service.create_order_from_demand(db, buyer, payload)
    return _order_out(order)


@router.get("/buyers/orders", response_model=List[OrderOut])
def list_buyer_orders(db: Session = Depends(get_db), buyer: Buyer = Depends(get_owned_buyer)):
    orders = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.buyer_id == buyer.id)
        .order_by(Order.requested_at.desc())
        .all()
    )
    return [_order_out(o) for o in orders]


@router.get("/buyers/orders/{order_id}", response_model=OrderOut)
def get_buyer_order(order_id: int, db: Session = Depends(get_db), buyer: Buyer = Depends(get_owned_buyer)):
    order = order_service.get_order_for_buyer(db, buyer, order_id)
    return _order_out(order)


@router.post("/buyers/orders/{order_id}/confirm", response_model=ConfirmOrderResponse)
def confirm_order(order_id: int, db: Session = Depends(get_db), buyer: Buyer = Depends(get_owned_buyer)):
    order, client_secret, is_mock = order_service.confirm_and_pay(db, buyer, order_id)
    message = (
        "Running in Stripe dev/mock mode -- no real charge is created. "
        "Call /verify-payment with the returned payment_reference to finish the flow."
        if is_mock else None
    )
    return ConfirmOrderResponse(order=_order_out(order), payment_client_secret=client_secret, payment_is_mock=is_mock, message=message)


@router.post("/buyers/orders/{order_id}/verify-payment", response_model=OrderOut)
def verify_payment(order_id: int, payload: VerifyPaymentRequest, db: Session = Depends(get_db), buyer: Buyer = Depends(get_owned_buyer)):
    order = order_service.verify_payment_and_finalize(db, buyer, order_id, payload)
    return _order_out(order)


@router.post("/buyers/orders/{order_id}/cancel", response_model=OrderOut)
def cancel_order(order_id: int, db: Session = Depends(get_db), buyer: Buyer = Depends(get_owned_buyer)):
    order = order_service.cancel_order(db, buyer, order_id)
    return _order_out(order)


@router.post("/buyers/orders/{order_id}/review", response_model=OrderOut)
def review_order(order_id: int, payload: ReviewIn, db: Session = Depends(get_db), buyer: Buyer = Depends(get_owned_buyer)):
    order = order_service.submit_review(db, buyer, order_id, payload.rating, payload.comment)
    return _order_out(order)


# ---------------- Farmer-side ----------------

@router.get("/farmers/orders", response_model=List[OrderOut])
def list_farmer_orders(db: Session = Depends(get_db), farmer: Farmer = Depends(get_owned_farmer)):
    order_ids = [row[0] for row in db.query(OrderItem.order_id).filter(OrderItem.farmer_id == farmer.id).distinct().all()]
    if not order_ids:
        return []
    orders = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.id.in_(order_ids))
        .order_by(Order.requested_at.desc())
        .all()
    )
    return [_order_out(o) for o in orders]


@router.put("/farmers/order-items/{item_id}/status", response_model=OrderItemOut)
def update_order_item_status(item_id: int, payload: OrderItemStatusUpdate, db: Session = Depends(get_db), farmer: Farmer = Depends(get_owned_farmer)):
    item = order_service.update_order_item_status(db, farmer, item_id, payload.status)
    return OrderItemOut(
        id=item.id, farmer_id=item.farmer_id, product_id=item.product_id,
        quantity=item.quantity, price_per_unit=item.price_per_unit,
        subtotal=item.subtotal, status=item.status.value,
    )


@router.get("/farmers/earnings")
def get_earnings(db: Session = Depends(get_db), farmer: Farmer = Depends(get_owned_farmer)):
    """
    Earnings are computed only from order items belonging to orders that
    have actually been paid (payment_status == paid) -- not merely matched
    or confirmed, so this never overstates real revenue.
    """
    rows = (
        db.query(OrderItem)
        .join(Order, OrderItem.order_id == Order.id)
        .filter(OrderItem.farmer_id == farmer.id, Order.payment_status == PaymentStatus.paid)
        .all()
    )
    total_earned = round(sum(r.subtotal for r in rows), 2)
    delivered = [r for r in rows if r.status.value == "delivered"]
    in_progress = [r for r in rows if r.status.value != "delivered"]
    return {
        "total_earned": total_earned,
        "delivered_value": round(sum(r.subtotal for r in delivered), 2),
        "in_progress_value": round(sum(r.subtotal for r in in_progress), 2),
        "paid_order_items_count": len(rows),
    }
