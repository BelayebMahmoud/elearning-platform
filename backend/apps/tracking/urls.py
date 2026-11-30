from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import InteractionViewSet, MaterialTrackingViewSet, ReadingStateViewSet

router = DefaultRouter()
router.register("interactions", InteractionViewSet, basename="interactions")
router.register("reading-states", ReadingStateViewSet, basename="reading-states")

tracking = MaterialTrackingViewSet
urlpatterns = router.urls + [
    path("materials/<int:pk>/track/", tracking.as_view({"post": "track"}), name="material-track"),
    path("materials/<int:pk>/progress/", tracking.as_view({"post": "progress"}), name="material-progress"),
]
