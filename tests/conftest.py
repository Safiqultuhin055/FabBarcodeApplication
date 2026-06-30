"""Shared pytest fixtures. Forces sqlite so tests run without SQL Server."""
import os

# Must run before Django settings import.
os.environ["DB_ENGINE"] = "sqlite"
os.environ.setdefault("SECRET_KEY", "test-secret-key")
os.environ["REQUEST_LOG_ASYNC"] = "False"  # synchronous logging during tests

import pytest  # noqa: E402
from rest_framework.test import APIClient  # noqa: E402


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def admin_user(db, django_user_model):
    return django_user_model.objects.create_user(
        username="admin", password="Admin@12345", email="admin@x.com",
        role="admin", is_staff=True, is_superuser=True,
    )


@pytest.fixture
def developer_user(db, django_user_model):
    return django_user_model.objects.create_user(
        username="dev", password="Passw0rd!", role="developer",
    )


@pytest.fixture
def viewer_user(db, django_user_model):
    return django_user_model.objects.create_user(
        username="viewer", password="Passw0rd!", role="viewer",
    )


@pytest.fixture
def auth_client(api_client, admin_user):
    """APIClient authenticated as admin via JWT."""
    resp = api_client.post(
        "/api/auth/login",
        {"username": "admin", "password": "Admin@12345"}, format="json",
    )
    token = resp.json()["access"]
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return api_client
