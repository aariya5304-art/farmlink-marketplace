"""
Unit tests for the matching engine's pure scoring/allocation logic.
No database required -- these exercise rank_candidates()/allocate_quantity()
directly, per spec section 30 (matching: single-farmer, multi-farmer,
distance filtering, inventory filtering, score calculation).
"""
from app.services.farmer_matching import Candidate, rank_candidates, allocate_quantity


def make_candidate(farmer_id, qty, price=50.0, quality=4.5, distance=5.0):
    return Candidate(
        farmer_id=farmer_id,
        farm_name=f"Farm {farmer_id}",
        product_id=farmer_id * 10,
        product_name="Tomatoes",
        price_per_unit=price,
        quality_rating=quality,
        available_quantity=qty,
        distance_km=distance,
    )


def test_single_farmer_fulfills_order():
    candidates = [make_candidate(1, qty=100)]
    scored = rank_candidates(candidates, radius_km=50)
    allocations = allocate_quantity(scored, quantity_needed=50)

    assert len(allocations) == 1
    assert allocations[0].allocated_quantity == 50
    assert allocations[0].farmer_id == 1


def test_multi_farmer_aggregation_matches_spec_example():
    # Spec example (section 11): 50kg tomatoes, Farmer A has 30kg, B has 20kg
    candidates = [
        make_candidate(1, qty=30, quality=4.5, distance=2.0),
        make_candidate(2, qty=20, quality=4.0, distance=3.0),
    ]
    scored = rank_candidates(candidates, radius_km=50)
    allocations = allocate_quantity(scored, quantity_needed=50)

    total = sum(a.allocated_quantity for a in allocations)
    assert total == 50
    assert len(allocations) == 2
    # No farmer is allocated more than they actually have
    for a in allocations:
        source = next(c for c in candidates if c.farmer_id == a.farmer_id)
        assert a.allocated_quantity <= source.available_quantity


def test_allocation_never_exceeds_demand():
    candidates = [make_candidate(1, qty=1000)]
    scored = rank_candidates(candidates, radius_km=50)
    allocations = allocate_quantity(scored, quantity_needed=50)

    assert sum(a.allocated_quantity for a in allocations) == 50


def test_higher_quality_closer_cheaper_ranks_first():
    better = make_candidate(1, qty=10, price=40.0, quality=4.9, distance=1.0)
    worse = make_candidate(2, qty=10, price=60.0, quality=3.5, distance=40.0)

    scored = rank_candidates([better, worse], radius_km=50)
    assert scored[0][0].farmer_id == 1


def test_insufficient_supply_is_reported_not_hidden():
    candidates = [make_candidate(1, qty=10)]
    scored = rank_candidates(candidates, radius_km=50)
    allocations = allocate_quantity(scored, quantity_needed=50)

    total = sum(a.allocated_quantity for a in allocations)
    assert total == 10
    assert total < 50  # caller (match_farmers_for_demand) sets fulfillable=False
