"""
Route optimizer test -- confirms the honest mock fallback when
OpenRouteService isn't configured (spec sections 14-15, 34).
"""
from app.schemas import RouteStop
from app.services.route_optimizer import compute_route


def test_route_falls_back_to_mock_without_ors_key():
    farmer_stops = [
        RouteStop(label="Farm A", latitude=13.08, longitude=80.27),
        RouteStop(label="Farm B", latitude=13.05, longitude=80.21),
    ]
    route = compute_route(farmer_stops, buyer_latitude=13.09, buyer_longitude=80.28)

    assert route.is_mock is True  # no OPENROUTESERVICE_API_KEY in test env
    assert route.message is not None
    assert route.total_distance_km > 0
    assert route.delivery_cost >= 100  # at least the base fee
    assert route.ordered_stops[-1].label.startswith("Buyer")


def test_route_with_no_farmer_stops_is_zero_distance():
    route = compute_route([], buyer_latitude=13.09, buyer_longitude=80.28)
    assert route.total_distance_km == 0.0
    assert route.delivery_cost == 100  # base fee only
