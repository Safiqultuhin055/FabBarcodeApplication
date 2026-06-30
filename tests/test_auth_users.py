"""Integration tests: JWT auth, profile, role-based user management."""
import pytest


@pytest.mark.django_db
def test_login_returns_tokens_and_user(api_client, admin_user):
    resp = api_client.post("/api/auth/login",
                           {"username": "admin", "password": "Admin@12345"}, format="json")
    assert resp.status_code == 200
    data = resp.json()
    assert "access" in data and "refresh" in data
    assert data["user"]["role"] == "admin"


@pytest.mark.django_db
def test_login_bad_credentials(api_client, admin_user):
    resp = api_client.post("/api/auth/login",
                           {"username": "admin", "password": "wrong"}, format="json")
    assert resp.status_code in (401, 400, 422)


@pytest.mark.django_db
def test_me_endpoint(auth_client):
    resp = auth_client.get("/api/auth/me")
    assert resp.status_code == 200
    assert resp.json()["user"]["username"] == "admin"


@pytest.mark.django_db
def test_admin_can_create_user(auth_client):
    resp = auth_client.post("/api/users/", {
        "username": "newdev", "password": "Passw0rd!", "role": "developer",
        "email": "nd@x.com",
    }, format="json")
    assert resp.status_code == 201
    assert resp.json()["user"]["username"] == "newdev"


@pytest.mark.django_db
def test_viewer_cannot_list_users(api_client, viewer_user):
    login = api_client.post("/api/auth/login",
                            {"username": "viewer", "password": "Passw0rd!"}, format="json")
    token = login.json()["access"]
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    resp = api_client.get("/api/users/")
    assert resp.status_code == 403


@pytest.mark.django_db
def test_refresh_token(api_client, admin_user):
    login = api_client.post("/api/auth/login",
                            {"username": "admin", "password": "Admin@12345"}, format="json")
    refresh = login.json()["refresh"]
    resp = api_client.post("/api/auth/refresh", {"refresh": refresh}, format="json")
    assert resp.status_code == 200
    assert "access" in resp.json()
