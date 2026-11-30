from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.activity import log_activity
from apps.core.permissions import IsAdmin

from .models import Ticket


class TicketSerializer(serializers.ModelSerializer):
    created_by_username = serializers.CharField(source="created_by.username", read_only=True)
    created_by_role = serializers.CharField(source="created_by.role", read_only=True)
    resolved_by_username = serializers.CharField(source="resolved_by.username", default=None, read_only=True)
    course_title = serializers.CharField(source="course.title", default=None, read_only=True)
    assignment_title = serializers.CharField(source="assignment.title", default=None, read_only=True)

    class Meta:
        model = Ticket
        fields = (
            "id",
            "subject",
            "description",
            "category",
            "priority",
            "status",
            "course",
            "course_title",
            "assignment",
            "assignment_title",
            "created_by",
            "created_by_username",
            "created_by_role",
            "resolution",
            "resolved_by_username",
            "resolved_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("status", "created_by", "resolution", "resolved_at", "priority")


class ResolveSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[s for s in Ticket.Status.values if s != Ticket.Status.OPEN])
    resolution = serializers.CharField(required=False, allow_blank=True, default="")
    priority = serializers.ChoiceField(choices=Ticket.Priority.choices, required=False)


class TicketViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Any user can open a ticket (e.g. dispute a grade); administrators resolve them."""

    serializer_class = TicketSerializer
    filterset_fields = ("status", "category", "priority")
    search_fields = ("subject", "description", "created_by__username")

    def get_queryset(self):
        qs = Ticket.objects.select_related("created_by", "resolved_by", "course", "assignment")
        user = self.request.user
        return qs if user.is_admin_role else qs.filter(created_by=user)

    def perform_create(self, serializer):
        ticket = serializer.save(created_by=self.request.user)
        log_activity(self.request.user, "ticket.opened", f"Ticket #{ticket.pk}: {ticket.subject}", ticket)

    @extend_schema(request=ResolveSerializer, responses=TicketSerializer)
    @action(detail=True, methods=["post"], permission_classes=[IsAdmin])
    def resolve(self, request, pk=None):
        ticket = self.get_object()
        data = ResolveSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        ticket.status = data.validated_data["status"]
        ticket.resolution = data.validated_data["resolution"] or ticket.resolution
        if "priority" in data.validated_data:
            ticket.priority = data.validated_data["priority"]
        if ticket.status in (Ticket.Status.RESOLVED, Ticket.Status.REJECTED):
            ticket.resolved_by = request.user
            ticket.resolved_at = timezone.now()
        ticket.save()
        log_activity(request.user, "ticket.updated", f"Ticket #{ticket.pk} → {ticket.status}", ticket)
        return Response(TicketSerializer(ticket).data)
