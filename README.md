# Margin — E-Learning Platform (Django REST + React)

DS2 2023 project — *e-learning Platform in Django*, Higher Institute of Management of Tunis.

A platform for **students, tutors and administrators**. The business logic is exposed through a **REST API (DRF)**. Data lives in **PostgreSQL**, and the graphical client is built in **React**.

| | |
|---|---|
| Backend | Django 4.2 LTS · Django REST Framework · SimpleJWT · drf-spectacular |
| Database | PostgreSQL 16 |
| Frontend | React 18 · Vite · React Router · TanStack Query · react-pdf · Recharts |
| Voice calls | Jitsi Meet rooms (voice-only), attendance recorded by the backend |
| Tests | 34 pytest tests run against PostgreSQL (services, permissions, REST) |

---

## 1. Quick start

### Option A — Docker (one command)

```bash
docker compose up --build
```

| URL | What |
|---|---|
| http://localhost:8080 | React app |
| http://localhost:8000/api/docs/ | Swagger UI (REST) |
| http://localhost:8000/django-admin/ | Django admin |

Demo data is loaded automatically (`SEED_DEMO=1`). All demo accounts use the password **`Passw0rd!`**:

| Username | Role |
|---|---|
| `admin` | Administrator |
| `tutor1`, `tutor2` | Tutors |
| `student1` … `student5` | Students |

### Option B — Local development

**Requirements:** Python **3.10–3.12** (the versions Django 4.2 supports), Node 18+, PostgreSQL.

```bash
# 1. Database
createuser -P elearning          # password: elearning
createdb -O elearning elearning

# 2. Backend
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env              # optional, the defaults match the commands above
python manage.py migrate
python manage.py seed_demo        # demo users, courses, PDFs, grades, attendance
python manage.py runserver        # http://localhost:8000

# 3. Frontend (second terminal)
cd frontend
npm install
npm run dev                       # http://localhost:5173 (proxies /api, /media)
```

Run the tests with `cd backend && pytest`. Lint with `ruff check .`.

---

## 2. Architecture

```
React SPA ──► /api/v1/* (REST, JWT) ──► services.py (business rules) ──► models ──► PostgreSQL
                                                  │
                                                  └─► ActivityLog (audit trail for admins)
```

**Design decisions**

- **Service layer.** Every rule — capacity checks, deadlines, grading bounds, ownership, attendance — lives in `apps/*/services.py`. REST views are thin adapters over these functions. Services raise `DomainError` / `NotAllowed` / `Conflict`, and the REST exception handler turns these into 400 / 403 / 409 responses with a `code` field.
- **Role-aware querysets.** `Material.objects.accessible_by(user)`, `Course.objects.visible_to(user)` and similar methods make data scoping a property of the model layer. A student cannot list another course's materials or another student's grades through any API.
- **Race-free enrollment.** `enroll_student` locks the course row (`SELECT … FOR UPDATE`), so two simultaneous enrollments cannot exceed capacity.
- **Database constraints back up the rules.** There are unique constraints on enrollment, submission, grade, reading state and attendance, plus a partial unique index that allows **only one active call per course**.
- **JWT authentication.** Tokens are issued by `/api/v1/auth/token/`. The token carries `role` and `username` claims so the client can route without an extra request.
- **Reading state.** Progress never goes backwards: it stores the furthest point reached. `position` stores the exact resume point (`{"page": 3}` for PDFs, `{"time": 81.4}` for video, `{"scroll": 0.42}` for text). Reaching 100% records a single `COMPLETE` interaction.

### Project structure

```
backend/
  config/            settings (env-driven), urls
  apps/
    core/            ActivityLog, permissions, domain exceptions, pagination, seed_demo command
    accounts/        custom User (role), auth endpoints, admin user management
    courses/         Course, Enrollment, Material, Assignment, Submission, Grade + services
    tracking/        InteractionHistory, ReadingState + services
    attendance/      CallSession, AttendanceRecord (voice-call roll call) + services
    support/         Ticket (disputes & issues resolved by admins)
    dashboards/      aggregate queries for the 3 dashboards + course analytics
  tests/             pytest suite
frontend/src/
  api/               axios client (JWT refresh), query/mutation hooks
  auth/              AuthContext, role-based route guard
  components/        layout, UI primitives, toasts
  pages/student|tutor|admin|shared
docs/                UML class diagram (.mmd source, .svg, .png)
```

---

## 3. UML class diagram

![UML class diagram](docs/uml-class-diagram.png)

The Mermaid source is in `docs/uml-class-diagram.mmd` and renders directly on GitHub and GitLab.

The spec's models (User, Course, Enrollment, Material, Assignment, Submission, Grade, Interaction History, Reading State) are implemented with every required field. Four models were added for the remaining requirements: **CallSession / AttendanceRecord** (voice calls to mark absences), **Ticket** (resolve disputes and issues) and **ActivityLog** (monitor platform activity).

---

## 4. Requirements coverage

| Requirement (spec) | Where |
|---|---|
| Secure authentication, 3 roles | `accounts` — JWT, password validators, role claim. Self-registration is limited to student or tutor; admins are created by admins |
| Student: enroll | `POST /courses/{id}/enroll/` |
| Student: access text / image / video / PDF | Material viewer (`/materials/:id`) with a PDF reader (react-pdf), video player, text reader and image view |
| Student: submit assignments | `POST /assignments/{id}/submit/` (text and/or file; resubmission allowed until the deadline) |
| Student: grades and feedback | `/grades/`, assignment page, dashboard |
| Student: interaction history | `InteractionHistory` (READ, DOWNLOAD, PROGRESS, COMPLETE, UPLOAD) · “Reading history” page |
| Student: save reading state | `POST /materials/{id}/progress/`; the viewer resumes at the saved page, time or scroll position |
| Tutor: create and manage courses | Course CRUD restricted to the owner (or an admin) |
| Tutor: upload materials (labs, PDF) | Multipart upload with per-type extension validation and a size limit |
| Tutor: evaluate and give feedback | Grading page → `POST /submissions/{id}/grade/` |
| Tutor: voice calls to mark absences | Start call → students join → ending the call marks non-joiners **ABSENT**; manual override available |
| Admin: manage accounts and roles | Users page → `/auth/users/` (role change, suspend, create) |
| Admin: monitor activity | `ActivityLog` + admin dashboard (30-day chart, recent activity) + `/activity/` |
| Admin: resolve disputes and issues | `Ticket` with categories (grade or attendance dispute, technical…) → `POST /tickets/{id}/resolve/` |
| Course attributes, CRUD | title, description, enrollment capacity (+ category, published flag) |
| Web service API | REST at `/api/v1/` (OpenAPI schema at `/api/schema/`) |
| Graphical client | React SPA |
| RDBMS | PostgreSQL (`DATABASE_URL`) |
| Dashboards for each role | `/student`, `/tutor` (+ per-course analytics), `/admin` |

---

## 5. API reference

### REST — `/api/v1/` (full interactive docs at `/api/docs/`)

| Endpoint | Methods | Who |
|---|---|---|
| `auth/register/` | POST | anyone |
| `auth/token/`, `auth/token/refresh/` | POST | anyone |
| `auth/me/`, `auth/change-password/` | GET/PATCH, POST | signed-in user |
| `auth/users/` (+ `{id}/toggle_active/`) | CRUD | admin |
| `courses/` (`?mine=true&search=`) | CRUD | read: all · write: tutor (own) / admin |
| `courses/{id}/enroll/`, `unenroll/` | POST | student |
| `courses/{id}/students/`, `analytics/` | GET | course tutor / admin |
| `enrollments/` | GET | scoped by role |
| `materials/` (`?course=`) | CRUD (multipart) | read: enrolled · write: course tutor |
| `materials/{id}/track/` | POST `{interaction_type}` | student |
| `materials/{id}/progress/` | POST `{progress, position}` | student |
| `assignments/` · `assignments/{id}/submit/` | CRUD · POST | tutor · student |
| `submissions/` (`?graded=false&assignment=`) · `{id}/grade/` | GET · POST | scoped · tutor |
| `grades/` · `grades/summary/` | GET | scoped by role |
| `interactions/`, `reading-states/` | GET (+ DELETE to reset) | scoped / student |
| `calls/` · `calls/active/` · `{id}/join/` · `{id}/end/` · `{id}/mark/` | POST/GET | tutor · student |
| `tickets/` · `tickets/{id}/resolve/` | POST/GET · POST | anyone · admin |
| `activity/` | GET | admin |
| `dashboard/student/`, `dashboard/tutor/`, `dashboard/admin/` | GET | the matching role |

```bash
TOKEN=$(curl -s -X POST localhost:8000/api/v1/auth/token/ -H 'Content-Type: application/json' \
  -d '{"username":"student1","password":"Passw0rd!"}' | jq -r .access)
curl -H "Authorization: Bearer $TOKEN" localhost:8000/api/v1/dashboard/student/
```

---

## 6. Voice calls and attendance

1. On a course page, the tutor opens **Voice calls & attendance** and clicks **Start voice call**. This creates a `CallSession` and a `PENDING` attendance record for every enrolled student.
2. Enrolled students see a banner on every page (polled every 15 s). **Join call** marks them `PRESENT` and opens the voice room (microphone on, camera off).
3. When the tutor clicks **End call and record absences**, everyone still pending is marked `ABSENT`. The tutor can correct any record afterwards, and corrected records are flagged as edited.
4. Absences appear in the student's attendance rate, the tutor's analytics (absence rate per course and per student) and `GET /courses/{id}/analytics/`. Students can dispute an absence through **Help & disputes**.

The audio itself runs on **Jitsi Meet** (`VOICE_CALL_BASE_URL`, default `https://meet.jit.si`). The public meet.jit.si server limits embedded calls to short demo sessions and may ask the first participant to sign in. For real use, point `VOICE_CALL_BASE_URL` to a self-hosted Jitsi (`docker-jitsi-meet`) or an 8x8 JaaS tenant. The attendance logic does not depend on the provider. The call page also offers an **Open the call in a new tab** link.

---

## 7. Security notes

- Passwords are checked with Django's validators. JWT access tokens last 60 minutes and refresh tokens rotate. The API is rate limited (60/min anonymous, 600/min per user).
- Uploads are checked by type (an extension whitelist per document type) and by size (`MAX_UPLOAD_SIZE_MB`).
- Every object access is scoped by role in the queryset, and ownership is re-checked in services. A tutor cannot edit or grade another tutor's course.
- Production: set `DJANGO_DEBUG=false`, a long `DJANGO_SECRET_KEY`, real `DJANGO_ALLOWED_HOSTS`, and serve `/media/` from nginx or object storage (`DJANGO_SERVE_MEDIA=false`).
- The SPA stores tokens in `localStorage` for simplicity. For stricter XSS protection, move the refresh token to an httpOnly cookie.
