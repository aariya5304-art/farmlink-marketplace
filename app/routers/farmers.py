"""
Farmer-facing endpoints: profile, product/inventory management,
and demand forecasting.

Order management and earnings are implemented in orders.py.
"""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_farmer
from app.models import User, Farmer, Product
from app.schemas import (
    FarmerProfileIn,
    FarmerProfileOut,
    ProductIn,
    ProductUpdate,
    ProductOut,
    ForecastResponse,
)
from app.services.demand_forecaster import forecast_demand

router = APIRouter(prefix="/farmers", tags=["farmers"])


def _get_owned_farmer(db: Session, user: User) -> Farmer:
    farmer = db.query(Farmer).filter(Farmer.user_id == user.id).first()

    if not farmer:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "error": {
                    "code": "FARMER_NOT_FOUND",
                    "message": "Farmer profile not found",
                },
            },
        )

    return farmer


# ---------------- Farmer profile ----------------

@router.post("/profile", response_model=FarmerProfileOut)
def create_or_update_profile(
    payload: FarmerProfileIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_farmer),
):
    farmer = db.query(Farmer).filter(Farmer.user_id == user.id).first()

    if not farmer:
        farmer = Farmer(
            user_id=user.id,
            **payload.model_dump(),
        )
        db.add(farmer)
    else:
        for field, value in payload.model_dump().items():
            setattr(farmer, field, value)

    db.commit()
    db.refresh(farmer)

    return farmer


@router.get("/profile", response_model=FarmerProfileOut)
def get_profile(
    db: Session = Depends(get_db),
    user: User = Depends(require_farmer),
):
    return _get_owned_farmer(db, user)


@router.put("/profile", response_model=FarmerProfileOut)
def update_profile(
    payload: FarmerProfileIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_farmer),
):
    farmer = _get_owned_farmer(db, user)

    for field, value in payload.model_dump().items():
        setattr(farmer, field, value)

    db.commit()
    db.refresh(farmer)

    return farmer


# ---------------- Products ----------------

@router.post(
    "/{farmer_id}/products",
    response_model=ProductOut,
    status_code=status.HTTP_201_CREATED,
)
def add_product(
    farmer_id: int,
    payload: ProductIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_farmer),
):
    farmer = _get_owned_farmer(db, user)

    if farmer.id != farmer_id:
        raise HTTPException(
            status_code=403,
            detail={
                "success": False,
                "error": {
                    "code": "FORBIDDEN",
                    "message": "You can only add products to your own farm",
                },
            },
        )

    product = Product(
        farmer_id=farmer.id,
        **payload.model_dump(),
    )

    db.add(product)
    db.commit()
    db.refresh(product)

    return product


@router.get("/{farmer_id}/products", response_model=List[ProductOut])
def list_farmer_products(
    farmer_id: int,
    db: Session = Depends(get_db),
):
    return (
        db.query(Product)
        .filter(Product.farmer_id == farmer_id)
        .all()
    )


@router.get("/products", response_model=List[ProductOut])
def list_my_products(
    db: Session = Depends(get_db),
    user: User = Depends(require_farmer),
):
    farmer = _get_owned_farmer(db, user)

    return (
        db.query(Product)
        .filter(Product.farmer_id == farmer.id)
        .all()
    )


@router.put("/products/{product_id}", response_model=ProductOut)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_farmer),
):
    farmer = _get_owned_farmer(db, user)

    product = (
        db.query(Product)
        .filter(
            Product.id == product_id,
            Product.farmer_id == farmer.id,
        )
        .first()
    )

    if not product:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "error": {
                    "code": "PRODUCT_NOT_FOUND",
                    "message": "Product not found",
                },
            },
        )

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(product, field, value)

    db.commit()
    db.refresh(product)

    return product


@router.delete(
    "/products/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_farmer),
):
    farmer = _get_owned_farmer(db, user)

    product = (
        db.query(Product)
        .filter(
            Product.id == product_id,
            Product.farmer_id == farmer.id,
        )
        .first()
    )

    if not product:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "error": {
                    "code": "PRODUCT_NOT_FOUND",
                    "message": "Product not found",
                },
            },
        )

    db.delete(product)
    db.commit()

    return None


# ---------------- Demand forecasting ----------------

@router.get("/forecasts", response_model=ForecastResponse)
def get_forecasts(
    category: str = Query(
        ...,
        description="Product category, e.g. 'vegetables'",
    ),
    days_ahead: int = Query(
        7,
        ge=1,
        le=30,
        description="Number of future days to forecast",
    ),
    db: Session = Depends(get_db),
    _user: User = Depends(require_farmer),
):
    """
    Return a demand forecast for a product category.

    The underlying forecasting service uses only paid-order history.
    When there is not enough history, it returns available=False instead
    of fabricating a prediction.
    """
    return forecast_demand(
        db=db,
        category=category,
        days_ahead=days_ahead,
    )