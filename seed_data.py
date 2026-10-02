"""
Development seed data.

Run against a running Postgres instance:

    python seed_data.py

Creates:
- two sample farmers
- two farmer profiles
- sample products
- one sample buyer
- one development admin

Safe to re-run:
existing users, profiles, and products are reused instead of duplicated.
"""

from app.database import SessionLocal, engine, Base
from app.models import User, UserType, Farmer, Buyer, Product
from app.utils.security import hash_password


SEED_PASSWORD = "password123"  # development only


def get_or_create_user(db, email, name, user_type):
    user = db.query(User).filter(User.email == email).first()

    if user:
        return user

    user = User(
        email=email,
        password_hash=hash_password(SEED_PASSWORD),
        name=name,
        user_type=user_type,
    )

    db.add(user)
    db.flush()

    return user


def seed():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        # ============================================================
        # Farmers
        # ============================================================

        rajesh_user = get_or_create_user(
            db,
            "rajesh@greenvalley.dev",
            "Rajesh Kumar",
            UserType.farmer,
        )

        rajesh_farmer = (
            db.query(Farmer)
            .filter(Farmer.user_id == rajesh_user.id)
            .first()
        )

        if not rajesh_farmer:
            rajesh_farmer = Farmer(
                user_id=rajesh_user.id,
                farm_name="Green Valley Farm",
                latitude=13.0827,
                longitude=80.2707,
                certification="Organic Certified",
                farming_methods="Organic, drip irrigation",
            )

            db.add(rajesh_farmer)
            db.flush()

        priya_user = get_or_create_user(
            db,
            "priya@organicparadise.dev",
            "Priya Singh",
            UserType.farmer,
        )

        priya_farmer = (
            db.query(Farmer)
            .filter(Farmer.user_id == priya_user.id)
            .first()
        )

        if not priya_farmer:
            priya_farmer = Farmer(
                user_id=priya_user.id,
                farm_name="Organic Paradise",
                latitude=13.0500,
                longitude=80.2121,
                certification="Pending",
                farming_methods="Natural farming",
            )

            db.add(priya_farmer)
            db.flush()

        # ============================================================
        # Products
        # ============================================================

        def ensure_product(
            farmer,
            name,
            category,
            price,
            unit,
            quantity,
            quality,
        ):
            existing = (
                db.query(Product)
                .filter(
                    Product.farmer_id == farmer.id,
                    Product.name == name,
                )
                .first()
            )

            if existing:
                return existing

            product = Product(
                farmer_id=farmer.id,
                name=name,
                category=category,
                price_per_unit=price,
                unit_type=unit,
                current_quantity=quantity,
                quality_rating=quality,
                available=True,
            )

            db.add(product)
            db.flush()

            return product

        ensure_product(
            rajesh_farmer,
            "Tomatoes",
            "vegetables",
            50,
            "kg",
            500,
            4.6,
        )

        ensure_product(
            rajesh_farmer,
            "Onions",
            "vegetables",
            40,
            "kg",
            300,
            4.3,
        )

        ensure_product(
            priya_farmer,
            "Spinach",
            "vegetables",
            60,
            "kg",
            200,
            4.8,
        )

        ensure_product(
            priya_farmer,
            "Tomatoes",
            "vegetables",
            55,
            "kg",
            150,
            4.9,
        )

        # ============================================================
        # Buyer
        # ============================================================

        buyer_user = get_or_create_user(
            db,
            "buyer@freshmart.dev",
            "FreshMart Buyer",
            UserType.buyer,
        )

        buyer = (
            db.query(Buyer)
            .filter(Buyer.user_id == buyer_user.id)
            .first()
        )

        if not buyer:
            buyer = Buyer(
                user_id=buyer_user.id,
                business_name="FreshMart Retail",
                latitude=13.0700,
                longitude=80.2500,
            )

            db.add(buyer)
            db.flush()

        # ============================================================
        # Development Admin
        # ============================================================

        admin_user = get_or_create_user(
            db,
            "admin@farmlink.dev",
            "FarmLink Admin",
            UserType.admin,
        )

        # Ensure an existing account has the correct role.
        if admin_user.user_type != UserType.admin:
            admin_user.user_type = UserType.admin

        db.commit()

        # ============================================================
        # Summary
        # ============================================================

        print("Seed data ready.")
        print()
        print("Farmer accounts:")
        print(
            f"  rajesh@greenvalley.dev / {SEED_PASSWORD}"
            "  (Green Valley Farm)"
        )
        print(
            f"  priya@organicparadise.dev / {SEED_PASSWORD}"
            "  (Organic Paradise)"
        )

        print()
        print("Buyer account:")
        print(
            f"  buyer@freshmart.dev / {SEED_PASSWORD}"
            "  (FreshMart Retail)"
        )

        print()
        print("Admin account:")
        print(
            f"  admin@farmlink.dev / {SEED_PASSWORD}"
            "  (FarmLink Admin)"
        )

        print()
        print("Products:")
        print("  Tomatoes x2 farms")
        print("  Onions")
        print("  Spinach")

        print()
        print(
            "Try POST /buyers/demand with "
            "category='vegetables' and quantity_needed=50"
        )
        print(
            "to test the matching engine across multiple farms."
        )

    finally:
        db.close()


if __name__ == "__main__":
    seed()