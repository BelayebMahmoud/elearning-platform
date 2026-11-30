"""Read-only aggregate queries backing the three dashboards."""

from datetime import timedelta

from django.db.models import Avg, Count, Exists, ExpressionWrapper, F, FloatField, OuterRef, Q
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.attendance.models import AttendanceRecord, CallSession
from apps.core.models import ActivityLog
from apps.courses.models import Assignment, Course, Enrollment, Grade, Material, Submission
from apps.support.models import Ticket
from apps.tracking.models import InteractionHistory, ReadingState

GRADE_PCT = ExpressionWrapper(F("grade") * 100.0 / F("assignment__max_score"), output_field=FloatField())


def _r(value, digits=1):
    return round(float(value), digits) if value is not None else None


def _course_completion(course_id: int, student_id: int, material_count: int) -> float:
    if not material_count:
        return 0.0
    total = sum(
        ReadingState.objects.filter(student_id=student_id, material__course_id=course_id).values_list(
            "progress", flat=True
        )
    )
    return round(float(total) / material_count, 1)


# --------------------------------------------------------------------------- #
# Student
# --------------------------------------------------------------------------- #
def student_dashboard(user: User) -> dict:
    now = timezone.now()
    courses = (
        Course.objects.enrolled_by(user)
        .select_related("tutor")
        .annotate(material_count=Count("materials", distinct=True))
    )
    course_rows = [
        {
            "id": c.id,
            "title": c.title,
            "category": c.category,
            "tutor": c.tutor.get_full_name() or c.tutor.username,
            "material_count": c.material_count,
            "progress": _course_completion(c.id, user.id, c.material_count),
        }
        for c in courses
    ]

    submitted_ids = Submission.objects.filter(student=user).values_list("assignment_id", flat=True)
    upcoming = (
        Assignment.objects.filter(course__enrollments__student=user, due_date__gte=now)
        .exclude(id__in=submitted_ids)
        .select_related("course")
        .order_by("due_date")[:6]
    )
    grades = Grade.objects.filter(student=user).select_related("assignment__course")
    attendance = AttendanceRecord.objects.filter(student=user).exclude(status="PENDING")

    return {
        "stats": {
            "enrolled_courses": len(course_rows),
            "pending_assignments": Assignment.objects.filter(course__enrollments__student=user, due_date__gte=now)
            .exclude(id__in=submitted_ids)
            .count(),
            "average_grade_pct": _r(grades.aggregate(v=Avg(GRADE_PCT))["v"]),
            "materials_completed": ReadingState.objects.filter(student=user, completed=True).count(),
            "absences": attendance.filter(status="ABSENT").count(),
            "attendance_rate": _r(attendance.filter(status="PRESENT").count() * 100 / attendance.count())
            if attendance.exists()
            else None,
        },
        "courses": course_rows,
        "upcoming_assignments": [
            {
                "id": a.id,
                "title": a.title,
                "course_id": a.course_id,
                "course_title": a.course.title,
                "due_date": a.due_date,
                "max_score": a.max_score,
            }
            for a in upcoming
        ],
        "recent_grades": [
            {
                "id": g.id,
                "assignment_id": g.assignment_id,
                "assignment_title": g.assignment.title,
                "course_title": g.assignment.course.title,
                "grade": g.grade,
                "max_score": g.assignment.max_score,
                "feedback": g.feedback,
                "graded_at": g.graded_at,
            }
            for g in grades[:5]
        ],
        "continue_reading": [
            {
                "material_id": s.material_id,
                "title": s.material.title,
                "document_type": s.material.document_type,
                "course_id": s.material.course_id,
                "course_title": s.material.course.title,
                "progress": float(s.progress),
                "last_read_at": s.last_read_at,
            }
            for s in ReadingState.objects.filter(student=user, completed=False).select_related("material__course")[:5]
        ],
        "recent_interactions": [
            {
                "id": i.id,
                "material_id": i.material_id,
                "material_title": i.material.title,
                "course_title": i.material.course.title,
                "interaction_type": i.interaction_type,
                "interaction_date": i.interaction_date,
            }
            for i in InteractionHistory.objects.filter(student=user).select_related("material__course")[:8]
        ],
    }


# --------------------------------------------------------------------------- #
# Tutor
# --------------------------------------------------------------------------- #
def tutor_dashboard(user: User) -> dict:
    courses = Course.objects.taught_by(user).annotate(
        enrolled=Count("enrollments", distinct=True),
        material_count=Count("materials", distinct=True),
        assignment_count=Count("assignments", distinct=True),
    )
    avg_by_course = dict(
        Grade.objects.filter(assignment__course__tutor=user)
        .values("assignment__course_id")
        .annotate(v=Avg(GRADE_PCT))
        .values_list("assignment__course_id", "v")
    )
    absent_by_course = dict(
        AttendanceRecord.objects.filter(session__course__tutor=user)
        .exclude(status="PENDING")
        .values("session__course_id")
        .annotate(rate=Count("id", filter=Q(status="ABSENT")) * 100.0 / Count("id"))
        .values_list("session__course_id", "rate")
    )
    graded = Grade.objects.filter(student=OuterRef("student"), assignment=OuterRef("assignment"))
    pending = (
        Submission.objects.filter(assignment__course__tutor=user)
        .filter(~Exists(graded))
        .select_related("student", "assignment__course")
        .order_by("submitted_at")
    )

    return {
        "stats": {
            "courses": courses.count(),
            "students": Enrollment.objects.filter(course__tutor=user).values("student").distinct().count(),
            "materials": Material.objects.filter(course__tutor=user).count(),
            "pending_submissions": pending.count(),
            "active_calls": CallSession.objects.filter(course__tutor=user, status="ACTIVE").count(),
            "average_grade_pct": _r(
                Grade.objects.filter(assignment__course__tutor=user).aggregate(v=Avg(GRADE_PCT))["v"]
            ),
        },
        "courses": [
            {
                "id": c.id,
                "title": c.title,
                "is_published": c.is_published,
                "enrolled": c.enrolled,
                "capacity": c.enrollment_capacity,
                "materials": c.material_count,
                "assignments": c.assignment_count,
                "average_grade_pct": _r(avg_by_course.get(c.id)),
                "absence_rate": _r(absent_by_course.get(c.id)),
            }
            for c in courses
        ],
        "pending_submissions": [
            {
                "id": s.id,
                "student": s.student.get_full_name() or s.student.username,
                "assignment_id": s.assignment_id,
                "assignment_title": s.assignment.title,
                "course_title": s.assignment.course.title,
                "submitted_at": s.submitted_at,
                "is_late": s.is_late,
            }
            for s in pending[:10]
        ],
    }


def course_analytics(course: Course) -> dict:
    enrolled = list(course.enrollments.select_related("student"))
    material_count = course.materials.count()

    assignments = course.assignments.annotate(
        submissions_n=Count("submissions", distinct=True),
        graded_n=Count("grades", distinct=True),
        avg_pct=Avg(ExpressionWrapper(F("grades__grade") * 100.0 / F("max_score"), output_field=FloatField())),
    )
    grade_avg = dict(
        Grade.objects.filter(assignment__course=course)
        .values("student_id")
        .annotate(v=Avg(GRADE_PCT))
        .values_list("student_id", "v")
    )
    att = {
        row["student_id"]: row
        for row in AttendanceRecord.objects.filter(session__course=course)
        .values("student_id")
        .annotate(present=Count("id", filter=Q(status="PRESENT")), absent=Count("id", filter=Q(status="ABSENT")))
    }
    completed = dict(
        ReadingState.objects.filter(material__course=course, completed=True)
        .values("student_id")
        .annotate(n=Count("id"))
        .values_list("student_id", "n")
    )

    return {
        "course": {
            "id": course.id,
            "title": course.title,
            "enrolled": len(enrolled),
            "capacity": course.enrollment_capacity,
            "materials": material_count,
        },
        "assignments": [
            {
                "id": a.id,
                "title": a.title,
                "due_date": a.due_date,
                "submissions": a.submissions_n,
                "graded": a.graded_n,
                "average_pct": _r(a.avg_pct),
                "submission_rate": _r(a.submissions_n * 100 / len(enrolled)) if enrolled else 0,
            }
            for a in assignments
        ],
        "students": [
            {
                "id": e.student_id,
                "username": e.student.username,
                "name": e.student.get_full_name() or e.student.username,
                "average_grade_pct": _r(grade_avg.get(e.student_id)),
                "materials_completed": completed.get(e.student_id, 0),
                "progress": _course_completion(course.id, e.student_id, material_count),
                "present": att.get(e.student_id, {}).get("present", 0),
                "absent": att.get(e.student_id, {}).get("absent", 0),
            }
            for e in enrolled
        ],
        "materials": [
            {
                "id": m.id,
                "title": m.title,
                "document_type": m.document_type,
                "reads": m.reads,
                "completed": m.done,
                "average_progress": _r(m.avg_progress),
            }
            for m in course.materials.annotate(
                reads=Count("interactions", filter=Q(interactions__interaction_type="READ"), distinct=True),
                done=Count("reading_states", filter=Q(reading_states__completed=True), distinct=True),
                avg_progress=Avg("reading_states__progress"),
            )
        ],
        "calls": list(
            course.call_sessions.annotate(
                present=Count("records", filter=Q(records__status="PRESENT")),
                absent=Count("records", filter=Q(records__status="ABSENT")),
            ).values("id", "started_at", "ended_at", "status", "present", "absent")[:10]
        ),
    }


# --------------------------------------------------------------------------- #
# Administrator
# --------------------------------------------------------------------------- #
def admin_dashboard() -> dict:
    now = timezone.now()
    since = now - timedelta(days=29)
    users_by_role = dict(User.objects.values("role").annotate(n=Count("id")).values_list("role", "n"))

    def daily(qs, field):
        rows = dict(
            qs.filter(**{f"{field}__gte": since})
            .annotate(day=TruncDate(field))
            .values("day")
            .annotate(n=Count("id"))
            .values_list("day", "n")
        )
        days = [(since + timedelta(days=i)).date() for i in range(30)]
        return [{"date": d.isoformat(), "count": rows.get(d, 0)} for d in days]

    return {
        "stats": {
            "users": sum(users_by_role.values()),
            "students": users_by_role.get(Role.STUDENT, 0),
            "tutors": users_by_role.get(Role.TUTOR, 0),
            "admins": users_by_role.get(Role.ADMIN, 0),
            "inactive_users": User.objects.filter(is_active=False).count(),
            "courses": Course.objects.count(),
            "enrollments": Enrollment.objects.count(),
            "materials": Material.objects.count(),
            "submissions": Submission.objects.count(),
            "open_tickets": Ticket.objects.filter(status__in=["OPEN", "IN_PROGRESS"]).count(),
            "active_calls": CallSession.objects.filter(status="ACTIVE").count(),
            "average_grade_pct": _r(Grade.objects.aggregate(v=Avg(GRADE_PCT))["v"]),
        },
        "signups_per_day": daily(User.objects.all(), "date_joined"),
        "activity_per_day": daily(ActivityLog.objects.all(), "created_at"),
        "interactions_by_type": list(
            InteractionHistory.objects.values("interaction_type").annotate(count=Count("id")).order_by("-count")
        ),
        "top_courses": [
            {
                "id": c.id,
                "title": c.title,
                "tutor": c.tutor.username,
                "enrolled": c.n,
                "capacity": c.enrollment_capacity,
            }
            for c in Course.objects.select_related("tutor").annotate(n=Count("enrollments")).order_by("-n")[:6]
        ],
        "recent_activity": [
            {
                "id": a.id,
                "actor": a.actor.username if a.actor else "system",
                "action": a.action,
                "description": a.description,
                "created_at": a.created_at,
            }
            for a in ActivityLog.objects.select_related("actor")[:15]
        ],
        "open_tickets": [
            {
                "id": t.id,
                "subject": t.subject,
                "category": t.category,
                "priority": t.priority,
                "created_by": t.created_by.username,
                "created_at": t.created_at,
            }
            for t in Ticket.objects.filter(status__in=["OPEN", "IN_PROGRESS"]).select_related("created_by")[:6]
        ],
    }
