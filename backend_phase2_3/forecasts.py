"""
Demand forecasting endpoint (spec section 17).
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.schemas import ForecastResponse
from app.services.demand_forecaster import forecast_demand

router = APIRouter(prefix="/forecasts", tags=["forecasts"])


@router.get("/demand", response_model=ForecastResponse)
def get_demand_forecast(
    category: str = Query(..., description="Product category, e.g. 'vegetables'"),
    days_ahead: int = Query(7, ge=1, le=30),
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    return forecast_demand(db, category, days_ahead)
