"""QR generation service — build payload, render natively, persist history."""
import logging
import time
from urllib.parse import urlencode

from .engine import PROVIDER_NAME, QROptions, render
from .models import QRCodeHistory
from .payloads import resolve_qr_type

logger = logging.getLogger("barcode_cloud")

_STYLE_KEYS = ("ecc", "scale", "border", "fg_color", "bg_color",
               "module_style", "gradient", "gradient_color", "image_type")


def options_from(data: dict) -> QROptions:
    return QROptions(
        ecc=data.get("ecc", "M"), scale=data.get("scale", 8),
        border=data.get("border", 4), fg_color=data.get("fg_color", "000000"),
        bg_color=data.get("bg_color", "FFFFFF"),
        module_style=data.get("module_style", "square"),
        gradient=data.get("gradient", "none"),
        gradient_color=data.get("gradient_color", "7C3AED"),
        image_type=data.get("image_type", "png"),
    )


def build_image_url(base_url: str, data: dict) -> str:
    params = {"type": data["type"]}
    params.update(data.get("input", {}))
    for k in _STYLE_KEYS:
        params[k] = data.get(k)
    base = (base_url or "").rstrip("/")
    return f"{base}/api/qr/image?{urlencode(params)}"


class QRService:
    def generate(self, *, data: dict, user=None, api_key=None, client_ip=None,
                 base_url: str = "", persist: bool = True) -> dict:
        start = time.perf_counter()
        opts = options_from(data)
        # Validate by rendering once (no logo for the shareable URL).
        render(data["content"], opts)
        image_url = build_image_url(base_url, data)
        elapsed = int((time.perf_counter() - start) * 1000)

        options = {k: data.get(k) for k in _STYLE_KEYS}
        result = {
            "success": True,
            "type": data["type"],
            "type_label": (resolve_qr_type(data["type"]).label
                           if resolve_qr_type(data["type"]) else data["type"]),
            "content": data["content"],
            "provider": PROVIDER_NAME,
            "image": image_url,
            "options": options,
            "response_time_ms": elapsed,
        }

        if persist:
            try:
                QRCodeHistory.objects.create(
                    payload_type=data["type"],
                    content=data["content"],
                    input=data.get("input", {}),
                    options=options,
                    image_url=image_url,
                    user=user if getattr(user, "is_authenticated", False) else None,
                    api_key=api_key if api_key and api_key.__class__.__name__ == "APIKey"
                    else None,
                    client_ip=client_ip,
                    success=True,
                    response_time_ms=elapsed,
                )
            except Exception:  # history must never break generation
                logger.exception("Failed to persist QR history")

        return result

    def render_bytes(self, *, data: dict, logo=None):
        """Render image bytes. Returns (bytes, content_type, filename)."""
        opts = options_from(data)
        content, content_type, ext = render(data["content"], opts, logo=logo)
        filename = f"qr_{data['type']}.{ext}"
        return content, content_type, filename
