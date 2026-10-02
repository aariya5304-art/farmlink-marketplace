"""create initial marketplace tables

Revision ID: 092db43d7d2d
Revises:
Create Date: 2026-09-27 00:43:05.975671
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = "092db43d7d2d"
down_revision = None
branch_labels = None
depends_on = None


# =========================================================
# PostgreSQL ENUM definitions
# =========================================================

user_type = postgresql.ENUM(
    "farmer",
    "buyer",
    "admin",
    name="usertype",
    create_type=False,
)

order_status = postgresql.ENUM(
    "requested",
    "matched",
    "confirmed",
    "in_transit",
    "delivered",
    "cancelled",
    name="orderstatus",
    create_type=False,
)

order_item_status = postgresql.ENUM(
    "pending",
    "confirmed",
    "shipped",
    "delivered",
    name="orderitemstatus",
    create_type=False,
)

payment_status = postgresql.ENUM(
    "unpaid",
    "pending",
    "paid",
    "failed",
    name="paymentstatus",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()

    # ---------------------------------------------------------
    # Create ENUM types only when they do not already exist.
    # ---------------------------------------------------------
    user_type.create(bind, checkfirst=True)
    order_status.create(bind, checkfirst=True)
    order_item_status.create(bind, checkfirst=True)
    payment_status.create(bind, checkfirst=True)

    # =========================================================
    # demand_forecasts
    # =========================================================

    op.create_table(
        "demand_forecasts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "product_category",
            sa.String(length=100),
            nullable=False,
        ),
        sa.Column(
            "forecast_date",
            sa.DateTime(),
            nullable=False,
        ),
        sa.Column(
            "predicted_quantity",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "confidence_score",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_demand_forecasts_id",
        "demand_forecasts",
        ["id"],
        unique=False,
    )

    op.create_index(
        "ix_demand_forecasts_product_category",
        "demand_forecasts",
        ["product_category"],
        unique=False,
    )

    # =========================================================
    # users
    # =========================================================

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),

        sa.Column(
            "email",
            sa.String(length=255),
            nullable=False,
        ),

        sa.Column(
            "password_hash",
            sa.String(length=255),
            nullable=False,
        ),

        sa.Column(
            "name",
            sa.String(length=255),
            nullable=False,
        ),

        sa.Column(
            "phone",
            sa.String(length=32),
            nullable=True,
        ),

        # FIXED ENUM COLUMN
        sa.Column(
            "user_type",
            user_type,
            nullable=False,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
        ),

        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
        ),

        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_users_email",
        "users",
        ["email"],
        unique=True,
    )

    op.create_index(
        "ix_users_id",
        "users",
        ["id"],
        unique=False,
    )

    # =========================================================
    # buyers
    # =========================================================

    op.create_table(
        "buyers",
        sa.Column("id", sa.Integer(), nullable=False),

        sa.Column(
            "user_id",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "business_name",
            sa.String(length=255),
            nullable=True,
        ),

        sa.Column(
            "latitude",
            sa.Float(),
            nullable=True,
        ),

        sa.Column(
            "longitude",
            sa.Float(),
            nullable=True,
        ),

        sa.Column(
            "average_rating",
            sa.Float(),
            nullable=True,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
        ),

        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),

        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )

    op.create_index(
        "ix_buyers_id",
        "buyers",
        ["id"],
        unique=False,
    )

    # =========================================================
    # farmers
    # =========================================================

    op.create_table(
        "farmers",
        sa.Column("id", sa.Integer(), nullable=False),

        sa.Column(
            "user_id",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "farm_name",
            sa.String(length=255),
            nullable=False,
        ),

        sa.Column(
            "latitude",
            sa.Float(),
            nullable=False,
        ),

        sa.Column(
            "longitude",
            sa.Float(),
            nullable=False,
        ),

        sa.Column(
            "certification",
            sa.String(length=255),
            nullable=True,
        ),

        sa.Column(
            "farming_methods",
            sa.String(length=255),
            nullable=True,
        ),

        sa.Column(
            "active",
            sa.Boolean(),
            nullable=False,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
        ),

        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),

        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )

    op.create_index(
        "ix_farmers_id",
        "farmers",
        ["id"],
        unique=False,
    )

    op.create_index(
        "ix_farmers_location",
        "farmers",
        ["latitude", "longitude"],
        unique=False,
    )

    # =========================================================
    # orders
    # =========================================================

    op.create_table(
        "orders",
        sa.Column("id", sa.Integer(), nullable=False),

        sa.Column(
            "buyer_id",
            sa.Integer(),
            nullable=False,
        ),

        # FIXED ENUM COLUMN
        sa.Column(
            "status",
            order_status,
            nullable=False,
        ),

        # Product pricing
        sa.Column(
            "product_subtotal",
            sa.Float(),
            nullable=True,
        ),

        sa.Column(
            "delivery_cost",
            sa.Float(),
            nullable=True,
        ),

        sa.Column(
            "total_price",
            sa.Float(),
            nullable=True,
        ),

        # Buyer location
        sa.Column(
            "buyer_latitude",
            sa.Float(),
            nullable=True,
        ),

        sa.Column(
            "buyer_longitude",
            sa.Float(),
            nullable=True,
        ),

        # Route information
        sa.Column(
            "route_distance_km",
            sa.Float(),
            nullable=True,
        ),

        sa.Column(
            "route_duration_minutes",
            sa.Float(),
            nullable=True,
        ),

        sa.Column(
            "route_is_mock",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),

        # Payment information
        sa.Column(
            "payment_status",
            payment_status,
            nullable=False,
            server_default="unpaid",
        ),

        sa.Column(
            "payment_reference",
            sa.String(length=255),
            nullable=True,
        ),

        sa.Column(
            "payment_is_mock",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),

        sa.Column(
            "paid_at",
            sa.DateTime(),
            nullable=True,
        ),

        # Order timestamps
        sa.Column(
            "requested_at",
            sa.DateTime(),
            nullable=False,
        ),

        sa.Column(
            "scheduled_delivery",
            sa.DateTime(),
            nullable=True,
        ),

        sa.Column(
            "completed_at",
            sa.DateTime(),
            nullable=True,
        ),

        # Delivery
        sa.Column(
            "delivery_address",
            sa.Text(),
            nullable=False,
        ),

        # Review
        sa.Column(
            "rating",
            sa.Integer(),
            nullable=True,
        ),

        sa.Column(
            "review_comment",
            sa.Text(),
            nullable=True,
        ),

        sa.ForeignKeyConstraint(
            ["buyer_id"],
            ["buyers.id"],
            ondelete="CASCADE",
        ),

        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_orders_id",
        "orders",
        ["id"],
        unique=False,
    )

    # =========================================================
    # products
    # =========================================================

    op.create_table(
        "products",
        sa.Column("id", sa.Integer(), nullable=False),

        sa.Column(
            "farmer_id",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "name",
            sa.String(length=255),
            nullable=False,
        ),

        sa.Column(
            "category",
            sa.String(length=100),
            nullable=False,
        ),

        sa.Column(
            "price_per_unit",
            sa.Float(),
            nullable=False,
        ),

        sa.Column(
            "unit_type",
            sa.String(length=32),
            nullable=False,
        ),

        sa.Column(
            "current_quantity",
            sa.Float(),
            nullable=False,
        ),

        sa.Column(
            "quality_rating",
            sa.Float(),
            nullable=False,
        ),

        sa.Column(
            "available",
            sa.Boolean(),
            nullable=False,
        ),

        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
        ),

        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
        ),

        sa.ForeignKeyConstraint(
            ["farmer_id"],
            ["farmers.id"],
            ondelete="CASCADE",
        ),

        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_products_category",
        "products",
        ["category"],
        unique=False,
    )

    op.create_index(
        "ix_products_category_available",
        "products",
        ["category", "available"],
        unique=False,
    )

    op.create_index(
        "ix_products_id",
        "products",
        ["id"],
        unique=False,
    )

    # =========================================================
    # order_items
    # =========================================================

    op.create_table(
        "order_items",
        sa.Column("id", sa.Integer(), nullable=False),

        sa.Column(
            "order_id",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "farmer_id",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "product_id",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "quantity",
            sa.Float(),
            nullable=False,
        ),

        sa.Column(
            "price_per_unit",
            sa.Float(),
            nullable=False,
        ),

        sa.Column(
            "subtotal",
            sa.Float(),
            nullable=False,
        ),

        # FIXED ENUM COLUMN
        sa.Column(
            "status",
            order_item_status,
            nullable=False,
        ),

        sa.ForeignKeyConstraint(
            ["farmer_id"],
            ["farmers.id"],
        ),

        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
            ondelete="CASCADE",
        ),

        sa.ForeignKeyConstraint(
            ["product_id"],
            ["products.id"],
        ),

        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_order_items_id",
        "order_items",
        ["id"],
        unique=False,
    )


def downgrade() -> None:
    bind = op.get_bind()

    # =========================================================
    # Drop tables in reverse dependency order
    # =========================================================

    op.drop_index(
        "ix_order_items_id",
        table_name="order_items",
    )
    op.drop_table("order_items")

    op.drop_index(
        "ix_products_id",
        table_name="products",
    )

    op.drop_index(
        "ix_products_category_available",
        table_name="products",
    )

    op.drop_index(
        "ix_products_category",
        table_name="products",
    )

    op.drop_table("products")

    op.drop_index(
        "ix_orders_id",
        table_name="orders",
    )
    op.drop_table("orders")

    op.drop_index(
        "ix_farmers_location",
        table_name="farmers",
    )

    op.drop_index(
        "ix_farmers_id",
        table_name="farmers",
    )

    op.drop_table("farmers")

    op.drop_index(
        "ix_buyers_id",
        table_name="buyers",
    )

    op.drop_table("buyers")

    op.drop_index(
        "ix_users_id",
        table_name="users",
    )

    op.drop_index(
        "ix_users_email",
        table_name="users",
    )

    op.drop_table("users")

    op.drop_index(
        "ix_demand_forecasts_product_category",
        table_name="demand_forecasts",
    )

    op.drop_index(
        "ix_demand_forecasts_id",
        table_name="demand_forecasts",
    )

    op.drop_table("demand_forecasts")

    # =========================================================
    # Drop PostgreSQL ENUM types
    # =========================================================

    payment_status.drop(bind, checkfirst=True)
    order_item_status.drop(bind, checkfirst=True)
    order_status.drop(bind, checkfirst=True)
    user_type.drop(bind, checkfirst=True)