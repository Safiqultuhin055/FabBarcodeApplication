"""
Cross-cutting middleware:

  SecurityHeadersMiddleware  -> defensive HTTP headers (XSS, sniff, frame)
  RequestLogMiddleware       -> persists every /api/ call to apilogs (async)
  ExceptionMiddleware        -> last-resort handler for non-DRF (HTML) views
"""
import logging
import threading
import time

from django.conf import settings
from django.db import close_old_connections
from django.http import JsonResponse

from .utils import get_client_ip

logger = logging.getLogger("barcode_cloud")


class SecurityHeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault("X-Content-Type-Options", "nosniff")
        response.setdefault("X-XSS-Protection", "1; mode=block")
        response.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.setdefault("X-Frame-Options", "SAMEORIGIN")
        return response


def _persist_log(payload: dict, manage_conn: bool = True):
    """Write one ApiLog row. In a worker thread we manage the DB connection;
    when called synchronously we reuse the request's connection."""
    if manage_conn:
        close_old_connections()
    try:
        from apilogs.models import ApiLog

        ApiLog.objects.create(**payload)
    except Exception:  # pragma: no cover - logging must never crash a request
        logger.exception("Failed to persist API log")
    finally:
        if manage_conn:
            close_old_connections()


class RequestLogMiddleware:
    """Times API requests and records them for analytics & audit."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.perf_counter()
        request._barcode_type = None
        request._barcode_value = None
        response = self.get_response(request)
        duration_ms = int((time.perf_counter() - start) * 1000)
        response["X-Response-Time-ms"] = str(duration_ms)

        _skip = ("/api/schema", "/api/health", "/api/docs", "/api/redoc")
        if request.path.startswith("/api/") and not request.path.startswith(_skip):
            try:
                user = getattr(request, "user", None)
                api_key = getattr(request, "auth", None)
                payload = {
                    "method": request.method,
                    "path": request.path[:255],
                    "query_string": request.META.get("QUERY_STRING", "")[:512],
                    "status_code": response.status_code,
                    "response_time_ms": duration_ms,
                    "client_ip": get_client_ip(request),
                    "user_agent": request.META.get("HTTP_USER_AGENT", "")[:255],
                    "user_id": user.id if getattr(user, "is_authenticated", False) else None,
                    "api_key_id": getattr(api_key, "id", None)
                    if api_key.__class__.__name__ == "APIKey"
                    else None,
                    "barcode_type": getattr(request, "_barcode_type", None),
                    "barcode_value": (getattr(request, "_barcode_value", None) or "")[:128]
                    or None,
                    "success": 200 <= response.status_code < 400,
                }
                if getattr(settings, "REQUEST_LOG_ASYNC", True):
                    threading.Thread(target=_persist_log, args=(payload,), daemon=True).start()
                else:
                    _persist_log(payload, manage_conn=False)
            except Exception:  # pragma: no cover
                logger.exception("RequestLogMiddleware failed to enqueue log")
        return response


class ExceptionMiddleware:
    """Catches uncaught exceptions from non-DRF views and returns clean output."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        logger.exception("Unhandled exception: %s", exception)
        if request.path.startswith("/api/"):
            status_code = getattr(exception, "status_code", 500)
            detail = str(exception) if settings.DEBUG else "Internal server error."
            return JsonResponse(
                {"success": False, "error": {"code": "server_error", "detail": detail}},
                status=status_code,
            )
        return None  # let Django render its HTML error page for dashboard views
