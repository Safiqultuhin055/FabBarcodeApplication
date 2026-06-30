"""Tests: health checks (TEC-IT mocked) + analytics aggregation."""
import pytest
import responses

from apilogs.models import ApiLog


@pytest.mark.django_db
def test_health_overall(api_client):
    resp = api_client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert "components" in data
    assert any(c["component"] == "sql_server" for c in data["components"])


@pytest.mark.django_db
def test_sql_health(api_client):
    resp = api_client.get("/api/health/sql")
    assert resp.status_code == 200
    assert resp.json()["status"] in ("healthy", "unhealthy")


@responses.activate
@pytest.mark.django_db
def test_tecit_health_mocked(api_client):
    responses.add(
        responses.GET, "https://barcode.tec-it.com/barcode.ashx",
        body=b"\x89PNG", status=200, content_type="image/png",
    )
    resp = api_client.get("/api/health/tecit")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"


@pytest.mark.django_db
def test_analytics_summary(auth_client, admin_user):
    # seed a couple of logs
    ApiLog.objects.create(method="GET", path="/api/barcode", status_code=200,
                          response_time_ms=100, success=True, user=admin_user,
                          barcode_type="Code128")
    ApiLog.objects.create(method="GET", path="/api/barcode", status_code=502,
                          response_time_ms=200, success=False, user=admin_user,
                          barcode_type="QRCode")
    resp = auth_client.get("/api/analytics/summary")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_api_calls"] >= 2
    assert 0 <= data["success_rate"] <= 100


@pytest.mark.django_db
def test_analytics_breakdown(auth_client, admin_user):
    ApiLog.objects.create(method="GET", path="/api/barcode", status_code=200,
                          success=True, user=admin_user, barcode_type="Code128")
    resp = auth_client.get("/api/analytics/breakdown")
    assert resp.status_code == 200
    body = resp.json()
    assert "top_types" in body and "status" in body
    assert body["status"]["success"] >= 0


@pytest.mark.django_db
def test_analytics_timeseries(auth_client):
    resp = auth_client.get("/api/analytics/timeseries?period=daily")
    assert resp.status_code == 200
    assert resp.json()["period"] == "daily"
    assert "labels" in resp.json()
