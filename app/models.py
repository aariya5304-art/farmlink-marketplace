"""
SQLAlchemy models for the Farm-to-Buyer Marketplace.

Includes:
- Phase 1 users, farmers, buyers, products
- Phase 2 orders, order items, payment state
- Phase 3 demand forecasts
"""

import enum
from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    ForeignKey,
    DateTime,
    Enum as SAEnum,
    Text,
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


# ============================================================
# ENUMS
# ============================================================

class UserType(str, enum.Enum):
    farmer = "farmer"
    buyer = "buyer"
    admin = "admin"


class OrderStatus(str, enum.Enum):
    requested = "requested"
    matched = "matched"
    confirmed = "confirmed"
    in_transit = "in_transit"
    delivered = "delivered"
    cancelled = "cancelled"


class OrderItemStatus(str, enum.Enum):
    pending = "pending"
    confirmed = "confirmed"
    shipped = "shipped"
    delivered = "delivered"


class PaymentStatus(str, enum.Enum):
    unpaid = "unpaid"
    pending = "pending"
    paid = "paid"
    failed = "failed"


# ============================================================
# USER
# ============================================================

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    email = Column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )

    password_hash = Column(
        String(255),
        nullable=False,
    )

    name = Column(
        String(255),
        nullable=False,
    )

    phone = Column(
        String(32),
        nullable=True,
    )

    user_type = Column(
        SAEnum(UserType),
        nullable=False,
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    farmer = relationship(
        "Farmer",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )

    buyer = relationship(
        "Buyer",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )


# ============================================================
# FARMER
# ============================================================

class Farmer(Base):
    __tablename__ = "farmers"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    farm_name = Column(
        String(255),
        nullable=False,
    )

    latitude = Column(
        Float,
        nullable=False,
    )

    longitude = Column(
        Float,
        nullable=False,
    )

    # Unique identity of the physical farm.
    #
    # Format:
    # normalized farm name | rounded latitude | rounded longitude
    #
    # Example:
    # green valley farm|13.123456|80.123456
    farm_identity_key = Column(
        String(512),
        nullable=True,
        unique=True,
        index=True,
    )

    certification = Column(
        String(255),
        nullable=True,
    )

    farming_methods = Column(
        String(255),
        nullable=True,
    )

    upi_id = Column(
        String(255),
        nullable=True,
    )

    active = Column(
        Boolean,
        default=True,
        nullable=False,
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    user = relationship(
        "User",
        back_populates="farmer",
    )

    products = relationship(
        "Product",
        back_populates="farmer",
        cascade="all, delete-orphan",
    )

    order_items = relationship(
        "OrderItem",
        back_populates="farmer",
    )

    __table_args__ = (
        Index(
            "ix_farmers_location",
            "latitude",
            "longitude",
        ),
    )

# ============================================================
# PRODUCT
# ============================================================

class Product(Base):
    __tablename__ = "products"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    farmer_id = Column(
        Integer,
        ForeignKey("farmers.id", ondelete="CASCADE"),
        nullable=False,
    )

    name = Column(
        String(255),
        nullable=False,
    )

    category = Column(
        String(100),
        nullable=False,
        index=True,
    )

    price_per_unit = Column(
        Float,
        nullable=False,
    )

    unit_type = Column(
        String(32),
        nullable=False,
    )

    current_quantity = Column(
        Float,
        nullable=False,
        default=0,
    )

    quality_rating = Column(
        Float,
        nullable=False,
        default=4.0,
    )

    available = Column(
        Boolean,
        default=True,
        nullable=False,
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    farmer = relationship(
        "Farmer",
        back_populates="products",
    )

    order_items = relationship(
        "OrderItem",
        back_populates="product",
    )

    __table_args__ = (
        Index(
            "ix_products_category_available",
            "category",
            "available",
        ),
    )


# ============================================================
# BUYER
# ============================================================

class Buyer(Base):
    __tablename__ = "buyers"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    business_name = Column(
        String(255),
        nullable=True,
    )

    latitude = Column(
        Float,
        nullable=True,
    )

    longitude = Column(
        Float,
        nullable=True,
    )

    average_rating = Column(
        Float,
        nullable=True,
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    user = relationship(
        "User",
        back_populates="buyer",
    )

    orders = relationship(
        "Order",
        back_populates="buyer",
        cascade="all, delete-orphan",
    )


# ============================================================
# ORDER
# ============================================================

class Order(Base):
    __tablename__ = "orders"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    buyer_id = Column(
        Integer,
        ForeignKey("buyers.id", ondelete="CASCADE"),
        nullable=False,
    )

    status = Column(
        SAEnum(OrderStatus),
        default=OrderStatus.requested,
        nullable=False,
    )

    # Product pricing
    product_subtotal = Column(
        Float,
        nullable=True,
    )

    delivery_cost = Column(
        Float,
        nullable=True,
    )

    total_price = Column(
        Float,
        nullable=True,
    )

    # Buyer delivery location
    delivery_address = Column(
        Text,
        nullable=False,
    )

    buyer_latitude = Column(
        Float,
        nullable=True,
    )

    buyer_longitude = Column(
        Float,
        nullable=True,
    )

    # Route information
    route_distance_km = Column(
        Float,
        nullable=True,
    )

    route_duration_minutes = Column(
        Float,
        nullable=True,
    )

    route_is_mock = Column(
        Boolean,
        default=True,
        nullable=False,
    )

    # Payment information
    payment_status = Column(
        SAEnum(PaymentStatus),
        default=PaymentStatus.unpaid,
        nullable=False,
    )

    payment_reference = Column(
        String(255),
        nullable=True,
    )

    payment_is_mock = Column(
        Boolean,
        default=False,
        nullable=False,
    )

    paid_at = Column(
        DateTime,
        nullable=True,
    )

    # Dates
    requested_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    scheduled_delivery = Column(
        DateTime,
        nullable=True,
    )

    completed_at = Column(
        DateTime,
        nullable=True,
    )

    # Review
    rating = Column(
        Integer,
        nullable=True,
    )

    review_comment = Column(
        Text,
        nullable=True,
    )

    buyer = relationship(
        "Buyer",
        back_populates="orders",
    )

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
    )


# ============================================================
# ORDER ITEM
# ============================================================

class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    order_id = Column(
        Integer,
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
    )

    farmer_id = Column(
        Integer,
        ForeignKey("farmers.id"),
        nullable=False,
    )

    product_id = Column(
        Integer,
        ForeignKey("products.id"),
        nullable=False,
    )

    quantity = Column(
        Float,
        nullable=False,
    )

    price_per_unit = Column(
        Float,
        nullable=False,
    )

    subtotal = Column(
        Float,
        nullable=False,
    )

    status = Column(
        SAEnum(OrderItemStatus),
        default=OrderItemStatus.pending,
        nullable=False,
    )

    order = relationship(
        "Order",
        back_populates="items",
    )

    farmer = relationship(
        "Farmer",
        back_populates="order_items",
    )

    product = relationship(
        "Product",
        back_populates="order_items",
    )


# ============================================================
# DEMAND FORECAST
# ============================================================

class DemandForecast(Base):
    __tablename__ = "demand_forecasts"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    product_category = Column(
        String(100),
        nullable=False,
        index=True,
    )

    forecast_date = Column(
        DateTime,
        nullable=False,
    )

    predicted_quantity = Column(
        Float,
        nullable=False,
    )

    confidence_score = Column(
        Float,
        nullable=False,
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )
# ============================================================
# PAYMENT ACKNOWLEDGEMENT
# ============================================================
class PaymentAcknowledgement(Base):
    """
    Records each farmer's acknowledgement of a direct UPI payment.
    The buyer submits one UTR for the order. Every farmer contributing
    products to that order must independently acknowledge receipt before
    the order becomes paid/confirmed.
    """
    __tablename__ = "payment_acknowledgements"
    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )
    order_id = Column(
        Integer,
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
    )
    farmer_id = Column(
        Integer,
        ForeignKey("farmers.id", ondelete="CASCADE"),
        nullable=False,
    )
    utr = Column(
        String(255),
        nullable=False,
    )
    note = Column(
        Text,
        nullable=True,
    )
    acknowledged_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )
    order = relationship(
        "Order",
    )
    farmer = relationship(
        "Farmer",
    )
    __table_args__ = (
        UniqueConstraint(
            "order_id",
            "farmer_id",
            name="uq_payment_ack_order_farmer",
        ),
    )


