"""
Root URL configuration for Barcode Cloud API.

  /api/...        REST API (JSON)
  /api/docs/      Swagger UI
  /api/redoc/     ReDoc
  /api/schema/    raw OpenAPI schema
  /admin/         Django admin
  /               Server-rendered dashboard (Bootstrap 5)
"""
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

api_patterns = [
    path("", include("core.urls")),        # health & monitoring
    path("", include("barcodes.urls")),     # /api/barcode, /api/barcode/types
    path("", include("qrcodes.urls")),       # /api/qr, /api/qr/image, /api/qr/types
    path("auth/", include("accounts.urls")),
    path("users/", include("accounts.user_urls")),
    path("apikeys/", include("apikeys.urls")),
    path("analytics/", include("analytics.urls")),
    path("logs/", include("apilogs.urls")),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    # API
    path("api/", include((api_patterns, "api"))),
    # OpenAPI / Swagger
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    # Dashboard (HTML)
    path("", include("dashboard.urls")),
]
