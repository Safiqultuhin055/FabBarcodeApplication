"""Health & monitoring services."""
import logging
import time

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


def check_engine() -> dict:
    """Render a throwaway barcode to confirm the native engine is healthy."""
    start = time.perf_counter()
    try:
        from barcodes.provider import selftest_ok

        selftest_ok()
        latency = round((time.perf_counter() - start) * 1000, 1)
        return {
            "component": "render_engine",
            "status": "healthy",
            "provider": "Barcode Cloud (native)",
            "latency_ms": latency,
        }
    except Exception as exc:  # pragma: no cover - defensive
        logger.error("Render engine health check failed: %s", exc)
        return {"component": "render_engine", "status": "unhealthy", "detail": str(exc)}


# Backwards-compatible alias for the /api/health/tecit route.
check_tecit = check_engine


def check_server() -> dict:
    uptime = round(time.time() - _STARTED_AT, 1)
    return {
        "component": "server",
        "status": "healthy",
        "uptime_seconds": uptime,
        "time": timezone.now().isoformat(),
    }


def full_health() -> dict:
    components = [check_server(), check_sql(), check_engine()]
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
