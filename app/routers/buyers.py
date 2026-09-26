"""
Buyer-facing endpoints: profile management and demand submission.

Order creation/confirmation/payment lives in order_service.py, planned for
build phase 2. /buyers/demand here runs the live matching engine and returns
the proposed allocation so the frontend can show it to the buyer -- it does
not yet create an order or reserve inventory. That reservation must happen
inside a database transaction (to prevent overselling across concurrent
buyers), which is exactly what order_service.py will add.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_buyer
from app.models import User, Buyer
from app.schemas import BuyerProfileIn, BuyerProfileOut, DemandRequest, MatchResult
from app.services.farmer_matching import match_farmers_for_demand

router = APIRouter(prefix="/buyers", tags=["buyers"])


def _get_owned_buyer(db: Session, user: User) -> Buyer:
    buyer = db.query(Buyer).filter(Buyer.user_id == user.id).first()
    if not buyer:
        raise HTTPException(
            status_code=404,
            detail={"success": False, "error": {"code": "BUYER_NOT_FOUND", "message": "Buyer profile not found"}},
        )
    return buyer


@router.get("/profile", response_model=BuyerProfileOut)
def get_profile(db: Session = Depends(get_db), user: User = Depends(require_buyer)):
    return _get_owned_buyer(db, user)


@router.put("/profile", response_model=BuyerProfileOut)
def update_profile(payload: BuyerProfileIn, db: Session = Depends(get_db), user: User = Depends(require_buyer)):
    buyer = _get_owned_buyer(db, user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(buyer, field, value)
    db.commit()
    db.refresh(buyer)
    return buyer


@router.post("/demand", response_model=MatchResult)
def create_demand(payload: DemandRequest, db: Session = Depends(get_db), user: User = Depends(require_buyer)):
    return match_farmers_for_demand(db, payload)


# --- Stubs for endpoints that depend on order_service.py (build phase 2) ---

@router.get("/orders")
def list_orders():
    raise HTTPException(status_code=501, detail={"success": False, "error": {"code": "NOT_IMPLEMENTED", "message": "Order management ships in build phase 2"}})


@router.get("/orders/{order_id}")
def get_order(order_id: int):
    raise HTTPException(status_code=501, detail={"success": False, "error": {"code": "NOT_IMPLEMENTED", "message": "Order management ships in build phase 2"}})


@router.post("/orders/{order_id}/confirm")
def confirm_order(order_id: int):
    raise HTTPException(status_code=501, detail={"success": False, "error": {"code": "NOT_IMPLEMENTED", "message": "Order confirmation and Stripe payment ship in build phase 2"}})


@router.post("/orders/{order_id}/cancel")
def cancel_order(order_id: int):
    raise HTTPException(status_code=501, detail={"success": False, "error": {"code": "NOT_IMPLEMENTED", "message": "Order management ships in build phase 2"}})


@router.post("/orders/{order_id}/review")
def review_order(order_id: int):
    raise HTTPException(status_code=501, detail={"success": False, "error": {"code": "NOT_IMPLEMENTED", "message": "Reviews ship after order fulfillment, in build phase 2"}})
