from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.courses.models import Assignment, Course, Material

PASSWORD = "S3cure-pass!"


def make_user(username, role):
    return User.objects.create_user(username=username, email=f"{username}@test.io", password=PASSWORD, role=role)


@pytest.fixture
def tutor(db):
    return make_user("tutor", Role.TUTOR)


@pytest.fixture
def other_tutor(db):
    return make_user("tutor2", Role.TUTOR)


@pytest.fixture
def student(db):
    return make_user("student", Role.STUDENT)


@pytest.fixture
def student2(db):
    return make_user("student2", Role.STUDENT)


@pytest.fixture
def admin(db):
    return make_user("admin", Role.ADMIN)


@pytest.fixture
def course(tutor):
    return Course.objects.create(title="SOA", description="Services", tutor=tutor, enrollment_capacity=2)


@pytest.fixture
def material(course):
    return Material.objects.create(course=course, title="Intro", document_type="TEXT", content="Hello")


@pytest.fixture
def assignment(course):
    return Assignment.objects.create(
        course=course, title="TP1", description="Do it", max_score=20, due_date=timezone.now() + timedelta(days=2)
    )


@pytest.fixture
def client_for():
    def _client(user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    return _client
