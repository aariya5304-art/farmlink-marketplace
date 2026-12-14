from dataclasses import dataclass
from typing import List, Optional
import math
import re
from sqlalchemy.orm import Session
from app.models import Farmer, Product
from app.schemas import DemandRequest, FarmerAllocation, MatchResult
EPSILON = 1e-9
def normalize_text(value) -> str:
    value = str(value or "").strip().lower()
    value = re.sub(r"[^a-z0-9\s]", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()
def singularize_word(word: str) -> str:
    if len(word) <= 3:
        return word
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("oes") and len(word) > 4:
        return word[:-2]
    if word.endswith(("ches", "shes", "xes", "zes")):
        return word[:-2]
    if word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word
def canonical_product_name(value: str) -> str:
    normalized = normalize_text(value)
    return " ".join(
        singularize_word(word)
        for word in normalized.split()
    )
def product_match_score(
    requested_name: str,
    available_name: str,
) -> Optional[float]:
    requested = canonical_product_name(requested_name)
    available = canonical_product_name(available_name)
    if not requested or not available:
        return None
    if requested == available:
        return 1.0
    if requested in available or available in requested:
        return 0.90
    return None
def haversine_km(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
) -> float:
    earth_radius_km = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1)
        * math.cos(phi2)
        * math.sin(dlambda / 2) ** 2
    )
    return (
        2
        * earth_radius_km
        * math.asin(
            math.sqrt(
                max(0.0, min(1.0, a))
            )
        )
    )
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
    match_score: float
def rank_candidates(
    candidates: List[Candidate],
) -> List[Candidate]:
    return sorted(
        candidates,
        key=lambda item: (
            item.distance_km,
            -item.match_score,
            -item.quality_rating,
            -item.available_quantity,
            item.price_per_unit,
            item.farmer_id,
            item.product_id,
        ),
    )
def allocate_quantity(
    candidates: List[Candidate],
    quantity_needed: float,
) -> List[FarmerAllocation]:
    remaining = max(0.0, float(quantity_needed))
    allocations = []
    for candidate in candidates:
        if remaining <= EPSILON:
            break
        available = max(
            0.0,
            float(candidate.available_quantity),
        )
        if available <= EPSILON:
            continue
        allocated = min(
            available,
            remaining,
        )
        if allocated <= EPSILON:
            continue
        subtotal = allocated * candidate.price_per_unit
        allocations.append(
            FarmerAllocation(
                farmer_id=candidate.farmer_id,
                farm_name=candidate.farm_name,
                product_id=candidate.product_id,
                product_name=candidate.product_name,
                price_per_unit=candidate.price_per_unit,
                quality_rating=candidate.quality_rating,
                distance_km=round(candidate.distance_km, 2),
                available_quantity=round(
                    candidate.available_quantity,
                    3,
                ),
                allocated_quantity=round(
                    allocated,
                    3,
                ),
                subtotal=round(
                    subtotal,
                    2,
                ),
                match_score=round(
                    candidate.match_score,
                    4,
                ),
            )
        )
        remaining -= allocated
    return allocations
def match_farmers_for_demand(
    db: Session,
    demand: DemandRequest,
) -> MatchResult:
    requested_category = normalize_text(
        demand.category
    )
    requested_unit = normalize_text(
        demand.unit_type
    )
    rows = (
        db.query(Product, Farmer)
        .join(
            Farmer,
            Product.farmer_id == Farmer.id,
        )
        .filter(
            Product.available.is_(True)
        )
        .filter(
            Farmer.active.is_(True)
        )
        .filter(
            Product.current_quantity > 0
        )
        .all()
    )
    candidates = []
    buyer_lat = demand.buyer_latitude
    buyer_lon = demand.buyer_longitude
    for product, farmer in rows:
        farmer_category = normalize_text(
            product.category
        )
        if farmer_category != requested_category:
            continue
        farmer_unit = normalize_text(
            product.unit_type
        )
        if farmer_unit != requested_unit:
            continue
        score = product_match_score(
            demand.product_name,
            product.name,
        )
        if score is None:
            continue
        # Coordinates are optional.
        # When unavailable, do not reject the farmer.
        if (
            buyer_lat is not None
            and buyer_lon is not None
            and farmer.latitude is not None
            and farmer.longitude is not None
        ):
            distance = haversine_km(
                float(buyer_lat),
                float(buyer_lon),
                float(farmer.latitude),
                float(farmer.longitude),
            )
        else:
            # Unknown distance goes after known distances.
            distance = float("inf")
        candidates.append(
            Candidate(
                farmer_id=farmer.id,
                farm_name=farmer.farm_name,
                product_id=product.id,
                product_name=product.name,
                price_per_unit=float(
                    product.price_per_unit
                ),
                quality_rating=float(
                    product.quality_rating
                ),
                available_quantity=float(
                    product.current_quantity
                ),
                distance_km=distance,
                match_score=score,
            )
        )
    if not candidates:
        return MatchResult(
            fulfillable=False,
            total_allocated=0.0,
            quantity_requested=float(
                demand.quantity_needed
            ),
            allocations=[],
            product_subtotal=0.0,
            message=(
                f"No active farmer currently has "
                f"'{demand.product_name}' available "
                f"in category '{demand.category}' "
                f"with unit '{demand.unit_type}'."
            ),
        )
    ranked = rank_candidates(candidates)
    allocations = allocate_quantity(
        ranked,
        float(demand.quantity_needed),
    )
    total_allocated = round(
        sum(
            item.allocated_quantity
            for item in allocations
        ),
        3,
    )
    product_subtotal = round(
        sum(
            item.subtotal
            for item in allocations
        ),
        2,
    )
    requested = float(
        demand.quantity_needed
    )
    fulfillable = (
        total_allocated
        >= requested - 1e-6
    )
    if fulfillable:
        message = (
            f"Full requirement of {requested:g} "
            f"{demand.unit_type} fulfilled using "
            f"{len(allocations)} farmer(s)."
        )
    else:
        shortage = round(
            requested - total_allocated,
            3,
        )
        message = (
            f"Partial fulfillment: "
            f"{total_allocated:g} of "
            f"{requested:g} "
            f"{demand.unit_type} available. "
            f"Shortage: {shortage:g} "
            f"{demand.unit_type}."
        )
    # Safety invariant: allocation can NEVER exceed demand.
    if total_allocated > requested + 1e-6:
        raise RuntimeError(
            "Matching invariant failed: "
            "allocated quantity exceeds demand."
        )
    return MatchResult(
        fulfillable=fulfillable,
        total_allocated=total_allocated,
        quantity_requested=requested,
        allocations=allocations,
        product_subtotal=product_subtotal,
        message=message,
    )
