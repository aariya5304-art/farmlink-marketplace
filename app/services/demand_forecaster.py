"""
Demand forecasting service.

Uses paid-order history to forecast demand by product category.
When there is not enough historical data, the service returns an empty
forecast rather than inventing predictions.
"""

from collections import defaultdict
from datetime import UTC, date, datetime, time, timedelta

import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sqlalchemy.orm import Session

from app.models import Order, OrderItem, Product, PaymentStatus
from app.schemas import ForecastPoint, ForecastResponse


MIN_TRAINING_DAYS = 10


def _season_for_month(month: int) -> int:
    """
    Coarse season encoding:
    0 = winter
    1 = spring
    2 = summer
    3 = autumn
    """
    return {
        12: 0,
        1: 0,
        2: 0,
        3: 1,
        4: 1,
        5: 1,
        6: 2,
        7: 2,
        8: 2,
        9: 3,
        10: 3,
        11: 3,
    }[month]


def _build_daily_demand(db: Session, category: str) -> pd.DataFrame:
    """
    Aggregate paid order quantities by day for the requested category.
    """
    rows = (
        db.query(OrderItem, Order, Product)
        .join(Order, OrderItem.order_id == Order.id)
        .join(Product, OrderItem.product_id == Product.id)
        .filter(Order.payment_status == PaymentStatus.paid)
        .filter(Product.category == category)
        .all()
    )

    if not rows:
        return pd.DataFrame()

    daily = defaultdict(
        lambda: {
            "quantity": 0.0,
            "price_total": 0.0,
            "price_count": 0,
        }
    )

    for item, order, _product in rows:
        source_dt = order.paid_at or order.requested_at
        day = source_dt.date()

        daily[day]["quantity"] += float(item.quantity)
        daily[day]["price_total"] += float(item.price_per_unit)
        daily[day]["price_count"] += 1

    records = []

    for day, agg in sorted(daily.items()):
        records.append(
            {
                "date": day,
                "quantity": agg["quantity"],
                "avg_price": (
                    agg["price_total"] / agg["price_count"]
                    if agg["price_count"]
                    else 0.0
                ),
            }
        )

    df = (
        pd.DataFrame(records)
        .sort_values("date")
        .reset_index(drop=True)
    )

    df["historical_quantity"] = (
        df["quantity"]
        .shift(1)
        .fillna(df["quantity"].mean())
    )

    return df


def forecast_demand(
    db: Session,
    category: str,
    days_ahead: int = 7,
) -> ForecastResponse:
    """
    Generate demand forecasts for a product category.

    If there are fewer than MIN_TRAINING_DAYS of daily paid-order
    history, return an empty forecast instead of fabricated values.
    """
    df = _build_daily_demand(db, category)

    if len(df) < MIN_TRAINING_DAYS:
        return ForecastResponse(forecasts=[])

    X = pd.DataFrame(
        {
            "day_of_week": df["date"].apply(lambda d: d.weekday()),
            "month": df["date"].apply(lambda d: d.month),
            "season": df["date"].apply(
                lambda d: _season_for_month(d.month)
            ),
            "avg_price": df["avg_price"],
            "historical_quantity": df["historical_quantity"],
        }
    )

    y = df["quantity"]

    model = RandomForestRegressor(
        n_estimators=100,
        random_state=42,
    )

    model.fit(X, y)

    # In-sample fit is used only as a modest confidence proxy.
    confidence = max(
        0.0,
        min(1.0, float(model.score(X, y))),
    )

    last_price = float(df["avg_price"].iloc[-1])
    last_quantity = float(df["quantity"].iloc[-1])
    last_date = df["date"].iloc[-1]

    future_dates = [
        last_date + timedelta(days=i)
        for i in range(1, days_ahead + 1)
    ]

    future_X = pd.DataFrame(
        {
            "day_of_week": [d.weekday() for d in future_dates],
            "month": [d.month for d in future_dates],
            "season": [
                _season_for_month(d.month)
                for d in future_dates
            ],
            "avg_price": [last_price] * len(future_dates),
            "historical_quantity": [
                last_quantity
            ] * len(future_dates),
        }
    )

    predictions = model.predict(future_X)

    forecasts = []

    for forecast_date, prediction in zip(
        future_dates,
        predictions,
    ):
        forecast_datetime = datetime.combine(
            forecast_date,
            time.min,
            tzinfo=UTC,
        )

        forecasts.append(
            ForecastPoint(
                product_category=category,
                forecast_date=forecast_datetime,
                predicted_quantity=round(
                    max(0.0, float(prediction)),
                    2,
                ),
                confidence_score=round(
                    confidence,
                    3,
                ),
            )
        )

    return ForecastResponse(forecasts=forecasts)