from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.accounts.models import Role, User

from .models import Assignment, Course, Enrollment, Grade, Material, Submission


class UserMiniSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "username", "full_name", "email")

    def get_full_name(self, obj):
        return obj.get_full_name() or obj.username


class CourseSerializer(serializers.ModelSerializer):
    tutor = UserMiniSerializer(read_only=True)
    tutor_id = serializers.PrimaryKeyRelatedField(
        source="tutor", queryset=User.objects.filter(role=Role.TUTOR), write_only=True, required=False
    )
    enrolled_count = serializers.IntegerField(source="enrolled_total", read_only=True)
    seats_left = serializers.IntegerField(read_only=True)
    is_enrolled = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = (
            "id",
            "title",
            "description",
            "category",
            "cover_image",
            "tutor",
            "tutor_id",
            "enrollment_capacity",
            "is_published",
            "enrolled_count",
            "seats_left",
            "is_enrolled",
            "created_at",
            "updated_at",
        )

    def get_is_enrolled(self, obj):
        enrolled_ids = self.context.get("enrolled_course_ids")
        if enrolled_ids is not None:
            return obj.id in enrolled_ids
        user = self.context["request"].user if "request" in self.context else None
        return bool(user and user.is_authenticated and obj.enrollments.filter(student=user).exists())


class EnrollmentSerializer(serializers.ModelSerializer):
    student = UserMiniSerializer(read_only=True)
    course_title = serializers.CharField(source="course.title", read_only=True)

    class Meta:
        model = Enrollment
        fields = ("id", "student", "course", "course_title", "enrolled_at")


class MaterialSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source="course.title", read_only=True)
    reading_state = serializers.SerializerMethodField()

    class Meta:
        model = Material
        fields = (
            "id",
            "title",
            "content",
            "file",
            "external_url",
            "course",
            "course_title",
            "document_type",
            "order",
            "uploaded_at",
            "reading_state",
        )
        read_only_fields = ("uploaded_at",)

    def get_reading_state(self, obj):
        states = self.context.get("reading_states") or {}
        state = states.get(obj.id)
        if not state:
            return None
        return {
            "progress": float(state.progress),
            "position": state.position,
            "completed": state.completed,
            "last_read_at": state.last_read_at,
        }

    def validate(self, attrs):
        instance = Material(
            **{
                **({f.name: getattr(self.instance, f.name) for f in Material._meta.fields} if self.instance else {}),
                **attrs,
            }
        )
        try:
            instance.clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)
        return attrs


class GradeSerializer(serializers.ModelSerializer):
    student = UserMiniSerializer(read_only=True)
    assignment_title = serializers.CharField(source="assignment.title", read_only=True)
    course_id = serializers.IntegerField(source="assignment.course_id", read_only=True)
    course_title = serializers.CharField(source="assignment.course.title", read_only=True)
    max_score = serializers.DecimalField(source="assignment.max_score", max_digits=5, decimal_places=2, read_only=True)
    graded_by = serializers.CharField(source="graded_by.username", default=None, read_only=True)

    class Meta:
        model = Grade
        fields = (
            "id",
            "student",
            "assignment",
            "assignment_title",
            "course_id",
            "course_title",
            "grade",
            "max_score",
            "feedback",
            "graded_by",
            "graded_at",
        )


class SubmissionSerializer(serializers.ModelSerializer):
    student = UserMiniSerializer(read_only=True)
    assignment_title = serializers.CharField(source="assignment.title", read_only=True)
    course_title = serializers.CharField(source="assignment.course.title", read_only=True)
    is_late = serializers.BooleanField(read_only=True)
    grade = serializers.SerializerMethodField()

    class Meta:
        model = Submission
        fields = (
            "id",
            "student",
            "assignment",
            "assignment_title",
            "course_title",
            "content",
            "file",
            "submitted_at",
            "is_late",
            "grade",
        )

    def get_grade(self, obj):
        grades = self.context.get("grades")
        grade = (
            grades.get((obj.student_id, obj.assignment_id))
            if grades is not None
            else (Grade.objects.filter(student_id=obj.student_id, assignment_id=obj.assignment_id).first())
        )
        return {"grade": grade.grade, "feedback": grade.feedback, "graded_at": grade.graded_at} if grade else None


class AssignmentSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source="course.title", read_only=True)
    is_open = serializers.BooleanField(read_only=True)
    submission_count = serializers.IntegerField(read_only=True, required=False)
    my_submission = serializers.SerializerMethodField()
    my_grade = serializers.SerializerMethodField()

    class Meta:
        model = Assignment
        fields = (
            "id",
            "title",
            "description",
            "course",
            "course_title",
            "due_date",
            "max_score",
            "attachment",
            "is_open",
            "submission_count",
            "my_submission",
            "my_grade",
            "created_at",
        )

    def _student(self):
        request = self.context.get("request")
        return request.user if request and request.user.is_authenticated and request.user.is_student else None

    def get_my_submission(self, obj):
        student = self._student()
        if not student:
            return None
        sub = obj.submissions.filter(student=student).first()
        return (
            {
                "id": sub.id,
                "content": sub.content,
                "file": sub.file.url if sub.file else None,
                "submitted_at": sub.submitted_at,
                "is_late": sub.is_late,
            }
            if sub
            else None
        )

    def get_my_grade(self, obj):
        student = self._student()
        if not student:
            return None
        grade = obj.grades.filter(student=student).first()
        return {"grade": grade.grade, "feedback": grade.feedback, "graded_at": grade.graded_at} if grade else None


class SubmitAssignmentSerializer(serializers.Serializer):
    content = serializers.CharField(required=False, allow_blank=True, default="")
    file = serializers.FileField(required=False, allow_null=True)


class GradeInputSerializer(serializers.Serializer):
    grade = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0)
    feedback = serializers.CharField(required=False, allow_blank=True, default="")
