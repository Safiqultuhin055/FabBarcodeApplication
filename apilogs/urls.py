from rest_framework.routers import DefaultRouter

from .views import ActivityLogViewSet, ApiLogViewSet, ErrorLogViewSet

router = DefaultRouter()
router.register(r"requests", ApiLogViewSet, basename="apilog")
router.register(r"errors", ErrorLogViewSet, basename="errorlog")
router.register(r"activity", ActivityLogViewSet, basename="activitylog")

urlpatterns = router.urls
