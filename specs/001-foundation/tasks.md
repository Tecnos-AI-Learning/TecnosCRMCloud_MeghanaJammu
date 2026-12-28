---

description: "Task list for feature 001 Foundation (login, users, app layout)"
---

# Tasks: Foundation (Login, Users, App Layout)

**Input**: Design documents from `specs/001-foundation/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md, quickstart.md

**Tests**: Included. Constitution principle V requires every acceptance scenario to have a pytest
test or a manual browser check; the mapping is in [quickstart.md](./quickstart.md).

**Organization**: Tasks are grouped by user story, so each story can be built and tested on its
own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on unfinished tasks)
- **[Story]**: Which user story the task belongs to (US1 to US6, as in spec.md)
- Paths are relative to the repository root: `backend/` and `frontend/` (plan.md, Project Structure)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the two projects and their configuration.

- [X] T001 Create the backend uv project in `backend/pyproject.toml` (Python 3.13) with the dependencies from plan.md Technical Context (fastapi, uvicorn, sqlalchemy 2.0, pydantic v2, pydantic-settings, email-validator, pymysql, cryptography, bcrypt, pyjwt, alembic; dev: pytest, httpx), and empty packages `backend/app/__init__.py`, `backend/app/models/__init__.py`, `backend/app/schemas/__init__.py`, `backend/app/services/__init__.py`, `backend/app/routers/__init__.py`, `backend/tests/__init__.py`
- [X] T002 [P] Create `backend/.env.example` with placeholders for `DATABASE_URL`, `TEST_DATABASE_URL`, `JWT_SECRET` (exactly `change-me-to-a-random-secret-of-at-least-32-characters`, research.md §12), `JWT_EXPIRE_MINUTES=480`, `LOGIN_MAX_FAILURES=5`, `LOGIN_WINDOW_MINUTES=15`, `LOGIN_BLOCK_MINUTES=15`; confirm the root `.gitignore` ignores `.env`, `.venv/`, `node_modules/` and `dist/`
- [X] T003 [P] Create the frontend Vite + React project (plain JavaScript) in `frontend/package.json`, `frontend/index.html`, `frontend/vite.config.js` (proxy `/api` → `http://localhost:8000`), with `react-router-dom` as the only extra dependency (research.md §8)
- [X] T004 Add pytest settings (`testpaths = ["tests"]`) to `backend/pyproject.toml` under `[tool.pytest.ini_options]`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Settings, database, models, error format, security helpers, current-user check and
the central permission module that every story uses.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [x] T005 Implement settings in `backend/app/config.py` with pydantic-settings reading `backend/.env`; refuse to load (clear message, how to fix) when `JWT_SECRET` is missing, shorter than 32 characters, or equal to the `.env.example` placeholder (spec FR-026, research.md §12)
- [x] T006 [P] Implement `utcnow()` returning a timezone-aware UTC time in `backend/app/clock.py`, so tests can replace it (research.md §5)
- [x] T007 Implement engine, `SessionLocal` and the `get_db` dependency in `backend/app/database.py` using `DATABASE_URL` from settings
- [x] T008 Implement `Base`, `TimestampMixin` (`created_at`, `updated_at` from `clock.utcnow`) and `OwnedMixin` (data-model.md OwnedMixin.owner_id) in `backend/app/models/base.py`
- [x] T009 [P] Implement the User model in `backend/app/models/user.py` with data-model.md users.id, users.full_name, users.email (unique), users.password_hash, users.user_type, users.is_active, users.token_version, users.created_at, users.updated_at
- [x] T010 [P] Implement the LoginAttempt model in `backend/app/models/login_attempt.py` with data-model.md login_attempts.email (primary key), login_attempts.failed_count, login_attempts.window_started_at, login_attempts.blocked_until
- [x] T011 Configure Alembic (`backend/alembic.ini`, `backend/alembic/env.py` using settings and `Base.metadata`) and create migration `backend/alembic/versions/0001_users_and_login_attempts.py` for the `users` and `login_attempts` tables (depends on T009, T010)
- [x] T012 Implement the standard error format in `backend/app/errors.py`: an `AppError(status, code, message, fields=None)` class and handlers for `AppError`, `HTTPException` (including 404 `not_found` for unknown `/api` paths), `RequestValidationError` (→ 422 `validation_error` with `fields`) and any other exception (→ 500 `internal_error`, "Something went wrong, please try again.", no technical details); codes and messages exactly as in contracts/api.md §Errors (spec FR-023)
- [x] T013 Implement security helpers in `backend/app/security.py`: bcrypt `hash_password` / `verify_password`, a fixed dummy hash for unknown emails, JWT `create_token(user)` with claims `sub`, `tv`, `iat`, `exp` (now + `JWT_EXPIRE_MINUTES`) and `decode_token`, and `validate_password(pw)` (at least 8 Unicode characters, at most 72 UTF-8 bytes, never trimmed, messages as in research.md §13; spec FR-015)
- [x] T014 Implement `get_current_user` in `backend/app/deps.py`: read `Authorization: Bearer`, raise 401 `not_authenticated` (missing/broken token), `session_expired` (expired), `session_ended` (user missing, inactive, or `token_version` ≠ `tv`) per research.md §2 and contracts/api.md
- [x] T015 Implement the central permission module in `backend/app/permissions.py`: `can(user, action, object_type, record=None)` with actions `read`/`create`/`edit`/`delete`, `require(...)` raising 403 `forbidden` ("You do not have permission to do this."), `visible_records(user, object_type, query)` and `can_manage_users(user)`, per research.md §7; add the `require_user_admin` dependency to `backend/app/deps.py` calling `can_manage_users` (spec FR-022, FR-013)
- [x] T016 Create the FastAPI app in `backend/app/main.py`: load settings at startup, register the error handlers from T012, and mount routers under `/api` (routers are added by the story phases)
- [x] T017 Implement `backend/tests/conftest.py`: before anything else, stop the run with `pytest.exit` if `TEST_DATABASE_URL` is missing/empty or points at the same host, port and database as `DATABASE_URL` (spec FR-027, research.md §11); create tables once on the test database, empty them before each test, override `get_db`, and provide fixtures `client`, `make_user(...)`, `auth_header(user)` and a controllable clock (patching `app.clock.utcnow`)
- [x] T018 [P] Write `backend/tests/test_config.py`: startup refused for missing, 31-character and placeholder `JWT_SECRET`; test guard refuses a missing `TEST_DATABASE_URL` and one equal to `DATABASE_URL` written differently (spec FR-026, FR-027)
- [x] T019 [P] Write `backend/tests/test_errors.py`: unknown `/api/...` path gives 404 in the standard shape; a validation error has `code`, `message`, `fields`; an unexpected exception gives 500 `internal_error` with no technical details (spec FR-023)
- [x] T020 [P] Implement the fetch wrapper in `frontend/src/api.js`: add `Authorization: Bearer` from storage, parse the standard error JSON into `{status, code, message, fields}`, and on a 401 clear the token and go to `/login` with the message for `session_expired` / `session_ended`, **except** a 401 from `POST /api/auth/login`, which does not clear anything or redirect and is returned to the login page so it can show the message (research.md §15; spec US1-2, US1-3)
- [x] T021 [P] Create the base look (own colours and wording, no Salesforce design; spec FR-024) in `frontend/src/styles.css`, plus `frontend/src/components/FieldError.jsx` for field messages
- [x] T022 Implement `AuthContext` in `frontend/src/auth.jsx`: token in `localStorage` (research.md §4), current user, `login(email, password)`, `logout()` (browser-only, research.md §3), and loading the user from `GET /api/me` on start
- [x] T023 Create `frontend/src/main.jsx` and the route skeleton in `frontend/src/App.jsx` (router + `AuthContext` provider; story phases add routes)

**Checkpoint**: backend starts, `uv run pytest` runs test_config and test_errors; frontend starts.

---

## Phase 3: User Story 1 - Log in and log out (Priority: P1) 🎯 MVP

**Goal**: email/password login with the same message for every failure, per-email blocking, fixed
8-hour logins, logout.

**Independent Test**: with a user created by a test fixture (or by US2's setup command in the
browser), log in, see the app, log out, and confirm pages need a login again.

### Tests for User Story 1

- [x] T024 [P] [US1] Write `backend/tests/test_login.py`: correct login returns token, `expires_at` and user (US1-1); wrong password, unknown email and inactive user with the correct password all give 401 `invalid_credentials` "Email or password is incorrect." (US1-2, US1-3, US1-10); email matched case-insensitively and trimmed, password not trimmed; an unknown email still runs one password check against the dummy hash (FR-002)
- [x] T025 [P] [US1] Write `backend/tests/test_login_blocking.py`: 5 failures then 429 `login_blocked` even with the correct password (US1-4); allowed again after 15 minutes via the clock fixture (US1-5); fixed window from the first failure; attempts during a block neither count nor extend it; unknown emails blocked the same way (US1-11); success resets the count; inactive correct-password attempt counts (US1-10)
- [x] T026 [P] [US1] Write `backend/tests/test_sessions.py` (login part): a token older than 8 hours gives 401 `session_expired` (US1-8); a token with a wrong `tv` gives `session_ended`; `GET /api/me` works with a valid token

### Implementation for User Story 1

- [x] T027 [P] [US1] Create login request/response schemas in `backend/app/schemas/auth.py` (`LoginRequest`, `LoginResponse` with `access_token`, `token_type`, `expires_at`, `user`) and the public `UserOut` (no password hash, no `token_version`) in `backend/app/schemas/user.py`, per contracts/api.md
- [x] T028 [US1] Implement blocking in `backend/app/services/login_throttle.py`: `check_blocked(db, email)`, `record_failure(db, email)`, `clear(db, email)` following the rules in research.md §5, using data-model.md login_attempts.failed_count, login_attempts.window_started_at, login_attempts.blocked_until and the settings limits; build the `login_blocked` message from `LOGIN_BLOCK_MINUTES` (spec FR-003)
- [x] T029 [US1] Implement `login(db, email, password)` in `backend/app/services/auth_service.py`: normalise email (data-model.md users.email), check block first, verify password (dummy hash for unknown email), treat inactive users as failures, clear on success, return token (spec FR-001 to FR-004)
- [x] T030 [US1] Implement `POST /api/auth/login` in `backend/app/routers/auth.py` and `GET /api/me` in `backend/app/routers/me.py`; include both in `backend/app/main.py`
- [x] T031 [P] [US1] Implement `frontend/src/components/RequireLogin.jsx`: redirect to `/login` when there is no token; on every route change call `GET /api/me` (a 401 is handled by `api.js`, T020) and store the fresh user in `AuthContext`, so expiry, deactivation and administrator changes are noticed at the next click on any page, and the header, sidebar and `RequireAdmin` always use the fresh user (research.md §15; spec US1-8, FR-004, FR-014, FR-025)
- [x] T032 [US1] Implement `frontend/src/pages/LoginPage.jsx`: email and password fields, error message from the API, the message passed after expiry/logout-by-admin, redirect to Home when already logged in (US1-9), no sign-up link (US2-3, FR-006)
- [x] T033 [US1] Implement `frontend/src/components/Header.jsx` ("Tecnos CRM Cloud", user's full name, "Log out" calling `logout()`) and `frontend/src/components/Layout.jsx` (header + page outlet); add `/login` and a protected `/` route in `frontend/src/App.jsx`

**Checkpoint**: tests T024–T026 pass; in the browser, login, wrong-password message and logout work (quickstart M1, M2).

---

## Phase 4: User Story 2 - First administrator from the setup step (Priority: P1)

**Goal**: a one-time command creates the first Administrator.

**Independent Test**: on an empty database run the command, then log in as that administrator;
running it again changes nothing.

### Tests for User Story 2

- [x] T034 [P] [US2] Write `backend/tests/test_seed.py`: creates one active admin when no users exist (US2-1); refuses with "Setup was already done..." and changes nothing when any user exists, including only inactive users (US2-2); refuses an invalid email, a 7-character password and a 25-Japanese-character password (75 bytes) (FR-015)

### Implementation for User Story 2

- [x] T035 [US2] Implement the setup command in `backend/app/seed.py` (`python -m app.seed --name ... --email ...`): password asked twice with `getpass`, `validate_password` from T013, creates data-model.md users.user_type `admin` with users.is_active true; outputs and exit codes as in contracts/api.md §Setup command (spec FR-007, FR-008)

**Checkpoint**: `uv run python -m app.seed ...` creates the first admin, who can log in.

---

## Phase 5: User Story 3 - App layout (Priority: P1)

**Goal**: every page has the header and a sidebar that shows only sections that exist; welcome
home page; "Page not found" inside the layout.

**Independent Test**: log in as an administrator and as a standard user and compare header,
sidebar and home page (quickstart M4).

### Implementation for User Story 3

- [x] T036 [P] [US3] Create the sidebar list in `frontend/src/nav.js` with the "Home" entry only (`{label, path, adminOnly}`); later stories and features append their own entries (spec FR-018)
- [x] T037 [US3] Implement `frontend/src/components/Sidebar.jsx` (renders `nav.js`, hiding `adminOnly` entries for standard users) and add it to `frontend/src/components/Layout.jsx`
- [x] T038 [P] [US3] Implement `frontend/src/pages/HomePage.jsx` (welcome message with the user's full name; FR-019)
- [x] T039 [P] [US3] Implement `frontend/src/pages/NotFoundPage.jsx` ("Page not found" inside the layout, link to Home; US3-6) and add Home and the catch-all route in `frontend/src/App.jsx`

**Checkpoint**: manual check M4 (header, Home, 404). "Users" and "My Password" appear when US5 and US6 add them.

---

## Phase 6: User Story 4 - Access rules and the central permission check (Priority: P1)

**Goal**: everything except login and health needs a logged-in active user; the permission
module answers correctly; health check works without login.

**Independent Test**: call every endpoint without a token (refused), call health (works), and
test the permission module directly.

### Tests for User Story 4

- [x] T040 [P] [US4] Write `backend/tests/test_health.py`: 200 `{"status":"ok","database":"ok"}` without login; `degraded`/`unreachable` when the database check fails (simulated); no user data in the body (US4-3, FR-021)
- [x] T041 [P] [US4] Write `backend/tests/test_access_rules.py` with a list of protected endpoints: each one returns 401 `not_authenticated` "Please log in." without a token (US4-2, FR-020, SC-003). At this checkpoint the list holds only the endpoints that exist (`GET /api/me`); T044 and T054 add the US5 and US6 endpoints to the same list
- [x] T042 [P] [US4] Write `backend/tests/test_permissions.py`: `can` allows read/create/edit/delete for an active user and refuses an inactive one; `visible_records` returns the query unchanged for an active user; `can_manage_users` is true only for an active admin (US4-4, US4-5, FR-022)

### Implementation for User Story 4

- [x] T043 [US4] Implement `GET /api/health` in `backend/app/routers/health.py` (database check with a simple query; always 200 with a status body) and include it in `backend/app/main.py`

**Checkpoint**: tests T040–T042 pass; manual check M2 (pages redirect to login).

---

## Phase 7: User Story 5 - User management by administrators (Priority: P2)

**Goal**: administrators list, create, edit, set passwords for, deactivate and reactivate users;
no deletes; self-protection and the last-administrator rule; ending logins.

**Independent Test**: as an administrator create a standard user, log in as them, deactivate them
(refused at next action), reactivate (must log in again).

### Tests for User Story 5

- [x] T044 [P] [US5] Write `backend/tests/test_users_admin.py`: list sorted by full name with type and status (US5-1); create (US5-2); duplicate email in different case → 409 `email_taken` (US5-3); field validation incl. too-short, over-72-byte and Japanese passwords (US5-4, FR-015); edit name/type keeps login (US5-5); self-deactivate/self-demote → 409 `cannot_remove_own_access` (US5-10); last active admin → 409 `last_admin` (US5-12); no DELETE route (US5-11); standard user and demoted admin get 403 `forbidden` (US4-6, US5-5). Also add the five `/api/users...` endpoints to the protected-endpoint list in `backend/tests/test_access_rules.py` (T041)
- [x] T045 [P] [US5] Extend `backend/tests/test_sessions.py`: admin email change, password set and deactivation each end the user's logins with `session_ended` (US5-6, US5-7, US5-8, FR-025); reactivation does not revive old tokens (US5-9); an admin setting their own password or email on `/api/users` ends their own current token (US5-13); name/type change does not end logins
- [x] T046 [P] [US5] Extend `backend/tests/test_login_blocking.py`: admin password set lifts the block (US1-6); email change clears the old email's row (US5-14); deactivation and reactivation leave the row unchanged

### Implementation for User Story 5

- [x] T047 [P] [US5] Add `UserCreate`, `UserUpdate` and `SetPassword` schemas to `backend/app/schemas/user.py` with data-model.md users.full_name, users.email, users.user_type validation and `validate_password` from T013
- [x] T048 [US5] Implement `backend/app/services/user_service.py`: `list_users`, `create_user`, `get_user`, `update_user` (raise data-model.md users.token_version once on email change and/or deactivation; delete the old email's login_attempts row; self-protection then last-admin count, no locking, research.md §14) and `set_password` (raise token_version, clear the email's login_attempts row) (spec FR-010 to FR-012, FR-025, FR-028)
- [x] T049 [US5] Implement `GET/POST /api/users`, `GET/PATCH /api/users/{id}`, `PUT /api/users/{id}/password` in `backend/app/routers/users.py`, all behind `require_user_admin`; no DELETE; include in `backend/app/main.py`
- [x] T050 [P] [US5] Implement `frontend/src/components/RequireAdmin.jsx`: uses the fresh user from `AuthContext` (T031) and shows "You do not have permission to do this." for non-administrators (US4-6, US5-5)
- [x] T051 [P] [US5] Implement `frontend/src/pages/UsersPage.jsx`: table of full name, email, type ("Administrator"/"Standard User"), status ("Active"/"Inactive"), link to edit, "New user" button; show `error.message` from any failed request (e.g. 403 after being demoted)
- [x] T052 [US5] Implement `frontend/src/pages/UserFormPage.jsx`: create (password typed twice, compared on screen), edit name/email/type, set password (typed twice), deactivate/reactivate; hide self-deactivate and self-demote; field errors via `FieldError`, and `error.message` from any failed request shown at the top (e.g. 403, 409 `email_taken`, `last_admin`); after changing one's own password or email, go to the login page
- [x] T053 [US5] Add `/users`, `/users/new`, `/users/:id` routes wrapped in `RequireAdmin` in `frontend/src/App.jsx`, and the `{label: "Users", path: "/users", adminOnly: true}` entry in `frontend/src/nav.js`

**Checkpoint**: tests T044–T046 pass; manual checks M5, M6.

---

## Phase 8: User Story 6 - Change own password (Priority: P3)

**Goal**: any logged-in user changes their own password after entering the current one, and stays
logged in.

**Independent Test**: change the password on "My Password", log out, log in with the new one.

### Tests for User Story 6

- [x] T054 [P] [US6] Write `backend/tests/test_own_password.py`: correct current password → 204 and the same token still works (US6-1, FR-016); wrong current password → 422 with field `current_password` "Current password is incorrect." (US6-2); too-short / over-72-byte new password refused (US6-3); afterwards only the new password logs in (US6-4). Also add `PUT /api/me/password` to the protected-endpoint list in `backend/tests/test_access_rules.py` (T041)

### Implementation for User Story 6

- [x] T055 [US6] Add `ChangeOwnPassword` to `backend/app/schemas/auth.py`, `change_own_password` (does not change data-model.md users.token_version) to `backend/app/services/auth_service.py`, and `PUT /api/me/password` to `backend/app/routers/me.py`
- [x] T056 [US6] Implement `frontend/src/pages/MyPasswordPage.jsx` (current password, new password twice, compared on screen, success message), add the `/my-password` route in `frontend/src/App.jsx` and the `{label: "My Password", path: "/my-password"}` entry in `frontend/src/nav.js`

**Checkpoint**: test T054 passes; manual check M7.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [x] T057 Run `uv run pytest` in `backend/` and fix any failure; confirm every row of the quickstart.md coverage table has a passing test or a manual check
- [x] T058 [P] Search `backend/app/` for any place a password or password hash could reach a log, error response or response body, and fix it (spec FR-015)
- [x] T059 [P] Review all screen wording in `frontend/src/` against spec FR-024 (own wording, no Salesforce names) and the exact messages in contracts/api.md
- [x] T060 [P] Update `README.md` with a short "Run locally" section that links to `specs/001-foundation/quickstart.md`
- [x] T061 Run the manual browser checks M1–M7 in `specs/001-foundation/quickstart.md` with the developer, including the timing notes (login under 10 seconds, SC-001; create a user under 1 minute, SC-002) and the first-time-user check (SC-006)
  - Note (2026-12-21): M1–M7 run by the developer, all passed, including SC-001 and SC-002 timings. SC-006 first-time-user check not done yet; to be done before the presentation.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none.
- **Foundational (Phase 2)**: needs Setup; blocks every story.
- **US1, US2, US3, US4**: each needs only Foundational.
- **US5**: needs Foundational; its frontend needs US1's `Layout`/`Header` (T033) and US3's `nav.js` (T036).
- **US6**: needs Foundational; its frontend needs T033 and T036; T055 edits files created in US1 (T027, T029, T030).
- **Polish (Phase 9)**: after the stories you decide to ship.

### Notes on cross-story checks

- The browser check for US1 needs a user: use US2's setup command (T035), or run US2 first.
- US3's sidebar shows "Users" and "My Password" only after US5 and US6 add them (by design: only sections that exist).
- US1-6 (admin password set lifts a block) and US4-6 (standard user refused on Users) are tested in US5's phase, because they need US5's endpoints.

### Within Each Story

- Tests and schemas first ([P]), then services, then routers, then frontend.
- `backend/app/main.py`, `frontend/src/App.jsx` and `frontend/src/nav.js` are edited by several stories: do those edits one at a time.

---

## Parallel Example: User Story 1

```text
# Tests together:
Task: "T024 Write backend/tests/test_login.py"
Task: "T025 Write backend/tests/test_login_blocking.py"
Task: "T026 Write backend/tests/test_sessions.py"

# Alongside them:
Task: "T027 Create schemas in backend/app/schemas/auth.py and backend/app/schemas/user.py"
Task: "T031 Implement frontend/src/components/RequireLogin.jsx"
```

## Parallel Example: User Story 5

```text
Task: "T044 Write backend/tests/test_users_admin.py"
Task: "T045 Extend backend/tests/test_sessions.py"
Task: "T046 Extend backend/tests/test_login_blocking.py"
Task: "T047 Add schemas to backend/app/schemas/user.py"
Task: "T050 Implement frontend/src/components/RequireAdmin.jsx"
Task: "T051 Implement frontend/src/pages/UsersPage.jsx"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 Setup, Phase 2 Foundational.
2. Phase 3 (US1) and Phase 4 (US2): login works with a real first administrator.
3. **Stop and validate**: tests pass; M1 and M2 in the browser.

### Incremental Delivery (the order to build in)

1. Setup + Foundational → backend and frontend start.
2. US1 + US2 → log in and log out (MVP).
3. US3 → header, sidebar, home page, 404.
4. US4 → health check and access-rule tests.
5. US5 → user management.
6. US6 → My Password.
7. Polish → full test run and manual checks M1–M7.

Each step leaves the app working (constitution principle I). If time runs out, US6 and then US5
can be left out; the app still works with the first administrator.

---

## Company style (added 2026-12-23, branch `001-review-fixes`)

- [x] T062 Change the app's look from green to our company's PowerPoint template in `frontend/src/styles.css` only: the colour variables and the font from research.md §16 (wine red `#A61C4B`, white page, dark grey text, Meiryo UI first, burnt orange `#B43A00` for errors, Delete and "Overdue"); every area on the page that used `--color-bg` uses `--color-subtle`; board columns `--color-column`; "Move to…" stage hover `--color-brand-soft-hover`; a 2 px wine red line under the page heading (`h1`) only; no other size, spacing or font size changes. Check the contrasts (research.md §16) and run `npm run build`; the developer runs quickstart M8

## Header with icons (added 2026-12-23, branch `001-review-fixes`)

- [x] T063 A cleaner header with icons, one row on a phone (research.md §17; spec US3-1 and FR-017 notes): new `frontend/src/components/Icons.jsx` with three self-drawn inline SVG line icons (menu, person, log out; 20–24 px, `stroke="currentColor"`, `aria-hidden="true"`, `focusable="false"`); `Header.jsx`: the menu button shows only the icon, "Hide menu" / "Show menu" as `aria-label` and `title`; Log out with icon and text, `aria-label` and `title` "Log out"; the full name after a person icon; `Sidebar.jsx`: the full name at the top of the menu, shown only on a phone, plain text; `styles.css`: header buttons without border, light hover, white focus ring, at least 40 × 40 px (44 × 44 px on a phone); on a phone (`767.98px`) one row (menu icon, app name, Log out icon at the right edge), the Log out text and the header's full name not displayed; exactly one full name displayed at each width; remove the old two-row header rules and comments; Layout's behaviour unchanged; no backend change, no new library. Run `npm run build`; the developer runs quickstart M9

---

## 001 review fixes (added 2026-12-23, branch `001-review-fixes`)

The five findings of the 001 review (PROJECT_CONTEXT.md section 6), research.md §18. Tests use
the `clock` fixture, never the PC's real time, and every test that replaces a session or a
dependency override puts it back in a `finally`, as `test_opportunity_concurrency.py` does. No
new library.

- [x] T064 (a) Login failures counted without lost updates (spec FR-003 note, Edge Cases; research.md §5, §18 (a)): new `backend/app/services/attempt_limits.py` with the shared window rules, the `INSERT ... ON DUPLICATE KEY UPDATE` that changes nothing (`sqlalchemy.dialects.mysql.insert`), the `SELECT ... FOR UPDATE` read with `populate_existing`, and the locked re-check; `AttemptWindowMixin` in `backend/app/models/base.py` used by `LoginAttempt`; `login_throttle.py` uses them; `auth_service.login` checks the block again with the lock after the password check, for a wrong and for a correct password (429 `login_blocked`, not counted). **Tests** in `backend/tests/test_login_blocking.py`: 8 wrong-password logins for the same new email at the same moment, all past the first block check before any failure is recorded (a barrier in the replaced `verify_password`, with a timeout) → exactly 5 × 401, 3 × 429, `failed_count` 5, no 500; a correct password whose email becomes blocked while it is checked → 429 and the row is kept. Proof: both tests fail with the old code
- [x] T065 (b) A limit on wrong current passwords on My Password (spec FR-016 note, US6-5, US6-6, Edge Cases; data-model.md password_change_attempts; contracts/api.md endpoint 4 and `password_change_blocked`; research.md §18 (b)): model `backend/app/models/password_change_attempt.py`, migration `backend/alembic/versions/0004_password_change_attempts.py` (with downgrade), `backend/app/services/password_change_throttle.py` on `attempt_limits.py`, `PASSWORD_CHANGE_BLOCKED_CODE` in `backend/app/errors.py`, `auth_service.change_own_password` (users row locked first), `user_service.set_password` clears the row. **Tests** in new `backend/tests/test_password_change_blocking.py`: the same two tests as T064 (8 at the same moment → 5 × 422, 3 × 429, count 5; blocked while checking → 429); 5 wrong then the correct one → 429 with the message, password unchanged, not checked; 4 do not block; fixed window; block end; tries during a block neither count nor extend it; separate from login in both directions; still logged in; cleared by a successful change and by an administrator; other users not affected; an invalid new password does not count. Change `test_wrong_current_password_does_not_count_as_a_failed_login` in `backend/tests/test_own_password.py` to the new rule (5 wrong tries, then the 6th is blocked, and still no `login_attempts` row)
- [x] T066 (c) The logout race (spec Edge Cases; research.md §15 note, §18 (c)): `frontend/src/api.js` handles a 401 only if the token the request was sent with is still stored (a request sent without a token as before); `frontend/src/auth.jsx` uses a `GET /api/me` answer (first load and `refreshUser`) only if the stored token is still the one it was sent with, and the first load still ends "Loading…"; `frontend/src/pages/LoginPage.jsx` goes to Home only when a token is stored. **Checks**: `npm run build`; the developer runs quickstart M10 (items 1, 6, 7, 8)
- [x] T067 (d) Settings at least 1 (spec FR-026 note; research.md §12 note, §18 (d); contracts/api.md setup command): `check_settings` in `backend/app/config.py` refuses `JWT_EXPIRE_MINUTES`, `LOGIN_MAX_FAILURES`, `LOGIN_WINDOW_MINUTES`, `LOGIN_BLOCK_MINUTES` below 1 with a `ConfigError` naming the setting. **Tests** in `backend/tests/test_config.py`: 0 and -1 refused and 1 accepted for each of the four; the server and the setup command refuse to start
- [x] T068 (e) Expired rows are deleted (spec FR-003 note; data-model.md; research.md §5, §18 (e)): `attempt_limits.delete_expired` after a counted and committed failure (login and My Password), in its own transaction: at most 100 keys per table read without a lock, then deleted by key with the expiry condition repeated; on failure roll back, log without emails, give the normal answer. **Tests** in new `backend/tests/test_attempt_cleanup.py`: expired rows deleted in both tables (also exactly at the window end and the block end), rows in their window or in a block kept, at most 100 per table each time, also after a My Password failure; a failing cleanup changes neither the answer nor the count, and its log has no email
  - Note (2026-12-23): code and tests of T064–T068 done: full suite 1161 passed, `alembic current` = `0004 (head)`, `alembic check` finds no differences, frontend builds. The two T064 tests were shown to fail with the old code. The developer ran the browser checks quickstart M10 (items 1–8): all passed (Dec 23), so T066 is done too.
- [x] T069 Findings of the independent review (`/code-review high`, `/security-review`; spec FR-016 note and Edge Cases; research.md §15 note, §18 (b) lock order, (c) note, (f); contracts/api.md endpoints 2 and 4, `session_ended`). No new library, no migration. (1) `auth_service.change_own_password`: for a correct current password lock the `users` row first, then compare and re-check, and make the new hash only after that, inside the lock; (2) remember the checked `password_hash` and `token_version`, read the locked row fresh (`FOR UPDATE`, `populate_existing`): `token_version` changed or inactive → 401 `session_ended`, only `password_hash` changed → 422 `current_password`, not counted; nothing saved in both cases; (3) `user_service.set_password`: hash first, then clear `login_attempts`, flush `users`, clear `password_change_attempts`; (4) `frontend/src/auth.jsx` `refreshUser` asks again with the new token when the stored token changed while it waited, returns `null` when no token is stored any more, throws as before otherwise; (5) `frontend/src/api.js` handles a 401 only if `getToken() === token`, also for a request sent without a token; (6) `LoginRequest` refuses an email longer than 254 characters after `normalize_email` with 422 on `email` (the same message as a too long email). **Tests**: `test_password_change_blocking.py`: blocked while the correct password is checked → `hash_password` not called; an administrator sets a password, changes the email or deactivates the user while the correct current password is checked → 401 `session_ended`, the administrator's password still works; the user changes it in another window meanwhile → 422, not counted; `test_users_admin.py`: the order of the SQL statements in endpoint 9 and in an email change (statements recorded with an engine event); `test_login.py`: 254 × "İ" as the login email → 422 on `email`, not counted; `test_own_password.py`: every test that counts a wrong try or a failed login uses the `clock` fixture (F8); `test_attempt_cleanup.py`: a row that gets a new failure between the read of the keys and the `DELETE` is kept (shown to fail without the repeated expiry condition). Checks: full suite, `alembic current` (0004) and `alembic check`, `npm run build`, `permissions.py` unchanged; the developer runs quickstart M11

## Fixes found by the reviews of 009 part 1 (added 2026-12-28, branch `009-activities`)

Decided by the developer (2026-12-28). No new library, no migration, no new setting.

- [x] T070 A login in another tab (spec Edge Cases; research.md §18 (g)): in `frontend/src/auth.jsx` one listener for the browser's `storage` event, with its cleanup; when the token key changed to a different, non-empty token, `window.location.reload()`; a removed token does nothing. `frontend/src/api.js` only exports the name of the key. The check in `frontend/src/useDelayedDelete.js` stays. **Checks**: `npm run build`; the developer runs quickstart M12 and a short M10 and M11 (passed, developer, 2026-12-28)
- [x] T071 Half of a character pair (spec Edge Cases; research.md §18 (h)): `saveable_text` of `backend/app/schemas/fields.py` for the full name in `backend/app/schemas/user.py`, and for the login password and the current password in `backend/app/schemas/auth.py` → 422 next to the field, not counted. **Tests** in `backend/tests/test_unsaveable_text.py` (login, Users, My Password), shown to fail with the old code

## Icons, logo and shorter hints (added 2026-12-28, branch `001-icons-logo`)

Decided by the developer (2026-12-28), research.md §19; spec notes at FR-017 and FR-024. Frontend only:
no backend change, no migration, no new setting. One new library, lucide-react (reason: research.md §19 (a)).

- [x] T072 The library and `Icons.jsx` (research.md §19 (a), (d)): add `lucide-react` with npm in `frontend/` (`package.json`, `package-lock.json`; never `--force` or `--legacy-peer-deps`). `frontend/src/components/Icons.jsx` is the only file that imports it, each icon by name; it exports our own names, each with `aria-hidden="true"`, `focusable="false"`, class `icon` and a default size. The three icons drawn by us (menu, person, log out) are replaced; `Header.jsx` keeps its behaviour, names, tooltips and sizes
- [x] T073 Icons on the screens (research.md §19 (b), (d); depends on T072): the menu (`nav.js`, `Sidebar.jsx`); the buttons New ..., Log activity, Edit, Delete, every save button, Search; the types in the list of Activities; the section headings of the record pages and the Convert page; the empty lists. The style rules in `styles.css`: `.btn` keeps its display value, no button gets taller, nothing is wider than the screen at 375, 768 and 1280 px. No ref, `data-button`, `tabIndex`, aria attribute, handler or order of elements changes
- [x] T074 The logo "Rising steps" (research.md §19 (c)): new `frontend/src/components/Logo.jsx` with a normal and a reversed version, `aria-hidden`; reversed, 28 px, before the app name in `Header.jsx`; normal, 48 px, on `LoginPage.jsx`; `frontend/public/favicon.svg`, linked in `frontend/index.html`
- [x] T075 Shorter hints (research.md §19 (e)): `AccountFormPage.jsx`, `MyPasswordPage.jsx`, `UserFormPage.jsx`; the empty lists of `AccountsPage.jsx`, `ContactsPage.jsx`, `OpportunitiesPage.jsx` and `LeadsPage.jsx` without the sentence 'Use "New ..." ...'
- [x] T076 Two older problems, CSS only, `frontend/src/styles.css` (2026-12-28, developer): (a) the line under the page heading was missing in the built version (research.md §16): `h1` and `.page-header:has(> h1)` become two separate rules with the same look; (b) the board made the page scroll sideways at 768 px (003 research.md §16 (e)): `.board-box` gets `position: relative`. **Checks**: `npm run build`; every `:has(` rule of `styles.css` is in the built CSS file; the developer runs quickstart M13 (11, 12)

**Checks**: `npm run build`, the size of the JavaScript file before and after, `git diff main -- backend` empty; the
developer runs quickstart M13.

*Note (2026-12-28):* the code of T072 to T075 is done. The frontend builds; the JavaScript file is 382.03 kB
(before: 372.73 kB), compressed 110.92 kB (107.24 kB). The new and the old build were compared in a browser with
invented data at 375, 768 and 1280 px: no button, heading or header is taller, and the names and the order of
everything that can get the focus are the same. **M13**: items 1 to 10 passed (developer, 2026-12-28), except the board at 768 px in item 9 (T076).

*Note (2026-12-28, T076):* the code is done. The frontend builds, and all three `:has(` rules of `styles.css` are in
the built CSS file. Checked in a browser with invented data in the built version at 375, 768 and 1280 px: one line
under the page heading, none at the `h2` sections; the page does not scroll sideways on the board (before: 1006 px
wide at 768 px). M13 items 11 and 12 passed (developer, 2026-12-28).

## Notes

- [P] tasks = different files, no dependencies on unfinished tasks
- [Story] label maps each task to a user story in spec.md
- Commit only when the developer says so (CLAUDE.md)
- Stop at any checkpoint to check the story on its own
