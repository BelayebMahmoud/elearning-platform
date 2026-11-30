import pytest

from apps.attendance import services as attendance
from apps.core.exceptions import Conflict, NotAllowed
from apps.courses.services import enroll_student
from apps.tracking import services as tracking
from apps.tracking.models import InteractionHistory

pytestmark = pytest.mark.django_db


class TestReadingState:
    def test_progress_never_goes_backwards_but_position_updates(self, course, material, student):
        enroll_student(student=student, course=course)
        tracking.update_reading_state(student=student, material=material, progress=60, position={"scroll": 0.6})
        state = tracking.update_reading_state(student=student, material=material, progress=30, position={"scroll": 0.3})
        assert float(state.progress) == 60
        assert state.position == {"scroll": 0.3}

    def test_completion_logged_once(self, course, material, student):
        enroll_student(student=student, course=course)
        tracking.update_reading_state(student=student, material=material, progress=100)
        tracking.update_reading_state(student=student, material=material, progress=100)
        assert InteractionHistory.objects.filter(student=student, interaction_type="COMPLETE").count() == 1

    def test_not_enrolled_is_denied(self, material, student):
        with pytest.raises(NotAllowed):
            tracking.update_reading_state(student=student, material=material, progress=10)

    def test_api_progress_and_history(self, client_for, course, material, student):
        enroll_student(student=student, course=course)
        client = client_for(student)
        assert (
            client.post(
                f"/api/v1/materials/{material.id}/track/", {"interaction_type": "READ"}, format="json"
            ).status_code
            == 201
        )
        res = client.post(
            f"/api/v1/materials/{material.id}/progress/", {"progress": 45, "position": {"page": 2}}, format="json"
        )
        assert res.status_code == 200 and res.json()["progress"] == "45.00"
        listed = client.get(f"/api/v1/materials/{material.id}/").json()
        assert listed["reading_state"]["position"] == {"page": 2}
        assert client.get("/api/v1/interactions/").json()["count"] == 1


class TestVoiceCallAttendance:
    def test_students_who_do_not_join_are_marked_absent(self, client_for, course, tutor, student, student2):
        enroll_student(student=student, course=course)
        enroll_student(student=student2, course=course)
        res = client_for(tutor).post("/api/v1/calls/", {"course": course.id}, format="json")
        assert res.status_code == 201
        call_id = res.json()["id"]
        assert "meet.jit.si" in res.json()["join_url"]

        active = client_for(student).get("/api/v1/calls/active/").json()
        assert [c["id"] for c in active] == [call_id]
        assert client_for(student).post(f"/api/v1/calls/{call_id}/join/").json()["my_status"] == "PRESENT"

        ended = client_for(tutor).post(f"/api/v1/calls/{call_id}/end/").json()
        statuses = {r["student_username"]: r["status"] for r in ended["records"]}
        assert statuses == {"student": "PRESENT", "student2": "ABSENT"}
        assert ended["absent_count"] == 1

    def test_only_one_active_call_per_course(self, course, tutor):
        attendance.start_call(tutor=tutor, course=course)
        with pytest.raises(Conflict):
            attendance.start_call(tutor=tutor, course=course)

    def test_tutor_can_override(self, course, tutor, student):
        enroll_student(student=student, course=course)
        call = attendance.start_call(tutor=tutor, course=course)
        attendance.end_call(tutor=tutor, session=call)
        record = attendance.mark_attendance(tutor=tutor, session=call, student_id=student.id, status="PRESENT")
        assert record.status == "PRESENT" and record.marked_manually

    def test_student_cannot_start_call(self, client_for, course, student):
        assert client_for(student).post("/api/v1/calls/", {"course": course.id}, format="json").status_code == 403


class TestSupportAndDashboards:
    def test_ticket_lifecycle(self, client_for, student, admin):
        res = client_for(student).post(
            "/api/v1/tickets/",
            {"subject": "Grade", "description": "Please review", "category": "GRADE_DISPUTE"},
            format="json",
        )
        assert res.status_code == 201
        tid = res.json()["id"]
        assert (
            client_for(student)
            .post(f"/api/v1/tickets/{tid}/resolve/", {"status": "RESOLVED"}, format="json")
            .status_code
            == 403
        )
        res = client_for(admin).post(
            f"/api/v1/tickets/{tid}/resolve/", {"status": "RESOLVED", "resolution": "Regraded"}, format="json"
        )
        assert res.json()["status"] == "RESOLVED" and res.json()["resolved_by_username"] == "admin"

    @pytest.mark.parametrize(
        "role_fixture,path,ok",
        [
            ("student", "student", 200),
            ("student", "tutor", 403),
            ("tutor", "tutor", 200),
            ("tutor", "admin", 403),
            ("admin", "admin", 200),
        ],
    )
    def test_dashboard_access(self, request, client_for, course, role_fixture, path, ok):
        user = request.getfixturevalue(role_fixture)
        assert client_for(user).get(f"/api/v1/dashboard/{path}/").status_code == ok
