"""Integration tests: API key creation + authentication backend."""
import pytest

from apikeys.models import APIKey


@pytest.mark.django_db
def test_create_key_returns_raw_once(auth_client):
    resp = auth_client.post("/api/apikeys/", {"name": "Test Key"}, format="json")
    assert resp.status_code == 201
    body = resp.json()
    assert body["success"] is True
    assert body["apikey"]["key"].startswith("bca_")


@pytest.mark.django_db
def test_apikey_authenticates_request(api_client, admin_user):
    key, raw = APIKey.generate(name="K", owner=admin_user)
    resp = api_client.get("/api/barcode?code=ABC&type=Code128", HTTP_X_API_KEY=raw)
    assert resp.status_code == 200
    assert resp.json()["success"] is True


@pytest.mark.django_db
def test_invalid_apikey_rejected(api_client):
    resp = api_client.get("/api/barcode?code=ABC&type=Code128",
                          HTTP_X_API_KEY="bca_dead_beef")
    assert resp.status_code in (401, 403)


@pytest.mark.django_db
def test_revoked_key_rejected(api_client, admin_user):
    key, raw = APIKey.generate(name="K", owner=admin_user)
    key.is_active = False
    key.save()
    resp = api_client.get("/api/barcode?code=ABC&type=Code128", HTTP_X_API_KEY=raw)
    assert resp.status_code in (401, 403)


@pytest.mark.django_db
def test_key_resolve_roundtrip(admin_user):
    key, raw = APIKey.generate(name="K", owner=admin_user)
    assert APIKey.resolve(raw).pk == key.pk
    assert APIKey.resolve("garbage") is None
