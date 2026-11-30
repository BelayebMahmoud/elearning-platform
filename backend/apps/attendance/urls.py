from rest_framework.routers import DefaultRouter

from .views import CallSessionViewSet

router = DefaultRouter()
router.register("calls", CallSessionViewSet, basename="calls")

urlpatterns = router.urls
