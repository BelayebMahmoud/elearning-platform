"""Course business logic.

Every write that has rules attached goes through these functions, so views stay
thin and the rules are tested in one place.
"""

from decimal import Decimal

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.core.activity import log_activity
from apps.core.exceptions import Conflict, DomainError, NotAllowed

from .models import Assignment, Course, Enrollment, Grade, Submission


# --------------------------------------------------------------------------- #
# Guards
# --------------------------------------------------------------------------- #
def ensure_can_manage_course(user, course: Course) -> None:
    if user.is_admin_role or (user.is_tutor and course.tutor_id == user.id):
        return
    raise NotAllowed("Only the course tutor or an administrator can do this.")


def is_enrolled(user, course: Course) -> bool:
    return Enrollment.objects.filter(student=user, course=course).exists()


def ensure_course_access(user, course: Course) -> None:
    if user.is_admin_role or course.tutor_id == user.id or is_enrolled(user, course):
        return
    raise NotAllowed("Enroll in this course to access its content.")


# --------------------------------------------------------------------------- #
# Courses
# --------------------------------------------------------------------------- #
def create_course(*, user, **data) -> Course:
    if not (user.is_tutor or user.is_admin_role):
        raise NotAllowed("Only tutors and administrators can create courses.")
    if user.is_tutor:
        data["tutor"] = user
    elif not data.get("tutor"):
        raise DomainError("Administrators must assign a tutor.", code="tutor_required")
    course = Course.objects.create(**data)
    log_activity(user, "course.created", f"Course '{course.title}' created", course)
    return course


def update_course(*, user, course: Course, **data) -> Course:
    ensure_can_manage_course(user, course)
    if user.is_tutor:
        data.pop("tutor", None)  # tutors cannot hand their course over
    new_capacity = data.get("enrollment_capacity")
    if new_capacity is not None and new_capacity < course.enrollments.count():
        raise DomainError("Capacity cannot be lower than the current number of enrolled students.")
    for field, value in data.items():
        setattr(course, field, value)
    course.save()
    log_activity(user, "course.updated", f"Course '{course.title}' updated", course)
    return course


def delete_course(*, user, course: Course) -> None:
    ensure_can_manage_course(user, course)
    log_activity(user, "course.deleted", f"Course '{course.title}' deleted")
    course.delete()


# --------------------------------------------------------------------------- #
# Enrollment
# --------------------------------------------------------------------------- #
def enroll_student(*, student, course: Course) -> Enrollment:
    if not student.is_student:
        raise NotAllowed("Only students can enroll in courses.")
    with transaction.atomic():
        # Lock the course row so concurrent enrollments cannot exceed capacity.
        locked = Course.objects.select_for_update().get(pk=course.pk)
        if not locked.is_published:
            raise DomainError("This course is not open for enrollment.", code="not_published")
        if Enrollment.objects.filter(student=student, course=locked).exists():
            raise Conflict("You are already enrolled in this course.", code="already_enrolled")
        if Enrollment.objects.filter(course=locked).count() >= locked.enrollment_capacity:
            raise Conflict("This course is full.", code="course_full")
        enrollment = Enrollment.objects.create(student=student, course=locked)
    log_activity(student, "course.enrolled", f"{student.username} enrolled in '{course.title}'", course)
    return enrollment


def unenroll_student(*, student, course: Course) -> None:
    deleted, _ = Enrollment.objects.filter(student=student, course=course).delete()
    if not deleted:
        raise DomainError("You are not enrolled in this course.", code="not_enrolled")
    log_activity(student, "course.unenrolled", f"{student.username} left '{course.title}'", course)


# --------------------------------------------------------------------------- #
# Assignments
# --------------------------------------------------------------------------- #
def submit_assignment(*, student, assignment: Assignment, content: str = "", file=None) -> Submission:
    if not student.is_student:
        raise NotAllowed("Only students can submit assignments.")
    if not is_enrolled(student, assignment.course):
        raise NotAllowed("You are not enrolled in this course.")
    if not content and not file:
        raise DomainError("Provide an answer or attach a file.", code="empty_submission")
    now = timezone.now()
    if now > assignment.due_date and not settings.ALLOW_LATE_SUBMISSIONS:
        raise DomainError("The due date has passed.", code="past_due")
    if Grade.objects.filter(student=student, assignment=assignment).exists():
        raise Conflict("This assignment has already been graded.", code="already_graded")

    submission, created = Submission.objects.get_or_create(
        student=student, assignment=assignment, defaults={"content": content, "file": file, "submitted_at": now}
    )
    if not created:  # resubmission before the deadline replaces the previous answer
        submission.content = content
        if file:
            submission.file = file
        submission.submitted_at = now
        submission.save()
    log_activity(
        student,
        "assignment.submitted",
        f"{student.username} {'submitted' if created else 'resubmitted'} '{assignment.title}'",
        submission,
    )
    return submission


def grade_submission(*, tutor, submission: Submission, grade, feedback: str = "") -> Grade:
    assignment = submission.assignment
    ensure_can_manage_course(tutor, assignment.course)
    grade = Decimal(str(grade))
    if grade < 0 or grade > assignment.max_score:
        raise DomainError(f"Grade must be between 0 and {assignment.max_score}.", code="invalid_grade")
    try:
        obj, _ = Grade.objects.update_or_create(
            student=submission.student,
            assignment=assignment,
            defaults={"grade": grade, "feedback": feedback, "graded_by": tutor},
        )
    except IntegrityError as exc:  # pragma: no cover - defensive
        raise Conflict("Could not save grade.") from exc
    log_activity(
        tutor,
        "assignment.graded",
        f"{submission.student.username} graded {grade}/{assignment.max_score} on '{assignment.title}'",
        obj,
    )
    return obj
