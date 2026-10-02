"""
Payment tests -- spec section 30 "Payments": payment creation, payment
verification, failed payment. Since no Stripe key is configured in tests,
these exercise the documented dev/mock mode directly, plus the
verification edge cases at the API layer.
"""
from app.services import payment as payment_service
from tests.conftest import register_and_login


def test_mock_payment_intent_created_without_stripe_key():
    client_secret, reference, is_mock = payment_service.create_payment_intent(amount=250.0)
    assert client_secret is None
    assert reference.startswith("mock_pi_")
    assert is_mock is True


def test_mock_payment_verifies_as_paid():
    _secret, reference, _mock = payment_service.create_payment_intent(amount=100.0)
    is_paid, is_mock = payment_service.verify_payment(reference)
    assert is_paid is True
    assert is_mock is True


def test_unrecognized_reference_without_stripe_configured_fails_safely():
    # A Stripe-shaped reference that isn't one of our mock ones, with no
    # Stripe account configured -- must not be treated as paid.
    is_paid, is_mock = payment_service.verify_payment("pi_not_a_real_intent")
    assert is_paid is False
    assert is_mock is True


def test_verify_payment_rejects_mismatched_reference(client):
    farmer_headers = register_and_login(client, "farmer@test.dev", "password123", "Test Farmer", "farmer")
    client.post("/farmers/profile", headers=farmer_headers, json={"farm_name": "F", "latitude": 13.08, "longitude": 80.27})
    client.post("/farmers/1/products", headers=farmer_headers, json={
        "name": "Tomatoes", "category": "vegetables", "price_per_unit": 50,
        "unit_type": "kg", "current_quantity": 50, "quality_rating": 4.5,
    })
    buyer_headers = register_and_login(client, "buyer@test.dev", "password123", "Test Buyer", "buyer")
    order = client.post("/buyers/orders", headers=buyer_headers, json={
        "product_name": "Tomatoes", "category": "vegetables", "quantity_needed": 10,
        "unit_type": "kg", "buyer_latitude": 13.09, "buyer_longitude": 80.28,
        "delivery_address": "123 Market St",
    }).json()
    client.post(f"/buyers/orders/{order['id']}/confirm", headers=buyer_headers)

    resp = client.post(
        f"/buyers/orders/{order['id']}/verify-payment", headers=buyer_headers,
        json={"payment_reference": "mock_pi_wrong_reference"},
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "PAYMENT_REFERENCE_MISMATCH"


def test_verify_payment_twice_is_rejected(client):
    farmer_headers = register_and_login(client, "farmer@test.dev", "password123", "Test Farmer", "farmer")
    client.post("/farmers/profile", headers=farmer_headers, json={"farm_name": "F", "latitude": 13.08, "longitude": 80.27})
    client.post("/farmers/1/products", headers=farmer_headers, json={
        "name": "Tomatoes", "category": "vegetables", "price_per_unit": 50,
        "unit_type": "kg", "current_quantity": 50, "quality_rating": 4.5,
    })
    buyer_headers = register_and_login(client, "buyer@test.dev", "password123", "Test Buyer", "buyer")
    order = client.post("/buyers/orders", headers=buyer_headers, json={
        "product_name": "Tomatoes", "category": "vegetables", "quantity_needed": 10,
        "unit_type": "kg", "buyer_latitude": 13.09, "buyer_longitude": 80.28,
        "delivery_address": "123 Market St",
    }).json()
    confirmed = client.post(f"/buyers/orders/{order['id']}/confirm", headers=buyer_headers).json()
    ref = confirmed["order"]["payment_reference"]

    first = client.post(f"/buyers/orders/{order['id']}/verify-payment", headers=buyer_headers, json={"payment_reference": ref})
    assert first.status_code == 200

    second = client.post(f"/buyers/orders/{order['id']}/verify-payment", headers=buyer_headers, json={"payment_reference": ref})
    assert second.status_code == 400
    assert second.json()["error"]["code"] == "INVALID_PAYMENT_STATE"
