# Margin — E-Learning Platform

An e-learning platform for **students, tutors and administrators**, built with **Django REST Framework**, **PostgreSQL** and **React**.

Students follow courses and read PDFs, videos and texts that remember where they stopped. They hand in assignments and get grades and feedback. Tutors publish material, grade work and take attendance through voice calls. Administrators manage accounts, watch platform activity and resolve disputes.

> DS2 2023 project — *e-learning Platform in Django*, Higher Institute of Management of Tunis.

![Student dashboard](docs/screenshots/01-student-dashboard.png)

## Contents

1. [Features](#1-features)
2. [Quick start with Docker](#2-quick-start-with-docker)
3. [Local development without Docker](#3-local-development-without-docker)
4. [Tech stack](#4-tech-stack)
5. [Architecture](#5-architecture)
6. [Project structure](#6-project-structure)
7. [Data model](#7-data-model)
8. [REST API](#8-rest-api)
9. [Voice calls and attendance](#9-voice-calls-and-attendance)
10. [Configuration](#10-configuration)
11. [Testing and linting](#11-testing-and-linting)
12. [Security](#12-security)
13. [Troubleshooting](#13-troubleshooting)
14. [Screenshots](#14-screenshots)
15. [Requirements coverage](#15-requirements-coverage)

---

## 1. Features

### Students
- Browse the course catalogue and enroll, within each course's capacity.
- Read **PDF, video, text and image** materials in the browser. Every material saves its reading state (PDF page, video time or scroll position) and resumes there next time.
- Submit assignments as text and/or a file, and resubmit until the deadline.
- See grades, tutor feedback, attendance rate and a full reading history.
- Join live voice calls, which counts as being present.
- Open tickets to dispute a grade or an absence.

### Tutors
- Create, edit and publish courses, and upload materials (PDF, labs, video, images, text).
- Create assignments, grade submissions and write feedback.
- Start a voice call to take attendance: students who don't join are marked **absent**.
- Per-course analytics: progress, grades and absence rate per student.

### Administrators
- Manage accounts: create users, change roles, suspend or reactivate.
- Follow platform activity on a 30-day chart and an audit log.
- Resolve tickets (grade disputes, attendance disputes, technical issues).
- Full access to every course, plus the Django admin site.

---

## 2. Quick start with Docker

**Requires:** [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows, macOS or Linux).

```bash
docker compose up --build -d
```

The first build takes a few minutes. When it finishes:

| URL | What |
|---|---|
| http://localhost:8080 | **React app** (start here) |
| http://localhost:8000/api/docs/ | Swagger UI: interactive REST documentation |
| http://localhost:8000/api/schema/ | OpenAPI schema (YAML) |
| http://localhost:8000/django-admin/ | Django admin site |

The database is migrated and filled with demo data automatically. All demo accounts use the password **`Passw0rd!`**. The login page also has one-click buttons for `student1`, `tutor1` and `admin`.

| Username | Role |
|---|---|
| `admin` | Administrator |
| `tutor1`, `tutor2` | Tutors |
| `student1` … `student5` | Students |

### Everyday commands

| Command | What it does |
|---|---|
| `docker compose up -d` | Start the stack in the background |
| `docker compose up --build -d` | Rebuild after changing code, then start |
| `docker compose ps` | Show container status |
| `docker compose logs -f backend` | Follow the Django logs |
| `docker compose down` | Stop the stack (keeps the database and uploads) |
| `docker compose down -v` | Stop and **delete** the database and uploads; demo data is seeded again on the next start |
| `docker compose exec backend python manage.py seed_demo --reset` | Recreate the demo data |
| `docker compose exec backend python manage.py createsuperuser` | Create your own admin account |

The stack runs three containers:

| Service | Image | Port | Role |
|---|---|---|---|
| `db` | `postgres:16-alpine` | 5432 | Database (volume `pgdata`) |
| `backend` | `python:3.12-slim` + gunicorn | 8000 | Django REST API (volume `media` for uploads) |
| `frontend` | `nginx:1.27-alpine` | 8080 | Serves the built React app and forwards `/api`, `/media`, `/django-admin` and `/static` to the backend |

---

## 3. Local development without Docker

Use this for hot reload while you work on the code.

**Requires:**
- **Python 3.10, 3.11 or 3.12.** Django 4.2 does not support newer versions.
- **Node.js 18 or newer.**
- **PostgreSQL**, either installed locally or started from Docker. The easiest way is to start only the database container: `docker compose up -d db`.

### 1. Database

If you use the Docker database, skip this step. With a local PostgreSQL:

```bash
createuser -P elearning          # password: elearning
createdb -O elearning elearning
```

The backend connects to `postgres://elearning:elearning@localhost:5432/elearning` by default.

### 2. Backend (http://localhost:8000)

macOS / Linux:

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Windows (PowerShell):

```powershell
cd backend
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

### 3. Frontend (http://localhost:5173)

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Vite forwards `/api`, `/media`, `/django-admin` and `/static` to `http://localhost:8000`, so the browser only talks to one origin. To use a backend somewhere else, set `VITE_BACKEND_URL` before `npm run dev`.

---

## 4. Tech stack

### Backend (Python)

| Library | Purpose |
|---|---|
| **Django 4.2 LTS** | Web framework: models, ORM, migrations, admin site |
| **Django REST Framework** | REST API: serializers, viewsets, permissions, pagination, rate limits |
| **djangorestframework-simplejwt** | JWT login and token refresh |
| **django-filter** | Query-string filters on list endpoints (`?course=`, `?graded=false`…) |
| **drf-spectacular** | OpenAPI schema and Swagger UI |
| **django-cors-headers** | Allows the React app to call the API from another origin |
| **psycopg 3** | PostgreSQL driver |
| **dj-database-url** | Reads the database settings from `DATABASE_URL` |
| **Pillow** | Image fields (course covers) and demo image generation |
| **gunicorn** | Production server in the container |
| **whitenoise** | Serves Django's static files (admin, Swagger) |
| **pytest, pytest-django, ruff** | Tests and linting (development only) |

### Frontend (JavaScript)

| Library | Purpose |
|---|---|
| **React 18** | UI components |
| **React Router 6** | Pages and role-based route guards |
| **TanStack Query 5** | Fetching, caching and refetching API data |
| **axios** | HTTP client with automatic JWT refresh |
| **react-pdf** | In-browser PDF reader that remembers the page |
| **Recharts** | Dashboard charts |
| **Vite 5** | Dev server and production build |

The CSS is hand-written; there is no UI framework.

### Infrastructure

**PostgreSQL 16** · **nginx** · **Docker Compose** · **Jitsi Meet** (voice calls, external service)

---

## 5. Architecture

```
                 ┌──────────────────────────── backend (Django) ─────────────────────────────┐
React app  ───►  │  /api/v1/*  ──►  views (DRF)  ──►  services.py  ──►  models  ──►  PostgreSQL │
(JWT Bearer)     │                                    (business rules)                        │
                 │                                         └──►  ActivityLog (audit trail)    │
                 └────────────────────────────────────────────────────────────────────────────┘
```

**Design decisions**

- **Business rules live in a service layer.** Capacity checks, deadlines, grade limits, ownership and attendance are all in `apps/*/services.py`. Views only validate input and call these functions, so every rule is in one place and is tested directly. Services raise `DomainError`, `NotAllowed` or `Conflict`, and the API returns them as **400**, **403** or **409** with a machine-readable `code` field:
  ```json
  { "detail": "This course is full.", "code": "course_full" }
  ```
- **Data is filtered by role in the model layer.** Methods like `Course.objects.visible_to(user)` and `Material.objects.accessible_by(user)` decide what each user may see. A student can never list another course's materials or another student's grades.
- **Enrollment is safe under concurrency.** `enroll_student` locks the course row (`SELECT … FOR UPDATE`), so two students cannot take the last seat at the same time.
- **The database enforces the rules too.** Unique constraints cover enrollments, submissions, grades, reading states and attendance records. A partial unique index allows **only one active call per course**.
- **The JWT carries the role.** Tokens include `role` and `username` claims, so the React app can route to the right dashboard without an extra request.
- **Reading progress only moves forward.** `progress` stores the furthest point reached, and `position` stores the exact resume point: `{"page": 3}` for a PDF, `{"time": 81.4}` for a video, `{"scroll": 0.42}` for text. Reaching 100% records a single `COMPLETE` event.

---

## 6. Project structure

```
elearning-platform/
├── docker-compose.yml          # db + backend + frontend
├── backend/
│   ├── config/                 # settings (read from environment variables), urls, wsgi
│   ├── apps/
│   │   ├── core/               # ActivityLog, permissions, domain errors, pagination, seed_demo command
│   │   ├── accounts/           # custom User with a role, auth endpoints, admin user management
│   │   ├── courses/            # Course, Enrollment, Material, Assignment, Submission, Grade
│   │   ├── tracking/           # InteractionHistory, ReadingState
│   │   ├── attendance/         # CallSession, AttendanceRecord (voice-call roll call)
│   │   ├── support/            # Ticket (disputes and issues)
│   │   └── dashboards/         # aggregate queries for the three dashboards and course analytics
│   ├── tests/                  # pytest suite
│   ├── Dockerfile, entrypoint.sh
│   └── requirements.txt, requirements-dev.txt, ruff.toml, pytest.ini, .env.example
├── frontend/
│   ├── src/
│   │   ├── api/                # axios client (JWT refresh), TanStack Query hooks
│   │   ├── auth/               # AuthContext, RequireRole route guard
│   │   ├── components/         # layout, UI primitives, toasts
│   │   ├── pages/              # student/, tutor/, admin/, shared/
│   │   └── styles/app.css
│   ├── Dockerfile, nginx.conf, vite.config.js
│   └── package.json
└── docs/
    ├── uml-class-diagram.mmd   # Mermaid source (also .svg and .png)
    ├── screenshots/
    └── test-report.txt
```

Each Django app follows the same layout: `models.py` → `services.py` (rules) → `serializers.py` → `views.py` → `urls.py`.

---

## 7. Data model

![UML class diagram](docs/uml-class-diagram.png)

The Mermaid source is [docs/uml-class-diagram.mmd](docs/uml-class-diagram.mmd); GitHub and GitLab render it directly.

| Model | App | Purpose |
|---|---|---|
| `User` | accounts | Account with a `role`: `STUDENT`, `TUTOR` or `ADMIN` |
| `Course` | courses | Title, description, tutor, enrollment capacity, category, published flag |
| `Enrollment` | courses | A student in a course (unique per pair) |
| `Material` | courses | Course content: `TEXT`, `IMAGE`, `VIDEO`, `PDF` or `LAB` |
| `Assignment` | courses | Work to hand in, with a due date and a maximum score |
| `Submission` | courses | A student's answer: text and/or a file |
| `Grade` | courses | Score and feedback for a submission |
| `InteractionHistory` | tracking | Events: `READ`, `DOWNLOAD`, `PROGRESS`, `COMPLETE`, `UPLOAD` |
| `ReadingState` | tracking | Progress (%) and resume position per student and material |
| `CallSession` | attendance | A voice call started by the tutor |
| `AttendanceRecord` | attendance | `PENDING`, `PRESENT` or `ABSENT` per student and call |
| `Ticket` | support | A dispute or issue for an administrator to resolve |
| `ActivityLog` | core | Audit trail of important actions |

The first nine models come from the project specification. The last four were added for voice-call attendance, disputes and activity monitoring.

---

## 8. REST API

Base URL: **`/api/v1/`**. The full interactive reference is at **http://localhost:8000/api/docs/**.

### Authentication

Get a token pair, then send the access token in the `Authorization` header. Access tokens last 60 minutes. Exchange the refresh token at `auth/token/refresh/` for a new pair; refresh tokens rotate and last 7 days.

```bash
curl -X POST http://localhost:8000/api/v1/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "student1", "password": "Passw0rd!"}'
# → {"refresh": "...", "access": "..."}

curl http://localhost:8000/api/v1/dashboard/student/ \
  -H "Authorization: Bearer <access token>"
```

PowerShell:

```powershell
$body = @{ username = "student1"; password = "Passw0rd!" } | ConvertTo-Json
$token = (Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/auth/token/ -ContentType "application/json" -Body $body).access
Invoke-RestMethod -Uri http://localhost:8000/api/v1/dashboard/student/ -Headers @{ Authorization = "Bearer $token" }
```

### Endpoints

| Endpoint | Methods | Who |
|---|---|---|
| `auth/register/` | POST | anyone (as a student or tutor only) |
| `auth/token/`, `auth/token/refresh/` | POST | anyone |
| `auth/me/` | GET, PATCH | signed-in user |
| `auth/change-password/` | POST | signed-in user |
| `auth/users/` · `auth/users/{id}/toggle_active/` | CRUD · POST | admin |
| `courses/` (`?mine=true`, `?search=`) | CRUD | read: everyone · write: the course's tutor or an admin |
| `courses/{id}/enroll/` · `courses/{id}/unenroll/` | POST | student |
| `courses/{id}/students/` · `courses/{id}/analytics/` | GET | the course's tutor or an admin |
| `enrollments/` | GET | filtered by role |
| `materials/` (`?course=`) | CRUD (multipart upload) | read: enrolled students · write: the course's tutor |
| `materials/{id}/track/` | POST `{interaction_type}` | student |
| `materials/{id}/progress/` | POST `{progress, position}` | student |
| `assignments/` · `assignments/{id}/submit/` | CRUD · POST | tutor · student |
| `submissions/` (`?graded=false`, `?assignment=`) · `submissions/{id}/grade/` | GET · POST | filtered by role · tutor |
| `grades/` · `grades/summary/` | GET | filtered by role |
| `interactions/`, `reading-states/` | GET (DELETE resets a reading state) | filtered by role · student |
| `calls/` · `calls/active/` · `calls/{id}/join/` · `calls/{id}/end/` · `calls/{id}/mark/` | GET, POST | tutor · student |
| `tickets/` · `tickets/{id}/resolve/` | GET, POST · POST | everyone · admin |
| `activity/` | GET | admin |
| `dashboard/student/`, `dashboard/tutor/`, `dashboard/admin/` | GET | the matching role |

List endpoints are paginated (20 items per page, `?page=`). The API is rate limited to 60 requests per minute for anonymous clients and 600 per minute per signed-in user.

---

## 9. Voice calls and attendance

1. On a course page, the tutor opens **Voice calls & attendance** and clicks **Start voice call**. This creates a `CallSession` and a `PENDING` attendance record for every enrolled student.
2. Enrolled students see a banner on every page; the app checks for active calls every 15 seconds. Clicking **Join call** marks them `PRESENT` and opens the voice room, with the microphone on and the camera off.
3. When the tutor clicks **End call and record absences**, everyone still `PENDING` becomes `ABSENT`. The tutor can correct any record afterwards, and corrected records are flagged as edited.
4. Absences appear in the student's attendance rate and in the tutor's analytics (`GET /courses/{id}/analytics/`). Students can dispute an absence from **Help & disputes**.

The audio runs on **Jitsi Meet**, at `https://meet.jit.si` by default. The public server limits embedded calls to short demo sessions and may ask the first participant to sign in. For real use, set `VOICE_CALL_BASE_URL` to a self-hosted Jitsi ([docker-jitsi-meet](https://github.com/jitsi/docker-jitsi-meet)) or an 8x8 JaaS tenant. The attendance logic does not depend on the provider, and the call page also offers an **Open the call in a new tab** link.

---

## 10. Configuration

All settings come from **environment variables** ([backend/config/settings.py](backend/config/settings.py)). The defaults work for local development, so nothing needs to be set to get started.

Nothing loads a `.env` file automatically. [backend/.env.example](backend/.env.example) lists the variables for reference. Set them in your shell, or in the `environment:` section of [docker-compose.yml](docker-compose.yml).

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `postgres://elearning:elearning@localhost:5432/elearning` | Database connection |
| `DJANGO_SECRET_KEY` | an insecure development key | **Set a long random value in production** |
| `DJANGO_DEBUG` | `true` | Debug mode; **must be `false` in production** |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,0.0.0.0,backend` | Host names Django accepts |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `http://localhost:5173,http://localhost:8080` | Origins trusted for CSRF (admin site) |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173,http://localhost:8080` | Origins allowed to call the API |
| `DJANGO_SERVE_MEDIA` | `true` | Let Django serve uploaded files; turn off when nginx or object storage serves them |
| `DJANGO_MEDIA_ROOT` | `backend/media` | Where uploads are stored |
| `DJANGO_TIME_ZONE` | `Africa/Tunis` | Time zone for due dates and dashboards |
| `DJANGO_SECURE_COOKIES` | `false` | Secure-only cookies (when `DEBUG` is off and the site uses HTTPS) |
| `MAX_UPLOAD_SIZE_MB` | `50` | Maximum upload size |
| `ALLOW_LATE_SUBMISSIONS` | `false` | Accept submissions after the due date |
| `JWT_ACCESS_MINUTES` | `60` | Access token lifetime |
| `VOICE_CALL_BASE_URL` | `https://meet.jit.si` | Jitsi server for voice calls |
| `LOG_LEVEL` | `INFO` | Logging level |
| `SEED_DEMO` | `0` (`1` in Docker Compose) | Docker only: load demo data when the container starts |

---

## 11. Testing and linting

The 34 tests run against PostgreSQL and cover the services, permissions and REST endpoints. pytest-django creates and removes a separate test database, so your data is untouched.

```bash
cd backend
pytest              # run the tests
ruff check .        # lint
```

To run them without installing Python locally, use the running Docker stack:

```bash
docker compose exec backend sh -c "pip install -q pytest pytest-django && python -m pytest -p no:cacheprovider"
```

The last recorded run is in [docs/test-report.txt](docs/test-report.txt).

---

## 12. Security

- **Passwords** are checked with Django's password validators. Self-registration is limited to students and tutors; only administrators can create other administrators.
- **Tokens:** access tokens last 60 minutes, and refresh tokens rotate.
- **Rate limits:** 60 requests per minute for anonymous clients, 600 per minute per user.
- **Uploads** are checked against an extension whitelist for each material type, and against `MAX_UPLOAD_SIZE_MB`.
- **Authorization** is checked twice: querysets only return what the user's role may see, and services check ownership again before any change. A tutor cannot edit or grade another tutor's course.
- **Audit trail:** important actions are recorded in `ActivityLog` for administrators.

**Before deploying to production:**
- Set `DJANGO_DEBUG=false`, a long random `DJANGO_SECRET_KEY` and your real `DJANGO_ALLOWED_HOSTS`.
- Serve `/media/` from nginx or object storage, and set `DJANGO_SERVE_MEDIA=false`.
- Use HTTPS and set `DJANGO_SECURE_COOKIES=true`.
- Change or remove the demo accounts. Their password is public in this README.
- The React app keeps tokens in `localStorage` for simplicity. For stronger XSS protection, move the refresh token to an httpOnly cookie.

---

## 13. Troubleshooting

| Problem | Fix |
|---|---|
| `port is already allocated` when starting Docker | Another program uses port 5432, 8000 or 8080. Stop it, or change the left-hand port in `docker-compose.yml` (for example `"5433:5432"`). |
| Django fails to install or start locally | Check `python --version`: Django 4.2 needs Python 3.10–3.12. |
| `connection refused` to the database | Start PostgreSQL (`docker compose up -d db`) and check `DATABASE_URL`. |
| Demo data is missing | Run `python manage.py seed_demo` (locally) or `docker compose exec backend python manage.py seed_demo --reset`. |
| Code changes don't show in Docker | Rebuild: `docker compose up --build -d`. |
| Signed out right after signing in | Clear the site's local storage in the browser, then sign in again. |
| The voice call asks you to sign in | The public meet.jit.si server requires it for the first participant. See [Voice calls and attendance](#9-voice-calls-and-attendance). |

---

## 14. Screenshots

| | |
|---|---|
| ![Student dashboard](docs/screenshots/01-student-dashboard.png) **Student dashboard** | ![PDF viewer](docs/screenshots/02-pdf-viewer-with-progress.png) **PDF viewer with saved progress** |
| ![Reading history](docs/screenshots/03-reading-history.png) **Reading history** | ![Tutor dashboard](docs/screenshots/04-tutor-dashboard.png) **Tutor dashboard** |
| ![Course analytics](docs/screenshots/05-course-analytics.png) **Course analytics** | ![Grading](docs/screenshots/06-grading.png) **Grading** |
| ![Voice call](docs/screenshots/07-voice-call-attendance.png) **Voice call and attendance** | ![Admin dashboard](docs/screenshots/08-admin-dashboard.png) **Admin dashboard** |
| ![User management](docs/screenshots/09-admin-users.png) **User management** | ![Disputes](docs/screenshots/10-admin-disputes.png) **Disputes and issues** |

---

## 15. Requirements coverage

| Requirement (spec) | Where it is implemented |
|---|---|
| Secure authentication, 3 roles | `accounts`: JWT, password validators, role claim |
| Student: enroll in courses | `POST /courses/{id}/enroll/` · catalogue page |
| Student: access text, image, video, PDF | Material viewer (`/materials/:id`) |
| Student: submit assignments | `POST /assignments/{id}/submit/` · assignment page |
| Student: view grades and feedback | `/grades/` · Grades page · dashboard |
| Student: interaction history | `InteractionHistory` · Reading history page |
| Student: save reading state | `POST /materials/{id}/progress/`; the viewer resumes at the saved position |
| Tutor: create and manage courses | Course CRUD, limited to the course owner or an admin |
| Tutor: upload materials (labs, PDF) | Multipart upload with type and size validation |
| Tutor: evaluate and give feedback | Grading page · `POST /submissions/{id}/grade/` |
| Tutor: voice calls to mark absences | Voice calls & attendance (see section 9) |
| Admin: manage accounts and roles | Users page · `/auth/users/` |
| Admin: monitor platform activity | `ActivityLog` · admin dashboard · `/activity/` |
| Admin: resolve disputes and issues | `Ticket` · `POST /tickets/{id}/resolve/` |
| Course attributes and CRUD | Title, description, enrollment capacity (plus category and published flag) |
| Web service API | REST at `/api/v1/`, documented with OpenAPI |
| Graphical client | React single-page app |
| Relational database | PostgreSQL 16 |
| A dashboard for each role | `/student`, `/tutor` (plus per-course analytics), `/admin` |
