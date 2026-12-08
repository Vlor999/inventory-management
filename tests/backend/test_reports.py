"""
Tests for report API endpoints (quarterly and monthly trends).
"""
import pytest

REPORT_FILTERS = [
    {"warehouse": "Tokyo"},
    {"category": "Sensors"},
    {"status": "Delivered"},
    {"month": "2025-03"},
    {"month": "Q2-2025"},
]


def _orders(client, params):
    return client.get("/api/orders", params=params).json()


class TestQuarterlyReports:
    """Test suite for /api/reports/quarterly."""

    def test_get_quarterly_reports(self, client):
        """Test unfiltered quarterly reports cover every order once."""
        response = client.get("/api/reports/quarterly")
        assert response.status_code == 200

        data = response.json()
        assert [q["quarter"] for q in data] == ["Q1-2025", "Q2-2025", "Q3-2025", "Q4-2025"]
        assert sum(q["total_orders"] for q in data) == len(_orders(client, {}))
        for q in data:
            for field in ["total_orders", "total_revenue", "delivered_orders",
                          "avg_order_value", "fulfillment_rate"]:
                assert field in q
            assert abs(q["avg_order_value"] - q["total_revenue"] / q["total_orders"]) < 0.01

    @pytest.mark.parametrize("params", REPORT_FILTERS)
    def test_get_quarterly_reports_filtered(self, client, params):
        """Test each filter restricts the report to the matching orders."""
        response = client.get("/api/reports/quarterly", params=params)
        assert response.status_code == 200

        data = response.json()
        expected = _orders(client, params)
        assert len(expected) > 0
        assert sum(q["total_orders"] for q in data) == len(expected)
        assert abs(sum(q["total_revenue"] for q in data)
                   - sum(o["total_value"] for o in expected)) < 0.01

    def test_get_quarterly_reports_no_match(self, client):
        """Test a filter matching no order returns an empty report."""
        response = client.get("/api/reports/quarterly", params={"warehouse": "Atlantis"})
        assert response.status_code == 200
        assert response.json() == []


class TestMonthlyTrends:
    """Test suite for /api/reports/monthly-trends."""

    def test_get_monthly_trends(self, client):
        """Test unfiltered trends list each month once, sorted."""
        response = client.get("/api/reports/monthly-trends")
        assert response.status_code == 200

        data = response.json()
        months = [m["month"] for m in data]
        assert months == sorted(set(months))
        assert len(months) == 12
        assert sum(m["order_count"] for m in data) == len(_orders(client, {}))

    @pytest.mark.parametrize("params", REPORT_FILTERS)
    def test_get_monthly_trends_filtered(self, client, params):
        """Test each filter restricts the trends to the matching orders."""
        response = client.get("/api/reports/monthly-trends", params=params)
        assert response.status_code == 200

        data = response.json()
        expected = _orders(client, params)
        assert len(expected) > 0
        assert sum(m["order_count"] for m in data) == len(expected)
        assert {m["month"] for m in data} == {o["order_date"][:7] for o in expected}

    def test_get_monthly_trends_single_month(self, client):
        """Test the month filter yields only that month."""
        data = client.get("/api/reports/monthly-trends", params={"month": "2025-03"}).json()
        assert [m["month"] for m in data] == ["2025-03"]

    def test_get_monthly_trends_no_match(self, client):
        """Test a filter matching no order returns an empty list."""
        response = client.get("/api/reports/monthly-trends", params={"category": "Nothing"})
        assert response.status_code == 200
        assert response.json() == []
