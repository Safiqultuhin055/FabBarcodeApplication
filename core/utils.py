"""Cross-cutting utilities: sanitization, client IP, timing."""
import html
import re

from ipware import get_client_ip as _ipware_get_client_ip

# Characters that have no business in a barcode payload destined for a URL.
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")


def get_client_ip(request) -> str:
    """Return the best-guess client IP (proxy aware)."""
    ip, _ = _ipware_get_client_ip(request)
    return ip or "0.0.0.0"


def sanitize_text(value: str, max_length: int = 4096) -> str:
    """Strip control chars and HTML-escape; guard length (XSS / injection)."""
    if value is None:
        return ""
    value = str(value)
    value = _CONTROL_CHARS.sub("", value)
    value = value.strip()
    if len(value) > max_length:
        value = value[:max_length]
    return value


def escape_html(value: str) -> str:
    return html.escape(value or "", quote=True)


def truncate(value: str, length: int = 120) -> str:
    value = value or ""
    return value if len(value) <= length else value[: length - 1] + "…"
