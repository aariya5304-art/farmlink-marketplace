"""
Integration tests for order creation, confirmation (inventory reservation),
payment verification, and farmer fulfillment -- spec section 30's "Orders"
and part of "Payments" test lists.
"""
from tests.conftest import register_and_login


def setup_farmer_with_product(client, qty=50, price=50.0, farmer_email="farmer@test.dev"):
    headers = register_and_login(client, farmer_email, "password123", "Test Farmer", "farmer")
    client.post("/farmers/profile", headers=headers, json={
        "farm_name": "Test Farm", "latitude": 13.08, "longitude": 80.27,
    })
    resp = client.post("/farmers/1/products", headers=headers, json={
        "name": "Tomatoes", "category": "vegetables", "price_per_unit": price,
        "unit_type": "kg", "current_quantity": qty, "quality_rating": 4.5,
    })
    return headers, resp.json()


def setup_buyer(client, email="buyer@test.dev"):
    return register_and_login(client, email, "password123", "Test Buyer", "buyer")


def demand_payload():
    return {
        "product_name": "Tomatoes", "category": "vegetables", "quantity_needed": 20,
        "unit_type": "kg", "buyer_latitude": 13.09, "buyer_longitude": 80.28,
        "delivery_address": "123 Market St",
    }


def test_full_order_lifecycle_happy_path(client):
    setup_farmer_with_product(client, qty=50)
    buyer_headers = setup_buyer(client)

    create_resp = client.post("/buyers/orders", headers=buyer_headers, json=demand_payload())
    assert create_resp.status_code == 201
    order = create_resp.json()
    assert order["status"] == "matched"
    assert order["payment_status"] == "unpaid"
    order_id = order["id"]

    confirm_resp = client.post(f"/buyers/orders/{order_id}/confirm", headers=buyer_headers)
    assert confirm_resp.status_code == 200
    confirmed = confirm_resp.json()
    assert confirmed["payment_is_mock"] is True  # no Stripe key configured in tests
    payment_reference = confirmed["order"]["payment_reference"]
    assert payment_reference is not None
    assert confirmed["order"]["total_price"] > 0
    assert confirmed["order"]["delivery_cost"] >= 0

    verify_resp = client.post(
        f"/buyers/orders/{order_id}/verify-payment", headers=buyer_headers,
        json={"payment_reference": payment_reference},
    )
    assert verify_resp.status_code == 200
    verified = verify_resp.json()
    assert verified["status"] == "confirmed"
    assert verified["payment_status"] == "paid"

    # Inventory was decremented at confirm time
    farmer_headers = register_and_login(client, "farmer@test.dev", "password123", "Test Farmer", "farmer")
    products = client.get("/farmers/products", headers=farmer_headers).json()
    tomatoes = next(p for p in products if p["name"] == "Tomatoes")
    assert tomatoes["current_quantity"] == 30  # 50 - 20

    # Farmer fulfills
    item_id = verified["items"][0]["id"]
    ship_resp = client.put(f"/farmers/order-items/{item_id}/status", headers=farmer_headers, json={"status": "shipped"})
    assert ship_resp.status_code == 200
    deliver_resp = client.put(f"/farmers/order-items/{item_id}/status", headers=farmer_headers, json={"status": "delivered"})
    assert deliver_resp.status_code == 200

    order_after = client.get(f"/buyers/orders/{order_id}", headers=buyer_headers).json()
    assert order_after["status"] == "delivered"

    review_resp = client.post(f"/buyers/orders/{order_id}/review", headers=buyer_headers, json={"rating": 5, "comment": "Great tomatoes"})
    assert review_resp.status_code == 200
    assert review_resp.json()["rating"] == 5


def test_order_creation_rejects_when_demand_exceeds_supply(client):
    setup_farmer_with_product(client, qty=5)  # only 5kg available
    buyer_headers = setup_buyer(client)

    resp = client.post("/buyers/orders", headers=buyer_headers, json=demand_payload())  # asks for 20kg
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "INSUFFICIENT_INVENTORY"


def test_confirm_never_oversells_across_concurrent_orders(client):
    """
    Two buyers both create orders against the same 20kg of stock, each
    asking for 20kg. Both order *creations* succeed (creation doesn't
    touch inventory), but only the first buyer's *confirm* should
    succeed -- the second must fail with INSUFFICIENT_INVENTORY rather
    than silently overselling.
    """
    setup_farmer_with_product(client, qty=20)

    buyer1 = setup_buyer(client, "buyer1@test.dev")
    buyer2 = setup_buyer(client, "buyer2@test.dev")

    order1 = client.post("/buyers/orders", headers=buyer1, json=demand_payload()).json()
    order2 = client.post("/buyers/orders", headers=buyer2, json=demand_payload()).json()

    confirm1 = client.post(f"/buyers/orders/{order1['id']}/confirm", headers=buyer1)
    assert confirm1.status_code == 200

    confirm2 = client.post(f"/buyers/orders/{order2['id']}/confirm", headers=buyer2)
    assert confirm2.status_code == 409
    assert confirm2.json()["error"]["code"] == "INSUFFICIENT_INVENTORY"


def test_cancel_before_confirm_touches_no_inventory(client):
    setup_farmer_with_product(client, qty=50)
    buyer_headers = setup_buyer(client)

    order = client.post("/buyers/orders", headers=buyer_headers, json=demand_payload()).json()
    cancel_resp = client.post(f"/buyers/orders/{order['id']}/cancel", headers=buyer_headers)
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled"

    farmer_headers = register_and_login(client, "farmer@test.dev", "password123", "Test Farmer", "farmer")
    products = client.get("/farmers/products", headers=farmer_headers).json()
    assert products[0]["current_quantity"] == 50  # untouched


def test_review_requires_delivered_order(client):
    setup_farmer_with_product(client, qty=50)
    buyer_headers = setup_buyer(client)

    order = client.post("/buyers/orders", headers=buyer_headers, json=demand_payload()).json()
    resp = client.post(f"/buyers/orders/{order['id']}/review", headers=buyer_headers, json={"rating": 5})
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "ORDER_NOT_DELIVERED"
