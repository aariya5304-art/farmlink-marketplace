"""
Farmer matching engine.

Scoring weights (per spec, section 10):
    quality_rating           40%
    distance (closer=better) 30%
    available_quantity       20%
    price competitiveness    10%

Given a buyer demand, this module:
  1. Finds available products in the requested category, from active
     farmers, within a configurable radius of the buyer.
  2. Scores each candidate farmer/product on the weighted criteria above.
  3. Greedily allocates quantity from the highest-scoring candidates first,
     splitting across multiple farmers when no single farmer can fulfill
     the full request (multi-farmer aggregation per section 11) -- never
     allocating more than a farmer's current_quantity, and never more in
     total than the buyer asked for.

The scoring/allocation functions are deliberately pure (no DB access) so
they can be unit-tested directly -- see tests/test_matching.py.
match_farmers_for_demand() is the only function that touches the database.
"""
import math
from dataclasses import dataclass
from typing import List, Tuple

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Product, Farmer
from app.schemas import DemandRequest, FarmerAllocation, MatchResult

settings = get_settings()


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two lat/lon points, in kilometers."""
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


@dataclass
class Candidate:
    farmer_id: int
    farm_name: str
    product_id: int
    product_name: str
    price_per_unit: float
    quality_rating: float
    available_quantity: float
    distance_km: float


def rank_candidates(candidates: List[Candidate], radius_km: float) -> List[Tuple[Candidate, float]]:
    """Returns (candidate, score) pairs sorted best-first."""
    if not candidates:
        return []

    prices = [c.price_per_unit for c in candidates]
    min_price, max_price = min(prices), max(prices)

    # "Adequate inventory" is judged relative to this demand's candidate
    # pool (the largest single offer among them), not an arbitrary constant.
    max_qty = max((c.available_quantity for c in candidates), default=1.0) or 1.0

    scored = []
    for c in candidates:
        quality_score = c.quality_rating / 5.0
        distance_score = max(0.0, 1 - (c.distance_km / radius_km))
        quantity_score = c.available_quantity / max_qty
        price_score = (
            1 - ((c.price_per_unit - min_price) / (max_price - min_price))
            if max_price > min_price else 0.5
        )
        score = (
            0.40 * quality_score
            + 0.30 * distance_score
            + 0.20 * quantity_score
            + 0.10 * price_score
        )
        scored.append((c, score))

    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored


def allocate_quantity(scored_candidates: List[Tuple[Candidate, float]], quantity_needed: float) -> List[FarmerAllocation]:
    """
    Greedily fills the order from the best-scoring candidates first.
    Never allocates more than a candidate's available_quantity, and never
    allocates more in total than quantity_needed.
    """
    allocations: List[FarmerAllocation] = []
    remaining = quantity_needed

    for candidate, score in scored_candidates:
        if remaining <= 1e-9:
            break
        take = min(candidate.available_quantity, remaining)
        if take <= 0:
            continue
        allocations.append(FarmerAllocation(
            farmer_id=candidate.farmer_id,
            farm_name=candidate.farm_name,
            product_id=candidate.product_id,
            product_name=candidate.product_name,
            price_per_unit=candidate.price_per_unit,
            quality_rating=candidate.quality_rating,
            distance_km=round(candidate.distance_km, 2),
            available_quantity=candidate.available_quantity,
            allocated_quantity=round(take, 3),
            subtotal=round(take * candidate.price_per_unit, 2),
            match_score=round(score, 4),
        ))
        remaining -= take

    return allocations


def match_farmers_for_demand(db: Session, demand: DemandRequest) -> MatchResult:
    radius_km = settings.matching_radius_km

    rows = (
        db.query(Product, Farmer)
        .join(Farmer, Product.farmer_id == Farmer.id)
        .filter(Product.category == demand.category)
        .filter(Product.available.is_(True))
        .filter(Farmer.active.is_(True))
        .filter(Product.current_quantity > 0)
        .all()
    )

    candidates: List[Candidate] = []
    for product, farmer in rows:
        distance = haversine_km(demand.buyer_latitude, demand.buyer_longitude, farmer.latitude, farmer.longitude)
        if distance > radius_km:
            continue
        candidates.append(Candidate(
            farmer_id=farmer.id,
            farm_name=farmer.farm_name,
            product_id=product.id,
            product_name=product.name,
            price_per_unit=product.price_per_unit,
            quality_rating=product.quality_rating,
            available_quantity=product.current_quantity,
            distance_km=distance,
        ))

    if not candidates:
        return MatchResult(
            fulfillable=False,
            total_allocated=0,
            quantity_requested=demand.quantity_needed,
            allocations=[],
            product_subtotal=0,
            message=f"No farmers within {radius_km:.0f} km currently have '{demand.category}' in stock.",
        )

    scored = rank_candidates(candidates, radius_km)
    allocations = allocate_quantity(scored, demand.quantity_needed)

    total_allocated = round(sum(a.allocated_quantity for a in allocations), 3)
    subtotal = round(sum(a.subtotal for a in allocations), 2)
    fulfillable = total_allocated >= demand.quantity_needed - 1e-6

    message = None
    if not fulfillable:
        message = (
            f"Only {total_allocated} of {demand.quantity_needed} {demand.unit_type} "
            f"could be sourced from farmers within {radius_km:.0f} km."
        )

    return MatchResult(
        fulfillable=fulfillable,
        total_allocated=total_allocated,
        quantity_requested=demand.quantity_needed,
        allocations=allocations,
        product_subtotal=subtotal,
        message=message,
    )
