"""
SQLAlchemy models. Mirrors the schema in the project spec (section 6):
users, farmers, buyers, products, orders, order_items, demand_forecasts.
"""
import enum
from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Float, Boolean, ForeignKey, DateTime,
    Enum as SAEnum, Text, Index
)
from sqlalchemy.orm import relationship

from app.database import Base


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


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    name = Column(String(255), nullable=False)
    phone = Column(String(32), nullable=True)
    user_type = Column(SAEnum(UserType), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    farmer = relationship("Farmer", back_populates="user", uselist=False, cascade="all, delete-orphan")
    buyer = relationship("Buyer", back_populates="user", uselist=False, cascade="all, delete-orphan")


class Farmer(Base):
    __tablename__ = "farmers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    farm_name = Column(String(255), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    certification = Column(String(255), nullable=True)
    farming_methods = Column(String(255), nullable=True)
    active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="farmer")
    products = relationship("Product", back_populates="farmer", cascade="all, delete-orphan")
    order_items = relationship("OrderItem", back_populates="farmer")

    __table_args__ = (
        Index("ix_farmers_location", "latitude", "longitude"),
    )


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False, index=True)
    price_per_unit = Column(Float, nullable=False)
    unit_type = Column(String(32), nullable=False)
    current_quantity = Column(Float, nullable=False, default=0)
    quality_rating = Column(Float, nullable=False, default=4.0)
    available = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    farmer = relationship("Farmer", back_populates="products")

    __table_args__ = (
        Index("ix_products_category_available", "category", "available"),
    )


class Buyer(Base):
    __tablename__ = "buyers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    business_name = Column(String(255), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    average_rating = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="buyer")
    orders = relationship("Order", back_populates="buyer")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    buyer_id = Column(Integer, ForeignKey("buyers.id", ondelete="CASCADE"), nullable=False)
    status = Column(SAEnum(OrderStatus), default=OrderStatus.requested, nullable=False)
    total_price = Column(Float, nullable=True)
    requested_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    scheduled_delivery = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    delivery_address = Column(Text, nullable=False)

    buyer = relationship("Buyer", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    farmer_id = Column(Integer, ForeignKey("farmers.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Float, nullable=False)
    price_per_unit = Column(Float, nullable=False)
    subtotal = Column(Float, nullable=False)
    status = Column(SAEnum(OrderItemStatus), default=OrderItemStatus.pending, nullable=False)

    order = relationship("Order", back_populates="items")
    farmer = relationship("Farmer", back_populates="order_items")
    product = relationship("Product")


class DemandForecast(Base):
    __tablename__ = "demand_forecasts"

    id = Column(Integer, primary_key=True, index=True)
    product_category = Column(String(100), nullable=False, index=True)
    forecast_date = Column(DateTime, nullable=False)
    predicted_quantity = Column(Float, nullable=False)
    confidence_score = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
