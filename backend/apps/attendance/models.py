import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.courses.models import Course


class CallSession(models.Model):
    """A voice call a tutor starts for a course. Students who join are present;
    everyone else is marked absent when the call ends."""

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "In progress"
        ENDED = "ENDED", "Ended"

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="call_sessions")
    tutor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="call_sessions")
    title = models.CharField(max_length=200, blank=True)
    room_name = models.CharField(max_length=100, unique=True, editable=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE, db_index=True)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-started_at",)
        constraints = [
            models.UniqueConstraint(fields=["course"], condition=Q(status="ACTIVE"), name="one_active_call_per_course")
        ]

    def __str__(self):
        return f"Call {self.room_name} ({self.status})"

    def save(self, *args, **kwargs):
        if not self.room_name:
            self.room_name = f"elearning-{self.course_id}-{uuid.uuid4().hex[:12]}"
        super().save(*args, **kwargs)

    @property
    def join_url(self) -> str:
        # Voice-only by default: camera off, audio on.
        return (
            f"{settings.VOICE_CALL_BASE_URL.rstrip('/')}/{self.room_name}"
            "#config.startWithVideoMuted=true&config.prejoinPageEnabled=false"
        )


class AttendanceRecord(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Not joined yet"
        PRESENT = "PRESENT", "Present"
        ABSENT = "ABSENT", "Absent"

    session = models.ForeignKey(CallSession, on_delete=models.CASCADE, related_name="records")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attendance")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    joined_at = models.DateTimeField(null=True, blank=True)
    marked_manually = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("student__username",)
        constraints = [models.UniqueConstraint(fields=["session", "student"], name="unique_attendance")]

    def __str__(self):
        return f"{self.student} – {self.status}"
