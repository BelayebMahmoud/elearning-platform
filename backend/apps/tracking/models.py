from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.courses.models import Material


class InteractionHistory(models.Model):
    """Every meaningful touch a student has with a course document."""

    class InteractionType(models.TextChoices):
        READ = "READ", "Opened / read"
        DOWNLOAD = "DOWNLOAD", "Downloaded"
        PROGRESS = "PROGRESS", "Progress saved"
        COMPLETE = "COMPLETE", "Completed"
        UPLOAD = "UPLOAD", "Uploaded"

    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="interactions")
    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name="interactions")
    interaction_type = models.CharField(max_length=10, choices=InteractionType.choices)
    interaction_date = models.DateTimeField(auto_now_add=True, db_index=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ("-interaction_date",)
        verbose_name_plural = "interaction history"
        indexes = [models.Index(fields=["student", "-interaction_date"])]

    def __str__(self):
        return f"{self.student} {self.interaction_type} {self.material}"


class ReadingState(models.Model):
    """Where a student is in a document, so they can resume later."""

    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reading_states")
    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name="reading_states")
    progress = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Percentage completed (0–100).",
    )
    # Viewer-specific resume point, e.g. {"page": 4} for PDFs, {"time": 312.5} for videos,
    # {"scroll": 0.42} for text.
    position = models.JSONField(default=dict, blank=True)
    completed = models.BooleanField(default=False)
    last_read_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-last_read_at",)
        constraints = [models.UniqueConstraint(fields=["student", "material"], name="unique_reading_state")]

    def __str__(self):
        return f"{self.student} – {self.material}: {self.progress}%"
