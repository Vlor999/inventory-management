"""
Tests for restocking order API endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def reset_restocking_orders():
    """Clear the in-memory restocking orders so each test starts empty."""
    main.restocking_orders.clear()
    yield
    main.restocking_orders.clear()


@pytest.fixture
def restocking_payload():
    """Valid restocking order request body."""
    return {
        "warehouse": "London",
        "budget": 5000,
        "items": [
            {"sku": "CTL-330", "quantity": 10},
            {"sku": "GSK-203", "quantity": 25},
        ],
    }


class TestRestockingOrdersEndpoints:
    """Test suite for restocking order endpoints."""

    def test_get_restocking_orders_empty(self, client):
        """Test listing restocking orders when none were submitted."""
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restocking_order(self, client, restocking_payload):
        """Test submitting a restocking order returns the stored order."""
        response = client.post("/api/restocking/orders", json=restocking_payload)
        assert response.status_code == 201

        order = response.json()
        for field in ["id", "order_number", "warehouse", "budget", "items",
                      "total_cost", "submitted_at", "lead_time_days", "expected_delivery"]:
            assert field in order
        assert order["warehouse"] == "London"
        assert order["order_number"].startswith("RST-")
        assert len(order["items"]) == 2

    def test_restocking_order_total_calculation(self, client, restocking_payload):
        """Test line totals and order total are computed server-side."""
        order = client.post("/api/restocking/orders", json=restocking_payload).json()

        for item in order["items"]:
            assert abs(item["line_total"] - item["quantity"] * item["unit_cost"]) < 0.01
        assert abs(order["total_cost"] - (10 * 156.0 + 25 * 4.2)) < 0.01

    @pytest.mark.parametrize("warehouse,expected_days", [
        ("San Francisco", 3),
        ("London", 7),
        ("Tokyo", 10),
    ])
    def test_restocking_order_lead_time_by_warehouse(self, client, restocking_payload,
                                                     warehouse, expected_days):
        """Test lead time and expected delivery derive from the destination warehouse."""
        from datetime import datetime

        restocking_payload["warehouse"] = warehouse
        order = client.post("/api/restocking/orders", json=restocking_payload).json()

        assert order["lead_time_days"] == expected_days
        submitted = datetime.fromisoformat(order["submitted_at"])
        expected = datetime.fromisoformat(order["expected_delivery"])
        assert (expected - submitted).days == expected_days

    def test_get_restocking_orders_after_create(self, client, restocking_payload):
        """Test submitted orders are listed, most recent first."""
        first = client.post("/api/restocking/orders", json=restocking_payload).json()
        restocking_payload["warehouse"] = "Tokyo"
        second = client.post("/api/restocking/orders", json=restocking_payload).json()

        response = client.get("/api/restocking/orders")
        assert response.status_code == 200

        data = response.json()
        assert [o["id"] for o in data] == [second["id"], first["id"]]

    def test_create_restocking_order_over_budget(self, client, restocking_payload):
        """Test an order whose total exceeds the budget is rejected."""
        restocking_payload["budget"] = 100
        response = client.post("/api/restocking/orders", json=restocking_payload)
        assert response.status_code == 400
        assert "exceeds budget" in response.json()["detail"].lower()
        assert client.get("/api/restocking/orders").json() == []

    def test_create_restocking_order_unknown_warehouse(self, client, restocking_payload):
        """Test an unknown destination warehouse is rejected."""
        restocking_payload["warehouse"] = "Atlantis"
        response = client.post("/api/restocking/orders", json=restocking_payload)
        assert response.status_code == 400
        assert "unknown warehouse" in response.json()["detail"].lower()

    def test_create_restocking_order_empty_items(self, client, restocking_payload):
        """Test an order without items fails validation."""
        restocking_payload["items"] = []
        response = client.post("/api/restocking/orders", json=restocking_payload)
        assert response.status_code == 422

    def test_create_restocking_order_non_positive_quantity(self, client, restocking_payload):
        """Test an item with zero quantity fails validation."""
        restocking_payload["items"][0]["quantity"] = 0
        response = client.post("/api/restocking/orders", json=restocking_payload)
        assert response.status_code == 422


class TestRestockingOrderPricing:
    """Test that the server resolves item name and unit cost by SKU (ADR 0005)."""

    def test_server_price_wins_over_client_values(self, client, restocking_payload):
        """Test name and unit_cost sent by the client are ignored."""
        restocking_payload["items"] = [
            {"sku": "CTL-330", "name": "Fake", "quantity": 10, "unit_cost": 0.01},
        ]
        order = client.post("/api/restocking/orders", json=restocking_payload).json()

        assert order["items"][0]["name"] == "Logic Controller Board"
        assert order["items"][0]["unit_cost"] == 156.0
        assert abs(order["total_cost"] - 1560.0) < 0.01

    def test_inventory_sku_priced_from_inventory(self, client, restocking_payload):
        """Test a SKU present in inventory takes the inventory unit cost."""
        inventory_item = next(i for i in main.inventory_items if i["sku"] == "PSU-501")
        restocking_payload["items"] = [{"sku": "PSU-501", "quantity": 2}]
        order = client.post("/api/restocking/orders", json=restocking_payload).json()

        assert order["items"][0]["unit_cost"] == inventory_item["unit_cost"]
        assert order["items"][0]["name"] == "5V 10A Switching Power Supply"

    def test_inventory_cost_and_forecast_name_win(self, client, restocking_payload, monkeypatch):
        """Test a SKU in both sources takes the inventory cost and the forecast name."""
        forecasts = [dict(f) for f in main.demand_forecasts]
        psu = next(f for f in forecasts if f["item_sku"] == "PSU-501")
        psu.update(item_name="Forecast PSU Name", unit_cost=999.0)
        monkeypatch.setattr(main, "demand_forecasts", forecasts)
        inventory_item = next(i for i in main.inventory_items if i["sku"] == "PSU-501")
        restocking_payload["items"] = [{"sku": "PSU-501", "quantity": 1}]
        order = client.post("/api/restocking/orders", json=restocking_payload).json()

        assert order["items"][0]["unit_cost"] == inventory_item["unit_cost"]
        assert order["items"][0]["name"] == "Forecast PSU Name"

    def test_sku_with_non_positive_cost_rejected(self, client, restocking_payload, monkeypatch):
        """Test a forecast-only SKU with a zero unit cost is refused with its own reason."""
        monkeypatch.setattr(main, "demand_forecasts", main.demand_forecasts + [{
            "id": "998", "item_sku": "ZERO-1", "item_name": "Zero Cost Part",
            "current_demand": 1, "forecasted_demand": 2, "trend": "stable", "period": "Q1",
            "unit_cost": 0,
        }])
        restocking_payload["items"] = [{"sku": "ZERO-1", "quantity": 1}]
        response = client.post("/api/restocking/orders", json=restocking_payload)

        assert response.status_code == 400
        assert "ZERO-1" in response.json()["detail"]
        assert "not positive" in response.json()["detail"]

    def test_inventory_only_sku_named_from_inventory(self, client, restocking_payload):
        """Test a SKU missing from the forecasts takes the inventory name and cost."""
        restocking_payload["items"] = [{"sku": "PCB-001", "quantity": 1}]
        order = client.post("/api/restocking/orders", json=restocking_payload).json()

        assert order["items"][0]["name"] == "Single Layer PCB Assembly"
        assert order["items"][0]["unit_cost"] == 24.99

    def test_unknown_sku_rejected(self, client, restocking_payload):
        """Test a SKU found neither in inventory nor in forecasts is refused."""
        restocking_payload["items"] = [{"sku": "NOPE-999", "quantity": 1}]
        response = client.post("/api/restocking/orders", json=restocking_payload)

        assert response.status_code == 400
        detail = response.json()["detail"]
        assert "NOPE-999" in detail
        assert "unknown sku" in detail.lower()
        assert client.get("/api/restocking/orders").json() == []

    def test_sku_without_unit_cost_rejected(self, client, restocking_payload, monkeypatch):
        """Test a forecast-only SKU without a unit cost is refused."""
        monkeypatch.setattr(main, "demand_forecasts", main.demand_forecasts + [{
            "id": "999", "item_sku": "NOCOST-1", "item_name": "No Cost Part",
            "current_demand": 1, "forecasted_demand": 2, "trend": "stable", "period": "Q1",
        }])
        restocking_payload["items"] = [{"sku": "NOCOST-1", "quantity": 1}]
        response = client.post("/api/restocking/orders", json=restocking_payload)

        assert response.status_code == 400
        detail = response.json()["detail"]
        assert "NOCOST-1" in detail
        assert "no unit cost" in detail.lower()


class TestRestockingWarehouses:
    """Test the restocking destination warehouses endpoint."""

    def test_get_restocking_warehouses(self, client):
        """Test warehouses and lead times are listed in constant order."""
        response = client.get("/api/restocking/warehouses")
        assert response.status_code == 200
        assert response.json() == [
            {"name": "San Francisco", "lead_time_days": 3},
            {"name": "London", "lead_time_days": 7},
            {"name": "Tokyo", "lead_time_days": 10},
        ]


class TestDemandRestockingFields:
    """Test the demand forecast fields used by the restocking recommendations."""

    def test_demand_forecasts_have_stock_and_cost(self, client):
        """Test each forecast exposes non-negative current stock and unit cost."""
        data = client.get("/api/demand").json()
        for forecast in data:
            assert isinstance(forecast["current_stock"], int)
            assert forecast["current_stock"] >= 0
            assert isinstance(forecast["unit_cost"], (int, float))
            assert forecast["unit_cost"] > 0
