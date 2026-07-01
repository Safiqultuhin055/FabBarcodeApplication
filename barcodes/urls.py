from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r"barcode/history", views.BarcodeHistoryViewSet, basename="barcode-history")

urlpatterns = [
    path("barcode", views.BarcodeGenerateView.as_view(), name="barcode-generate"),
    path("barcode/types", views.BarcodeTypesView.as_view(), name="barcode-types"),
    path("barcode/image", views.barcode_image, name="barcode-image"),
    path("barcode/download", views.barcode_download, name="barcode-download"),
] + router.urls
