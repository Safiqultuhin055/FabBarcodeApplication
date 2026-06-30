"""Barcode generation service — orchestrates validation, provider, history."""
import logging
import time

from core.exceptions import ValidationError
from core.utils import sanitize_text

from .models import BarcodeHistory
from .provider import PROVIDER_NAME, BarcodeOptions, TecItProvider
from .repositories import BarcodeHistoryRepository
from .types import resolve_type

logger = logging.getLogger("barcode_cloud")


class BarcodeService:
    def __init__(self, provider: TecItProvider | None = None):
        self.provider = provider or TecItProvider()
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
        image_url = self.provider.build_url(value, btype, opts)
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

    def download(self, *, value: str, type_name: str, options: BarcodeOptions):
        """Return (bytes, content_type, filename) for PNG/SVG download."""
        value = sanitize_text(value, max_length=512)
        btype = resolve_type(type_name or "Code128")
        if btype is None:
            raise ValidationError(f"Unsupported barcode type: '{type_name}'.")
        url = self.provider.build_url(value, btype, options)
        content, content_type = self.provider.fetch_image(url)
        ext = "svg" if options.image_type.lower() == "svg" else "png"
        filename = f"{btype.key}_{value[:24]}.{ext}".replace("/", "_")
        return content, content_type, filename
