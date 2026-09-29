"""
Demand forecasting (spec section 17).

Trains a scikit-learn RandomForestRegressor on daily paid-order demand,
per product category, and predicts quantity for the next N days.

Historical features: day of week, month, season, average price that day,
and a lag feature (previous day's quantity) standing in for "historical
quantity" -- the spec's suggested feature set.

If there isn't enough history to train a meaningful model, this returns
available=False with a clear message rather than a fabricated prediction
(spec section 17 / 34's rule against fake functionality). MIN_TRAINING_DAYS
is deliberately small (10) so the seeded dev data can demonstrate a real
forecast, but in production this should be considerably higher before the
prediction is trusted.
"""
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Optional

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sqlalchemy.orm import Session

from app.models import Order, OrderItem, Product, PaymentStatus
from app.schemas import ForecastResponse, ForecastPoint

MIN_TRAINING_DAYS = 10


def _season_for_month(month: int) -> int:
    # 0=winter, 1=spring, 2=summer, 3=autumn -- coarse, numeric so it's a
    # usable model feature without one-hot encoding for a minimal build.
    return {12: 0, 1: 0, 2: 0, 3: 1, 4: 1, 5: 1, 6: 2, 7: 2, 8: 2, 9: 3, 10: 3, 11: 3}[month]


def _build_daily_demand(db: Session, category: str) -> pd.DataFrame:
    rows = (
        db.query(OrderItem, Order, Product)
        .join(Order, OrderItem.order_id == Order.id)
        .join(Product, OrderItem.product_id == Product.id)
        .filter(Order.payment_status == PaymentStatus.paid)
        .filter(Product.category == category)
        .all()
    )

    daily = defaultdict(lambda: {"quantity": 0.0, "price_total": 0.0, "price_count": 0})
    for item, order, _product in rows:
        day = (order.paid_at or order.requested_at).date()
        daily[day]["quantity"] += item.quantity
        daily[day]["price_total"] += item.price_per_unit
        daily[day]["price_count"] += 1

    if not daily:
        return pd.DataFrame()

    records = []
    for day, agg in sorted(daily.items()):
        records.append({
            "date": day,
            "quantity": agg["quantity"],
            "avg_price": agg["price_total"] / agg["price_count"],
        })
    df = pd.DataFrame(records).sort_values("date").reset_index(drop=True)
    df["historical_quantity"] = df["quantity"].shift(1).fillna(df["quantity"].mean())
    return df


def _features_for_dates(dates, price: float, last_known_quantity: float) -> pd.DataFrame:
    return pd.DataFrame({
        "day_of_week": [d.weekday() for d in dates],
        "month": [d.month for d in dates],
        "season": [_season_for_month(d.month) for d in dates],
        "price": [price] * len(dates),
        "historical_quantity": [last_known_quantity] * len(dates),
    })


def forecast_demand(db: Session, category: str, days_ahead: int = 7) -> ForecastResponse:
    df = _build_daily_demand(db, category)

    if len(df) < MIN_TRAINING_DAYS:
        return ForecastResponse(
            available=False,
            category=category,
            points=[],
            message=(
                f"Only {len(df)} day(s) of paid-order history for '{category}' -- "
                f"need at least {MIN_TRAINING_DAYS} to train a forecast. "
                "This will improve automatically as more orders complete."
            ),
        )

    X = pd.DataFrame({
        "day_of_week": df["date"].apply(lambda d: d.weekday()),
        "month": df["date"].apply(lambda d: d.month),
        "season": df["date"].apply(lambda d: _season_for_month(d.month)),
        "avg_price": df["avg_price"],
        "historical_quantity": df["historical_quantity"],
    })
    y = df["quantity"]

    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X, y)

    # Rough in-sample fit as a confidence proxy -- not held-out accuracy.
    # With this little data a proper train/test split would starve the
    # model, so this is a deliberately modest signal, not a claim of
    # real-world accuracy.
    in_sample_r2 = max(0.0, min(1.0, model.score(X, y)))

    last_price = float(df["avg_price"].iloc[-1])
    last_quantity = float(df["quantity"].iloc[-1])
    last_date = df["date"].iloc[-1]

    future_dates = [last_date + timedelta(days=i) for i in range(1, days_ahead + 1)]
    future_X = pd.DataFrame({
        "day_of_week": [d.weekday() for d in future_dates],
        "month": [d.month for d in future_dates],
        "season": [_season_for_month(d.month) for d in future_dates],
        "avg_price": [last_price] * len(future_dates),
        "historical_quantity": [last_quantity] * len(future_dates),
    })
    predictions = model.predict(future_X)

    points = [
        ForecastPoint(
            date=d.isoformat(),
            product_category=category,
            predicted_quantity=round(max(0.0, float(p)), 2),
            confidence=round(in_sample_r2, 3),
        )
        for d, p in zip(future_dates, predictions)
    ]

    return ForecastResponse(available=True, category=category, points=points)
