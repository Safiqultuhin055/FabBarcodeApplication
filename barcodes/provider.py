"""
TEC-IT provider integration. This module is the ONLY place that knows the
provider URL and parameter mapping. Never exposed to the frontend.

Builds:
  https://barcode.tec-it.com/barcode.ashx?data={DATA}&code={CODE}&translate-esc=on&...
"""
import logging
from dataclasses import dataclass, field
from urllib.parse import urlencode

import requests
from django.conf import settings

from core.exceptions import ProviderError

from .types import BarcodeType

logger = logging.getLogger("barcode_cloud")

PROVIDER_NAME = "TEC-IT"

# Image formats TEC-IT understands (our value -> &imagetype=).
IMAGE_TYPES = {
    "png": "Png",
    "svg": "Svg",
    "gif": "Gif",
    "jpg": "Jpg",
    "bmp": "Bmp",
}


@dataclass
class BarcodeOptions:
    """All tunable generation options (validated upstream by the serializer)."""

    width: int = 300
    height: int = 100
    scale: int = 2                 # mapped to dpi (scale * 96)
    rotation: int = 0              # 0 / 90 / 180 / 270
    margin: int = 0                # quiet zone (advisory metadata)
    fg_color: str = "000000"       # foreground hex, no '#'
    bg_color: str = "FFFFFF"       # background hex, no '#'
    font_size: int = 10            # advisory metadata
    show_text: bool = True
    image_type: str = "png"
    extra: dict = field(default_factory=dict)


def _clean_hex(value: str, default: str) -> str:
    if not value:
        return default
    return value.lstrip("#").strip()[:8] or default


class TecItProvider:
    """Builds provider URLs and (optionally) fetches the rendered image."""

    def __init__(self, base_url: str | None = None, timeout: int | None = None):
        self.base_url = base_url or settings.TECIT_BASE_URL
        self.timeout = timeout or settings.TECIT_TIMEOUT

    def build_params(self, data: str, btype: BarcodeType, opts: BarcodeOptions) -> dict:
        params = {
            "data": data,
            "code": btype.tecit_code,
            "translate-esc": "on",
            "dpi": max(48, min(opts.scale * 96, 1200)),
            "imagetype": IMAGE_TYPES.get(opts.image_type.lower(), "Png"),
            "rotation": opts.rotation if opts.rotation in (0, 90, 180, 270) else 0,
            "color": _clean_hex(opts.fg_color, "000000"),
            "bgcolor": _clean_hex(opts.bg_color, "FFFFFF"),
            # TEC-IT hides human-readable text when hidehrt=True.
            "hidehrt": "False" if opts.show_text else "True",
        }
        if opts.margin:
            params["quietzone"] = opts.margin
        # Allow callers to pass provider-specific extras (e.g. eclevel for QR).
        params.update({k: v for k, v in opts.extra.items() if v not in (None, "")})
        return params

    def build_url(self, data: str, btype: BarcodeType, opts: BarcodeOptions) -> str:
        query = urlencode(self.build_params(data, btype, opts), doseq=True)
        return f"{self.base_url}?{query}"

    def fetch_image(self, url: str) -> tuple[bytes, str]:
        """Download the rendered barcode. Returns (content, content_type)."""
        try:
            resp = requests.get(url, timeout=self.timeout)
        except requests.RequestException as exc:
            logger.error("TEC-IT request failed: %s", exc)
            raise ProviderError(f"Could not reach barcode provider: {exc}") from exc

        if resp.status_code != 200:
            raise ProviderError(
                f"Provider returned HTTP {resp.status_code}.", code="provider_http_error"
            )
        content_type = resp.headers.get("Content-Type", "application/octet-stream")
        if not (content_type.startswith("image") or "svg" in content_type):
            raise ProviderError("Provider did not return an image.", code="provider_bad_response")
        return resp.content, content_type
