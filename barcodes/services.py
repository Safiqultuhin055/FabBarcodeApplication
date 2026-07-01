"""Barcode generation service — validation, native rendering, history.

The image is rendered in-process by :mod:`barcodes.provider` and served from
our OWN endpoint (``/api/barcode/image``). No external provider is involved.
"""
import logging
import time
from urllib.parse import urlencode

from core.exceptions import ValidationError
from core.utils import sanitize_text

from .provider import PROVIDER_NAME, BarcodeOptions, render
from .repositories import BarcodeHistoryRepository
from .types import resolve_type

logger = logging.getLogger("barcode_cloud")


def build_image_url(base_url: str, value: str, type_key: str, opts: BarcodeOptions) -> str:
    """Absolute (or root-relative) URL to our own image endpoint."""
    query = urlencode({
        "code": value, "type": type_key, "scale": opts.scale, "rotation": opts.rotation,
        "margin": opts.margin, "fg_color": opts.fg_color, "bg_color": opts.bg_color,
        "font_size": opts.font_size, "show_text": str(opts.show_text).lower(),
        "image_type": opts.image_type, "height": opts.height,
    })
    base = (base_url or "").rstrip("/")
    return f"{base}/api/barcode/image?{query}"


class BarcodeService:
    def __init__(self):
        self.repo = BarcodeHistoryRepository()

    def generate(
        self,
        *,
        value: str,
        type_name: str,
        options: BarcodeOptions | None = None,
        user=None,
        api_key=None,
        client_ip=None,
        base_url: str = "",
        persist: bool = True,
    ) -> dict:
        start = time.perf_counter()

        value = sanitize_text(value, max_length=512)
        if not value:
            raise ValidationError("Barcode data is required.", code="empty_data")

        btype = resolve_type(type_name or "Code128")
        if btype is None:
            raise ValidationError(
                f"Unsupported barcode type: '{type_name}'.", code="unsupported_type"
            )

        opts = options or BarcodeOptions()
        # Validate by actually rendering once (raises ValidationError on bad data).
        render(value, btype, opts)
        image_url = build_image_url(base_url, value, btype.key, opts)
        elapsed = int((time.perf_counter() - start) * 1000)

        result = {
            "success": True,
            "barcode": value,
            "type": btype.key,
            "provider": PROVIDER_NAME,
            "image": image_url,
            "options": {
                "width": opts.width, "height": opts.height, "scale": opts.scale,
                "rotation": opts.rotation, "margin": opts.margin,
                "fg_color": opts.fg_color, "bg_color": opts.bg_color,
                "font_size": opts.font_size, "show_text": opts.show_text,
                "image_type": opts.image_type,
            },
            "response_time_ms": elapsed,
        }

        if persist:
            try:
                self.repo.create(
                    value=value,
                    barcode_type=btype.key,
                    image_url=image_url,
                    options=result["options"],
                    user=user if getattr(user, "is_authenticated", False) else None,
                    api_key=api_key if api_key and api_key.__class__.__name__ == "APIKey"
                    else None,
                    client_ip=client_ip,
                    success=True,
                    response_time_ms=elapsed,
                )
            except Exception:  # history must never break generation
                logger.exception("Failed to persist barcode history")

        return result

    def render_bytes(self, *, value: str, type_name: str, options: BarcodeOptions):
        """Render image bytes. Returns (bytes, content_type, filename)."""
        value = sanitize_text(value, max_length=512)
        if not value:
            raise ValidationError("Barcode data is required.", code="empty_data")
        btype = resolve_type(type_name or "Code128")
        if btype is None:
            raise ValidationError(f"Unsupported barcode type: '{type_name}'.")
        content, content_type, ext = render(value, btype, options)
        filename = f"{btype.key}_{value[:24]}.{ext}".replace("/", "_")
        return content, content_type, filename

    # Backwards-compatible alias (was TEC-IT download).
    def download(self, *, value: str, type_name: str, options: BarcodeOptions):
        return self.render_bytes(value=value, type_name=type_name, options=options)
