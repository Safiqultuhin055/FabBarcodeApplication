"""Integration tests: barcode generation API."""
import pytest

from barcodes.models import BarcodeHistory


@pytest.mark.django_db
def test_types_endpoint_public(api_client):
    resp = api_client.get("/api/barcode/types")
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["count"] == 14


@pytest.mark.django_db
def test_generate_requires_auth(api_client):
    resp = api_client.get("/api/barcode?code=123&type=Code128")
    assert resp.status_code in (401, 403)


@pytest.mark.django_db
def test_generate_get(auth_client):
    resp = auth_client.get("/api/barcode?code=0102202600001&type=Code128")
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["barcode"] == "0102202600001"
    assert data["type"] == "Code128"
    assert data["provider"] == "Barcode Cloud"        # our own engine
    # image points to our own endpoint, not an external provider
    assert "/api/barcode/image" in data["image"]
    assert "tec-it" not in data["image"].lower()
    assert "code=0102202600001" in data["image"]
    # History row recorded
    assert BarcodeHistory.objects.filter(value="0102202600001").exists()


@pytest.mark.django_db
def test_generate_post_with_options(auth_client):
    resp = auth_client.post(
        "/api/barcode",
        {"code": "HELLO", "type": "QRCode", "scale": 5, "show_text": False},
        format="json",
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["type"] == "QRCode"
    assert "type=QRCode" in data["image"]
    assert "scale=5" in data["image"]
    assert "show_text=false" in data["image"]


@pytest.mark.django_db
def test_image_endpoint_public_png(api_client):
    """The image URL is public and returns real PNG bytes."""
    resp = api_client.get("/api/barcode/image?code=0102202600001&type=Code128&image_type=png")
    assert resp.status_code == 200
    assert resp["Content-Type"] == "image/png"
    assert resp.content[:8] == b"\x89PNG\r\n\x1a\n"


@pytest.mark.django_db
def test_image_endpoint_svg(api_client):
    resp = api_client.get("/api/barcode/image?code=HELLO&type=QRCode&image_type=svg")
    assert resp.status_code == 200
    assert resp["Content-Type"] == "image/svg+xml"
    assert b"<svg" in resp.content


@pytest.mark.django_db
def test_generate_unsupported_type(auth_client):
    resp = auth_client.post("/api/barcode", {"code": "X", "type": "Nope"}, format="json")
    assert resp.status_code == 422 or resp.status_code == 400
    assert resp.json()["success"] is False


@pytest.mark.django_db
def test_generate_empty_code(auth_client):
    resp = auth_client.post("/api/barcode", {"code": "", "type": "Code128"}, format="json")
    assert resp.status_code in (400, 422)


@pytest.mark.django_db
def test_history_listing(auth_client):
    auth_client.get("/api/barcode?code=AAA&type=Code128")
    resp = auth_client.get("/api/barcode/history/")
    assert resp.status_code == 200
    assert resp.json()["count"] >= 1
