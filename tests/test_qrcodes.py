"""Tests: QR content builders + native render engine + API."""
import pytest

from qrcodes.engine import QROptions, render
from qrcodes.models import QRCodeHistory
from qrcodes.payloads import QR_TYPES, build_content, resolve_qr_type

ALL_TYPES = [t.key for t in QR_TYPES]


# ---- payload builders -----------------------------------------------------
def test_type_registry_count():
    assert len(QR_TYPES) == 17
    assert resolve_qr_type("wifi") is not None
    assert resolve_qr_type("nope") is None


def test_build_url_adds_scheme():
    assert build_content("url", {"url": "example.com"}) == "https://example.com"


def test_build_wifi_string():
    s = build_content("wifi", {"ssid": "Net", "password": "pw", "encryption": "WPA"})
    assert s.startswith("WIFI:T:WPA;S:Net;P:pw;")


def test_build_wifi_escapes_specials():
    s = build_content("wifi", {"ssid": "My;Net", "password": "a,b", "encryption": "WPA"})
    assert "My\\;Net" in s and "a\\,b" in s


def test_build_vcard():
    s = build_content("vcard", {"first_name": "John", "last_name": "Doe",
                                 "email": "j@x.com"})
    assert s.startswith("BEGIN:VCARD") and s.strip().endswith("END:VCARD")
    assert "FN:John Doe" in s and "EMAIL:j@x.com" in s


def test_build_email_and_geo():
    assert build_content("email", {"to": "a@b.com", "subject": "Hi"}).startswith("mailto:a@b.com?subject=")
    assert build_content("geo", {"lat": "23.8", "lng": "90.4"}) == "geo:23.8,90.4"


# ---- engine ---------------------------------------------------------------
@pytest.mark.parametrize("t", ALL_TYPES)
def test_render_png_all_types(t):
    content = build_content(t, {f.name: "test" for f in resolve_qr_type(t).fields})
    b, mime, ext = render(content or "x", QROptions(image_type="png"))
    assert mime == "image/png"
    assert b[:8] == b"\x89PNG\r\n\x1a\n"


def test_render_svg_and_gradient():
    b, mime, _ = render("hello", QROptions(image_type="svg"))
    assert mime == "image/svg+xml" and b"<svg" in b
    b2, _, _ = render("hello", QROptions(gradient="radial", gradient_color="06b6d4"))
    assert b2[:8] == b"\x89PNG\r\n\x1a\n"


def test_render_with_logo_forces_h():
    from PIL import Image

    logo = Image.new("RGB", (60, 60), (255, 0, 0))
    b, mime, _ = render("with-logo", QROptions(), logo=logo)
    assert mime == "image/png" and len(b) > 100


# ---- API ------------------------------------------------------------------
@pytest.mark.django_db
def test_types_endpoint_public(api_client):
    resp = api_client.get("/api/qr/types")
    assert resp.status_code == 200
    assert resp.json()["count"] == 17


@pytest.mark.django_db
def test_generate_requires_auth(api_client):
    resp = api_client.post("/api/qr", {"type": "url", "url": "x.com"}, format="json")
    assert resp.status_code in (401, 403)


@pytest.mark.django_db
def test_generate_url(auth_client):
    resp = auth_client.post("/api/qr", {"type": "url", "url": "dbl-digital.com"}, format="json")
    assert resp.status_code == 200
    data = resp.json()
    assert data["provider"] == "Barcode Cloud"
    assert data["content"] == "https://dbl-digital.com"
    assert "/api/qr/image" in data["image"]
    assert QRCodeHistory.objects.filter(payload_type="url").exists()


@pytest.mark.django_db
def test_generate_missing_required(auth_client):
    resp = auth_client.post("/api/qr", {"type": "wifi"}, format="json")
    assert resp.status_code in (400, 422)


@pytest.mark.django_db
def test_image_endpoint_public(api_client):
    resp = api_client.get("/api/qr/image?type=text&text=hello&image_type=png")
    assert resp.status_code == 200
    assert resp["Content-Type"] == "image/png"
    assert resp.content[:8] == b"\x89PNG\r\n\x1a\n"


@pytest.mark.django_db
def test_image_endpoint_svg(api_client):
    resp = api_client.get("/api/qr/image?type=url&url=x.com&image_type=svg")
    assert resp.status_code == 200
    assert resp["Content-Type"] == "image/svg+xml"
