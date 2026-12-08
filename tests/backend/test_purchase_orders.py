"""
Tests for purchase order API endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def reset_purchase_orders():
    """Clear the in-memory purchase orders so each test starts empty."""
    main.purchase_orders.clear()
    yield
    main.purchase_orders.clear()


@pytest.fixture
def purchase_order_payload():
    """Purchase order request body for backlog item 1."""
    return {
        "backlog_item_id": "1",
        "supplier_name": "Acme Filters",
        "quantity": 350,
        "unit_cost": 12.5,
        "expected_delivery_date": "2025-11-01",
        "notes": "Rush",
    }


class TestPurchaseOrdersEndpoints:
    """Test suite for purchase order endpoints."""

    def test_create_purchase_order(self, client, purchase_order_payload):
        """Test creating a purchase order returns the stored order."""
        response = client.post("/api/purchase-orders", json=purchase_order_payload)
        assert response.status_code == 201

        po = response.json()
        assert po["id"]
        assert po["status"] == "Pending"
        assert "created_date" in po
        for field, value in purchase_order_payload.items():
            assert po[field] == value

    def test_get_purchase_order_by_backlog_item(self, client, purchase_order_payload):
        """Test fetching the purchase order of a backlog item."""
        created = client.post("/api/purchase-orders", json=purchase_order_payload).json()

        response = client.get("/api/purchase-orders/1")
        assert response.status_code == 200
        assert response.json() == created

    def test_backlog_flags_item_with_purchase_order(self, client, purchase_order_payload):
        """Test that /api/backlog reports the new purchase order."""
        client.post("/api/purchase-orders", json=purchase_order_payload)

        backlog = {item["id"]: item for item in client.get("/api/backlog").json()}
        assert backlog["1"]["has_purchase_order"] is True
        assert backlog["2"]["has_purchase_order"] is False

    def test_get_nonexistent_purchase_order(self, client):
        """Test fetching the purchase order of an item that has none."""
        response = client.get("/api/purchase-orders/1")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_purchase_order_unknown_backlog_item(self, client, purchase_order_payload):
        """Test that a purchase order needs an existing backlog item."""
        response = client.post(
            "/api/purchase-orders", json={**purchase_order_payload, "backlog_item_id": "nonexistent-999"}
        )
        assert response.status_code == 404

    def test_create_duplicate_purchase_order(self, client, purchase_order_payload):
        """Test that a backlog item gets at most one purchase order."""
        client.post("/api/purchase-orders", json=purchase_order_payload)
        response = client.post("/api/purchase-orders", json=purchase_order_payload)
        assert response.status_code == 409

    @pytest.mark.parametrize("override", [
        {"quantity": 0},
        {"unit_cost": 0},
        {"supplier_name": ""},
        {"expected_delivery_date": "soon"},
    ])
    def test_create_purchase_order_invalid_payload(self, client, purchase_order_payload, override):
        """Test that an invalid purchase order body is rejected."""
        response = client.post("/api/purchase-orders", json={**purchase_order_payload, **override})
        assert response.status_code == 422
