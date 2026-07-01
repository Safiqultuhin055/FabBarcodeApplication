"""Unit tests: barcode type registry + native render engine."""
import pytest

from barcodes.provider import BarcodeOptions, render
from barcodes.types import SUPPORTED_TYPES, resolve_type, type_keys

SAMPLES = {
    "Code128": "0102202600001", "Code39": "CODE39", "Code93": "CODE93",
    "Code11": "1234567", "EAN13": "4006381333931", "EAN8": "96385074",
    "UPC": "036000291452", "GS1-128": "00123456780000000001", "MSI": "1234567",
    "Codabar": "A40156B", "QRCode": "https://dbl-digital.com",
    "PDF417": "PDF417 Sample", "DataMatrix": "DataMatrix-123", "Aztec": "Aztec-123",
}


def test_resolve_known_type():
    assert resolve_type("Code128").key == "Code128"
    assert resolve_type("code128").key == "Code128"  # case-insensitive


def test_resolve_aliases():
    assert resolve_type("qr").key == "QRCode"
    assert resolve_type("upc-a").key == "UPC"
    assert resolve_type("gs1128").key == "GS1-128"


def test_resolve_unknown():
    assert resolve_type("NotARealType") is None
    assert resolve_type("") is None


def test_type_keys_count():
    assert len(type_keys()) == 14


@pytest.mark.parametrize("t", [t.key for t in SUPPORTED_TYPES])
def test_render_png_all_types(t):
    content, mime, ext = render(SAMPLES[t], resolve_type(t), BarcodeOptions(image_type="png"))
    assert mime == "image/png"
    assert content[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(content) > 100


@pytest.mark.parametrize("t", [t.key for t in SUPPORTED_TYPES])
def test_render_svg_all_types(t):
    content, mime, ext = render(SAMPLES[t], resolve_type(t), BarcodeOptions(image_type="svg"))
    assert mime == "image/svg+xml"
    assert b"<svg" in content


def test_render_respects_rotation():
    a, _, _ = render("HELLO", resolve_type("Code128"), BarcodeOptions(rotation=0))
    b, _, _ = render("HELLO", resolve_type("Code128"), BarcodeOptions(rotation=90))
    assert a != b  # rotated raster differs


def test_render_invalid_data_raises():
    from core.exceptions import ValidationError

    with pytest.raises(ValidationError):
        render("ABC", resolve_type("EAN13"), BarcodeOptions())  # EAN13 needs digits
    with pytest.raises(ValidationError):
        render("XYZ", resolve_type("MSI"), BarcodeOptions())    # MSI digits only
