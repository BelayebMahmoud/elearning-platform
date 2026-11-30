from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Count, Q
from django.utils import timezone

from apps.core.models import TimeStampedModel

User = settings.AUTH_USER_MODEL

ALLOWED_EXTENSIONS = {
    "PDF": ["pdf"],
    "LAB": ["pdf", "zip", "ipynb", "py", "txt", "md"],
    "IMAGE": ["png", "jpg", "jpeg", "gif", "webp", "svg"],
    "VIDEO": ["mp4", "webm", "ogg", "mov"],
    "TEXT": ["txt", "md"],
}


def validate_file_size(file):
    limit = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if file and file.size > limit:
        raise ValidationError(f"File too large (max {settings.MAX_UPLOAD_SIZE_MB} MB).")


# --------------------------------------------------------------------------- #
# QuerySets: role-aware visibility lives next to the models it filters.
# --------------------------------------------------------------------------- #
class CourseQuerySet(models.QuerySet):
    def with_stats(self):
        return self.annotate(enrolled_count=Count("enrollments", distinct=True))

    def visible_to(self, user):
        if user.is_admin_role:
            return self.all()
        if user.is_tutor:
            return self.filter(Q(is_published=True) | Q(tutor=user))
        return self.filter(is_published=True)

    def taught_by(self, user):
        return self.filter(tutor=user)

    def enrolled_by(self, user):
        return self.filter(enrollments__student=user)


class CourseScopedQuerySet(models.QuerySet):
    """For models with a `course` FK: what a user may access."""

    course_lookup = "course"

    def accessible_by(self, user):
        if user.is_admin_role:
            return self.all()
        if user.is_tutor:
            return self.filter(**{f"{self.course_lookup}__tutor": user})
        return self.filter(**{f"{self.course_lookup}__enrollments__student": user}).distinct()


class AssignmentScopedQuerySet(CourseScopedQuerySet):
    course_lookup = "assignment__course"

    def accessible_by(self, user):
        if user.is_student:
            return self.filter(student=user)
        return super().accessible_by(user)


# --------------------------------------------------------------------------- #
# Models
# --------------------------------------------------------------------------- #
class Course(TimeStampedModel):
    title = models.CharField(max_length=200)
    description = models.TextField()
    tutor = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="courses_taught", limit_choices_to={"role": "TUTOR"}
    )
    enrollment_capacity = models.PositiveIntegerField(default=30, validators=[MinValueValidator(1)])
    category = models.CharField(max_length=80, blank=True)
    cover_image = models.ImageField(upload_to="courses/covers/", blank=True, null=True)
    is_published = models.BooleanField(default=True)

    objects = CourseQuerySet.as_manager()

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=["tutor", "is_published"])]

    def __str__(self):
        return self.title

    @property
    def enrolled_total(self) -> int:
        return getattr(self, "enrolled_count", None) or self.enrollments.count()

    @property
    def seats_left(self) -> int:
        return max(self.enrollment_capacity - self.enrolled_total, 0)


class Enrollment(models.Model):
    student = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="enrollments", limit_choices_to={"role": "STUDENT"}
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="enrollments")
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-enrolled_at",)
        constraints = [models.UniqueConstraint(fields=["student", "course"], name="unique_enrollment")]

    def __str__(self):
        return f"{self.student} → {self.course}"


class Material(models.Model):
    class DocumentType(models.TextChoices):
        TEXT = "TEXT", "Text"
        IMAGE = "IMAGE", "Image"
        VIDEO = "VIDEO", "Video"
        PDF = "PDF", "PDF document"
        LAB = "LAB", "Lab"

    title = models.CharField(max_length=200)
    content = models.TextField(blank=True, help_text="Text body, or description for file-based materials.")
    file = models.FileField(upload_to="materials/%Y/%m/", blank=True, null=True, validators=[validate_file_size])
    external_url = models.URLField(blank=True, help_text="Optional link, e.g. a hosted video.")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="materials")
    document_type = models.CharField(max_length=10, choices=DocumentType.choices, default=DocumentType.PDF)
    order = models.PositiveIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    objects = CourseScopedQuerySet.as_manager()

    class Meta:
        ordering = ("order", "uploaded_at")

    def __str__(self):
        return self.title

    def clean(self):
        if self.document_type == self.DocumentType.TEXT and not (self.content or self.file):
            raise ValidationError("Text materials need content or a .txt/.md file.")
        if self.document_type != self.DocumentType.TEXT and not (self.file or self.external_url):
            raise ValidationError("Upload a file or provide an external URL.")
        if self.file:
            FileExtensionValidator(ALLOWED_EXTENSIONS[self.document_type])(self.file)


class Assignment(TimeStampedModel):
    title = models.CharField(max_length=200)
    description = models.TextField()
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="assignments")
    due_date = models.DateTimeField()
    max_score = models.DecimalField(max_digits=5, decimal_places=2, default=20)
    attachment = models.FileField(
        upload_to="assignments/%Y/%m/",
        blank=True,
        null=True,
        validators=[validate_file_size],
        help_text="Optional lab statement / instructions file.",
    )

    objects = CourseScopedQuerySet.as_manager()

    class Meta:
        ordering = ("due_date",)

    def __str__(self):
        return f"{self.course}: {self.title}"

    @property
    def is_open(self) -> bool:
        return timezone.now() <= self.due_date


class Submission(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="submissions")
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submissions")
    content = models.TextField(blank=True)
    file = models.FileField(upload_to="submissions/%Y/%m/", blank=True, null=True, validators=[validate_file_size])
    submitted_at = models.DateTimeField(default=timezone.now)

    objects = AssignmentScopedQuerySet.as_manager()

    class Meta:
        ordering = ("-submitted_at",)
        constraints = [models.UniqueConstraint(fields=["student", "assignment"], name="unique_submission")]

    def __str__(self):
        return f"{self.student} – {self.assignment}"

    @property
    def is_late(self) -> bool:
        return self.submitted_at > self.assignment.due_date


class Grade(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="grades")
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="grades")
    grade = models.DecimalField(
        max_digits=5, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(1000)]
    )
    feedback = models.TextField(blank=True)
    graded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="grades_given")
    graded_at = models.DateTimeField(auto_now=True)

    objects = AssignmentScopedQuerySet.as_manager()

    class Meta:
        ordering = ("-graded_at",)
        constraints = [models.UniqueConstraint(fields=["student", "assignment"], name="unique_grade")]

    def __str__(self):
        return f"{self.student} – {self.assignment}: {self.grade}"
