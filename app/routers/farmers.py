"""
Farmer-facing endpoints: profile, product/inventory management,
and demand forecasting.

Order management and earnings are implemented in orders.py.
"""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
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


router = APIRouter(
    prefix="/farmers",
    tags=["farmers"],
)


# ============================================================
# Farm identity
# ============================================================

def build_farm_identity_key(
    farm_name: str,
    latitude: float,
    longitude: float,
) -> str:
    """
    Create a stable identity key for a physical farm.

    The same normalized farm name + coordinates represents
    the same farm.
    """

    normalized_name = " ".join(
        farm_name.strip().lower().split()
    )

    normalized_latitude = round(float(latitude), 5)
    normalized_longitude = round(float(longitude), 5)

    return (
        f"{normalized_name}|"
        f"{normalized_latitude:.5f}|"
        f"{normalized_longitude:.5f}"
    )


# ============================================================
# Helpers
# ============================================================

def _get_owned_farmer(
    db: Session,
    user: User,
) -> Farmer:
    farmer = (
        db.query(Farmer)
        .filter(Farmer.user_id == user.id)
        .first()
    )

    if not farmer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "success": False,
                "error": {
                    "code": "FARMER_NOT_FOUND",
                    "message": "Farmer profile not found",
                },
            },
        )

    return farmer


def _check_duplicate_farm(
    db: Session,
    farm_identity_key: str,
    user_id: int,
    farmer_id: int | None = None,
) -> None:
    """
    Prevent another farmer account from registering the
    same physical farm.
    """

    query = (
        db.query(Farmer)
        .filter(
            Farmer.farm_identity_key == farm_identity_key,
            Farmer.user_id != user_id,
        )
    )

    if farmer_id is not None:
        query = query.filter(Farmer.id != farmer_id)

    duplicate = query.first()

    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "success": False,
                "error": {
                    "code": "FARM_ALREADY_REGISTERED",
                    "message": (
                        "This farm is already registered "
                        "under another farmer account."
                    ),
                },
            },
        )


# ============================================================
# Farmer profile
# ============================================================

@router.post(
    "/profile",
    response_model=FarmerProfileOut,
)
def create_or_update_profile(
    payload: FarmerProfileIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_farmer),
):
    """
    Create or update the authenticated farmer profile.

    Duplicate farm identities are rejected.

    Farm identity:
        normalized farm name + latitude + longitude
    """

    payload_data = payload.model_dump()

    farm_identity_key = build_farm_identity_key(
        payload_data["farm_name"],
        payload_data["latitude"],
        payload_data["longitude"],
    )

    farmer = (
        db.query(Farmer)
        .filter(Farmer.user_id == user.id)
        .first()
    )

    # --------------------------------------------------------
    # Check duplicate physical farm
    # --------------------------------------------------------

    _check_duplicate_farm(
        db=db,
        farm_identity_key=farm_identity_key,
        user_id=user.id,
        farmer_id=farmer.id if farmer else None,
    )

    # --------------------------------------------------------
    # Create farmer profile
    # --------------------------------------------------------

    if not farmer:
        farmer = Farmer(
            user_id=user.id,
            **payload_data,
            farm_identity_key=farm_identity_key,
        )

        db.add(farmer)

    # --------------------------------------------------------
    # Update existing farmer profile
    # --------------------------------------------------------

    else:
        for field, value in payload_data.items():
            setattr(
                farmer,
                field,
                value,
            )

        farmer.farm_identity_key = farm_identity_key

    try:
        db.commit()

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "success": False,
                "error": {
                    "code": "DUPLICATE_FARM",
                    "message": (
                        "This farm is already registered "
                        "by another farmer account."
                    ),
                },
            },
        )

    db.refresh(farmer)

    return farmer


@router.get(
    "/profile",
    response_model=FarmerProfileOut,
)
def get_my_profile(
    db: Session = Depends(get_db),
    user: User = Depends(require_farmer),
):
    """
    Return the authenticated farmer's profile.
    """

    return _get_owned_farmer(
        db=db,
        user=user,
    )


@router.put(
    "/profile",
    response_model=FarmerProfileOut,
)
def update_my_profile(
    payload: FarmerProfileIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_farmer),
):
    """
    Update the authenticated farmer's profile.

    A farmer cannot change their profile to an already
    registered physical farm.
    """

    farmer = _get_owned_farmer(
        db=db,
        user=user,
    )

    payload_data = payload.model_dump()

    farm_identity_key = build_farm_identity_key(
        payload_data["farm_name"],
        payload_data["latitude"],
        payload_data["longitude"],
    )

    _check_duplicate_farm(
        db=db,
        farm_identity_key=farm_identity_key,
        user_id=user.id,
        farmer_id=farmer.id,
    )

    for field, value in payload_data.items():
        setattr(
            farmer,
            field,
            value,
        )

    farmer.farm_identity_key = farm_identity_key

    try:
        db.commit()

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "success": False,
                "error": {
                    "code": "DUPLICATE_FARM",
                    "message": (
                        "This farm is already registered "
                        "by another farmer account."
                    ),
                },
            },
        )

    db.refresh(farmer)

    return farmer


# ============================================================
# Products
# ============================================================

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
    farmer = _get_owned_farmer(
        db=db,
        user=user,
    )

    if farmer.id != farmer_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "success": False,
                "error": {
                    "code": "FORBIDDEN",
                    "message": (
                        "You can only add products "
                        "to your own farm"
                    ),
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


@router.get(
    "/{farmer_id}/products",
    response_model=List[ProductOut],
)
def list_farmer_products(
    farmer_id: int,
    db: Session = Depends(get_db),
):
    return (
        db.query(Product)
        .filter(Product.farmer_id == farmer_id)
        .all()
    )


@router.get(
    "/products",
    response_model=List[ProductOut],
)
def list_my_products(
    db: Session = Depends(get_db),
    user: User = Depends(require_farmer),
):
    farmer = _get_owned_farmer(
        db=db,
        user=user,
    )

    return (
        db.query(Product)
        .filter(Product.farmer_id == farmer.id)
        .all()
    )


@router.put(
    "/products/{product_id}",
    response_model=ProductOut,
)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_farmer),
):
    farmer = _get_owned_farmer(
        db=db,
        user=user,
    )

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
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "success": False,
                "error": {
                    "code": "PRODUCT_NOT_FOUND",
                    "message": "Product not found",
                },
            },
        )

    for field, value in payload.model_dump(
        exclude_unset=True
    ).items():
        setattr(
            product,
            field,
            value,
        )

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
    farmer = _get_owned_farmer(
        db=db,
        user=user,
    )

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
            status_code=status.HTTP_404_NOT_FOUND,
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


# ============================================================
# Demand forecasting
# ============================================================

@router.get(
    "/forecasts",
    response_model=ForecastResponse,
)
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

    The underlying forecasting service uses only paid-order
    history. When there is not enough history, it returns
    available=False instead of fabricating a prediction.
    """

    return forecast_demand(
        db=db,
        category=category,
        days_ahead=days_ahead,
    )