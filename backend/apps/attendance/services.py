from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.core.activity import log_activity
from apps.core.exceptions import Conflict, DomainError, NotAllowed
from apps.courses.models import Course
from apps.courses.services import ensure_can_manage_course, is_enrolled

from .models import AttendanceRecord, CallSession

Status = AttendanceRecord.Status


@transaction.atomic
def start_call(*, tutor, course: Course, title: str = "") -> CallSession:
    ensure_can_manage_course(tutor, course)
    try:
        with transaction.atomic():
            session = CallSession.objects.create(
                course=course, tutor=tutor, title=title or f"{course.title} – roll call"
            )
    except IntegrityError as exc:
        raise Conflict("A call is already in progress for this course.", code="call_active") from exc
    AttendanceRecord.objects.bulk_create(
        [
            AttendanceRecord(session=session, student_id=sid)
            for sid in course.enrollments.values_list("student_id", flat=True)
        ]
    )
    log_activity(tutor, "call.started", f"Voice call started for '{course.title}'", session)
    return session


def join_call(*, student, session: CallSession) -> AttendanceRecord:
    if session.status != CallSession.Status.ACTIVE:
        raise DomainError("This call has ended.", code="call_ended")
    if not is_enrolled(student, session.course):
        raise NotAllowed("You are not enrolled in this course.")
    record, _ = AttendanceRecord.objects.get_or_create(session=session, student=student)
    if record.status != Status.PRESENT:
        record.status = Status.PRESENT
        record.joined_at = timezone.now()
        record.save(update_fields=["status", "joined_at", "updated_at"])
    return record


@transaction.atomic
def end_call(*, tutor, session: CallSession) -> CallSession:
    ensure_can_manage_course(tutor, session.course)
    if session.status == CallSession.Status.ENDED:
        return session
    absent = session.records.filter(status=Status.PENDING).update(status=Status.ABSENT, updated_at=timezone.now())
    session.status = CallSession.Status.ENDED
    session.ended_at = timezone.now()
    session.save(update_fields=["status", "ended_at"])
    log_activity(tutor, "call.ended", f"Call for '{session.course.title}' ended – {absent} absent", session)
    return session


def mark_attendance(*, tutor, session: CallSession, student_id: int, status: str) -> AttendanceRecord:
    ensure_can_manage_course(tutor, session.course)
    if status not in (Status.PRESENT, Status.ABSENT):
        raise DomainError("Status must be PRESENT or ABSENT.")
    try:
        record = session.records.get(student_id=student_id)
    except AttendanceRecord.DoesNotExist as exc:
        raise DomainError("This student is not part of the call.") from exc
    record.status = status
    record.marked_manually = True
    record.save(update_fields=["status", "marked_manually", "updated_at"])
    return record
