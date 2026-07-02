"""QR payload builders.

Each content TYPE declares its input fields (for the dashboard form and the
/api/qr/types endpoint) and a ``build`` function that turns validated field
values into the raw string a QR scanner understands.

Single source of truth for: the type registry, field specs, and encoding.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Field:
    name: str
    label: str
    type: str = "text"          # text | url | email | tel | number | textarea | password | select | checkbox
    required: bool = False
    placeholder: str = ""
    options: tuple = ()          # for select

    def to_dict(self) -> dict:
        d = {"name": self.name, "label": self.label, "type": self.type,
             "required": self.required, "placeholder": self.placeholder}
        if self.options:
            d["options"] = list(self.options)
        return d


@dataclass(frozen=True)
class QRType:
    key: str
    label: str
    icon: str
    fields: tuple
    build: Callable[[dict], str]
    color: str = "#2563eb"          # brand colour for the icon tile
    category: str = "Basic"          # grouping in the UI

    def to_dict(self) -> dict:
        return {"key": self.key, "label": self.label, "icon": self.icon,
                "color": self.color, "category": self.category,
                "fields": [f.to_dict() for f in self.fields]}


def _g(data: dict, name: str, default: str = "") -> str:
    v = data.get(name, default)
    return "" if v is None else str(v)


# ---- WiFi / vCard escaping ------------------------------------------------
def _wifi_escape(s: str) -> str:
    for ch in ("\\", ";", ",", ":", '"'):
        s = s.replace(ch, "\\" + ch)
    return s


def _vcard_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


# ---- Builders -------------------------------------------------------------
def _b_url(d):
    url = _g(d, "url").strip()
    if url and not url.startswith(("http://", "https://", "ftp://")):
        url = "https://" + url
    return url


def _b_text(d):
    return _g(d, "text")


def _b_email(d):
    to = _g(d, "to").strip()
    subject = _g(d, "subject")
    body = _g(d, "body")
    from urllib.parse import quote

    q = []
    if subject:
        q.append("subject=" + quote(subject))
    if body:
        q.append("body=" + quote(body))
    return f"mailto:{to}" + ("?" + "&".join(q) if q else "")


def _b_phone(d):
    return "tel:" + _g(d, "phone").strip().replace(" ", "")


def _b_sms(d):
    number = _g(d, "phone").strip().replace(" ", "")
    msg = _g(d, "message")
    return f"SMSTO:{number}:{msg}"


def _b_whatsapp(d):
    from urllib.parse import quote

    number = "".join(c for c in _g(d, "phone") if c.isdigit())
    text = _g(d, "message")
    base = f"https://wa.me/{number}"
    return base + ("?text=" + quote(text) if text else "")


def _b_wifi(d):
    enc = (_g(d, "encryption", "WPA") or "nopass").upper()
    if enc not in ("WPA", "WEP", "NOPASS"):
        enc = "WPA"
    ssid = _wifi_escape(_g(d, "ssid"))
    pw = _wifi_escape(_g(d, "password"))
    hidden = "true" if str(d.get("hidden", "")).lower() in ("true", "1", "on", "yes") else "false"
    pw_part = "" if enc == "NOPASS" else f"P:{pw};"
    return f"WIFI:T:{enc};S:{ssid};{pw_part}H:{hidden};;"


def _b_vcard(d):
    first = _vcard_escape(_g(d, "first_name"))
    last = _vcard_escape(_g(d, "last_name"))
    lines = [
        "BEGIN:VCARD", "VERSION:3.0",
        f"N:{last};{first};;;",
        f"FN:{_vcard_escape((first + ' ' + last).strip())}",
    ]
    if _g(d, "org"):
        lines.append(f"ORG:{_vcard_escape(_g(d, 'org'))}")
    if _g(d, "title"):
        lines.append(f"TITLE:{_vcard_escape(_g(d, 'title'))}")
    if _g(d, "phone"):
        lines.append(f"TEL;TYPE=CELL:{_g(d, 'phone')}")
    if _g(d, "email"):
        lines.append(f"EMAIL:{_g(d, 'email')}")
    if _g(d, "url"):
        lines.append(f"URL:{_g(d, 'url')}")
    if _g(d, "address"):
        lines.append(f"ADR;TYPE=WORK:;;{_vcard_escape(_g(d, 'address'))};;;;")
    lines.append("END:VCARD")
    return "\n".join(lines)


def _b_geo(d):
    lat = _g(d, "lat").strip()
    lng = _g(d, "lng").strip()
    return f"geo:{lat},{lng}"


def _social(base: str):
    """Builder for handle-based social links (strips a leading @)."""
    def _b(d):
        v = _g(d, "username").strip().lstrip("@")
        if v.startswith(("http://", "https://")):
            return v
        return base + v
    return _b


def _b_event(d):
    def _dt(v):
        # accept "2026-07-01T09:00" -> "20260701T090000"
        return v.replace("-", "").replace(":", "").replace(" ", "T")[:15].ljust(0)

    lines = ["BEGIN:VEVENT", f"SUMMARY:{_vcard_escape(_g(d, 'title'))}"]
    if _g(d, "location"):
        lines.append(f"LOCATION:{_vcard_escape(_g(d, 'location'))}")
    if _g(d, "start"):
        lines.append(f"DTSTART:{_dt(_g(d, 'start'))}")
    if _g(d, "end"):
        lines.append(f"DTEND:{_dt(_g(d, 'end'))}")
    if _g(d, "description"):
        lines.append(f"DESCRIPTION:{_vcard_escape(_g(d, 'description'))}")
    lines.append("END:VEVENT")
    return "\n".join(lines)


# ---- Registry -------------------------------------------------------------
QR_TYPES: list[QRType] = [
    QRType("url", "Website / URL", "link-45deg", (
        Field("url", "URL", "url", True, "https://example.com"),
    ), _b_url, "#2563eb", "Basic"),
    QRType("text", "Plain Text", "fonts", (
        Field("text", "Text", "textarea", True, "Any text…"),
    ), _b_text, "#64748b", "Basic"),
    QRType("email", "Email", "envelope-at", (
        Field("to", "To", "email", True, "name@example.com"),
        Field("subject", "Subject", "text"),
        Field("body", "Message", "textarea"),
    ), _b_email, "#ea4335", "Basic"),
    QRType("phone", "Phone Call", "telephone", (
        Field("phone", "Phone number", "tel", True, "+8801XXXXXXXXX"),
    ), _b_phone, "#16a34a", "Basic"),
    QRType("sms", "SMS", "chat-dots", (
        Field("phone", "Phone number", "tel", True, "+8801XXXXXXXXX"),
        Field("message", "Message", "textarea"),
    ), _b_sms, "#0ea5e9", "Basic"),
    QRType("wifi", "Wi-Fi", "wifi", (
        Field("ssid", "Network name (SSID)", "text", True, "MyWiFi"),
        Field("password", "Password", "password"),
        Field("encryption", "Security", "select", False, "", ("WPA", "WEP", "nopass")),
        Field("hidden", "Hidden network", "checkbox"),
    ), _b_wifi, "#6366f1", "Basic"),
    QRType("geo", "Location", "geo-alt", (
        Field("lat", "Latitude", "number", True, "23.8103"),
        Field("lng", "Longitude", "number", True, "90.4125"),
    ), _b_geo, "#ef4444", "Basic"),
    QRType("event", "Calendar Event", "calendar-event", (
        Field("title", "Event title", "text", True),
        Field("location", "Location", "text"),
        Field("start", "Start (YYYY-MM-DDTHH:MM)", "text", False, "2026-07-01T09:00"),
        Field("end", "End (YYYY-MM-DDTHH:MM)", "text", False, "2026-07-01T10:00"),
        Field("description", "Description", "textarea"),
    ), _b_event, "#d97706", "Basic"),

    # ---- Contact ----
    QRType("vcard", "Contact (vCard)", "person-vcard", (
        Field("first_name", "First name", "text", True),
        Field("last_name", "Last name", "text"),
        Field("phone", "Phone", "tel"),
        Field("email", "Email", "email"),
        Field("org", "Organisation", "text"),
        Field("title", "Job title", "text"),
        Field("url", "Website", "url"),
        Field("address", "Address", "text"),
    ), _b_vcard, "#7c3aed", "Contact"),

    # ---- Social / messaging ----
    QRType("whatsapp", "WhatsApp", "whatsapp", (
        Field("phone", "Number (with country code)", "tel", True, "8801XXXXXXXXX"),
        Field("message", "Prefilled message", "textarea"),
    ), _b_whatsapp, "#25d366", "Social"),
    QRType("youtube", "YouTube", "youtube", (
        Field("url", "Video / channel URL", "url", True, "https://youtube.com/@channel"),
    ), _b_url, "#ff0000", "Social"),
    QRType("instagram", "Instagram", "instagram", (
        Field("username", "Username", "text", True, "@handle"),
    ), _social("https://instagram.com/"), "#e1306c", "Social"),
    QRType("facebook", "Facebook", "facebook", (
        Field("url", "Page / profile URL", "url", True, "https://facebook.com/page"),
    ), _b_url, "#1877f2", "Social"),
    QRType("telegram", "Telegram", "telegram", (
        Field("username", "Username", "text", True, "@handle"),
    ), _social("https://t.me/"), "#229ed9", "Social"),
    QRType("linkedin", "LinkedIn", "linkedin", (
        Field("url", "Profile / company URL", "url", True, "https://linkedin.com/in/you"),
    ), _b_url, "#0a66c2", "Social"),
    QRType("twitter", "X (Twitter)", "twitter-x", (
        Field("username", "Username", "text", True, "@handle"),
    ), _social("https://x.com/"), "#0f172a", "Social"),
    QRType("appstore", "App Store", "apple", (
        Field("url", "App URL", "url", True, "https://apps.apple.com/app/id..."),
    ), _b_url, "#0d96f6", "Social"),
]

_BY_KEY = {t.key: t for t in QR_TYPES}


def resolve_qr_type(key: str) -> QRType | None:
    return _BY_KEY.get((key or "").strip().lower())


def type_keys() -> list[str]:
    return [t.key for t in QR_TYPES]


def build_content(key: str, data: dict) -> str:
    t = resolve_qr_type(key)
    if t is None:
        raise ValueError(f"Unknown QR content type: {key}")
    return t.build(data or {})
