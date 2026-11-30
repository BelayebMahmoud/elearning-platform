from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.permissions import IsStudent
from apps.courses.models import Material

from . import services
from .models import InteractionHistory, ReadingState
from .serializers import (
    InteractionSerializer,
    ProgressInputSerializer,
    ReadingStateSerializer,
    TrackInputSerializer,
)


class InteractionViewSet(viewsets.ReadOnlyModelViewSet):
    """History of document interactions. Students see theirs; tutors their courses'; admins all."""

    serializer_class = InteractionSerializer
    filterset_fields = ("interaction_type", "material", "material__course", "student")

    def get_queryset(self):
        user = self.request.user
        qs = InteractionHistory.objects.select_related("student", "material__course")
        if user.is_admin_role:
            return qs
        if user.is_tutor:
            return qs.filter(material__course__tutor=user)
        return qs.filter(student=user)


class ReadingStateViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet
):
    """A student's saved reading/viewing progress. DELETE resets a document."""

    serializer_class = ReadingStateSerializer
    permission_classes = (IsStudent,)
    filterset_fields = ("material", "material__course", "completed")

    def get_queryset(self):
        return ReadingState.objects.filter(student=self.request.user).select_related("material__course")


class MaterialTrackingViewSet(viewsets.GenericViewSet):
    """Write endpoints nested under /materials/{id}/ for the document viewer."""

    permission_classes = (IsStudent,)
    queryset = Material.objects.all()

    def _material(self, pk):
        return get_object_or_404(Material.objects.select_related("course"), pk=pk)

    @extend_schema(request=TrackInputSerializer, responses=InteractionSerializer)
    @action(detail=True, methods=["post"])
    def track(self, request, pk=None):
        data = TrackInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        interaction = services.record_interaction(
            student=request.user,
            material=self._material(pk),
            interaction_type=data.validated_data["interaction_type"],
            **data.validated_data["metadata"],
        )
        return Response(InteractionSerializer(interaction).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=ProgressInputSerializer, responses=ReadingStateSerializer)
    @action(detail=True, methods=["post"])
    def progress(self, request, pk=None):
        data = ProgressInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        state = services.update_reading_state(student=request.user, material=self._material(pk), **data.validated_data)
        return Response(ReadingStateSerializer(state).data)
