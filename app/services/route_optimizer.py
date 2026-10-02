"""
Delivery route optimization.

Orders farmer pickup stops (nearest-neighbor, by straight-line distance)
then appends the buyer as the final stop, then asks OpenRouteService for
real driving distance/duration along that stop order.

If OPENROUTESERVICE_API_KEY is not configured, or the ORS request fails,
this falls back to a haversine-distance estimate and sets is_mock=True --
per spec section 34/15, we never silently pretend an estimate is a real
routed distance.
"""
from typing import List, Optional, Tuple

import requests

from app.config import get_settings
from app.schemas import RouteStop, RouteOut
from app.services.farmer_matching import haversine_km

settings = get_settings()

ORS_DIRECTIONS_URL = "https://api.openrouteservice.org/v2/directions/driving-car"

# Rough fallback average speed used only for the haversine-based estimate.
MOCK_AVERAGE_SPEED_KMH = 30.0


def _nearest_neighbor_order(stops: List[RouteStop], start_lat: float, start_lon: float) -> List[RouteStop]:
    """Greedy nearest-neighbor ordering of pickup stops from a start point."""
    remaining = list(stops)
    ordered: List[RouteStop] = []
    cur_lat, cur_lon = start_lat, start_lon

    while remaining:
        nearest = min(remaining, key=lambda s: haversine_km(cur_lat, cur_lon, s.latitude, s.longitude))
        ordered.append(nearest)
        remaining.remove(nearest)
        cur_lat, cur_lon = nearest.latitude, nearest.longitude

    return ordered


def _haversine_route_estimate(ordered_stops: List[RouteStop]) -> Tuple[float, float]:
    """Total distance/duration for a fixed stop order, estimated with haversine."""
    total_km = 0.0
    for a, b in zip(ordered_stops, ordered_stops[1:]):
        total_km += haversine_km(
            a.latitude,
            a.longitude,
            b.latitude,
            b.longitude,
        )
    duration_minutes = (total_km / MOCK_AVERAGE_SPEED_KMH) * 60
    return round(total_km, 2), round(duration_minutes, 1)


def _call_openrouteservice(ordered_stops: List[RouteStop]) -> Optional[Tuple[float, float]]:
    """Returns (distance_km, duration_minutes) from ORS, or None on any failure."""
    if not settings.routing_configured:
        return None
    try:
        coordinates = [[s.longitude, s.latitude] for s in ordered_stops]  # ORS wants [lon, lat]
        response = requests.post(
            ORS_DIRECTIONS_URL,
            json={"coordinates": coordinates},
            headers={
                "Authorization": settings.openrouteservice_api_key,
                "Content-Type": "application/json",
            },
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        summary = data["routes"][0]["summary"]
        distance_km = summary["distance"] / 1000.0
        duration_minutes = summary["duration"] / 60.0
        return round(distance_km, 2), round(duration_minutes, 1)
    except Exception:
        # Network error, bad key, quota exceeded, malformed response, etc.
        # Fall back to the honest haversine estimate rather than failing
        # the whole order flow over a routing-provider hiccup.
        return None


def compute_route(
    farmer_stops: List[RouteStop],
    buyer_latitude: float,
    buyer_longitude: float,
) -> RouteOut:
    """Build a delivery route and calculate distance/cost."""
    buyer_stop = RouteStop(
        label="Buyer",
        latitude=buyer_latitude,
        longitude=buyer_longitude,
    )
    # No farmers: zero distance and base delivery fee only.
    if not farmer_stops:
        return RouteOut(
            stops=[buyer_stop],
            total_distance_km=0.0,
            estimated_duration_minutes=0.0,
            delivery_cost=round(settings.delivery_base_fee, 2),
            is_mock=True,
            message=(
                "OpenRouteService is not configured (or the request failed), "
                "so distance/duration are a straight-line estimate rather than "
                "a routed one. Set OPENROUTESERVICE_API_KEY for real routing."
            ),
        )
    # Start from the buyer and choose the nearest farmer at each step.
    pickup_order = _nearest_neighbor_order(
        farmer_stops,
        buyer_latitude,
        buyer_longitude,
    )
    # Complete route: buyer -> farmers -> buyer.
    ordered = [
        buyer_stop,
        *pickup_order,
        RouteStop(
            label="Buyer (delivery)",
            latitude=buyer_latitude,
            longitude=buyer_longitude,
        ),
    ]
    real = _call_openrouteservice(ordered)
    if real is not None:
        distance_km, duration_minutes = real
        used_real_routing = True
    else:
        distance_km, duration_minutes = _haversine_route_estimate(ordered)
        used_real_routing = False
    is_mock = not used_real_routing
    delivery_cost = round(
        settings.delivery_base_fee
        + settings.delivery_per_km * distance_km,
        2,
    )
    message = None
    if is_mock:
        message = (
            "OpenRouteService is not configured (or the request failed), "
            "so distance/duration are a straight-line estimate rather than "
            "a routed one. Set OPENROUTESERVICE_API_KEY for real routing."
        )
    return RouteOut(
        ordered_stops=ordered,
        total_distance_km=distance_km,
        estimated_duration_minutes=duration_minutes,
        delivery_cost=delivery_cost,
        is_mock=is_mock,
        message=message,
    )
