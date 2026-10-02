"""
Admin endpoints (spec section 3): read-only visibility for platform
operators. Kept intentionally minimal/read-only for this build -- account
suspension, refunds, etc. aren't implemented, so this doesn't pretend to
offer them.

There's no self-serve way to become an admin (UserRegister only accepts
"farmer"/"buyer" -- see schemas.py), matching the spec's note that admin
accounts are provisioned separately. seed_data.py creates one for local
development.
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import require_admin
from app.models import User, Farmer, Buyer, Product, Order, PaymentStatus
from app.schemas import UserOut, FarmerProfileOut, BuyerProfileOut, ProductOut, OrderOut, OrderItemOut

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=List[UserOut])
def list_users(db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    return db.query(User).all()


@router.get("/farmers", response_model=List[FarmerProfileOut])
def list_farmers(db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    return db.query(Farmer).all()


@router.get("/buyers", response_model=List[BuyerProfileOut])
def list_buyers(db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    return db.query(Buyer).all()


@router.get("/products", response_model=List[ProductOut])
def list_products(db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    return db.query(Product).all()


@router.get("/orders", response_model=List[OrderOut])
def list_orders(
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    query = db.query(Order).options(joinedload(Order.items))
    if status_filter:
        query = query.filter(Order.status == status_filter)
    orders = query.order_by(Order.requested_at.desc()).all()
    return [
        OrderOut(
            id=o.id, buyer_id=o.buyer_id, status=o.status.value, total_price=o.total_price,
            product_subtotal=o.product_subtotal, delivery_cost=o.delivery_cost,
            route_distance_km=o.route_distance_km, route_duration_minutes=o.route_duration_minutes,
            route_is_mock=o.route_is_mock, payment_status=o.payment_status.value,
            payment_reference=o.payment_reference, payment_is_mock=o.payment_is_mock,
            delivery_address=o.delivery_address, requested_at=o.requested_at,
            completed_at=o.completed_at, rating=o.rating, review_comment=o.review_comment,
            items=[
                OrderItemOut(id=i.id, farmer_id=i.farmer_id, product_id=i.product_id, quantity=i.quantity,
                              price_per_unit=i.price_per_unit, subtotal=i.subtotal, status=i.status.value)
                for i in o.items
            ],
        ) for o in orders
    ]


@router.get("/analytics")
def platform_analytics(db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    total_users = db.query(User).count()
    total_farmers = db.query(Farmer).count()
    total_buyers = db.query(Buyer).count()
    total_products = db.query(Product).count()
    total_orders = db.query(Order).count()
    paid_orders = db.query(Order).filter(Order.payment_status == PaymentStatus.paid).all()
    gross_revenue = round(sum(o.total_price or 0 for o in paid_orders), 2)

    return {
        "total_users": total_users,
        "total_farmers": total_farmers,
        "total_buyers": total_buyers,
        "total_products": total_products,
        "total_orders": total_orders,
        "paid_orders": len(paid_orders),
        "gross_revenue": gross_revenue,
    }
