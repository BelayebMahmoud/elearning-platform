from django.db.models import Count, Q
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.permissions import IsStudent, IsTutorOrAdmin
from apps.courses.models import Course

from . import services
from .models import AttendanceRecord, CallSession


class AttendanceRecordSerializer(serializers.ModelSerializer):
    student_username = serializers.CharField(source="student.username", read_only=True)
    student_name = serializers.SerializerMethodField()

    class Meta:
        model = AttendanceRecord
        fields = ("id", "student", "student_username", "student_name", "status", "joined_at", "marked_manually")

    def get_student_name(self, obj):
        return obj.student.get_full_name() or obj.student.username


class CallSessionSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source="course.title", read_only=True)
    tutor_username = serializers.CharField(source="tutor.username", read_only=True)
    join_url = serializers.CharField(read_only=True)
    present_count = serializers.IntegerField(read_only=True, default=0)
    absent_count = serializers.IntegerField(read_only=True, default=0)
    total_count = serializers.IntegerField(read_only=True, default=0)
    records = serializers.SerializerMethodField()
    my_status = serializers.SerializerMethodField()

    class Meta:
        model = CallSession
        fields = (
            "id",
            "course",
            "course_title",
            "tutor_username",
            "title",
            "room_name",
            "join_url",
            "status",
            "started_at",
            "ended_at",
            "present_count",
            "absent_count",
            "total_count",
            "records",
            "my_status",
        )
        read_only_fields = ("room_name", "status", "started_at", "ended_at")

    def _user(self):
        return self.context["request"].user

    def get_records(self, obj):
        if self._user().is_student:
            return None
        return AttendanceRecordSerializer(obj.records.select_related("student"), many=True).data

    def get_my_status(self, obj):
        user = self._user()
        if not user.is_student:
            return None
        record = obj.records.filter(student=user).first()
        return record.status if record else None


class StartCallSerializer(serializers.Serializer):
    course = serializers.PrimaryKeyRelatedField(queryset=Course.objects.all())
    title = serializers.CharField(required=False, allow_blank=True, default="")


class MarkSerializer(serializers.Serializer):
    student = serializers.IntegerField()
    status = serializers.ChoiceField(choices=[AttendanceRecord.Status.PRESENT, AttendanceRecord.Status.ABSENT])


class CallSessionViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Voice-call roll calls.

    Tutor: POST /calls/ to start → students join → POST /calls/{id}/end/ marks
    everyone who did not join as ABSENT. Tutors can also override per student.
    """

    serializer_class = CallSessionSerializer
    filterset_fields = ("course", "status")

    def get_queryset(self):
        user = self.request.user
        qs = CallSession.objects.select_related("course", "tutor").annotate(
            present_count=Count("records", filter=Q(records__status="PRESENT")),
            absent_count=Count("records", filter=Q(records__status="ABSENT")),
            total_count=Count("records"),
        )
        if user.is_admin_role:
            return qs
        if user.is_tutor:
            return qs.filter(course__tutor=user)
        return qs.filter(course__enrollments__student=user)

    def get_permissions(self):
        if self.action in ("create", "end", "mark"):
            return [IsTutorOrAdmin()]
        if self.action == "join":
            return [IsStudent()]
        return super().get_permissions()

    @extend_schema(request=StartCallSerializer, responses=CallSessionSerializer)
    def create(self, request):
        data = StartCallSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        session = services.start_call(
            tutor=request.user, course=data.validated_data["course"], title=data.validated_data["title"]
        )
        return Response(
            self.get_serializer(self.get_queryset().get(pk=session.pk)).data, status=status.HTTP_201_CREATED
        )

    @extend_schema(request=None, responses=CallSessionSerializer)
    @action(detail=True, methods=["post"])
    def join(self, request, pk=None):
        session = self.get_object()
        services.join_call(student=request.user, session=session)
        return Response(self.get_serializer(self.get_queryset().get(pk=session.pk)).data)

    @extend_schema(request=None, responses=CallSessionSerializer)
    @action(detail=True, methods=["post"])
    def end(self, request, pk=None):
        session = services.end_call(tutor=request.user, session=self.get_object())
        return Response(self.get_serializer(self.get_queryset().get(pk=session.pk)).data)

    @extend_schema(request=MarkSerializer, responses=AttendanceRecordSerializer)
    @action(detail=True, methods=["post"])
    def mark(self, request, pk=None):
        data = MarkSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        record = services.mark_attendance(
            tutor=request.user,
            session=self.get_object(),
            student_id=data.validated_data["student"],
            status=data.validated_data["status"],
        )
        return Response(AttendanceRecordSerializer(record).data)

    @action(detail=False, methods=["get"])
    def active(self, request):
        """Calls currently in progress for the user's courses (students poll this)."""
        qs = self.get_queryset().filter(status=CallSession.Status.ACTIVE)
        return Response(self.get_serializer(qs, many=True).data)
