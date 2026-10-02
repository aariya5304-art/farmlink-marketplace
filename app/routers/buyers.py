"""
Buyer-facing endpoints.

Buyer profile management and demand submission live here.

Order creation, confirmation, payment, cancellation and reviews are
implemented in app/routers/orders.py.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_buyer
from app.models import User, Buyer
from app.schemas import (
    BuyerProfileIn,
    BuyerProfileOut,
    DemandRequest,
    MatchResult,
)
from app.services.farmer_matching import match_farmers_for_demand


router = APIRouter(
    prefix="/buyers",
    tags=["buyers"],
)


def _get_owned_buyer(db: Session, user: User) -> Buyer:
    """
    Return the buyer profile belonging to the authenticated user.
    """

    buyer = (
        db.query(Buyer)
        .filter(Buyer.user_id == user.id)
        .first()
    )

    if not buyer:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "error": {
                    "code": "BUYER_NOT_FOUND",
                    "message": "Buyer profile not found",
                },
            },
        )

    return buyer


@router.get(
    "/profile",
    response_model=BuyerProfileOut,
)
def get_profile(
    db: Session = Depends(get_db),
    user: User = Depends(require_buyer),
):
    """
    Get the authenticated buyer's profile.
    """

    return _get_owned_buyer(db, user)


@router.put(
    "/profile",
    response_model=BuyerProfileOut,
)
def update_profile(
    payload: BuyerProfileIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_buyer),
):
    """
    Update the authenticated buyer's profile.
    """

    buyer = _get_owned_buyer(db, user)

    for field, value in payload.model_dump(
        exclude_unset=True
    ).items():
        setattr(buyer, field, value)

    db.commit()
    db.refresh(buyer)

    return buyer


@router.post(
    "/demand",
    response_model=MatchResult,
)
def create_demand(
    payload: DemandRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_buyer),
):
    """
    Submit a buyer demand request.

    This performs farmer/product matching and returns the proposed
    allocation. It does not create an order or reserve inventory.

    Actual order creation and inventory reservation are handled by
    app/routers/orders.py and app/services/order_service.py.
    """

    return match_farmers_for_demand(
        db,
        payload,
    )