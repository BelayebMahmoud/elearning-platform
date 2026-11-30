from rest_framework import serializers, viewsets

from .models import ActivityLog
from .permissions import IsAdmin


class ActivityLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(source="actor.username", default=None, read_only=True)

    class Meta:
        model = ActivityLog
        fields = (
            "id",
            "actor",
            "actor_username",
            "action",
            "description",
            "target_type",
            "target_id",
            "metadata",
            "created_at",
        )


class ActivityLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Administrator-only audit trail of platform activity."""

    serializer_class = ActivityLogSerializer
    permission_classes = (IsAdmin,)
    queryset = ActivityLog.objects.select_related("actor")
    filterset_fields = ("action", "actor")
    search_fields = ("description", "actor__username")
