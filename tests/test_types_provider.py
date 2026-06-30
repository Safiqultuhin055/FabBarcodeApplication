"""Unit tests: barcode type registry + TEC-IT provider URL building."""
from urllib.parse import parse_qs, urlparse

from barcodes.provider import BarcodeOptions, TecItProvider
from barcodes.types import resolve_type, type_keys


def test_resolve_known_type():
    assert resolve_type("Code128").tecit_code == "Code128"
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


def test_provider_url_contains_required_params():
    p = TecItProvider(base_url="https://barcode.tec-it.com/barcode.ashx")
    btype = resolve_type("Code128")
    url = p.build_url("0102202600001", btype, BarcodeOptions(scale=3))
    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    assert parsed.netloc == "barcode.tec-it.com"
    assert qs["data"] == ["0102202600001"]
    assert qs["code"] == ["Code128"]
    assert qs["translate-esc"] == ["on"]
    assert qs["dpi"] == ["288"]  # scale 3 * 96


def test_provider_color_cleaning_and_showtext():
    p = TecItProvider()
    btype = resolve_type("Code39")
    opts = BarcodeOptions(fg_color="#112233", bg_color="ffffff", show_text=False)
    params = p.build_params("ABC", btype, opts)
    assert params["color"] == "112233"
    assert params["hidehrt"] == "True"


def test_provider_rotation_guard():
    p = TecItProvider()
    btype = resolve_type("Code128")
    params = p.build_params("X", btype, BarcodeOptions(rotation=45))
    assert params["rotation"] == 0  # invalid rotation falls back to 0
