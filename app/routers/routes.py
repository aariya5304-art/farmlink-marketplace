"""
Standalone route-preview endpoint. Not required by the buyer journey
(order confirmation computes its own authoritative route -- see
order_service.py) but useful for the frontend to show a route estimate
earlier, and matches the routers/routes.py file the spec's folder
structure calls for (section 27).
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Farmer
from app.schemas import RoutePreviewRequest, RouteOut, RouteStop
from app.services.route_optimizer import compute_route

router = APIRouter(prefix="/routes", tags=["routes"])


@router.post("/preview", response_model=RouteOut)
def preview_route(payload: RoutePreviewRequest, db: Session = Depends(get_db), _user=Depends(get_current_user)):
    farmers = db.query(Farmer).filter(Farmer.id.in_(payload.farmer_ids)).all()
    if len(farmers) != len(set(payload.farmer_ids)):
        raise HTTPException(status_code=404, detail={"success": False, "error": {"code": "FARMER_NOT_FOUND", "message": "One or more farmer_ids were not found"}})

    stops = [RouteStop(label=f.farm_name, latitude=f.latitude, longitude=f.longitude) for f in farmers]
    return compute_route(stops, payload.buyer_latitude, payload.buyer_longitude)
