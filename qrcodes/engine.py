"""Native QR rendering engine — Barcode Cloud's own generator.

Raster (PNG/GIF/JPG/BMP) via ``qrcode`` StyledPilImage (module shapes, colour
gradients, centre logo). Vector (SVG) via ``segno`` (plain colour — styling and
logos apply to raster only). No external service.
"""
from __future__ import annotations

import io
import logging
from dataclasses import dataclass, field

import qrcode
from qrcode.constants import (
    ERROR_CORRECT_H,
    ERROR_CORRECT_L,
    ERROR_CORRECT_M,
    ERROR_CORRECT_Q,
)
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.colormasks import (
    HorizontalGradiantColorMask,
    RadialGradiantColorMask,
    SolidFillColorMask,
    SquareGradiantColorMask,
    VerticalGradiantColorMask,
)
from qrcode.image.styles.moduledrawers.pil import (
    CircleModuleDrawer,
    GappedSquareModuleDrawer,
    HorizontalBarsDrawer,
    RoundedModuleDrawer,
    SquareModuleDrawer,
    VerticalBarsDrawer,
)

from core.exceptions import ValidationError

logger = logging.getLogger("barcode_cloud")

PROVIDER_NAME = "Barcode Cloud"

IMAGE_TYPES = {
    "png": ("PNG", "image/png"),
    "svg": ("svg", "image/svg+xml"),
    "gif": ("GIF", "image/gif"),
    "jpg": ("JPEG", "image/jpeg"),
    "bmp": ("BMP", "image/bmp"),
}

_ECC = {"L": ERROR_CORRECT_L, "M": ERROR_CORRECT_M,
        "Q": ERROR_CORRECT_Q, "H": ERROR_CORRECT_H}
_ECC_SEGNO = {"L": "l", "M": "m", "Q": "q", "H": "h"}

_DRAWERS = {
    "square": SquareModuleDrawer,
    "gapped": GappedSquareModuleDrawer,
    "rounded": RoundedModuleDrawer,
    "dots": CircleModuleDrawer,
    "vbars": VerticalBarsDrawer,
    "hbars": HorizontalBarsDrawer,
}
MODULE_STYLES = tuple(_DRAWERS.keys())
GRADIENTS = ("none", "radial", "horizontal", "vertical", "square")


@dataclass
class QROptions:
    ecc: str = "M"                 # L/M/Q/H (auto-H when logo present)
    scale: int = 8                 # box size (px per module)
    border: int = 4                # quiet zone in modules
    fg_color: str = "000000"
    bg_color: str = "FFFFFF"
    module_style: str = "square"
    gradient: str = "none"
    gradient_color: str = "7C3AED"  # second colour used by gradients
    image_type: str = "png"
    extra: dict = field(default_factory=dict)


def _rgb(hex6: str, default: str) -> tuple[int, int, int]:
    h = (hex6 or default).lstrip("#").strip()
    if len(h) != 6:
        h = default
    try:
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]
    except ValueError:
        return _rgb(default, "000000")


def _hex(hex6: str, default: str) -> str:
    return "#" + "".join(f"{c:02x}" for c in _rgb(hex6, default))


def _color_mask(opts: QROptions):
    bg = _rgb(opts.bg_color, "FFFFFF")
    fg = _rgb(opts.fg_color, "000000")
    c2 = _rgb(opts.gradient_color, "7C3AED")
    g = (opts.gradient or "none").lower()
    if g == "radial":
        return RadialGradiantColorMask(back_color=bg, center_color=fg, edge_color=c2)
    if g == "square":
        return SquareGradiantColorMask(back_color=bg, center_color=fg, edge_color=c2)
    if g == "horizontal":
        return HorizontalGradiantColorMask(back_color=bg, left_color=fg, right_color=c2)
    if g == "vertical":
        return VerticalGradiantColorMask(back_color=bg, top_color=fg, bottom_color=c2)
    return SolidFillColorMask(back_color=bg, front_color=fg)


def _clamp(v, lo, hi, default):
    try:
        return max(lo, min(hi, int(v)))
    except (TypeError, ValueError):
        return default


def render(content: str, opts: QROptions, logo=None) -> tuple[bytes, str, str]:
    """Render ``content`` as a QR image. Returns (bytes, content_type, ext).

    ``logo`` is an optional PIL.Image embedded in the centre (raster only).
    """
    if not content:
        raise ValidationError("QR content is empty.", code="empty_content")

    key = (opts.image_type or "png").lower()
    fmt, mime = IMAGE_TYPES.get(key, IMAGE_TYPES["png"])
    scale = _clamp(opts.scale, 1, 40, 8)
    border = _clamp(opts.border, 0, 20, 4)
    ecc = (opts.ecc or "M").upper()
    if ecc not in _ECC:
        ecc = "M"
    if logo is not None:
        ecc = "H"  # logos need max redundancy

    try:
        if fmt == "svg":
            import segno

            q = segno.make(content, error=_ECC_SEGNO[ecc])
            buf = io.BytesIO()
            q.save(buf, kind="svg", scale=scale, border=border,
                   dark=_hex(opts.fg_color, "000000"), light=_hex(opts.bg_color, "FFFFFF"))
            return buf.getvalue(), mime, "svg"

        qr = qrcode.QRCode(error_correction=_ECC[ecc], box_size=scale, border=border)
        qr.add_data(content)
        qr.make(fit=True)
        drawer = _DRAWERS.get(opts.module_style, SquareModuleDrawer)()
        kwargs = {
            "image_factory": StyledPilImage,
            "module_drawer": drawer,
            "color_mask": _color_mask(opts),
        }
        if logo is not None:
            kwargs["embeded_image"] = logo
        img = qr.make_image(**kwargs).convert("RGB")
        out = io.BytesIO()
        img.save(out, format=fmt)
        return out.getvalue(), mime, key
    except ValidationError:
        raise
    except Exception as exc:  # pragma: no cover - defensive
        logger.exception("QR render failed")
        raise ValidationError(f"Could not render QR: {exc}", code="render_error") from exc


def selftest_ok() -> bool:
    render("https://dbl-digital.com", QROptions(image_type="png"))
    return True
