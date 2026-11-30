from decimal import Decimal

from django.db import transaction

from apps.core.exceptions import DomainError, NotAllowed
from apps.courses.models import Material
from apps.courses.services import is_enrolled

from .models import InteractionHistory, ReadingState

Type = InteractionHistory.InteractionType


def _ensure_student_access(student, material: Material) -> None:
    if not student.is_student:
        raise NotAllowed("Only students have reading progress.")
    if not is_enrolled(student, material.course):
        raise NotAllowed("Enroll in this course to access its materials.")


def record_interaction(*, student, material: Material, interaction_type: str, **metadata) -> InteractionHistory:
    _ensure_student_access(student, material)
    if interaction_type not in Type.values:
        raise DomainError(f"Unknown interaction type '{interaction_type}'.")
    return InteractionHistory.objects.create(
        student=student, material=material, interaction_type=interaction_type, metadata=metadata
    )


@transaction.atomic
def update_reading_state(*, student, material: Material, progress, position: dict | None = None) -> ReadingState:
    """Save the resume point. Progress never goes backwards (it is the furthest point reached)."""
    _ensure_student_access(student, material)
    progress = Decimal(str(progress)).quantize(Decimal("0.01"))
    if not (0 <= progress <= 100):
        raise DomainError("Progress must be between 0 and 100.", code="invalid_progress")

    state, _ = ReadingState.objects.select_for_update().get_or_create(student=student, material=material)
    was_completed = state.completed
    state.progress = max(state.progress, progress)
    state.position = position or state.position
    state.completed = state.progress >= 100
    state.save()

    if state.completed and not was_completed:
        InteractionHistory.objects.create(student=student, material=material, interaction_type=Type.COMPLETE)
    return state


def reset_reading_state(*, student, material: Material) -> None:
    ReadingState.objects.filter(student=student, material=material).delete()
