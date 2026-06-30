"""Custom exceptions and the DRF exception handler."""
import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_default_handler

logger = logging.getLogger("barcode_cloud")


class BarcodeCloudError(Exception):
    """Base class for domain errors. Carries an HTTP status + code."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "A business error occurred."
    code = "error"

    def __init__(self, detail: str | None = None, code: str | None = None):
        self.detail = detail or self.default_detail
        if code:
            self.code = code
        super().__init__(self.detail)


class ValidationError(BarcodeCloudError):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = "Validation failed."
    code = "validation_error"


class ProviderError(BarcodeCloudError):
    """Raised when the TEC-IT provider fails."""

    status_code = status.HTTP_502_BAD_GATEWAY
    default_detail = "Barcode provider error."
    code = "provider_error"


class RateLimitError(BarcodeCloudError):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_detail = "Rate limit exceeded."
    code = "rate_limited"


class NotFoundError(BarcodeCloudError):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "Resource not found."
    code = "not_found"


def _envelope(success: bool, detail, code: str, extra: dict | None = None) -> dict:
    body = {"success": success, "error": {"code": code, "detail": detail}}
    if extra:
        body.update(extra)
    return body


def api_exception_handler(exc, context):
    """Uniform JSON error envelope for the whole API."""
    # Domain errors first.
    if isinstance(exc, BarcodeCloudError):
        logger.warning("Domain error: %s", exc.detail, extra={"code": exc.code})
        return Response(
            _envelope(False, exc.detail, exc.code),
            status=exc.status_code,
        )

    # Fall back to DRF's handler for APIException subclasses.
    response = drf_default_handler(exc, context)
    if response is not None:
        detail = response.data
        code = "error"
        if isinstance(detail, dict) and "detail" in detail and len(detail) == 1:
            code = getattr(detail["detail"], "code", "error")
            detail = str(detail["detail"])
        response.data = _envelope(False, detail, code)
        return response

    # Truly unexpected -> 500, logged with stack trace.
    logger.exception("Unhandled exception in API view")
    return Response(
        _envelope(False, "Internal server error.", "server_error"),
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
