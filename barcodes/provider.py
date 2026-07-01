"""
Native barcode rendering engine — Barcode Cloud's OWN generator.

No external provider. Every symbology is encoded and rasterised in-process:

  * 1D linear  — python-barcode (Code128/39, EAN13/8, UPC-A, GS1-128, Codabar)
                 + in-house encoders for Code93 / Code11 / MSI
  * 2D matrix  — qrcode (QR), ppf.datamatrix (Data Matrix),
                 aztec_code_generator (Aztec)
  * 2D stacked — pdf417gen (PDF417)

`render()` returns raw image bytes (PNG/SVG/GIF/JPG/BMP) so the API can stream
them straight from our server. `BarcodeOptions` / `IMAGE_TYPES` keep the same
shape the rest of the app already imports.
"""
from __future__ import annotations

import io
import logging
from dataclasses import dataclass, field

from core.exceptions import ValidationError

from .types import BarcodeType

logger = logging.getLogger("barcode_cloud")

# Branding shown in the API response (was "TEC-IT").
PROVIDER_NAME = "Barcode Cloud"

# Output formats we can emit  (our key -> (PIL format | "svg", mime)).
IMAGE_TYPES = {
    "png": ("PNG", "image/png"),
    "svg": ("svg", "image/svg+xml"),
    "gif": ("GIF", "image/gif"),
    "jpg": ("JPEG", "image/jpeg"),
    "bmp": ("BMP", "image/bmp"),
}

# Our type key -> python-barcode class name.
_PYBARCODE_MAP = {
    "Code128": "code128",
    "Code39": "code39",
    "EAN13": "ean13",
    "EAN8": "ean8",
    "UPC": "upca",
    "GS1-128": "gs1_128",
    "Codabar": "codabar",
}
_MATRIX_2D = {"QRCode", "DataMatrix", "Aztec"}


@dataclass
class BarcodeOptions:
    """All tunable generation options (validated upstream by the serializer)."""

    width: int = 300
    height: int = 100
    scale: int = 2                 # px per module (1D) / cell multiplier (2D)
    rotation: int = 0              # 0 / 90 / 180 / 270
    margin: int = 0                # quiet-zone in modules (0 => sensible default)
    fg_color: str = "000000"
    bg_color: str = "FFFFFF"
    font_size: int = 10
    show_text: bool = True
    image_type: str = "png"
    extra: dict = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Colour helpers
# ---------------------------------------------------------------------------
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


# ---------------------------------------------------------------------------
# In-house 1D encoders (Code93 / Code11 / MSI) — produce a module string
# where '1' = bar, '0' = space.
# ---------------------------------------------------------------------------
def _widths_to_modules(widths, start_bar=True) -> str:
    out, bar = [], start_bar
    for w in widths:
        out.append(("1" if bar else "0") * int(w))
        bar = not bar
    return "".join(out)


# --- MSI (Plessey) : digits only, start 110 / stop 1001, bit 1->110 0->100 ---
def _encode_msi(data: str) -> str:
    if not data.isdigit():
        raise ValidationError("MSI accepts digits only.", code="invalid_data")
    out = ["110"]
    for ch in data:
        for bit in format(int(ch), "04b"):
            out.append("110" if bit == "1" else "100")
    out.append("1001")
    return "".join(out)


# --- Code 11 (USD-8) : 0-9 and '-' ; 5-element width patterns (B S B S B) ---
_C11 = {
    "0": (1, 1, 1, 1, 2), "1": (2, 1, 1, 1, 2), "2": (1, 2, 1, 1, 2),
    "3": (2, 2, 1, 1, 1), "4": (1, 1, 2, 1, 2), "5": (2, 1, 2, 1, 1),
    "6": (1, 2, 2, 1, 1), "7": (1, 1, 1, 2, 2), "8": (2, 1, 1, 2, 1),
    "9": (2, 1, 1, 1, 1), "-": (1, 1, 2, 1, 1),
}
_C11_START = (1, 1, 2, 2, 1)  # also used as stop


def _encode_code11(data: str) -> str:
    for ch in data:
        if ch not in _C11:
            raise ValidationError("Code11 accepts digits and '-' only.", code="invalid_data")
    chars = [_C11_START] + [_C11[c] for c in data] + [_C11_START]
    return "0".join(_widths_to_modules(w) for w in chars)  # narrow-space separator


# --- Code 93 : 0-9 A-Z and - . space $ / + %  (+ C/K checksums) --------------
# Each symbol = 6 element widths (B S B S B S) summing to 9 modules.
_C93_WIDTHS = [
    "131112", "111213", "111312", "111411", "121113", "121212", "121311",
    "111114", "131211", "141111",                                   # 0-9
    "211113", "211212", "211311", "221112", "221211", "231111", "112113",
    "112212", "112311", "122112", "132111", "111123", "111222", "111321",
    "121122", "131121", "212112", "212211", "211122", "211221", "221121",
    "222111", "112122", "112221", "122121", "212121",               # A-Z
]
# The special characters (- . space $ / + %) and the start/stop marker
# are defined explicitly to avoid transcription drift:
_C93_SPECIAL = {
    "-": "121131", ".": "311112", " ": "311211", "$": "321111",
    "/": "112131", "+": "113121", "%": "211131",
}
_C93_START = "111141"  # '*' start/stop marker; a single terminating bar is appended.


def _c93_table():
    table = {}
    for i, ch in enumerate("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
        table[ch] = _C93_WIDTHS[i]
    table.update(_C93_SPECIAL)
    return table


def _c93_value_order():
    # Value index 0..46 used for checksum weighting.
    return list("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-. $/+%")


def _encode_code93(data: str) -> str:
    table = _c93_table()
    order = _c93_value_order()
    for ch in data:
        if ch not in table:
            raise ValidationError(
                "Code93 accepts 0-9, A-Z and - . space $ / + %.", code="invalid_data"
            )
    values = [order.index(ch) for ch in data]

    def _check(vals, mod):
        weight, total = 1, 0
        for v in reversed(vals):
            total += v * weight
            weight = weight + 1 if weight < mod else 1
        return total % 47

    c = _check(values, 20)
    k = _check(values + [c], 15)
    symbols = [_C93_START]
    symbols += [table[ch] for ch in data]
    symbols += [_C93_WIDTHS_ALL()[c], _C93_WIDTHS_ALL()[k]]
    symbols.append(_C93_START)
    mods = "".join(_widths_to_modules(s) for s in symbols)  # each starts with a bar
    return mods + "1"  # terminating bar


def _C93_WIDTHS_ALL():
    order = _c93_value_order()
    table = _c93_table()
    return [table[ch] for ch in order]


# Structural self-test — every 1D width pattern must total 9 (Code93) etc.
def _selftest():
    for ch, w in _c93_table().items():
        assert sum(int(d) for d in w) == 9, f"Code93 pattern for {ch!r} != 9 modules"


_selftest()


def _encode_1d(type_key: str, data: str) -> tuple[str, str]:
    """Return (module_string, human_text) for a 1D symbology."""
    if type_key in _PYBARCODE_MAP:
        import barcode as pybc

        cls = pybc.get_barcode_class(_PYBARCODE_MAP[type_key])
        try:
            obj = cls(data, add_checksum=False) if type_key == "Code39" else cls(data)
            modules = "".join(obj.build())
            text = obj.get_fullcode()
        except Exception as exc:  # invalid data for this symbology
            raise ValidationError(str(exc), code="invalid_data") from exc
        return modules, text
    if type_key == "Code93":
        return _encode_code93(data), data
    if type_key == "Code11":
        return _encode_code11(data), data
    if type_key == "MSI":
        return _encode_msi(data), data
    raise ValidationError(f"Unsupported symbology: {type_key}", code="unsupported_type")


# ---------------------------------------------------------------------------
# 2D matrix builders  -> list[list[bool]]
# ---------------------------------------------------------------------------
def _to_bool_matrix(rows) -> list[list[bool]]:
    out = []
    for row in rows:
        if isinstance(row, str):
            out.append([c in ("#", "1", "X", "*") for c in row])
        else:
            out.append([bool(c) for c in row])
    return out


def _matrix_for(type_key: str, data: str) -> list[list[bool]]:
    if type_key == "QRCode":
        import qrcode

        q = qrcode.QRCode(border=0, box_size=1,
                          error_correction=qrcode.constants.ERROR_CORRECT_M)
        q.add_data(data)
        q.make(fit=True)
        return _to_bool_matrix(q.get_matrix())
    if type_key == "DataMatrix":
        from ppf.datamatrix import DataMatrix

        dm = DataMatrix(data)
        return _to_bool_matrix(dm.matrix)
    if type_key == "Aztec":
        from aztec_code_generator import AztecCode

        az = AztecCode(data)
        return _to_bool_matrix(az.matrix)
    raise ValidationError(f"Unsupported 2D symbology: {type_key}", code="unsupported_type")


# ---------------------------------------------------------------------------
# Rasterisers
# ---------------------------------------------------------------------------
def _runs(modules: str):
    """Yield (start_index, length) for each consecutive run of bars ('1')."""
    i, n = 0, len(modules)
    while i < n:
        if modules[i] == "1":
            j = i
            while j < n and modules[j] == "1":
                j += 1
            yield i, j - i
            i = j
        else:
            i += 1


def _rotate_png(img, rotation, bg):
    if rotation in (90, 180, 270):
        return img.rotate(-rotation, expand=True, fillcolor=bg)
    return img


def _render_1d_raster(modules, text, opts, fmt):
    from PIL import Image, ImageDraw, ImageFont

    fg, bg = _rgb(opts.fg_color, "000000"), _rgb(opts.bg_color, "FFFFFF")
    mw = max(1, int(opts.scale))
    qz = opts.margin if opts.margin else 10          # quiet zone in modules
    bar_h = max(20, int(opts.height))
    total_modules = len(modules) + 2 * qz
    img_w = total_modules * mw

    font = None
    text_h = 0
    if opts.show_text and text:
        try:
            font = ImageFont.load_default(size=max(8, int(opts.font_size)))
        except TypeError:
            font = ImageFont.load_default()
        text_h = max(12, int(opts.font_size) + 6)

    img_h = bar_h + text_h
    img = Image.new("RGB", (img_w, img_h), bg)
    draw = ImageDraw.Draw(img)
    x0 = qz * mw
    for start, length in _runs(modules):
        x = x0 + start * mw
        draw.rectangle([x, 0, x + length * mw - 1, bar_h - 1], fill=fg)

    if font is not None:
        try:
            tb = draw.textbbox((0, 0), text, font=font)
            tw = tb[2] - tb[0]
        except Exception:
            tw = len(text) * 6
        draw.text(((img_w - tw) / 2, bar_h + 1), text, fill=fg, font=font)

    img = _rotate_png(img, opts.rotation, bg)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def _render_matrix_raster(matrix, opts, fmt):
    from PIL import Image

    fg, bg = _rgb(opts.fg_color, "000000"), _rgb(opts.bg_color, "FFFFFF")
    px = max(2, int(opts.scale) * 3)
    border = opts.margin if opts.margin else 4
    rows, cols = len(matrix), len(matrix[0]) if matrix else 0
    w = (cols + 2 * border) * px
    h = (rows + 2 * border) * px
    img = Image.new("RGB", (w, h), bg)
    from PIL import ImageDraw

    draw = ImageDraw.Draw(img)
    for r, row in enumerate(matrix):
        for c, on in enumerate(row):
            if on:
                x = (c + border) * px
                y = (r + border) * px
                draw.rectangle([x, y, x + px - 1, y + px - 1], fill=fg)

    img = _rotate_png(img, opts.rotation, bg)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def _svg_wrap(inner, w, h, rotation, bg_hex):
    if rotation == 90:
        ow, oh, tf = h, w, f"translate({h},0) rotate(90)"
    elif rotation == 180:
        ow, oh, tf = w, h, f"translate({w},{h}) rotate(180)"
    elif rotation == 270:
        ow, oh, tf = h, w, f"translate(0,{w}) rotate(270)"
    else:
        ow, oh, tf = w, h, None
    g = f'<g transform="{tf}">{inner}</g>' if tf else inner
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{ow}" height="{oh}" '
        f'viewBox="0 0 {ow} {oh}">'
        f'<rect width="{ow}" height="{oh}" fill="{bg_hex}"/>{g}</svg>'
    ).encode()


def _render_1d_svg(modules, text, opts):
    fg, bg = _hex(opts.fg_color, "000000"), _hex(opts.bg_color, "FFFFFF")
    mw = max(1, int(opts.scale))
    qz = opts.margin if opts.margin else 10
    bar_h = max(20, int(opts.height))
    total_modules = len(modules) + 2 * qz
    w = total_modules * mw
    text_h = max(12, int(opts.font_size) + 6) if (opts.show_text and text) else 0
    h = bar_h + text_h
    parts = []
    x0 = qz * mw
    for start, length in _runs(modules):
        parts.append(f'<rect x="{x0 + start * mw}" y="0" width="{length * mw}" '
                     f'height="{bar_h}" fill="{fg}"/>')
    if text_h:
        parts.append(
            f'<text x="{w / 2}" y="{bar_h + text_h - 4}" fill="{fg}" '
            f'font-family="monospace" font-size="{opts.font_size}" '
            f'text-anchor="middle">{_svg_escape(text)}</text>'
        )
    return _svg_wrap("".join(parts), w, h, opts.rotation, bg)


def _render_matrix_svg(matrix, opts):
    fg, bg = _hex(opts.fg_color, "000000"), _hex(opts.bg_color, "FFFFFF")
    px = max(2, int(opts.scale) * 3)
    border = opts.margin if opts.margin else 4
    rows, cols = len(matrix), len(matrix[0]) if matrix else 0
    w = (cols + 2 * border) * px
    h = (rows + 2 * border) * px
    parts = []
    for r, row in enumerate(matrix):
        for c, on in enumerate(row):
            if on:
                parts.append(f'<rect x="{(c + border) * px}" y="{(r + border) * px}" '
                             f'width="{px}" height="{px}" fill="{fg}"/>')
    return _svg_wrap("".join(parts), w, h, opts.rotation, bg)


def _svg_escape(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;").replace('"', "&quot;"))


# ---------------------------------------------------------------------------
# PDF417 (stacked) — pdf417gen renders both raster & svg for us
# ---------------------------------------------------------------------------
def _render_pdf417(data, opts, want_svg, fmt):
    from pdf417gen import encode

    codes = encode(data, columns=6, security_level=2)
    scale = max(2, int(opts.scale))
    fg, bg = _hex(opts.fg_color, "000000"), _hex(opts.bg_color, "FFFFFF")
    pad = (opts.margin if opts.margin else 4) * scale
    if want_svg:
        from xml.etree import ElementTree

        from pdf417gen import render_svg

        tree = render_svg(codes, scale=scale, ratio=3, color=fg)
        root = tree.getroot() if hasattr(tree, "getroot") else tree
        return ElementTree.tostring(root)
    from pdf417gen import render_image

    img = render_image(codes, scale=scale, ratio=3, padding=pad,
                       fg_color=fg, bg_color=bg).convert("RGB")
    img = _rotate_png(img, opts.rotation, _rgb(opts.bg_color, "FFFFFF"))
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------
def render(value: str, btype: BarcodeType, opts: BarcodeOptions) -> tuple[bytes, str, str]:
    """Render ``value`` as ``btype``. Returns (image_bytes, content_type, ext)."""
    key = (opts.image_type or "png").lower()
    fmt, mime = IMAGE_TYPES.get(key, IMAGE_TYPES["png"])
    want_svg = fmt == "svg"
    ext = "svg" if want_svg else key

    tk = btype.key
    try:
        if tk == "PDF417":
            content = _render_pdf417(value, opts, want_svg, "PNG" if not want_svg else fmt)
        elif tk in _MATRIX_2D:
            matrix = _matrix_for(tk, value)
            content = _render_matrix_svg(matrix, opts) if want_svg \
                else _render_matrix_raster(matrix, opts, fmt)
        else:
            modules, text = _encode_1d(tk, value)
            content = _render_1d_svg(modules, text, opts) if want_svg \
                else _render_1d_raster(modules, text, opts, fmt)
    except ValidationError:
        raise
    except Exception as exc:  # pragma: no cover - defensive
        logger.exception("Barcode render failed for %s", tk)
        raise ValidationError(f"Could not render {tk}: {exc}", code="render_error") from exc

    return content, mime, ext


def selftest_ok() -> bool:
    """Cheap render used by the health check."""
    from .types import resolve_type

    render("HEALTH123", resolve_type("Code128"), BarcodeOptions(image_type="png"))
    return True
