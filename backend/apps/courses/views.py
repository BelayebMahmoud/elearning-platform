from django.db.models import Avg, Count, Exists, OuterRef
from django_filters import rest_framework as filters
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.core.activity import log_activity
from apps.core.permissions import IsCourseOwnerOrAdmin, IsStudent, IsTutorOrAdmin, ReadOnlyOrTutorOrAdmin
from apps.tracking.models import ReadingState

from . import services
from .models import Assignment, Course, Enrollment, Grade, Material, Submission
from .serializers import (
    AssignmentSerializer,
    CourseSerializer,
    EnrollmentSerializer,
    GradeInputSerializer,
    GradeSerializer,
    MaterialSerializer,
    SubmissionSerializer,
    SubmitAssignmentSerializer,
)

UPLOAD_PARSERS = (MultiPartParser, FormParser, JSONParser)


# --------------------------------------------------------------------------- #
# Courses
# --------------------------------------------------------------------------- #
class CourseFilter(filters.FilterSet):
    mine = filters.BooleanFilter(method="filter_mine", help_text="Student: enrolled. Tutor: taught.")

    class Meta:
        model = Course
        fields = ("category", "tutor", "is_published")

    def filter_mine(self, queryset, name, value):
        if not value:
            return queryset
        user = self.request.user
        return queryset.taught_by(user) if user.is_tutor else queryset.enrolled_by(user)


class CourseViewSet(viewsets.ModelViewSet):
    serializer_class = CourseSerializer
    permission_classes = (ReadOnlyOrTutorOrAdmin, IsCourseOwnerOrAdmin)
    filterset_class = CourseFilter
    search_fields = ("title", "description", "category", "tutor__username")
    ordering_fields = ("created_at", "title")
    parser_classes = UPLOAD_PARSERS

    def get_queryset(self):
        return Course.objects.visible_to(self.request.user).select_related("tutor").with_stats()

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        user = self.request.user
        if user.is_authenticated and user.is_student:
            ctx["enrolled_course_ids"] = set(user.enrollments.values_list("course_id", flat=True))
        return ctx

    def perform_create(self, serializer):
        serializer.instance = services.create_course(user=self.request.user, **serializer.validated_data)

    def perform_update(self, serializer):
        serializer.instance = services.update_course(
            user=self.request.user, course=serializer.instance, **serializer.validated_data
        )

    def perform_destroy(self, instance):
        services.delete_course(user=self.request.user, course=instance)

    @extend_schema(request=None, responses=EnrollmentSerializer)
    @action(detail=True, methods=["post"], permission_classes=[IsStudent])
    def enroll(self, request, pk=None):
        enrollment = services.enroll_student(student=request.user, course=self.get_object())
        return Response(EnrollmentSerializer(enrollment).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=None, responses={204: None})
    @action(detail=True, methods=["post"], permission_classes=[IsStudent])
    def unenroll(self, request, pk=None):
        services.unenroll_student(student=request.user, course=self.get_object())
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(responses=EnrollmentSerializer(many=True))
    @action(detail=True, methods=["get"], permission_classes=[IsTutorOrAdmin])
    def students(self, request, pk=None):
        course = self.get_object()
        services.ensure_can_manage_course(request.user, course)
        enrollments = course.enrollments.select_related("student", "course")
        return Response(EnrollmentSerializer(enrollments, many=True).data)

    @action(detail=True, methods=["get"], permission_classes=[IsTutorOrAdmin])
    def analytics(self, request, pk=None):
        """Per-course performance analytics for the tutor dashboard."""
        from apps.dashboards.selectors import course_analytics

        course = self.get_object()
        services.ensure_can_manage_course(request.user, course)
        return Response(course_analytics(course))


# --------------------------------------------------------------------------- #
# Materials
# --------------------------------------------------------------------------- #
class MaterialViewSet(viewsets.ModelViewSet):
    serializer_class = MaterialSerializer
    permission_classes = (ReadOnlyOrTutorOrAdmin, IsCourseOwnerOrAdmin)
    filterset_fields = ("course", "document_type")
    search_fields = ("title", "content")
    parser_classes = UPLOAD_PARSERS

    def get_queryset(self):
        return Material.objects.accessible_by(self.request.user).select_related("course")

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        user = self.request.user
        if user.is_authenticated and user.is_student:
            ctx["reading_states"] = {s.material_id: s for s in ReadingState.objects.filter(student=user)}
        return ctx

    def perform_create(self, serializer):
        services.ensure_can_manage_course(self.request.user, serializer.validated_data["course"])
        material = serializer.save()
        log_activity(
            self.request.user,
            "material.uploaded",
            f"'{material.title}' ({material.document_type}) added to '{material.course.title}'",
            material,
        )

    def perform_update(self, serializer):
        if "course" in serializer.validated_data:
            services.ensure_can_manage_course(self.request.user, serializer.validated_data["course"])
        serializer.save()

    def perform_destroy(self, instance):
        log_activity(self.request.user, "material.deleted", f"'{instance.title}' removed")
        instance.delete()


# --------------------------------------------------------------------------- #
# Assignments, submissions, grades
# --------------------------------------------------------------------------- #
class AssignmentViewSet(viewsets.ModelViewSet):
    serializer_class = AssignmentSerializer
    permission_classes = (ReadOnlyOrTutorOrAdmin, IsCourseOwnerOrAdmin)
    filterset_fields = ("course",)
    search_fields = ("title", "description")
    ordering_fields = ("due_date", "created_at")
    parser_classes = UPLOAD_PARSERS

    def get_queryset(self):
        qs = Assignment.objects.accessible_by(self.request.user).select_related("course")
        if not self.request.user.is_student:
            qs = qs.annotate(submission_count=Count("submissions", distinct=True))
        return qs

    def perform_create(self, serializer):
        services.ensure_can_manage_course(self.request.user, serializer.validated_data["course"])
        assignment = serializer.save()
        log_activity(self.request.user, "assignment.created", f"Assignment '{assignment.title}' created", assignment)

    def perform_update(self, serializer):
        if "course" in serializer.validated_data:
            services.ensure_can_manage_course(self.request.user, serializer.validated_data["course"])
        serializer.save()

    @extend_schema(request=SubmitAssignmentSerializer, responses=SubmissionSerializer)
    @action(detail=True, methods=["post"], permission_classes=[IsStudent])
    def submit(self, request, pk=None):
        data = SubmitAssignmentSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        submission = services.submit_assignment(
            student=request.user,
            assignment=self.get_object(),
            content=data.validated_data.get("content", ""),
            file=data.validated_data.get("file"),
        )
        return Response(
            SubmissionSerializer(submission, context=self.get_serializer_context()).data, status=status.HTTP_201_CREATED
        )


class SubmissionFilter(filters.FilterSet):
    graded = filters.BooleanFilter(field_name="is_graded")
    course = filters.NumberFilter(field_name="assignment__course")

    class Meta:
        model = Submission
        fields = ("assignment", "student")


class SubmissionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = SubmissionSerializer
    filterset_class = SubmissionFilter
    ordering_fields = ("submitted_at",)

    def get_queryset(self):
        graded = Grade.objects.filter(student=OuterRef("student"), assignment=OuterRef("assignment"))
        return (
            Submission.objects.accessible_by(self.request.user)
            .select_related("student", "assignment__course")
            .annotate(is_graded=Exists(graded))
        )

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["grades"] = {(g.student_id, g.assignment_id): g for g in Grade.objects.accessible_by(self.request.user)}
        return ctx

    @extend_schema(request=GradeInputSerializer, responses=GradeSerializer)
    @action(detail=True, methods=["post"], permission_classes=[IsTutorOrAdmin])
    def grade(self, request, pk=None):
        data = GradeInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        grade = services.grade_submission(tutor=request.user, submission=self.get_object(), **data.validated_data)
        return Response(GradeSerializer(grade).data)


class GradeViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = GradeSerializer
    filterset_fields = ("assignment", "assignment__course", "student")

    def get_queryset(self):
        return Grade.objects.accessible_by(self.request.user).select_related(
            "student", "assignment__course", "graded_by"
        )

    @action(detail=False, methods=["get"])
    def summary(self, request):
        """Average grade per course for the current scope."""
        rows = (
            self.get_queryset()
            .values("assignment__course_id", "assignment__course__title")
            .annotate(average=Avg("grade"), count=Count("id"))
            .order_by("assignment__course__title")
        )
        return Response(
            [
                {
                    "course_id": r["assignment__course_id"],
                    "course_title": r["assignment__course__title"],
                    "average": round(float(r["average"] or 0), 2),
                    "count": r["count"],
                }
                for r in rows
            ]
        )


class EnrollmentViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """Students: own enrollments. Tutors: their courses' rosters. Admins: all."""

    serializer_class = EnrollmentSerializer
    filterset_fields = ("course",)

    def get_queryset(self):
        user = self.request.user
        qs = Enrollment.objects.select_related("student", "course")
        if user.is_admin_role:
            return qs
        if user.is_tutor:
            return qs.filter(course__tutor=user)
        return qs.filter(student=user)
