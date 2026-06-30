"""Supported barcode symbologies and their TEC-IT provider codes.

Single source of truth for validation, the dropdown in the UI, and the
/api/barcode/types endpoint. `tecit_code` is the value passed as `&code=`.
"""
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class BarcodeType:
    key: str          # canonical key used by our API (case-insensitive match)
    label: str        # human label for UI
    tecit_code: str   # value sent to TEC-IT as &code=
    category: str     # grouping for UI
    sample: str       # a valid sample payload

    def to_dict(self) -> dict:
        return asdict(self)


SUPPORTED_TYPES: list[BarcodeType] = [
    BarcodeType("Code128", "Code 128", "Code128", "1D Linear", "0102202600001"),
    BarcodeType("Code39", "Code 39", "Code39", "1D Linear", "CODE-39"),
    BarcodeType("Code93", "Code 93", "Code93", "1D Linear", "CODE93"),
    BarcodeType("Code11", "Code 11", "Code11", "1D Linear", "1234567"),
    BarcodeType("EAN13", "EAN-13", "EAN13", "Retail", "4006381333931"),
    BarcodeType("EAN8", "EAN-8", "EAN8", "Retail", "96385074"),
    BarcodeType("UPC", "UPC-A", "UPCA", "Retail", "036000291452"),
    BarcodeType("GS1-128", "GS1-128", "GS1-128", "GS1", "(01)09521234543213"),
    BarcodeType("MSI", "MSI Plessey", "MSI", "1D Linear", "1234567"),
    BarcodeType("Codabar", "Codabar", "Codabar", "1D Linear", "A40156B"),
    BarcodeType("QRCode", "QR Code", "QRCode", "2D Matrix", "https://dbl-digital.com"),
    BarcodeType("PDF417", "PDF417", "PDF417", "2D Stacked", "PDF417 Sample"),
    BarcodeType("DataMatrix", "Data Matrix", "DataMatrix", "2D Matrix", "DataMatrix-123"),
    BarcodeType("Aztec", "Aztec Code", "Aztec", "2D Matrix", "Aztec-123"),
]

_BY_KEY = {t.key.lower(): t for t in SUPPORTED_TYPES}
# Accept a few common aliases.
_ALIASES = {
    "qr": "QRCode",
    "qrcode": "QRCode",
    "upca": "UPC",
    "upc-a": "UPC",
    "datamatrix": "DataMatrix",
    "gs1128": "GS1-128",
}


def resolve_type(name: str) -> BarcodeType | None:
    if not name:
        return None
    key = name.strip().lower()
    if key in _ALIASES:
        key = _ALIASES[key].lower()
    return _BY_KEY.get(key)


def type_keys() -> list[str]:
    return [t.key for t in SUPPORTED_TYPES]
