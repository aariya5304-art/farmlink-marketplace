"""
Pydantic schemas for the Farm-to-Buyer Marketplace API.

Includes:
- Authentication/profile schemas
- Farmer/product schemas
- Buyer schemas
- Demand/matching schemas
- Order schemas
- Direct UPI payment schemas
- Route preview schemas
- Forecasting schemas
"""

from datetime import datetime
from typing import List, Optional, Literal

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    ConfigDict,
)


# ============================================================
# AUTHENTICATION
# ============================================================

class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    name: str
    phone: Optional[str] = None
    user_type: Literal["farmer", "buyer"]

    # Farmer registration fields
    farm_name: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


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


# ============================================================
# FARMER PROFILE
# ============================================================

class FarmerProfileIn(BaseModel):
    farm_name: str
    latitude: float
    longitude: float
    certification: Optional[str] = None
    farming_methods: Optional[str] = None
    upi_id: Optional[str] = None


class FarmerProfileOut(FarmerProfileIn):
    id: int
    user_id: int
    active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================
# PRODUCTS
# ============================================================

class ProductIn(BaseModel):
    name: str
    category: str
    price_per_unit: float = Field(gt=0)
    unit_type: str
    current_quantity: float = Field(ge=0)
    quality_rating: float = Field(
        default=4.0,
        ge=0,
        le=5,
    )
    available: bool = True


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    price_per_unit: Optional[float] = Field(
        default=None,
        gt=0,
    )
    unit_type: Optional[str] = None
    current_quantity: Optional[float] = Field(
        default=None,
        ge=0,
    )
    quality_rating: Optional[float] = Field(
        default=None,
        ge=0,
        le=5,
    )
    available: Optional[bool] = None


class ProductOut(ProductIn):
    id: int
    farmer_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================
# BUYER PROFILE
# ============================================================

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


# ============================================================
# DEMAND / FARMER MATCHING
# ============================================================

class DemandRequest(BaseModel):
    product_name: str
    category: str
    quantity_needed: float = Field(gt=0)
    unit_type: str
    buyer_latitude: Optional[float] = None
    buyer_longitude: Optional[float] = None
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


# ============================================================
# ORDER CREATION
# ============================================================

class CreateOrderRequest(BaseModel):
    product_name: str
    category: str
    quantity_needed: float = Field(gt=0)
    unit_type: str

    buyer_latitude: Optional[float] = None
    buyer_longitude: Optional[float] = None

    delivery_address: str


# ============================================================
# ORDER ITEMS
# ============================================================

class OrderItemOut(BaseModel):
    id: int

    farmer_id: int
    product_id: int

    quantity: float
    price_per_unit: float
    subtotal: float

    status: str

    model_config = ConfigDict(from_attributes=True)


class OrderItemStatusUpdate(BaseModel):
    status: Literal[
        "pending",
        "confirmed",
        "shipped",
        "delivered",
    ]


# ============================================================
# ORDER RESPONSE
# ============================================================

class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = None


class OrderOut(BaseModel):
    id: int
    buyer_id: int

    status: str

    total_price: Optional[float] = None
    product_subtotal: Optional[float] = None
    delivery_cost: Optional[float] = None

    route_distance_km: Optional[float] = None
    route_duration_minutes: Optional[float] = None
    route_is_mock: bool

    # Direct UPI payment
    payment_status: str
    payment_reference: Optional[str] = None
    payment_is_mock: bool
    paid_at: Optional[datetime] = None

    delivery_address: str

    requested_at: datetime
    completed_at: Optional[datetime] = None

    rating: Optional[int] = None
    review_comment: Optional[str] = None

    items: List[OrderItemOut] = Field(
        default_factory=list
    )

    model_config = ConfigDict(from_attributes=True)


# ============================================================
# DIRECT UPI PAYMENT
# ============================================================

class FarmerUPIInfo(BaseModel):
    """
    UPI payment information for one farmer participating
    in a potentially multi-farmer order.
    """

    farmer_id: int
    farm_name: str
    upi_id: str

    # Amount that belongs to this farmer.
    # These fields allow the buyer to know exactly how much
    # to pay to each farmer.
    quantity: Optional[float] = None
    amount_due: Optional[float] = None


class ConfirmOrderResponse(BaseModel):
    """
    Returned after an order is confirmed/reserved.

    The buyer pays farmers directly through UPI.
    """

    order: OrderOut

    payment_method: str = "upi_direct"

    farmer_upi_ids: List[FarmerUPIInfo] = Field(
        default_factory=list
    )

    payment_is_mock: bool = False

    message: Optional[str] = None


class SubmitPaymentRequest(BaseModel):
    """
    Buyer submits the UPI transaction reference/UTR
    after paying the farmer(s).
    """

    utr: str = Field(
        min_length=4,
        max_length=255,
    )


class AcknowledgePaymentRequest(BaseModel):
    """
    Farmer acknowledges that the payment was actually
    received in their bank/UPI account.
    """

    utr: str = Field(
        min_length=4,
        max_length=255,
    )

    note: Optional[str] = Field(
        default=None,
        max_length=500,
    )


# ============================================================
# ROUTE PREVIEW
# ============================================================

class RouteStop(BaseModel):
    label: str
    latitude: float
    longitude: float


class RoutePreviewRequest(BaseModel):
    farmer_ids: List[int] = Field(
        min_length=1
    )

    buyer_latitude: Optional[float] = None
    buyer_longitude: Optional[float] = None


class RouteOut(BaseModel):
    ordered_stops: List[RouteStop] = Field(
        default_factory=list
    )

    total_distance_km: float = 0.0
    estimated_duration_minutes: float = 0.0

    delivery_cost: float = 100.0

    is_mock: bool = False

    message: Optional[str] = None

    @property
    def stops(self) -> List[RouteStop]:
        return self.ordered_stops

    @property
    def distance_km(self) -> float:
        return self.total_distance_km

    @property
    def duration_minutes(self) -> float:
        return self.estimated_duration_minutes


# ============================================================
# FORECASTING
# ============================================================

class ForecastPoint(BaseModel):
    product_category: str
    forecast_date: datetime

    predicted_quantity: float
    confidence_score: float

    model_config = ConfigDict(
        from_attributes=True
    )


ForecastItem = ForecastPoint


class ForecastResponse(BaseModel):
    forecasts: List[ForecastPoint]