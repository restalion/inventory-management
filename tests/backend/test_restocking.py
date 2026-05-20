"""
Tests for restocking API endpoints.
"""
from datetime import datetime, timedelta


class TestRestockingRecommendations:
    """Test suite for GET /api/restocking/recommendations."""

    def test_returns_items_within_budget(self, client):
        """Total cost must never exceed the provided budget."""
        budget = 10000
        response = client.get(f"/api/restocking/recommendations?budget={budget}")
        assert response.status_code == 200

        data = response.json()
        assert data["budget"] == budget
        assert data["total_cost"] <= budget
        assert data["items_count"] == len(data["items"])

    def test_recommendations_shape(self, client):
        """Each item must include the priced/joined fields from inventory."""
        response = client.get("/api/restocking/recommendations?budget=50000")
        assert response.status_code == 200

        items = response.json()["items"]
        assert len(items) > 0
        for item in items:
            assert "sku" in item
            assert "name" in item
            assert "category" in item
            assert "quantity" in item
            assert "unit_cost" in item
            assert "line_total" in item
            assert item["quantity"] > 0
            assert item["unit_cost"] > 0
            # line_total should match quantity * unit_cost (allowing rounding)
            assert abs(item["line_total"] - item["quantity"] * item["unit_cost"]) < 0.01

    def test_zero_budget_returns_empty(self, client):
        """Budget of 0 returns no recommendations."""
        response = client.get("/api/restocking/recommendations?budget=0")
        assert response.status_code == 200

        data = response.json()
        assert data["items"] == []
        assert data["total_cost"] == 0
        assert data["items_count"] == 0

    def test_default_budget_is_zero(self, client):
        """Missing budget query param defaults to 0 (no items)."""
        response = client.get("/api/restocking/recommendations")
        assert response.status_code == 200
        assert response.json()["items_count"] == 0


class TestSubmitRestockingOrder:
    """Test suite for POST /api/restocking/orders."""

    def test_submit_creates_order_visible_via_get_orders(self, client):
        """A submitted restocking order shows up immediately in GET /api/orders
        with an RST- order_number and a 7-day expected delivery."""
        # Get one real SKU/cost from recommendations so the test payload is
        # consistent with what the backend would actually produce.
        rec_resp = client.get("/api/restocking/recommendations?budget=50000")
        recs = rec_resp.json()["items"]
        assert len(recs) > 0
        first = recs[0]

        payload = {
            "items": [
                {
                    "sku": first["sku"],
                    "name": first["name"],
                    "quantity": first["quantity"],
                    "unit_price": first["unit_cost"],
                }
            ]
        }

        post_resp = client.post("/api/restocking/orders", json=payload)
        assert post_resp.status_code == 200
        created = post_resp.json()

        assert created["order_number"].startswith("RST-")
        assert created["customer"] == "Internal Restocking"
        assert created["status"] == "Processing"

        # Expected delivery should be ~7 days after order_date.
        order_date = datetime.fromisoformat(created["order_date"])
        expected = datetime.fromisoformat(created["expected_delivery"])
        delta = expected - order_date
        # Allow a small drift around 7 days (datetime.now() called twice).
        assert timedelta(days=6, hours=23) < delta < timedelta(days=7, hours=1)

        # The order must be visible in the full orders list.
        orders_resp = client.get("/api/orders")
        all_order_numbers = [o["order_number"] for o in orders_resp.json()]
        assert created["order_number"] in all_order_numbers

    def test_empty_items_rejected(self, client):
        """Posting an empty items array returns 400."""
        response = client.post("/api/restocking/orders", json={"items": []})
        assert response.status_code == 400
