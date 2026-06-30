"""Health & monitoring services."""
import logging
import time

import requests
from django.conf import settings
from django.db import connection
from django.utils import timezone

logger = logging.getLogger("barcode_cloud")

# Process start time for a simple uptime metric.
_STARTED_AT = time.time()


def check_sql() -> dict:
    """Ping the configured database with a trivial query."""
    start = time.perf_counter()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        latency = round((time.perf_counter() - start) * 1000, 1)
        return {
            "component": "sql_server",
            "status": "healthy",
            "engine": connection.vendor,
            "latency_ms": latency,
        }
    except Exception as exc:  # pragma: no cover - depends on DB availability
        logger.error("SQL health check failed: %s", exc)
        return {"component": "sql_server", "status": "unhealthy", "detail": str(exc)}


def check_tecit() -> dict:
    """Probe the TEC-IT provider with a minimal barcode request."""
    start = time.perf_counter()
    url = settings.TECIT_BASE_URL
    try:
        resp = requests.get(
            url,
            params={"data": "1", "code": "Code128", "translate-esc": "on"},
            timeout=settings.TECIT_TIMEOUT,
        )
        latency = round((time.perf_counter() - start) * 1000, 1)
        ok = resp.status_code == 200 and resp.headers.get("Content-Type", "").startswith("image")
        return {
            "component": "tecit",
            "status": "healthy" if ok else "degraded",
            "http_status": resp.status_code,
            "latency_ms": latency,
        }
    except requests.RequestException as exc:
        logger.warning("TEC-IT health check failed: %s", exc)
        return {"component": "tecit", "status": "unhealthy", "detail": str(exc)}


def check_server() -> dict:
    uptime = round(time.time() - _STARTED_AT, 1)
    return {
        "component": "server",
        "status": "healthy",
        "uptime_seconds": uptime,
        "time": timezone.now().isoformat(),
    }


def full_health() -> dict:
    components = [check_server(), check_sql(), check_tecit()]
    overall = "healthy"
    for c in components:
        if c["status"] == "unhealthy":
            overall = "unhealthy"
            break
        if c["status"] == "degraded" and overall == "healthy":
            overall = "degraded"
    return {
        "success": overall != "unhealthy",
        "status": overall,
        "service": "Barcode Cloud API",
        "version": "1.0.0",
        "time": timezone.now().isoformat(),
        "components": components,
    }
