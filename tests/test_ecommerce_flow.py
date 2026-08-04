from __future__ import annotations


def _signup(client, email: str, password: str = "StrongPass123"):
    return client.post(
        "/api/v1/auth/signup",
        json={"email": email, "password": password, "full_name": "Test User", "phone": "9999999999"},
    )


def _login(client, email: str, password: str = "StrongPass123") -> str:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def test_order_payment_review_flow(client):
    assert _signup(client, "admin@example.com").status_code == 201
    admin_token = _login(client, "admin@example.com")
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    category = client.post("/api/v1/categories", json={"name": "Mobiles"}, headers=admin_headers)
    assert category.status_code == 201, category.text
    category_id = category.json()["id"]

    product = client.post(
        "/api/v1/products",
        json={
            "name": "Interview Phone",
            "category_id": category_id,
            "brand": "OpenAI",
            "price": "50000.00",
            "discount_percent": "10.00",
            "stock": 5,
            "is_featured": True,
        },
        headers=admin_headers,
    )
    assert product.status_code == 201, product.text
    product_id = product.json()["id"]

    assert _signup(client, "customer@example.com").status_code == 201
    customer_token = _login(client, "customer@example.com")
    customer_headers = {"Authorization": f"Bearer {customer_token}"}

    cart = client.post(
        "/api/v1/cart/items",
        json={"product_id": product_id, "quantity": 2},
        headers=customer_headers,
    )
    assert cart.status_code == 201, cart.text
    assert cart.json()["subtotal"] == "90000.00"

    order = client.post("/api/v1/orders", json={}, headers=customer_headers)
    assert order.status_code == 201, order.text
    order_id = order.json()["id"]

    payment = client.post("/api/v1/payments/create", json={"order_id": order_id}, headers=customer_headers)
    assert payment.status_code == 201, payment.text
    payment_id = payment.json()["id"]

    verified = client.post(
        "/api/v1/payments/verify",
        json={"payment_id": payment_id, "success": True},
        headers=customer_headers,
    )
    assert verified.status_code == 200, verified.text

    review = client.post(
        "/api/v1/reviews",
        json={"product_id": product_id, "rating": 5, "title": "Solid", "comment": "Works as expected"},
        headers=customer_headers,
    )
    assert review.status_code == 201, review.text

    dashboard = client.get("/api/v1/admin/dashboard", headers=admin_headers)
    assert dashboard.status_code == 200, dashboard.text
    assert dashboard.json()["total_orders"] == 1
