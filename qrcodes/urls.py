from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r"qr/history", views.QRHistoryViewSet, basename="qr-history")

urlpatterns = [
    path("qr", views.QRGenerateView.as_view(), name="qr-generate"),
    path("qr/image", views.qr_image, name="qr-image"),
    path("qr/render", views.qr_render, name="qr-render"),
    path("qr/download", views.qr_download, name="qr-download"),
    path("qr/types", views.QRTypesView.as_view(), name="qr-types"),
] + router.urls
