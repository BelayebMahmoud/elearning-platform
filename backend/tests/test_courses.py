from datetime import timedelta

import pytest
from django.utils import timezone

from apps.core.exceptions import Conflict, DomainError, NotAllowed
from apps.courses import services
from apps.courses.models import Enrollment, Grade

from .conftest import PASSWORD, make_user

pytestmark = pytest.mark.django_db


class TestAuth:
    def test_register_and_login_returns_role(self, client):
        res = client.post(
            "/api/v1/auth/register/",
            {"username": "newbie", "email": "n@test.io", "password": "Xy7-strong-pass", "role": "TUTOR"},
            content_type="application/json",
        )
        assert res.status_code == 201
        res = client.post(
            "/api/v1/auth/token/",
            {"username": "newbie", "password": "Xy7-strong-pass"},
            content_type="application/json",
        )
        assert res.status_code == 200
        assert res.json()["user"]["role"] == "TUTOR"

    def test_cannot_self_register_as_admin(self, client):
        res = client.post(
            "/api/v1/auth/register/",
            {"username": "evil", "email": "e@test.io", "password": "Xy7-strong-pass", "role": "ADMIN"},
            content_type="application/json",
        )
        assert res.status_code == 400

    def test_admin_manages_roles(self, client_for, admin, student):
        res = client_for(admin).patch(f"/api/v1/auth/users/{student.id}/", {"role": "TUTOR"}, format="json")
        assert res.status_code == 200
        student.refresh_from_db()
        assert student.role == "TUTOR"

    def test_student_cannot_list_users(self, client_for, student):
        assert client_for(student).get("/api/v1/auth/users/").status_code == 403


class TestCourses:
    def test_tutor_creates_course_owned_by_them(self, client_for, tutor):
        res = client_for(tutor).post(
            "/api/v1/courses/", {"title": "New", "description": "D", "enrollment_capacity": 10}, format="json"
        )
        assert res.status_code == 201
        assert res.json()["tutor"]["id"] == tutor.id

    def test_student_cannot_create_course(self, client_for, student):
        res = client_for(student).post("/api/v1/courses/", {"title": "x", "description": "y"}, format="json")
        assert res.status_code == 403

    def test_other_tutor_cannot_edit(self, client_for, course, other_tutor):
        res = client_for(other_tutor).patch(f"/api/v1/courses/{course.id}/", {"title": "Hacked"}, format="json")
        assert res.status_code in (403, 404)

    def test_capacity_cannot_drop_below_enrolled(self, course, tutor, student, student2):
        services.enroll_student(student=student, course=course)
        services.enroll_student(student=student2, course=course)
        with pytest.raises(DomainError):
            services.update_course(user=tutor, course=course, enrollment_capacity=1)


class TestEnrollment:
    def test_enroll_via_api(self, client_for, course, student):
        res = client_for(student).post(f"/api/v1/courses/{course.id}/enroll/")
        assert res.status_code == 201
        assert Enrollment.objects.filter(student=student, course=course).exists()

    def test_duplicate_enrollment_conflicts(self, course, student):
        services.enroll_student(student=student, course=course)
        with pytest.raises(Conflict):
            services.enroll_student(student=student, course=course)

    def test_capacity_is_enforced(self, client_for, course, student, student2):
        services.enroll_student(student=student, course=course)
        services.enroll_student(student=student2, course=course)
        third = make_user("third", "STUDENT")
        res = client_for(third).post(f"/api/v1/courses/{course.id}/enroll/")
        assert res.status_code == 409
        assert res.json()["code"] == "course_full"

    def test_tutor_cannot_enroll(self, course, other_tutor):
        with pytest.raises(NotAllowed):
            services.enroll_student(student=other_tutor, course=course)

    def test_materials_hidden_until_enrolled(self, client_for, course, material, student):
        client = client_for(student)
        assert client.get(f"/api/v1/materials/?course={course.id}").json()["count"] == 0
        services.enroll_student(student=student, course=course)
        assert client.get(f"/api/v1/materials/?course={course.id}").json()["count"] == 1


class TestAssignments:
    def test_submit_requires_enrollment(self, assignment, student):
        with pytest.raises(NotAllowed):
            services.submit_assignment(student=student, assignment=assignment, content="answer")

    def test_submit_and_grade_flow(self, client_for, course, assignment, student, tutor):
        services.enroll_student(student=student, course=course)
        res = client_for(student).post(f"/api/v1/assignments/{assignment.id}/submit/", {"content": "my answer"})
        assert res.status_code == 201
        sub_id = res.json()["id"]

        res = client_for(tutor).post(
            f"/api/v1/submissions/{sub_id}/grade/", {"grade": "16.5", "feedback": "Good"}, format="json"
        )
        assert res.status_code == 200
        assert Grade.objects.get(student=student, assignment=assignment).grade == 16.5

        grades = client_for(student).get("/api/v1/grades/").json()
        assert grades["count"] == 1 and grades["results"][0]["feedback"] == "Good"

    def test_cannot_submit_after_due_date(self, course, assignment, student):
        services.enroll_student(student=student, course=course)
        assignment.due_date = timezone.now() - timedelta(minutes=1)
        assignment.save()
        with pytest.raises(DomainError):
            services.submit_assignment(student=student, assignment=assignment, content="late")

    def test_grade_bounds(self, course, assignment, student, tutor):
        services.enroll_student(student=student, course=course)
        sub = services.submit_assignment(student=student, assignment=assignment, content="a")
        with pytest.raises(DomainError):
            services.grade_submission(tutor=tutor, submission=sub, grade=25)

    def test_other_tutor_cannot_grade(self, course, assignment, student, other_tutor):
        services.enroll_student(student=student, course=course)
        sub = services.submit_assignment(student=student, assignment=assignment, content="a")
        with pytest.raises(NotAllowed):
            services.grade_submission(tutor=other_tutor, submission=sub, grade=10)

    def test_no_resubmission_after_grading(self, course, assignment, student, tutor):
        services.enroll_student(student=student, course=course)
        sub = services.submit_assignment(student=student, assignment=assignment, content="a")
        services.grade_submission(tutor=tutor, submission=sub, grade=10)
        with pytest.raises(Conflict):
            services.submit_assignment(student=student, assignment=assignment, content="b")

    def test_password_fixture_is_usable(self, client, student):
        assert (
            client.post(
                "/api/v1/auth/token/", {"username": "student", "password": PASSWORD}, content_type="application/json"
            ).status_code
            == 200
        )
