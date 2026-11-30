"""Populate the database with demo users, courses and activity.

    python manage.py seed_demo            # idempotent: skips if demo data exists
    python manage.py seed_demo --reset    # wipe demo users/courses first

All demo accounts use the password `Passw0rd!`.
"""

import io
from datetime import timedelta

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.attendance import services as attendance_services
from apps.courses import services as course_services
from apps.courses.models import Assignment, Course, Material
from apps.support.models import Ticket
from apps.tracking import services as tracking_services

PASSWORD = "Passw0rd!"
SAMPLE_VIDEO = "https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.mp4"


def make_pdf(title: str, pages: list[str]) -> bytes:
    """Build a small valid multi-page PDF without extra dependencies."""
    objects: list[bytes] = []
    page_ids = []
    font_id = 3
    objects.append(b"")  # 1: catalog (filled later)
    objects.append(b"")  # 2: pages (filled later)
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    for i, body in enumerate(pages, start=1):
        lines = [f"{title} - page {i}/{len(pages)}", ""] + body.split("\n")
        text = (
            "BT /F1 14 Tf 60 760 Td 18 TL "
            + " ".join(f"({line.replace('(', '[').replace(')', ']')}) Tj T*" for line in lines)
            + " ET"
        )
        stream = text.encode("latin-1", "replace")
        objects.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
        content_id = len(objects)
        objects.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 %d 0 R >> >> "
            b"/Contents %d 0 R >>" % (font_id, content_id)
        )
        page_ids.append(len(objects))
    objects[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objects[1] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (
        b" ".join(b"%d 0 R" % p for p in page_ids),
        len(page_ids),
    )

    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for n, obj in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n" % n + obj + b"\nendobj\n")
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1))
    for off in offsets:
        out.write(b"%010d 00000 n \n" % off)
    out.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref))
    return out.getvalue()


def make_png(label: str, color=(37, 99, 235)) -> bytes:
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (960, 540), color)
    draw = ImageDraw.Draw(img)
    for i in range(0, 960, 60):
        draw.line([(i, 0), (i, 540)], fill=tuple(min(c + 25, 255) for c in color))
    draw.rectangle([80, 200, 880, 340], fill=(255, 255, 255))
    draw.text((110, 255), label, fill=(15, 23, 42))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class Command(BaseCommand):
    help = "Seed demo data (users, courses, materials, assignments, grades, attendance)."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing demo data first.")

    @transaction.atomic
    def handle(self, *args, reset=False, **options):
        if reset:
            Course.objects.filter(tutor__username__in=["tutor1", "tutor2"]).delete()
            User.objects.filter(username__in=self._usernames()).delete()
        if User.objects.filter(username="tutor1").exists():
            self.stdout.write(self.style.WARNING("Demo data already present (use --reset to recreate)."))
            return

        users = self._users()
        t1, t2 = users["tutor1"], users["tutor2"]
        students = [users[f"student{i}"] for i in range(1, 6)]
        now = timezone.now()

        django = course_services.create_course(
            user=t1,
            title="Web Services with Django",
            category="Software Engineering",
            description="Build service-oriented applications with Django: REST with DRF, SOAP with Spyne "
            "and GraphQL with graphene-django.",
            enrollment_capacity=30,
        )
        react = course_services.create_course(
            user=t1,
            title="Modern Front-end with React",
            category="Web Development",
            description="Components, hooks, routing and data fetching for single-page applications.",
            enrollment_capacity=25,
        )
        db = course_services.create_course(
            user=t2,
            title="Relational Databases & PostgreSQL",
            category="Data",
            description="Data modelling, SQL, indexing and transactions with PostgreSQL.",
            enrollment_capacity=3,
        )

        # Materials ---------------------------------------------------------
        def material(course, title, doc_type, order, **kw):
            m = Material(
                course=course,
                title=title,
                document_type=doc_type,
                order=order,
                content=kw.pop("content", ""),
                external_url=kw.pop("external_url", ""),
            )
            if "file" in kw:
                name, data = kw.pop("file")
                m.file.save(name, ContentFile(data), save=False)
            m.full_clean()
            m.save()
            return m

        m1 = material(
            django,
            "Introduction to SOA",
            Material.DocumentType.TEXT,
            1,
            content=(
                "Service-Oriented Architecture (SOA) structures an application as a set of services that "
                "communicate over a network through well-defined contracts.\n\n"
                "In this course we expose the same business logic through three styles of API:\n\n"
                "- REST: resource-oriented, JSON over HTTP, built with Django REST Framework.\n"
                "- SOAP: contract-first XML messaging described by a WSDL, built with Spyne.\n"
                "- GraphQL: a typed query language where the client asks for exactly the fields it needs.\n\n"
                "Keeping business rules in a service layer means each API is a thin adapter.\n\n" * 3
            ),
        )
        m2 = material(
            django,
            "Lecture 1 – REST with DRF (slides)",
            Material.DocumentType.PDF,
            2,
            file=(
                "rest-with-drf.pdf",
                make_pdf(
                    "REST with DRF",
                    [
                        "Resources and URIs\nHTTP verbs: GET POST PUT PATCH DELETE\nStatus codes",
                        "Serializers turn models into JSON\nValidation lives in serializers",
                        "ViewSets + Routers generate URL patterns\nPermissions and authentication",
                        "Pagination, filtering and search\nOpenAPI documentation with drf-spectacular",
                    ],
                ),
            ),
        )
        m3 = material(
            django,
            "Lab 1 – Build a SOAP service",
            Material.DocumentType.LAB,
            3,
            file=(
                "lab1-soap.pdf",
                make_pdf(
                    "Lab 1 - SOAP with Spyne",
                    [
                        "Goal: expose ListCourses and EnrollStudent over SOAP",
                        "Step 1: define ComplexModel types\nStep 2: write a ServiceBase with @rpc methods",
                        "Step 3: test with the WSDL and a SOAP client (zeep / SoapUI)",
                    ],
                ),
            ),
        )
        material(
            django,
            "Architecture diagram",
            Material.DocumentType.IMAGE,
            4,
            file=("architecture.png", make_png("Client -> REST / SOAP / GraphQL -> Services -> PostgreSQL")),
        )
        material(django, "Demo video: Django admin tour", Material.DocumentType.VIDEO, 5, external_url=SAMPLE_VIDEO)
        r1 = material(
            react,
            "Hooks cheat-sheet",
            Material.DocumentType.TEXT,
            1,
            content=(
                "useState stores local state. useEffect synchronises with external systems. "
                "useMemo and useCallback memoise values and functions.\n\n" * 6
            ),
        )
        material(
            react,
            "Routing with React Router",
            Material.DocumentType.PDF,
            2,
            file=(
                "react-router.pdf",
                make_pdf("React Router", ["Routes and nested layouts", "Loaders and navigation"]),
            ),
        )
        material(
            db,
            "Normal forms",
            Material.DocumentType.PDF,
            1,
            file=("normal-forms.pdf", make_pdf("Normal forms", ["1NF", "2NF", "3NF and BCNF"])),
        )

        # Assignments ---------------------------------------------------------
        a_past = Assignment.objects.create(
            course=django,
            title="TP1 – REST API for a library",
            max_score=20,
            description="Design and implement a REST API for books and loans with DRF. Submit a link to your "
            "repository and a short report.",
            due_date=now - timedelta(days=3),
        )
        a_next = Assignment.objects.create(
            course=django,
            title="TP2 – SOAP enrollment service",
            max_score=20,
            description="Expose an EnrollStudent SOAP operation with Spyne and test it with zeep.",
            due_date=now + timedelta(days=6),
        )
        Assignment.objects.create(
            course=react,
            title="Mini-project – Course catalogue UI",
            max_score=20,
            description="Build a catalogue page with search and filters using React Query.",
            due_date=now + timedelta(days=12),
        )

        # Enrollments, submissions, grades -----------------------------------
        for s in students:
            course_services.enroll_student(student=s, course=django)
        for s in students[:3]:
            course_services.enroll_student(student=s, course=react)
        for s in students[:2]:
            course_services.enroll_student(student=s, course=db)

        from django.test import override_settings

        with override_settings(ALLOW_LATE_SUBMISSIONS=True):
            for i, s in enumerate(students[:4]):
                sub = course_services.submit_assignment(
                    student=s,
                    assignment=a_past,
                    content=f"Repository: https://github.com/{s.username}/library-api\nEndpoints implemented: "
                    "books, authors, loans. Tests included.",
                )
                sub.submitted_at = a_past.due_date - timedelta(hours=10 - i)
                sub.save(update_fields=["submitted_at"])
                if i < 3:
                    course_services.grade_submission(
                        tutor=t1,
                        submission=sub,
                        grade=[17.5, 14, 11][i],
                        feedback=[
                            "Excellent work, clean serializers.",
                            "Good, but add pagination.",
                            "Endpoints work; permissions are missing.",
                        ][i],
                    )
        course_services.submit_assignment(
            student=students[0], assignment=a_next, content="Draft: WSDL generated, EnrollStudent works locally."
        )

        # Reading progress & interactions -------------------------------------
        for s, (p1, p2, p3) in zip(students, [(100, 100, 40), (100, 50, 0), (60, 25, 0), (100, 0, 0), (10, 0, 0)]):
            for m, p in ((m1, p1), (m2, p2), (m3, p3)):
                if p:
                    tracking_services.record_interaction(student=s, material=m, interaction_type="READ")
                    tracking_services.update_reading_state(
                        student=s,
                        material=m,
                        progress=p,
                        position={"page": max(1, round(p / 25))} if m.document_type != "TEXT" else {"scroll": p / 100},
                    )
        tracking_services.record_interaction(student=students[0], material=m3, interaction_type="DOWNLOAD")
        tracking_services.record_interaction(student=students[0], material=r1, interaction_type="READ")

        # A finished roll-call: 3 joined, 2 absent ----------------------------
        call = attendance_services.start_call(tutor=t1, course=django, title="Week 3 roll call")
        for s in students[:3]:
            attendance_services.join_call(student=s, session=call)
        attendance_services.end_call(tutor=t1, session=call)

        # Support ticket -------------------------------------------------------
        Ticket.objects.create(
            created_by=students[2],
            category=Ticket.Category.GRADE_DISPUTE,
            assignment=a_past,
            course=django,
            subject="TP1 grade review",
            description="I implemented permissions in a separate branch; could the grade be reviewed?",
        )
        Ticket.objects.create(
            created_by=students[4],
            category=Ticket.Category.TECHNICAL,
            subject="Video does not load",
            description="The demo video stays black on Safari.",
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data created. Accounts (password '{PASSWORD}'): admin, tutor1, tutor2, student1..student5"
            )
        )

    @staticmethod
    def _usernames():
        return ["admin", "tutor1", "tutor2"] + [f"student{i}" for i in range(1, 6)]

    def _users(self) -> dict[str, User]:
        spec = [
            ("admin", "Amira", "Admin", Role.ADMIN),
            ("tutor1", "Chaouki", "Bensalem", Role.TUTOR),
            ("tutor2", "Leila", "Trabelsi", Role.TUTOR),
            ("student1", "Yassine", "Ben Ali", Role.STUDENT),
            ("student2", "Sarra", "Haddad", Role.STUDENT),
            ("student3", "Omar", "Jlassi", Role.STUDENT),
            ("student4", "Nour", "Gharbi", Role.STUDENT),
            ("student5", "Ines", "Mansour", Role.STUDENT),
        ]
        users = {}
        for username, first, last, role in spec:
            user = User.objects.filter(username=username).first()
            if not user:
                user = User(
                    username=username,
                    email=f"{username}@elearning.local",
                    first_name=first,
                    last_name=last,
                    role=role,
                    is_superuser=(role == Role.ADMIN),
                )
                user.set_password(PASSWORD)
                user.save()
            users[username] = user
        return users
