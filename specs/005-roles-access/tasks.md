---

description: "Task list for 005 Roles and Access"
---

# Tasks: Roles and Access

**Input**: `specs/005-roles-access/`: [spec.md](./spec.md), [plan.md](./plan.md), [research.md](./research.md),
[data-model.md](./data-model.md), [contracts/api.md](./contracts/api.md), [quickstart.md](./quickstart.md)

**Tests**: required (constitution V), written in the same phase as the code they test.

**Organization**: the 8 build phases of plan.md in the same order, then the final phase. "§" = a section of
research.md. A number alone (13, 44) = an endpoint of the contracts. M1 to M9 = checks of quickstart.md section 5.

**Format**: `- [ ] ID [P?] [Story] Description`. **[P]** = the files do not overlap with other open tasks. **(developer)** =
done by the developer, not by the chat. The final phase has no story labels.

## Rules

**Chats and stops**

- **One safe stop = one VS Code chat.** Stops: 1a, 1b, 2a, 2b, 2c, 2d, 3, 4a, 4b, 5, 6, 7a, 7b, 8, then the final phase.
- At the start: read `PROJECT_CONTEXT.md`, `CLAUDE.md`, `.specify/memory/constitution.md`, `REVIEW.md`, "Rules" and the
  present phase of this file, and the sections of the 005 documents that the prompt names. If something is unclear, read
  more. Check `git branch --show-current` = `005-roles-access`. Never read `backend/.env`.
- **At every stop** (PowerShell 5.1, one command per line), then the report, then stop:

  ```powershell
  cd backend
  uv run alembic current
  uv run pytest
  cd ..\frontend
  npm run build
  ```

  Expected: `0006` at stop 1a, `0007 (head)` from stop 1b on.
- **No commit, push or merge without the developer.** The finished stop is committed at the start of the next chat, when the
  prompt says so.
- Status: the 005 row in `PROJECT_CONTEXT.md` (at most 600 characters, no phases or findings); details of a finished phase at
  the end of `PROJECT_HISTORY.md`.

**Old tests (SC-012, §9)**

- The report of each stop lists **every changed old test with its reason**, one of the five: (1) the replaced user type; (2)
  the old rule "every active user may do everything"; (3) the new text of a refused owner; (4) the new fields in the answers;
  (5) *(2026-12-28, developer)* only `test_create_answers_an_error_from_the_flush_as_one_from_the_commit` in `test_contacts.py`
  and `test_opportunities.py`, in stop 2d: it may replace the function that builds the answer; cases and results stay.
- No expected result becomes less strict. No test is deleted. A test that fails for any other reason: stop and ask.

**Merging and cutting**

- Phases 2, 3 and 4 are merged only together. Nothing is merged before the final phase.
- Cutting a phase needs the developer's decision and a dated note in the spec. **Decision points**: before phase 6 (cut
  second), before stop 7b, the locked forms (cut third), before phase 8 (**cut first**).

**Code**

- Rules about records only in `backend/app/permissions.py`, always called through the module (`permissions.can`, ...). No role
  name in a screen or in another service (FR-047); the user rules of data-model.md are in `user_service.py`.
- Order of checks: contracts/api.md. Answers are built after the flush and before the commit (§3).
- A new endpoint goes into `PROTECTED_ENDPOINTS` (`backend/tests/test_access_rules.py`) and `USER_ENDPOINTS`
  (`backend/tests/test_users_admin.py`) in the task that adds it.
- Dated notes in older documents (§11) are written in the phase that makes them true, never earlier.
- SQLAlchemy only, no new library, no new setting. Texts exactly as in data-model.md "Messages" (FR-048).

**Lock proof: a test about locks must be able to fail**

- Each task marked **Lock proof** names what is taken out of the code for one run. The named tests must then fail. Put it
  back; they pass. Report both results. The change is never committed.
- Tests about locks use the pattern of `backend/tests/test_activity_concurrency.py`, with its clean-up (003 research §9).

---

## Phase 1: Roles and managers (US1)

**Goal**: role and manager replace the user type. Every active user still has all rights on records.

**Independent test**: User Story 1, "Independent Test".

### 1a. Backend, migration file, setup command, old tests

- [X] T001 [US1] **(developer)** Stop your backend (`uvicorn`) **before any code changes**, and keep it stopped until T018 is done: the new code does not work with the old table, and `--reload` would load it at once
- [X] T002 [US1] `backend/app/models/user.py`: `ROLES` with its four constants, data-model.md `users.role` and `users.manager_id`, relationship `manager`, no `user_type`. New `backend/app/models/app_lock.py`: data-model.md `app_locks.name`. Export both in `backend/app/models/__init__.py` (FR-001, FR-006, §1, §4)
- [X] T003 [US1] New `backend/alembic/versions/0007_roles.py` (`down_revision` 0006): the steps of data-model.md "Migration 0007" in that order, and the downgrade. **Only written, not run**: no alembic `upgrade` in this chat (FR-009, §1)
- [X] T004 [US1] `backend/app/permissions.py`: `can_manage_users` by role; `allowed` for the logged-in user, made only with `can_manage_users` and `can(create)`. `backend/app/errors.py`: `manager_has_team` (FR-004, FR-027, §6; contracts "Errors")
- [X] T005 [US1] `backend/app/schemas/user.py` and `backend/app/schemas/auth.py`: `role`, `manager`, `manager_id` and the answer of 54; the logged-in user with `allowed` in `backend/app/routers/auth.py` (2) and `backend/app/routers/me.py` (3) (contracts "Changed objects"; US1-10). The manager is loaded together with the list (5), without an extra query for each user
- [X] T006 [US1] New `backend/app/services/user_lock.py`: the one lock, and the row made again when it is missing (FR-012, §4)
- [X] T007 [US1] `backend/app/services/user_service.py`, 6 and 8: the steps of §4 **with its trap in step 2**; all rules in the order of data-model.md "Rules when a user is saved", without rule 8 (seats); the manager choice for 54. An email used twice at the same moment now already fails at the flush: `409 email_taken` there and at the commit. No function name with "delete" or "remove" (an old test checks this) (FR-005 to FR-009, FR-011, FR-012)
- [X] T008 [US1] `409 try_again` for 6, 8 and 9 in `backend/app/services/user_service.py` and for 4 in `backend/app/services/auth_service.py`, each around the whole action (FR-049, §4 "Safety net")
- [X] T009 [US1] `backend/app/routers/users.py`: 54, declared before `/users/{id}`, with both endpoint lists of the tests (US1-4, US1-20, FR-029)
- [X] T010 [US1] `backend/app/seed.py`: the first user is an Administrator (FR-010, US1-3)
- [X] T011 [US1] `backend/tests/conftest.py`: `make_user(role=..., manager=...)`, default **Administrator**; the `db` fixture empties `manager_id` first (§1, §9)
- [X] T012 [US1] The 12 test files of §9, group "user type → role". `test_standard_user_is_refused` becomes one test for each of the three other roles. Tests about user management name the role of every user. Where a request makes someone a Sales Rep, it also sends a correct manager. **In a test that creates, reactivates or changes the role of a user through the service or a request, the same limit as in T013**: at most 4 active users with Administrator, CEO or Sales Manager and 5 active Sales Reps, so phase 8 does not change it (SC-012, §9)
- [X] T013 [P] [US1] New `backend/tests/test_user_roles.py`: US1-2, 1-4 to 1-14, 1-17, 1-19, 1-20; the order when several rules are broken; fields sent together; `/me` and login with `allowed`; no user request works for the three other roles, also about themselves. **At most 4 active users with Administrator, CEO or Sales Manager and 5 active Sales Reps in one test**, so phase 8 does not change it (FR-001, FR-004 to FR-009, FR-011, SC-005)
- [X] T014 [P] [US1] New `backend/tests/test_user_concurrency.py`: US1-15, US1-16 (`at_once`, repeated); an email change and a login; a create during a waiting user change is answered at once; a second session holds the lock and saves a change, and the waiting request sees it; 1213 and 1205 raised once for 4, 6, 8 and 9 → `409 try_again`, nothing saved, another number stays 500. **Lock proof**, two runs: without the `FOR UPDATE` in `user_lock.py`; without the `db.rollback()` of step 2 (FR-012, FR-049, SC-008, §4)

**Stop 1a.** pytest uses only the test database.
**Not usable in the browser after 1a**: the whole app. The backend must stay stopped, because the development database still has
the old table. The code can be reviewed and committed.

### The migration, in this order (in the chat of 1b, before its code)

- [X] T015 [US1] **STOP (developer)**: make the backup and write down the numbers ([quickstart section 1](./quickstart.md#1-back-up-the-development-database-first)). **Nobody runs `alembic upgrade head` on the development database before the developer says that the backup is there and that its last line says "Dump completed"**
- [X] T016 [US1] Only after that sentence: in `backend/`, `uv run alembic upgrade head`. Then wait: **(developer)** "Check the update" of [quickstart section 2](./quickstart.md#2-setup-and-tests), **only the numbers** (the SQL part), compared with those of T015. The backend is still stopped, so the login comes after T018 (US1-1, SC-004)
- [X] T017 [US1] `uv run alembic downgrade 0006`. Then wait: **(developer)** the numbers of quickstart section 1 are the same as in T015
- [X] T018 [US1] `uv run alembic upgrade head` again, `uv run alembic current` = `0007 (head)`, `uv run alembic check` = no differences; **(developer)** the numbers of "Check the update" once more. If a step stops in the middle or a number differs: change nothing more, tell the developer, restore the backup (quickstart section 1). Only when all numbers are right: **(developer)** start the backend again, then log in with an old administrator and an old standard user (US1-1, SC-004)

**Between T018 and the end of 1b**: login, records and "My Password" work. "Users" is missing in the menu and `/users` is refused
for **everyone**, because the old screens still ask for the user type.

### 1b. Menu, Users page, user form

- [X] T019 [US1] `frontend/src/nav.js`, `frontend/src/components/Sidebar.jsx`, `frontend/src/components/RequireAdmin.jsx`: only `user.allowed.manage_users` (FR-004, FR-027, §8)
- [X] T020 [US1] `frontend/src/pages/UsersPage.jsx`: role and manager, "No manager"; `frontend/src/userLabels.js` without user types; `frontend/src/styles.css` where needed (FR-009, FR-029, FR-031)
- [X] T021 [US1] `frontend/src/pages/UserFormPage.jsx`: role and manager from 54, no role chosen in advance, the manager only where `needs_manager`, "There is no active Sales Manager yet. ..."; `manager_id` errors at the field; Deactivate and Reactivate send only `is_active` (US1-4 to US1-9, US1-20, FR-029, §8 "User form")
- [X] T022 [P] [US1] Dated notes, phase 1 of §11: `specs/001-foundation/data-model.md`, `contracts/api.md` (User, 6, 8, 403 row, `manager_has_team`, `try_again` for 4, 6, 8, 9), `research.md` §7 and §14, `quickstart.md` M4 to M6

**Stop 1b, end of phase 1.**

- [X] T023 [US1] **(developer)** Make the try-out users and their records ([quickstart section 3](./quickstart.md#3-try-out-users)), all five steps. Not before T018: a downgrade would lose their roles and managers

**Browser checks (developer)**: restart the backend and press Ctrl+F5.
1. As an old administrator and as an old standard user: login works, all records are there (section 2).
2. M1 as Aiko, at 375, 768 and 1280 px.
3. M1, last part, as Ken, Mari and Sato at 1280 px: no "Users", `/users` by address refused; Sato loses the role Administrator on
   the Users page.
4. As Ken: every record can still be opened, edited and deleted (nothing has changed yet).

---

## Phase 2: Who sees and does what (US2, US3), backend

**Goal**: the table of rights decides everything; every change is checked again with fresh data; nobody waits for a hidden
record. **The rule for a new owner does not change in this phase**: 21 and `owners.py` keep "every active user" (plan, Build order).

**Independent test**: User Stories 2 and 3, "Independent Test", with direct requests.

2b and 2c may be joined when 2b was small; the developer decides this in the prompt.

### 2a. Table of rights, `can`, `visible_records`, `allowed`

- [X] T024 [US2] `backend/app/permissions.py`: the table of §2 with `change_owner`; `can` and `visible_records` from it; `allowed(user, kind, record)`; `ValueError` for an unknown kind. The kind `"user"` keeps the old rule. The Activity rules do not change, and `change_owner` for an Activity is an unknown action (`ValueError`) (FR-002, FR-003, FR-013 to FR-016, FR-047, §2)
- [X] T025 [US3] `allowed` in every answer of contracts "Changed objects": `backend/app/schemas/account.py`, `contact.py`, `lead.py`, `opportunity.py`, `activity.py`; `backend/app/services/account_service.py` (new `to_out`, today the rows are sent directly) with `backend/app/routers/accounts.py`, `contact_service.py`, `lead_service.py`, `opportunity_service.py`, `board_service.py` (the cards), `activity_service.py`. No extra query for each row (FR-027, §6)
- [X] T026 [US3] Old tests: `backend/tests/test_permissions.py` (reason 2) and the 7 files of §9, group "answers compared as a whole", and `test_opportunities.py`, as far as `allowed` changes them (reason 4; `owner.is_active` follows in T050). In `test_contacts.py` and `test_opportunities.py`, `test_create_answers_an_error_from_the_flush_as_one_from_the_commit` makes its user by hand: it gets the role Administrator (reason 1) (SC-012)
- [X] T027 [US2] New `backend/tests/test_role_matrix.py`, part 1: `can(read)` = `visible_records` for every role, kind and kind of owner of §2, also for Activities and an inactive user; the rights `read` and `edit` are the same for an Account and an Opportunity (§2, needed for the rows of an Activity); then US2-1 to US2-7, US2-9 to US2-12 with direct requests: lists, search, board, totals, choices; hidden = unknown id (FR-013 to FR-016, SC-001 to SC-003)
- [X] T028 [US3] `backend/tests/test_role_matrix.py`, part 2: every cell of the table of User Story 3 with direct requests, for each role and kind; US3-1 to US3-8 with the order of the answers; Sato's own record; nothing changes after a refusal (FR-002, FR-003, SC-001)
- [X] T029 [US2] `backend/tests/test_role_matrix.py`, part 3: the next request after a changed role, manager or owner (FR-005, SC-005); Edge Cases "Special users" and "Links between records"; exceptions 2 to 5 of FR-017; US2-8 and a hidden `account_id` in 18 (FR-018); names of people (FR-019)
- [X] T030 [P] [US3] New `backend/tests/test_allowed.py`, first part: each list, the board and 46 need the same number of queries with 3 and with 30 records of several owners (§6)

**Stop 2a. Not yet correct**: after a lock the old owner data may be used; 13, 14, 18 and 19 do not lock; a request about a hidden
Opportunity or Lead can wait. All tables already give the right answer when nobody saves at the same moment.

### 2b. The helper, for Accounts and Contacts

- [X] T031 [US8] New `backend/app/services/record_access.py`: `find` and `get_locked`, steps 2 to 5 of §5, with the fresh owner of §3 (step 1, the size of the id, is T069) (FR-035, FR-036)
- [X] T032 [US8] 13 and 14 in `backend/app/services/account_service.py` and `backend/app/routers/accounts.py`: `get_locked` through the helper; answer before the commit; `try_again` for 13. The refusal because of Opportunities stays (FR-035, FR-036, FR-049)
- [X] T033 [US8] The same for 18 and 19 in `backend/app/services/contact_service.py` and `backend/app/routers/contacts.py`. "Choose an Account from the list." for an Account deleted in between now comes from the flush; `_commit` keeps its name, arguments and behaviour, because old tests call it directly (FR-018, FR-035, FR-036, FR-049)
- [X] T034 [US8] New `backend/tests/test_hidden_no_wait.py`, first part, for 13, 14, 18, 19: (a) **older snapshot** (§3 "Tests"): the record gets another owner, the owner changes team, the owner becomes CEO → 404, nothing saved; (b) another session holds a hidden record → the answer for an unknown id in less than 1 second, and a visible record does wait. **Lock proof**, three runs of the helper: without `FOR UPDATE` and `populate_existing`; without the fresh read of the owner; without the first read without a lock (US8-1, US8-2, SC-009)

**Stop 2b. Not yet correct**: Opportunities, Leads, Convert and Activities still use the old reads (as after 2a).

### 2c. Opportunities and Leads

- [X] T035 [US8] 27 to 32: `get_locked` of `backend/app/services/opportunity_service.py` keeps its name and arguments and calls the helper; `backend/app/services/opportunity_stages.py` and `backend/app/routers/opportunities.py`: answer before the commit, `try_again`. `_commit` stays as in T033 (FR-036, FR-049, §3, §5)
- [X] T036 [US8] 38 to 41: the same in `backend/app/services/lead_service.py`, `backend/app/services/lead_stages.py` and `backend/app/routers/leads.py` (FR-036, FR-049, §3, §5)
- [X] T037 [US8] `backend/tests/test_hidden_no_wait.py`: (a) and (b) of T034 for 27 to 32 and 38 to 41. The files `test_opportunity_concurrency.py` and `test_lead_concurrency.py` pass **unchanged**; if one fails: stop and ask (SC-012) (US8-1, US8-2, SC-009)

**Stop 2c. Not yet correct**: Convert can wait for a hidden Account or Contact; a CEO who logs an Activity can wait; the
creates can still answer 500 after 1213 or 1205. *(Corrected 2026-12-28: Convert does not wait for a hidden Lead any more,
because `lead_service.get_locked` uses the helper since 2c.)*

### 2d. Convert, Activities, creates, and the tests of all saves

- [X] T038 [US8] `backend/app/services/lead_convert.py` and `backend/app/routers/leads.py`: the Lead through the helper, still called as `lead_service.get_locked(...)`, because old tests replace this function; the chosen Account and Contact first without a lock, only after the Lead's checks, still both refused together (422); answer before the commit; `convert_try_again` stays (FR-036, §4 "The record locks of each action", §5)
- [X] T039 [US8] `backend/app/services/activity_service.py`, 47 to 50: the right before the first lock and again after it (FR-037, US8-3, §5)
- [X] T040 [US8] The creates 11, 16, 24, 36 in `account_service.py`, `contact_service.py`, `opportunity_service.py`, `lead_service.py` (`backend/app/services/`) and their routers: answer before the commit, `try_again` around the whole action (FR-049, §3)
- [X] T041 [US8] `backend/tests/test_hidden_no_wait.py`: (a) of T034 for Convert and one Activity change; (b) for the Lead, Account and Contact of 44 and for 47 to 50; Sato is refused at once while someone saves the Account (US8-1 to US8-3, SC-009)
- [X] T042 [US8] `backend/tests/test_hidden_no_wait.py`: **14 against 18 and 14 against 27**, each with the new and the old Account, with the allowed answers and "never half saved" of §4 "Tests of the pairs". **Lock proof**: without the answer for an Account deleted in between (`_account_gone_or_raise`) the runs where the delete is first give a 500. Report how often each side was first; if one never was, start that order on purpose with a held lock
- [X] T043 [US8] `backend/tests/test_hidden_no_wait.py`: 1213 and 1205 raised once, at the flush and at the commit, for **every save**: 11, 13, 16, 18, 19, 24, 27, 29 to 32, 36, 38 to 41 → `409 try_again`, nothing saved; another number stays 500. This test, not T042, proves the safety net, because a real deadlock cannot be forced (FR-049, §4) *(2026-12-28: one can, 14 against 18 with the old Account; T042 has a test for it, §4)*
- [X] T044 [P] [US2] Dated notes, phase 2 of §11: `specs/001-foundation/contracts/api.md` (`try_again` for all saves); `specs/002-accounts-contacts/contracts/api.md`; `specs/003-opportunities/contracts/api.md`, `research.md` §1 and §9, `data-model.md`; `specs/004-leads/contracts/api.md`, `research.md` §4 and §5, `data-model.md`; `specs/009-activities/research.md` §3, `contracts/api.md`. Only the sentences about rights, locks and `try_again`, not the owner texts

**Stop 2d, end of phase 2. Not yet correct**: the new owner (phase 3), the buttons (phase 4), a Lead of a CEO (phase 5), ids that
are too large (phase 7). A Sales Rep can still give a record to anyone.

**Browser checks (developer)**: restart the backend and press Ctrl+F5.
**Buttons that still show although they are refused**: for Sato every "New ...", Edit, Delete, "Move to" and dragging, Won, Lost,
Reopen, Not a fit, Convert, "Log activity", Done and Not done; for Ken "Delete" on an Account and an
Opportunity. This stays so until phase 4.
1. M2 as Ken, Mari, Sato and Aiko, at 1280 px; the lists and the board also at 375 px.
2. As Sato: "Edit" on any record and save → "You do not have permission to do this."
3. As Ken: "Delete" on "Ken Account" → refused after the 5 seconds; delete a new Lead of Ken → works.

---

## Phase 3: The new owner (US4)

**Goal**: the choice and the check of a new owner follow one rule, and the forms show it.

**Independent test**: User Story 4, "Independent Test".

- [X] T045 [US4] `backend/app/permissions.py`: `visible_records(user, "user", ...)` with the conditions of §3 "The rule for the new owner", **never a subquery on `users`**. 21 in `backend/app/routers/choices.py` uses it unchanged; only its text is corrected (FR-020 to FR-023, §2, §7)
- [X] T046 [US4] `backend/app/services/owners.py`: **two small functions** for all four kinds, and the new text. (1) **The right to change the owner**: steps 2 and 3 of §3, 403, called before the state rules. (2) **The new owner**: steps 2 and 4 of §3, 422 "Choose an owner from the list.", called together with the other field rules, so all field errors come in one answer. Each service calls both, at these two places (contracts "Order of checks", 5 to 7; §7) (FR-020, FR-023, FR-024)
- [X] T047 [US4] 13, 18, 27 and 38 use it: `account_service.py`, `contact_service.py`, `opportunity_service.py`, `lead_service.py` in `backend/app/services/` (US4-1 to US4-7)
- [X] T048 [US4] `owner.is_active` in the four full objects: `backend/app/schemas/choices.py` (the object that `schemas/activity.py` has today), `account.py`, `contact.py`, `lead.py`, `opportunity.py` in `backend/app/schemas/`, and their services. Summaries, choices and matches stay as they are (FR-024, §6)
- [X] T049 [US4] `frontend/src/components/OwnerSelect.jsx`: text or choice by `allowed.change_owner`, "(inactive)" only from the server. `AccountFormPage.jsx` and `ContactFormPage.jsx` use it instead of their copies; `LeadFormPage.jsx` and `OpportunityFormPage.jsx` pass the new values (all in `frontend/src/pages/`). No owner field for a new record (FR-020 to FR-025, §7)
- [X] T050 [US4] Old tests: the 5 files of §9, group "new text for a refused owner" (reason 3), and whole answers with `owner.is_active` (reason 4) (SC-012)
- [X] T051 [P] [US4] New `backend/tests/test_new_owner.py`: US4-1 to US4-8 for each role, each kind of owner and each kind of record; the choice 21 = what the server accepts; the saver still sees the record; the 403 comes before 409 and 422 (FR-020 to FR-025, SC-006)
- [X] T052 [US4] `backend/tests/test_new_owner.py`, "Tests for the new owner" of §3: **older snapshot** (the new owner is deactivated, gets another manager, becomes CEO) for Mari and Aiko and all four kinds → 422, owner unchanged; another session holds the row of a user outside the choice → 422 in less than 1 second. **Lock proof**, two runs of `owners.py`: the second read without the lock; without the first read
- [X] T053 [P] [US4] Dated notes, phase 3 of §11: `specs/002-accounts-contacts/contracts/api.md` (21, owner text), `research.md` §1, §2, §9, `data-model.md`; `specs/003-opportunities/contracts/api.md`, `research.md` §1, `data-model.md`; `specs/004-leads/contracts/api.md`, `data-model.md`: only the owner choice and the owner text

**Stop 3, end of phase 3.**

**Browser checks (developer)**: restart the backend and press Ctrl+F5. The buttons listed at the end of phase 2 **still show**
although they are refused.
1. M3 as Ken, Mari and Aiko, at 375, 768 and 1280 px, one record of each kind.
2. As Sato by address: the form of "Sato Account" still opens, with the owner as text; saving is refused.

---

## Phase 4: Screens (US5)

**Goal**: nobody sees a button that would only be refused. **First point at which 005 could be merged**, after the final phase.

**Independent test**: User Story 5, "Independent Test".

### 4a. Buttons

- [X] T054 [US5] "New ..." by `user.allowed.create` in `frontend/src/pages/`: `LeadsPage.jsx`, `AccountsPage.jsx`, `ContactsPage.jsx`, `OpportunitiesPage.jsx`, `OpportunityBoardPage.jsx`, the sections of `AccountDetailPage.jsx`, and "New Account" in `OpportunityFormPage.jsx` (FR-026, §8 table)
- [X] T055 [US5] The buttons of the four record pages by `record.allowed`, together with the state: `LeadDetailPage.jsx`, `AccountDetailPage.jsx`, `ContactDetailPage.jsx`, `OpportunityDetailPage.jsx` in `frontend/src/pages/`. After a 403 the Account and Contact pages also load the record again (US5-1 to US5-4, US5-8, US5-9, FR-026, §8)
- [X] T056 [US5] `frontend/src/components/MoveToMenu.jsx` and dragging in `frontend/src/pages/OpportunityBoardPage.jsx` by `card.allowed.edit`; `frontend/src/components/ActivitiesSection.jsx`: "Log activity" by the **page's** record, the other buttons by `activity.allowed` (US5-3, FR-026, §8)
- [X] T057 [P] [US5] `backend/tests/test_allowed.py`: for each role and kind of owner, every value of `allowed` is the same as what the server then accepts or refuses; `allowed` does not depend on the state (US5-1 to US5-4, US5-8, US5-9, FR-027, SC-007)

**Stop 4a. Consistent**: every shown button works. **Not yet correct**: a form or Convert page opened by address shows a form
that is refused at the save; a Contact with a hidden Account looks as if it had none; the questions for Lost, Not a fit and Reopen
close after `try_again`.

### 4b. No permission, "Account not available", questions that stay open

- [X] T058 [US5] New `frontend/src/components/NoPermission.jsx`, used by `RequireAdmin.jsx`, the four form pages and `LeadConvertPage.jsx`; a hidden record gives "not found" first (US5-5 to US5-7, FR-028, §8)
- [X] T059 [US2] `account_hidden` in `backend/app/schemas/contact.py` and `backend/app/services/contact_service.py`. Tests in `backend/tests/test_allowed.py`: in 15 to 18; **not** in the matches of the duplicate warning, 42 and 43. Whole answers in `backend/tests/test_contacts.py` (reason 4) (US2-7, FR-017 no. 6, §6)
- [X] T060 [US2] "Account not available" in `ContactDetailPage.jsx`, `ContactsPage.jsx` and as the chosen entry in `ContactFormPage.jsx` (`frontend/src/pages/`); what the form sends for the Account: see the note (US2-7, US2-8, FR-018)
  - *(2026-12-28, developer)* **Corrected**: this task said "`account_id` is sent only when changed". That was against the Edge Case "The Account of Ken's Contact becomes hidden ... while Ken has the Contact's form open" and 002 US2-6; the spec wins. "Account not available" still chosen: `account_id` is not sent, so the link stays. Another Account: its id. "No Account" after a visible or a hidden Account: `null`. Unchanged and visible when the form was opened: its id, as today, so a deleted or newly hidden Account is refused next to the field. No Account before and after: not sent, as today
- [X] T061 [US5] `frontend/src/components/ActionDialog.jsx`: stays open after the code `try_again`, with the message at its top and everything typed; every other 409 still closes it. Check the other rows of the table of §8, "A save that is refused with `try_again`", by reading (FR-049)
- [X] T062 [P] [US5] Dated notes, phase 4 of §11: `specs/002-accounts-contacts/research.md` and `data-model.md` (null for a hidden Account); `specs/003-opportunities/research.md` §14 and `contracts/api.md` Errors (a question stays open after `try_again`)

**Stop 4b, end of phase 4.**

**Browser checks (developer)**: restart the backend and press Ctrl+F5.
1. M4, buttons, as Ken, Mari, Sato and Aiko, at 375, 768 and 1280 px.
2. M4, by address: as Sato the four "new" pages, a form, the Convert page; as Ken a hidden form and Convert page.
3. M4, "Ken Contact" and "Ken Account" given to Yui, as Ken and Mari, at 1280 px.
4. M4, "A save that must be tried again", as Ken and Aiko, at one width. End with `ROLLBACK;`.
5. M4, "Rights that change on an open page", as Sato and Aiko, at 1280 px.

---

## Phase 5: Convert and duplicates (US6)

**Goal**: a Lead of a CEO is converted like one of an inactive owner; the rest is proved with real roles.

**Independent test**: User Story 6, "Independent Test".

- [X] T063 [US6] `backend/app/services/lead_convert.py`: the new records belong to the converting user when the Lead's fresh owner is inactive or a CEO. The question goes to `permissions.py` ("may this owner create?"), no role name in this file (FR-032, FR-047, US6-5)
- [X] T064 [P] [US6] New `backend/tests/test_role_convert.py`: US6-1 to US6-8 for each role; the owner becomes CEO after the page was opened (older snapshot); the hidden-Account sentence, exception 1 of FR-017, on the create and on the Convert page; nothing about hidden Contacts and Leads (FR-032 to FR-034)
- [X] T065 [P] [US6] Dated notes, phase 5 of §11: `specs/004-leads/contracts/api.md`, `research.md` §4 ("Owner"), `data-model.md`

**Stop 5, end of phase 5.**

**Browser checks (developer)**: restart the backend and press Ctrl+F5.
1. M5 as Mari, Ken and Aiko, at 1280 px; the Convert page also at 375 px.

---

## Phase 6: "Who can do what" (US7)

> **Decision point (developer)**: build it, or cut it (second) with a dated note in the spec.
> *(2026-12-28, developer)* **Decided: phase 6 is built, not cut**, in the same chat as phase 5.

**Goal**: one read-only page with the rights and the team tree. **Independent test**: User Story 7, "Independent Test".

- [X] T066 [US7] `rights_overview()` in `backend/app/permissions.py`, only from the table, with the four rows of an Activity (§2). 55 in `backend/app/routers/users.py`, before `/users/{id}`, with its answer in `backend/app/schemas/user.py`, the team tree in `backend/app/services/user_service.py`, and both endpoint lists of the tests (FR-030, data-model.md "Orders", contracts 55)
- [X] T067 [P] [US7] New `backend/tests/test_who_can_do_what.py`: order and words, "(inactive)" users, a manager without a team (US7-1 to US7-3); refused for the three other roles (US7-4); **every cell compared with a direct request** (US7-5, SC-011)
- [X] T068 [US7] New `frontend/src/pages/AccessOverviewPage.jsx` with its route in `frontend/src/App.jsx` (before `users/:id`, inside `RequireAdmin`), the link in `frontend/src/pages/UsersPage.jsx`, and `frontend/src/styles.css` (cards at 375 px) (US7-1 to US7-3, US7-6, FR-030, FR-031, §8)

**Stop 6, end of phase 6.**

**Browser checks (developer)**: restart the backend and press Ctrl+F5.
1. M6 as Aiko, at 375, 768 and 1280 px, also only with the keyboard, with the time of SC-010.
2. M6 as Ken by address: no permission.

---

## Phase 7: Safe answers, the rest (US8)

**Goal**: ids that are too large, the password text, the waiting tests of all endpoints, locked forms.

**Independent test**: User Story 8, "Independent Test".

### 7a. Backend and tests

- [X] T069 [US8] Ids that are too large: step 1 of §5 in `backend/app/services/record_access.py`, used by every read and change of one record in `backend/app/services/` (`activity_service.py` drops its own copy); 7, 8 and 9 in `user_service.py`; `?account_id=`, `account_id`, `owner_id` and `manager_id` in a query or body count as unknown (FR-038, US8-4, §5, §14 no. 5)
- [X] T070 [US8] `validate_password` in `backend/app/security.py` uses the text of `saveable_text`, so also the setup command. Tests in `backend/tests/test_unsaveable_text.py` for 4, 6, 9 and in `backend/tests/test_seed.py`. Dated note in `specs/001-foundation/research.md` §18 (h) ("new passwords ... not changed") (FR-040, US8-6)
- [X] T071 [US8] `backend/tests/test_hidden_no_wait.py`, complete: a table of **all** endpoints with an id; each has (b) of T034 when it changes something, and a too large id = an unknown id. A new endpoint without an entry fails the test (US8-2 to US8-4, FR-036 to FR-038, SC-003, SC-009). *(2026-12-28, developer)* 8 and 9 change a user: only Administrators may call them and no user is hidden from an Administrator, so they have no case (b) (FR-036 is about records). They still have the case "too large id"

**Stop 7a. Safe**; only the forms are still open during a save. No browser check.

### 7b. Locked forms

> **Decision point (developer)**: build it, or cut it (third) with a dated note in the spec. T069 to T071 are never cut.
> *(2026-12-28, developer)* **Decided: the locked forms are built, not cut**, in the same chat as 7a.

- [X] T072 [US8] `focusFirstError` in `frontend/src/components/DuplicateWarning.jsx` runs after the render (the trap of §8). One `<fieldset disabled>` while saving in `LeadFormPage.jsx`, `AccountFormPage.jsx`, `ContactFormPage.jsx`, `OpportunityFormPage.jsx` (`frontend/src/pages/`); the warning's links and "Save anyway" keep their rules (US8-5, FR-039)
- [X] T073 [US8] The same fieldset in `frontend/src/pages/UserFormPage.jsx` (details, new user, password) and `frontend/src/pages/MyPasswordPage.jsx` (US8-5, FR-039)

**Stop 7b, end of phase 7.**

**Browser checks (developer)**: restart the backend and press Ctrl+F5.
1. M7 as Aiko, at 1280 px; one form also at 375 px.
2. M4, "A save that must be tried again", once more with one form: the fields can be changed after the message.

---

## Phase 8: Licenses (US9)

> **Decision point (developer)**: build it, or cut it (**first**) with a dated note in the spec. Nothing else needs it.
> *(2026-12-29, developer)* **Decided: left for later.** T074 to T077 stay unticked and are not part of 005. They are built last,
> after 014, with their own spec in `specs/016-licenses` (spec.md, note at User Story 9). Next after stop 7b: the final phase.

**Goal**: the role decides the license, and each license has a fixed number of seats. **Independent test**: User Story 9.

- [ ] T074 [US9] New `backend/app/services/licenses.py` (§12, data-model.md "Not stored, worked out"); `no_free_license` in `backend/app/errors.py`; one call in `backend/app/services/user_service.py`, as the last rule, under the lock (FR-041 to FR-045)
- [ ] T075 [US9] 56 in `backend/app/routers/users.py`, before `/users/{id}`, with `backend/app/schemas/user.py` and both endpoint lists of the tests; dated note for the new code in `specs/001-foundation/contracts/api.md` (FR-046, contracts 56)
- [ ] T076 [US9] The two lines on `frontend/src/pages/UsersPage.jsx`, `frontend/src/styles.css` where needed (US9-1, FR-046)
- [ ] T077 [US9] New `backend/tests/test_licenses.py`: US9-1 to US9-5, US9-7. US9-6 in `backend/tests/test_user_concurrency.py`. **Lock proof**: without the lock of `user_lock.py`, US9-6 fails. An old user test that now has too many active users: stop and ask, because SC-012 does not name this reason (FR-041 to FR-046, SC-008)

**Stop 8, end of phase 8.**

**Browser checks (developer)**: restart the backend and press Ctrl+F5.
1. M8 as Aiko, at 375, 768 and 1280 px.

---

## Final phase (needed, never skipped)

- [X] T078 `REVIEW.md`: locked reads of Accounts and Contacts through the helper, one more written exception ("Account not available" on a Contact), the one lock for user changes (§11, last row)
- [X] T079 `/code-review high` in its own chat, **report only**, no fixes. Areas: (1) rights and hidden records: `permissions.py`, every list, choice and message; (2) locks and fresh data: `record_access.py`, `owners.py`, `lead_convert.py`, `activity_service.py`; (3) user rules and migration: `user_service.py`, `user_lock.py`, `0007_roles.py`; (4) screens: `frontend/src/`
  *(2026-12-29)* Result, together with T080: five findings to fix, A to E, all older than 005 (001 research §18 (i), 005 research §8)
- [X] T080 `/security-review` in its own chat, **report only**, no fixes, with the same four areas
  *(2026-12-29)* Result: see T079, sorted together by the developer; all five are fixed in T081
- [X] T081 One chat for the fixes: the developer sorts the findings of T079 and T080 first; when a rule changes, `spec.md` and `research.md` come before the code. A test for each fixed mistake
  *(2026-12-29)* Result: five findings (A to E) fixed; 5 new tests for A and B, each failed without its fix; C, D and E checked in Edge
- [X] T082 The full suite, `npm run build`, `uv run alembic check`; the list of all changed old tests with their reasons, over all phases (SC-012); a search for role names outside `permissions.py`, `models/user.py`, `user_service.py` and `backend/app/seed.py` (FR-047); our own names and texts (FR-048). *(2026-12-29, developer)* `seed.py` is new in this list, because the setup command makes the first Administrator; `licenses.py` does not exist in 005
  *(2026-12-29)* Result: 4384 tests passed, no model differences, the frontend builds; FR-047 and FR-048 without a finding; the list of old tests is in `PROJECT_HISTORY.md`
- [X] T083 **(developer)** Restart the backend, press Ctrl+F5, then M9, as each role
  *(2026-12-29)* Result: the full browser round M9 is done, all checks passed (developer)
- [X] T084 `/speckit-converge` in its own chat: "Converged", or new tasks here, then again. *(2026-12-29, developer)* Phase 8 (T074 to T077) is not part of 005, so it is not remaining work
  *(2026-12-29)* Result: Converged: 43 FR, 12 SC, 77 scenarios, no gaps, no new tasks
- [X] T085 `PROJECT_CONTEXT.md` (sections 4 and 6), `PROJECT_HISTORY.md` (at the end, with the date), `README.md` (005 done), and the boxes of this file
- [X] T086 **(developer)** The pull request and the merge, only after T084 says "Converged" (2026-12-29) pull request #6, merge 142c9b0
- [X] T087 **(developer)** After the merge: delete the backup file `before-0007.sql` (quickstart section 1) (2026-12-29) deleted by the developer

---

## Dependencies

- Phases in their order. US1 (phase 1) is needed by all others. US2 to US5 = phases 2 to 4, merged only together.
- 1a → T015 to T018 → 1b → T023. Inside phase 1: T002 → T003 to T011 → T012 to T014.
- 2a → 2b (the helper) → 2c → 2d. T046 needs the helper; T058 to T061 need 4a only for the browser checks.
- Phases 5, 6, 7 and 8 do not need each other. T077 needs T014. T071 lists only endpoints that exist.
- **Parallel** ([P]): T013 with T014; T030 with T027; T051 with T053; T064 with T065; T067 with T068. The dated notes with everything.
- **Smallest useful result**: phases 1 to 5 and 7a, and the final phase.

## Coverage

**User stories**

| Story | Tasks |
|---|---|
| US1 | T001 to T023 (1-18: `test_own_password.py`, T012) |
| US2 | T024, T027, T029, T044, T059, T060 |
| US3 | T024 to T026, T028, T030 |
| US4 | T045 to T053 |
| US5 | T054 to T058, T061, T062 |
| US6 | T063 to T065 |
| US7 | T066 to T068 |
| US8 | T031 to T043, T069 to T073 |
| US9 | T074 to T077 |

**Requirements**

| FR | Tasks | FR | Tasks |
|---|---|---|---|
| FR-001 | T002, T005, T013 | FR-026 | T054, T055, T056 |
| FR-002 | T024, T028 | FR-027 | T004, T005, T019, T025, T057 |
| FR-003 | T024, T028 | FR-028 | T058 |
| FR-004 | T004, T012, T013, T019 | FR-029 | T009, T020, T021 |
| FR-005 | T007, T013, T029 | FR-030 | T066, T067, T068 |
| FR-006 | T002, T007, T013 | FR-031 | T020, T021, T068, and the widths in every browser check |
| FR-007 | T007, T013 | FR-032 | T063, T064 |
| FR-008 | T007, T013 | FR-033 | T038, T064 |
| FR-009 | T003, T007, T013, T016, T020 | FR-034 | T064 |
| FR-010 | T010, T012 | FR-035 | T031 to T034 |
| FR-011 | T007, T012, T013 | FR-036 | T031 to T038, T041, T071 |
| FR-012 | T006, T007, T014 | FR-037 | T039, T041, T071 |
| FR-013 | T024, T027 | FR-038 | T069, T071 |
| FR-014 | T024, T027 | FR-039 | T072, T073 |
| FR-015 | T024, T027 | FR-040 | T070 |
| FR-016 | T024, T027, T071 | FR-041 | T074, T077 |
| FR-017 | T029 (2 to 5), T059 and T060 (6), T064 (1) | FR-042 | T074, T077 |
| FR-018 | T029, T033, T060 | FR-043 | T074, T077 |
| FR-019 | T029 | FR-044 | T006, T074, T077 |
| FR-020 | T045, T046, T049, T051 | FR-045 | T074, T077 |
| FR-021 | T045, T049, T051 | FR-046 | T075, T076, T077 |
| FR-022 | T045, T049, T051 | FR-047 | T024, T063, T079, T082 |
| FR-023 | T045, T046, T049, T051, T052 | FR-048 | T082, and the texts of data-model.md in every task |
| FR-024 | T046, T048, T049, T051 | FR-049 | T008, T014, T032, T033, T035, T036, T040, T043, T061 |
| FR-025 | T049, T051 | | |

**Success criteria**

| SC | Tasks | SC | Tasks |
|---|---|---|---|
| SC-001 | T027, T028 | SC-007 | T057, checks of phase 4 |
| SC-002 | T027 | SC-008 | T014, T077 |
| SC-003 | T027, T071 | SC-009 | T034, T037, T041, T071 |
| SC-004 | T015 to T018, check 1 of phase 1 | SC-010 | checks of phase 6 |
| SC-005 | T013, T029 | SC-011 | T067 |
| SC-006 | T051 | SC-012 | T012, T026, T050, T059, T082 |
