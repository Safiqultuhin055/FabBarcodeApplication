"""Tests: health checks (TEC-IT mocked) + analytics aggregation."""
import pytest
import responses
from django.core.management import call_command

from analytics.models import DailyTypeUsage, DailyUsage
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


@pytest.mark.django_db
def test_engine_health(api_client):
    """Native render engine self-test (was the TEC-IT probe)."""
    resp = api_client.get("/api/health/tecit")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "healthy"
    assert body["component"] == "render_engine"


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


@pytest.mark.django_db
def test_summary_growth_fields(auth_client, admin_user):
    ApiLog.objects.create(method="GET", path="/api/barcode", status_code=200,
                          success=True, user=admin_user, barcode_type="Code128")
    data = auth_client.get("/api/analytics/summary").json()
    assert "today_growth" in data and "monthly_growth" in data


# ---- persisted aggregates ------------------------------------------------
@pytest.mark.django_db
def test_daily_usage_signal_increments():
    """Creating an ApiLog bumps the day's aggregate via post_save signal."""
    ApiLog.objects.create(method="GET", path="/api/barcode", status_code=200,
                          response_time_ms=120, success=True, barcode_type="Code128")
    ApiLog.objects.create(method="GET", path="/api/barcode", status_code=500,
                          response_time_ms=80, success=False, barcode_type="Code128")
    row = DailyUsage.objects.get()
    assert row.total_calls == 2
    assert row.success_calls == 1
    assert row.failure_calls == 1
    assert row.sum_response_ms == 200
    assert row.avg_response_ms == 100.0
    assert DailyTypeUsage.objects.get(barcode_type="Code128").count == 2


@pytest.mark.django_db
def test_rollup_command_rebuilds(admin_user):
    ApiLog.objects.create(method="GET", path="/api/barcode", status_code=200,
                          response_time_ms=100, success=True, user=admin_user,
                          barcode_type="QRCode")
    # Corrupt the signal-maintained row, then repair via the command.
    DailyUsage.objects.update(total_calls=999)
    call_command("rollup_analytics", "--truncate")
    row = DailyUsage.objects.get()
    assert row.total_calls == 1
    assert row.distinct_users == 1


@pytest.mark.django_db
def test_timeseries_uses_aggregate_source(auth_client):
    ApiLog.objects.create(method="GET", path="/api/barcode", status_code=200,
                          success=True, barcode_type="Code128")
    data = auth_client.get("/api/analytics/timeseries?period=daily").json()
    assert data["source"] == "aggregate"
    assert sum(data["total"]) >= 1


@pytest.mark.django_db
def test_hourly_endpoint(auth_client):
    ApiLog.objects.create(method="GET", path="/api/barcode", status_code=200, success=True)
    data = auth_client.get("/api/analytics/hourly?days=7").json()
    assert len(data["labels"]) == 24
    assert len(data["counts"]) == 24
    assert sum(data["counts"]) >= 1


@pytest.mark.django_db
def test_export_csv(auth_client, admin_user):
    ApiLog.objects.create(method="GET", path="/api/barcode", status_code=200,
                          success=True, user=admin_user, barcode_type="Code128")
    resp = auth_client.get("/api/analytics/export")
    assert resp.status_code == 200
    assert resp["Content-Type"] == "text/csv"
    body = b"".join(resp.streaming_content).decode()
    assert "date,total_calls" in body
