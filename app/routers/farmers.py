"""
Farmer-facing endpoints: profile and product/inventory management.

/farmers/orders, /farmers/earnings and /farmers/forecasts are documented
here as clearly-marked stubs so the API surface exists for the frontend,
but they return HTTP 501 until order_service.py and demand_forecaster.py
are built in later phases -- per the spec's rule against fake functionality,
this is more honest than returning made-up data.
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_farmer
from app.models import User, Farmer, Product
from app.schemas import FarmerProfileIn, FarmerProfileOut, ProductIn, ProductUpdate, ProductOut

router = APIRouter(prefix="/farmers", tags=["farmers"])


def _get_owned_farmer(db: Session, user: User) -> Farmer:
    farmer = db.query(Farmer).filter(Farmer.user_id == user.id).first()
    if not farmer:
        raise HTTPException(
            status_code=404,
            detail={"success": False, "error": {"code": "FARMER_NOT_FOUND", "message": "Farmer profile not found"}},
        )
    return farmer


@router.post("/profile", response_model=FarmerProfileOut)
def create_or_update_profile(payload: FarmerProfileIn, db: Session = Depends(get_db), user: User = Depends(require_farmer)):
    farmer = db.query(Farmer).filter(Farmer.user_id == user.id).first()
    if not farmer:
        farmer = Farmer(user_id=user.id, **payload.model_dump())
        db.add(farmer)
    else:
        for field, value in payload.model_dump().items():
            setattr(farmer, field, value)
    db.commit()
    db.refresh(farmer)
    return farmer


@router.get("/profile", response_model=FarmerProfileOut)
def get_profile(db: Session = Depends(get_db), user: User = Depends(require_farmer)):
    return _get_owned_farmer(db, user)


@router.put("/profile", response_model=FarmerProfileOut)
def update_profile(payload: FarmerProfileIn, db: Session = Depends(get_db), user: User = Depends(require_farmer)):
    farmer = _get_owned_farmer(db, user)
    for field, value in payload.model_dump().items():
        setattr(farmer, field, value)
    db.commit()
    db.refresh(farmer)
    return farmer


@router.post("/{farmer_id}/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def add_product(farmer_id: int, payload: ProductIn, db: Session = Depends(get_db), user: User = Depends(require_farmer)):
    farmer = _get_owned_farmer(db, user)
    if farmer.id != farmer_id:
        raise HTTPException(
            status_code=403,
            detail={"success": False, "error": {"code": "FORBIDDEN", "message": "You can only add products to your own farm"}},
        )
    product = Product(farmer_id=farmer.id, **payload.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@router.get("/{farmer_id}/products", response_model=List[ProductOut])
def list_farmer_products(farmer_id: int, db: Session = Depends(get_db)):
    return db.query(Product).filter(Product.farmer_id == farmer_id).all()


@router.get("/products", response_model=List[ProductOut])
def list_my_products(db: Session = Depends(get_db), user: User = Depends(require_farmer)):
    farmer = _get_owned_farmer(db, user)
    return db.query(Product).filter(Product.farmer_id == farmer.id).all()


@router.put("/products/{product_id}", response_model=ProductOut)
def update_product(product_id: int, payload: ProductUpdate, db: Session = Depends(get_db), user: User = Depends(require_farmer)):
    farmer = _get_owned_farmer(db, user)
    product = db.query(Product).filter(Product.id == product_id, Product.farmer_id == farmer.id).first()
    if not product:
        raise HTTPException(
            status_code=404,
            detail={"success": False, "error": {"code": "PRODUCT_NOT_FOUND", "message": "Product not found"}},
        )
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(product, field, value)
    db.commit()
    db.refresh(product)
    return product


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, db: Session = Depends(get_db), user: User = Depends(require_farmer)):
    farmer = _get_owned_farmer(db, user)
    product = db.query(Product).filter(Product.id == product_id, Product.farmer_id == farmer.id).first()
    if not product:
        raise HTTPException(
            status_code=404,
            detail={"success": False, "error": {"code": "PRODUCT_NOT_FOUND", "message": "Product not found"}},
        )
    db.delete(product)
    db.commit()
    return None


# --- Stubs for endpoints that depend on order_service.py / demand_forecaster.py ---

@router.get("/orders")
def list_farmer_orders():
    raise HTTPException(
        status_code=501,
        detail={"success": False, "error": {"code": "NOT_IMPLEMENTED", "message": "Order management ships in build phase 2 (order_service.py)"}},
    )


@router.get("/earnings")
def get_earnings():
    raise HTTPException(
        status_code=501,
        detail={"success": False, "error": {"code": "NOT_IMPLEMENTED", "message": "Earnings reporting ships in build phase 2, once orders exist"}},
    )


@router.get("/forecasts")
def get_forecasts():
    raise HTTPException(
        status_code=501,
        detail={"success": False, "error": {"code": "NOT_IMPLEMENTED", "message": "Demand forecasting ships in build phase 3 (demand_forecaster.py)"}},
    )
