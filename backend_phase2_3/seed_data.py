"""
Development seed data (spec section 31).

Run against a running Postgres instance (or any DATABASE_URL target):

    python seed_data.py

Creates two sample farmers with products, one sample buyer, and (optional)
one historical order so build phase 3's demand forecaster has something to
train on. Safe to re-run -- it skips creating a user if the email already
exists, rather than erroring or duplicating data.
"""
from app.database import SessionLocal, engine, Base
from app.models import User, UserType, Farmer, Buyer, Product

SEED_PASSWORD = "password123"  # dev-only seed accounts -- never use in production


def get_or_create_user(db, email, name, user_type):
    user = db.query(User).filter(User.email == email).first()
    if user:
        return user
    from app.utils.security import hash_password
    user = User(email=email, password_hash=hash_password(SEED_PASSWORD), name=name, user_type=user_type)
    db.add(user)
    db.flush()
    return user


def seed():
    Base.metadata.create_all(bind=engine)  # convenience for quick local demos; use Alembic in real deployments
    db = SessionLocal()
    try:
        # --- Farmers ---
        rajesh_user = get_or_create_user(db, "rajesh@greenvalley.test", "Rajesh Kumar", UserType.farmer)
        rajesh_farmer = db.query(Farmer).filter(Farmer.user_id == rajesh_user.id).first()
        if not rajesh_farmer:
            rajesh_farmer = Farmer(
                user_id=rajesh_user.id, farm_name="Green Valley Farm",
                latitude=13.0827, longitude=80.2707,  # Chennai area
                certification="Organic Certified", farming_methods="Organic, drip irrigation",
            )
            db.add(rajesh_farmer)
            db.flush()

        priya_user = get_or_create_user(db, "priya@organicparadise.test", "Priya Singh", UserType.farmer)
        priya_farmer = db.query(Farmer).filter(Farmer.user_id == priya_user.id).first()
        if not priya_farmer:
            priya_farmer = Farmer(
                user_id=priya_user.id, farm_name="Organic Paradise",
                latitude=13.0500, longitude=80.2121,
                certification="Pending", farming_methods="Natural farming",
            )
            db.add(priya_farmer)
            db.flush()

        # --- Products ---
        def ensure_product(farmer, name, category, price, unit, qty, quality):
            existing = db.query(Product).filter(Product.farmer_id == farmer.id, Product.name == name).first()
            if existing:
                return existing
            product = Product(
                farmer_id=farmer.id, name=name, category=category,
                price_per_unit=price, unit_type=unit, current_quantity=qty,
                quality_rating=quality, available=True,
            )
            db.add(product)
            db.flush()
            return product

        tomatoes_a = ensure_product(rajesh_farmer, "Tomatoes", "vegetables", 50, "kg", 500, 4.6)
        onions = ensure_product(rajesh_farmer, "Onions", "vegetables", 40, "kg", 300, 4.3)
        spinach = ensure_product(priya_farmer, "Spinach", "vegetables", 60, "kg", 200, 4.8)
        tomatoes_b = ensure_product(priya_farmer, "Tomatoes", "vegetables", 55, "kg", 150, 4.9)

        # --- Buyer ---
        buyer_user = get_or_create_user(db, "buyer@freshmart.test", "FreshMart Buyer", UserType.buyer)
        buyer = db.query(Buyer).filter(Buyer.user_id == buyer_user.id).first()
        if not buyer:
            buyer = Buyer(user_id=buyer_user.id, business_name="FreshMart Retail", latitude=13.07, longitude=80.25)
            db.add(buyer)
            db.flush()

        db.commit()

        print("Seed data ready:")
        print(f"  Farmer login: rajesh@greenvalley.test / {SEED_PASSWORD}  (Green Valley Farm)")
        print(f"  Farmer login: priya@organicparadise.test / {SEED_PASSWORD}  (Organic Paradise)")
        print(f"  Buyer login:  buyer@freshmart.test / {SEED_PASSWORD}  (FreshMart Retail)")
        print("  Products: Tomatoes (x2 farms), Onions, Spinach")
        print("\n  Try: POST /buyers/demand with category='vegetables', quantity_needed=50")
        print("  to see the matching engine rank and (if needed) aggregate across farms.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
