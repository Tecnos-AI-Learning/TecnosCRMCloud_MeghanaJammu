# Implementation Plan: Foundation (Login, Users, App Layout)

**Branch**: `001-foundation` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Build the app shell every later feature plugs into: email/password login with a JWT that lasts a
fixed 8 hours, per-email login blocking (5 failures in 15 minutes), a one-time setup command that
creates the first administrator, administrator-only user management (no deletes), a "My Password"
page, a React layout with header and a configurable sidebar, a public health check, one standard
JSON error format, and one central permission module that decides actions (read, create, edit,
delete), list visibility and user management. For now it allows every active user everything
and lets only active administrators manage users. The system never lets the last active
administrator be deactivated or demoted (a simple count; simultaneous changes are an accepted
risk).

Logins are ended server-side with a per-user `token_version` number carried inside the JWT:
an administrator setting a user's password, changing their email or deactivating them increases
it, so every older token stops working at the next request, even after reactivation. The backend
refuses to start without a strong `JWT_SECRET`, and the tests refuse to run unless they point at
a separate test database. Details and alternatives: [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.13 (managed by uv) for the backend; JavaScript (ES2022) for the
frontend, built with Vite on Node.js LTS

**Primary Dependencies**: Backend: FastAPI, SQLAlchemy 2.0, Pydantic v2, pydantic-settings,
email-validator, PyMySQL (+ cryptography), bcrypt, PyJWT, Alembic, Uvicorn. Frontend: React,
React Router. (Each library is justified in [research.md](./research.md) §8.)
*(2026-12-28, T072)* Also lucide-react for the icons ([research.md](./research.md) §19).

**Storage**: MySQL 8 (local install). Database `tecnos_crm` for the app, `tecnos_crm_test` for tests.

**Testing**: pytest + FastAPI TestClient (via httpx) against the MySQL test database for every
backend scenario; written manual browser checks in [quickstart.md](./quickstart.md) for the
screen-only scenarios.

**Target Platform**: Developer PC (Windows 11) running the backend on `localhost:8000` and the
Vite dev server on `localhost:5173`; desktop browsers (Chrome, Edge).

**Project Type**: Web application (backend API + single-page frontend)

**Performance Goals**: Login to home page in under 10 seconds including typing (SC-001); every
page and request feels instant for one company (fewer than 100 users).

**Constraints**: PowerShell 5.1 commands (no `&&`); secrets only in `.env`; no SQL built from
strings; passwords at least 8 characters and at most 72 bytes in UTF-8 (bcrypt only uses the
first 72 bytes); `JWT_SECRET` at least 32 characters and not the `.env.example` placeholder;
tests only against a separate `TEST_DATABASE_URL`.

**Scale/Scope**: One company, fewer than 100 users; 6 screens (Login, Home, Users list, User
form, My Password, Page not found); 9 API endpoints.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How this plan complies | Result |
|---|---|---|
| I. Always working, in slices | Feature lives in `specs/001-foundation`. Ends with a running backend + frontend; no later feature exists yet to break. Alembic migrations let later features add tables without touching these. | Pass |
| II. Spec first | spec.md is clarified (all clarification sessions, incl. the security checklist review); plan.md, tasks.md and `/speckit-analyze` done; no code yet. | Pass |
| III. Security by default | bcrypt hashes; JWT `Authorization: Bearer`; every route except `POST /api/auth/login` and `GET /api/health` depends on `get_current_user`; `app/permissions.py` is the single check point (allows all active users); SQLAlchemy ORM only; `.env` + `.env.example`; startup refuses a missing, short or placeholder `JWT_SECRET` (FR-026). Owner rule: no business records exist in 001; an `OwnedMixin` (`owner_id` → users) is created now for 002+. | Pass |
| IV. Keep it simple | Stack exactly as stated. Extra libraries (Alembic, React Router, pydantic-settings, email-validator, PyJWT, PyMySQL) each save clear work; reasons recorded in research.md §8. No state library (React context only). *(2026-12-28, T072)* One more library, lucide-react (ISC license): about 20 icons in one style; drawing them ourselves costs more time. Only `components/Icons.jsx` imports it; see research.md §19. | Pass (justified) |
| V. Tested against the spec | Every acceptance scenario maps to a pytest test or a manual check (table in quickstart.md). | Pass |
| VI. Original product | Name "Tecnos CRM Cloud", own colours and wording; no Salesforce names, logos or layout. *(2026-12-23)* The colours and font now follow our company's PowerPoint template (wine red instead of green); see research.md §16. *(2026-12-28, T072–T074)* Our own logo "Rising steps", not the company logo; general line icons, no star and no crown; see research.md §19. | Pass |
| Technical Constraints | One error format (contracts/api.md §Errors); PowerShell-friendly commands in quickstart.md; settings from `.env`. | Pass |
| Workflow | Feature 001 is large, so `/speckit-checklist` was **run** (required): `checklists/security.md`, reviewed 39/39. `/speckit-clarify` and `/speckit-analyze` done. | Pass |

**Post-design re-check (after Phase 1)**: still Pass. The design added no new libraries or
layers beyond those above. The health check always answers `200` with a status body, so it
does not conflict with the single error format. *(2026-12-28)* Still Pass with lucide-react, added
later for the icons (T072, research.md §19).

## Project Structure

### Documentation (this feature)

```text
specs/001-foundation/
├── plan.md              # This file
├── research.md          # Phase 0: decisions and alternatives
├── data-model.md        # Phase 1: tables, rules, state changes
├── quickstart.md        # Phase 1: setup, run, test, manual browser checks
├── contracts/
│   └── api.md           # Phase 1: REST endpoints + error format
├── checklists/
│   └── requirements.md  # Spec quality checklist (from /speckit-specify)
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
backend/
├── pyproject.toml            # uv project (Python 3.13)
├── .env.example              # placeholders; real values in .env (not committed)
├── alembic.ini
├── alembic/
│   └── versions/             # 0001_users_and_login_attempts.py
├── app/
│   ├── main.py               # FastAPI app, routers under /api, error handlers
│   ├── config.py             # Settings read from .env; refuses a weak JWT_SECRET at startup
│   ├── database.py           # engine, SessionLocal, get_db
│   ├── errors.py             # AppError + handlers -> standard error JSON
│   ├── security.py           # bcrypt hash/verify, JWT create/decode
│   ├── deps.py               # get_current_user, require_user_admin
│   ├── permissions.py        # THE central permission check (allows all active users)
│   ├── clock.py              # utcnow() (patched in tests)
│   ├── seed.py               # one-time setup command: first administrator
│   ├── models/
│   │   ├── base.py           # Base, TimestampMixin, OwnedMixin (for 002+)
│   │   ├── user.py
│   │   └── login_attempt.py
│   ├── schemas/
│   │   ├── auth.py
│   │   └── user.py
│   ├── services/
│   │   ├── auth_service.py   # login, change own password
│   │   ├── login_throttle.py # 5 failures / 15 min blocking
│   │   └── user_service.py   # create, edit, set password, activate/deactivate, last-admin rule
│   └── routers/
│       ├── health.py
│       ├── auth.py
│       ├── me.py
│       └── users.py
└── tests/
    ├── conftest.py           # guard: separate TEST_DATABASE_URL; client, fixtures, clock control
    ├── test_config.py        # JWT_SECRET startup check + test-database guard
    ├── test_health.py
    ├── test_errors.py
    ├── test_login.py
    ├── test_login_blocking.py
    ├── test_sessions.py
    ├── test_access_rules.py
    ├── test_permissions.py
    ├── test_users_admin.py
    ├── test_own_password.py
    └── test_seed.py

frontend/
├── package.json
├── vite.config.js            # proxies /api -> http://localhost:8000
├── index.html
└── src/
    ├── main.jsx
    ├── App.jsx               # routes
    ├── api.js                # fetch wrapper: adds Bearer token, handles 401 + error JSON
    ├── auth.jsx              # AuthContext: token, current user, login, logout
    ├── nav.js                # sidebar entries; later features append here
    ├── styles.css
    ├── components/
    │   ├── Layout.jsx        # Header + Sidebar + page outlet
    │   ├── Header.jsx
    │   ├── Sidebar.jsx
    │   ├── RequireLogin.jsx
    │   ├── RequireAdmin.jsx
    │   └── FieldError.jsx
    └── pages/
        ├── LoginPage.jsx
        ├── HomePage.jsx
        ├── UsersPage.jsx
        ├── UserFormPage.jsx  # create + edit + set password + activate/deactivate
        ├── MyPasswordPage.jsx
        └── NotFoundPage.jsx
```

**Structure Decision**: web application with two top-level folders, `backend/` (FastAPI) and
`frontend/` (React + Vite). Backend code is grouped by layer (models, schemas, services,
routers), so each later feature adds one file per layer. The frontend has one file per page,
and the sidebar is driven by `nav.js`.

## Complexity Tracking

No constitution violations. The extra libraries are within principle IV, because each one
clearly saves work; the reasons are recorded in [research.md](./research.md) §8.
