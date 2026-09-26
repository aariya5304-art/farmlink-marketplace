"""
Pydantic schemas: request/response models for the API.
"""
from datetime import datetime
from typing import List, Optional, Literal

from pydantic import BaseModel, EmailStr, Field, ConfigDict


# ---------- Auth ----------

class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    name: str
    phone: Optional[str] = None
    user_type: Literal["farmer", "buyer"]  # admin accounts are provisioned separately


class UserOut(BaseModel):
    id: int
    email: EmailStr
    name: str
    phone: Optional[str] = None
    user_type: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# ---------- Farmer ----------

class FarmerProfileIn(BaseModel):
    farm_name: str
    latitude: float
    longitude: float
    certification: Optional[str] = None
    farming_methods: Optional[str] = None


class FarmerProfileOut(FarmerProfileIn):
    id: int
    user_id: int
    active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProductIn(BaseModel):
    name: str
    category: str
    price_per_unit: float = Field(gt=0)
    unit_type: str
    current_quantity: float = Field(ge=0)
    quality_rating: float = Field(default=4.0, ge=0, le=5)
    available: bool = True


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    price_per_unit: Optional[float] = Field(default=None, gt=0)
    unit_type: Optional[str] = None
    current_quantity: Optional[float] = Field(default=None, ge=0)
    quality_rating: Optional[float] = Field(default=None, ge=0, le=5)
    available: Optional[bool] = None


class ProductOut(ProductIn):
    id: int
    farmer_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------- Buyer ----------

class BuyerProfileIn(BaseModel):
    business_name: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class BuyerProfileOut(BuyerProfileIn):
    id: int
    user_id: int
    average_rating: Optional[float] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------- Demand / Matching ----------

class DemandRequest(BaseModel):
    product_name: str
    category: str
    quantity_needed: float = Field(gt=0)
    unit_type: str
    buyer_latitude: float
    buyer_longitude: float
    delivery_address: str


class FarmerAllocation(BaseModel):
    farmer_id: int
    farm_name: str
    product_id: int
    product_name: str
    price_per_unit: float
    quality_rating: float
    distance_km: float
    available_quantity: float
    allocated_quantity: float
    subtotal: float
    match_score: float


class MatchResult(BaseModel):
    fulfillable: bool
    total_allocated: float
    quantity_requested: float
    allocations: List[FarmerAllocation]
    product_subtotal: float
    message: Optional[str] = None
