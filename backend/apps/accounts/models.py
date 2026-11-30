from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class Role(models.TextChoices):
    STUDENT = "STUDENT", "Student"
    TUTOR = "TUTOR", "Tutor"
    ADMIN = "ADMIN", "Administrator"


class PlatformUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("role", Role.ADMIN)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    """Platform user. Spec fields: username, password, email, role, date_joined."""

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.STUDENT, db_index=True)
    bio = models.TextField(blank=True)

    objects = PlatformUserManager()

    REQUIRED_FIELDS = ["email"]

    class Meta:
        ordering = ("username",)

    def save(self, *args, **kwargs):
        # Administrators can always reach the Django admin site.
        if self.role == Role.ADMIN:
            self.is_staff = True
        if self.is_superuser:
            self.role = Role.ADMIN
        super().save(*args, **kwargs)

    @property
    def is_student(self) -> bool:
        return self.role == Role.STUDENT

    @property
    def is_tutor(self) -> bool:
        return self.role == Role.TUTOR

    @property
    def is_admin_role(self) -> bool:
        return self.role == Role.ADMIN

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
