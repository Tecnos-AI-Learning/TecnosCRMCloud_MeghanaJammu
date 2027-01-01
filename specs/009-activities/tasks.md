---

description: "Task list for 009 Activities and My Day"
---

# Tasks: Activities and My Day

**Input**: `specs/009-activities/` — [spec.md](./spec.md), [plan.md](./plan.md),
[research.md](./research.md), [data-model.md](./data-model.md),
[contracts/api.md](./contracts/api.md), [quickstart.md](./quickstart.md) (plan reviewed and approved
by the developer, 2026-12-24: Q1–Q3 decided, four additions)

**Tests**: required (constitution V). Tests are written **in the same phase** as the code they test.
The coverage table at the end maps every scenario, edge case, requirement and success criterion to a
task and a test or manual check (M numbers from quickstart.md).

**Organization**: eight phases, **one per build step of plan.md**, in that order (as in 003 and 004,
not by user story). Every task has its story label, except the tasks of phase 8.

## Format: `[ID] [P?] [E/V?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency on an unfinished task)
- **[E]**: edit phase (phase 6) only; **[V]**: move phase (phase 7) only. Each can be cut with one note
  *(2027-01-01, developer: **[E]** is cut. **[V]** is built, not cut. E1 to E10 are something else: the decisions of
  2027-01-01 in spec.md.)*
- **[Story]**: US1–US9 of spec.md
- Paths from the repository root: `backend/app/`, `backend/tests/`, `frontend/src/`, `specs/`

## How every phase runs

1. **Start each phase in a new VS Code chat.** Read `PROJECT_CONTEXT.md`, `CLAUDE.md`,
   `.specify/memory/constitution.md`, `REVIEW.md`, the 009 documents and this file. Check
   `git branch --show-current` = `009-activities`. Never read `backend/.env`.
2. **First, commit the finished phase (or part 2a) before this one**, when the developer's prompt says so. This is
   after the guide's review and the developer's browser checks. (Phase 1 starts with the commit of the
   plan and the tasks.)
3. Do the phase's tasks in order, with their tests.
4. **End of every phase** (PowerShell 5.1, one command per line):

   ```powershell
   cd backend
   uv run alembic current
   uv run pytest
   cd ..\frontend
   npm run build
   ```

   All backend tests pass (001–004 included, SC-011) and the frontend builds. Then update the **009 row
   in `PROJECT_CONTEXT.md` section 6** (phase done, number of tests, browser checks open), report, and
   **stop**. Do not commit.
   *(2026-12-28, developer:)* The status row in `PROJECT_CONTEXT.md` no longer gets phase details (at most 600
   characters, no phases or findings). The details of a finished step go to the end of `PROJECT_HISTORY.md`.
5. The developer does the phase's **numbered browser checks**: only what this phase changed. The full
   round over all pages is in phase 8.
6. The app works after every phase (constitution I). **No task outside phase 6 needs phase 6, and no
   task outside phase 7 needs phase 7.**

**Time**: about 6 hours on Fri Dec 25 for 009 and the start of 008. Decide about phases 6 and 7 when
phase 5 is finished: with less than about 2 hours left, cut both and go to phase 8 (plan.md).

*(2026-12-28, developer.)* **009 is merged in two parts; nothing is cut.** The times above are no longer
valid (new build order: PROJECT_CONTEXT.md section 4).

- **Part 1 = phases 1 to 3.** Before its merge: T046 and T047 for what exists, both report-only reviews
  (T048 and T049, only areas 1, 2 and 4), the fixes, the full suite, and the browser checks M1 to M5, M9 and
  M10 for what exists. **T046 to T052 are not ticked for part 1.**
- **Part 2 = phases 4 to 8**, later, on a new branch from `main` that the developer creates (step 1 above then
  checks that branch). T046 to T052 are then done, and ticked, for the whole feature.
- `/speckit-converge` runs only at the end of part 2, because it would report phases 4 to 7 as missing. This
  is an exception, for 009 only, to "merged only after a Converged result" at the end of phase 8.
- *(2026-12-28, developer.)* The merge in two parts now follows constitution 1.1.0, principle I. After part 1,
  009 is **not done**: it is done only after part 2 is Converged.
- *(2026-12-28, developer.)* **The one fix step after both reviews of part 1** (T050 for part 1, not ticked):
  - A: the My Day sentence is switched off until My Day exists (spec FR-019 note; research §8 (n)). **T035
    switches it on again.**
  - B: a fast double tap on Done or Not done changes only once (spec Edge Cases; research §8 (o)).
  - C: the form's fields are disabled while it saves (spec FR-011 note; research §8 (p)).
  - D: half of a character pair gives 422, not 500, in every text field (spec FR-044 note; research §5; tests in
    `backend/tests/test_unsaveable_text.py`). The 001 part is 001 T071.
  - E: a login in another tab loads this tab again: 001 T070.
  - F: the comment about the endpoints 46 to 50 in `backend/app/main.py`.
  - Accepted: two risks (research §3). Moved to 005: PROJECT_CONTEXT.md section 4, "Connected effects".

### Part 2, valid now

*(2027-01-01, developer.)* Where an older line of this file says something else, this is valid. The decisions E1 to E10 are
in spec.md, "Session 2027-01-01".

- **Branch** `009-my-day`. The alembic head is **0008**. Part 2 has no migration and no new package.
- **Phases**: 4, 5, 7, 8. **Phase 6 (edit) is cut** (E1). **Phase 7 is built**, with dragging (E2, E3; T045 and T053), and ends with the Edge run (T054).
- **After each phase**: only the tests of that phase, at most 10 minutes. Then, in `frontend`: `npm test`, `npm run
  texts:check`, `npm run build`. "Then the full suite" in phases 4, 5 and 7 is not valid. Red twice for the same reason,
  or stuck: stop and tell the developer.
- **The full suite runs once**, in phase 8, in the background, at most 30 minutes. Never two pytest runs at the same time.
- **Not made**: lock proofs, "broken copies", sweeps over all pages and widths. **One** short headless Edge run for
  the whole part, at most 10 minutes: T054. The timing tests of SC-002 stay; they are short.
- **No "Quiet test" deals by SQL.** The demo data of 010 has quiet deals.
- **Browser checks**: the rounds M6 to M10 and M12 are **not made** for part 2. The **five checks** in quickstart.md ("The
  five checks of part 2") replace them; the developer makes them in T051. This is the short way, decided by the developer.
  The old rounds stay written, with the note that they are not made. Never write that an old round was made. M11 is cut. M13 stays open.
- **Texts**: every task brings its texts in English and Japanese together (word table in spec.md; 015
  `contracts/texts.md`). `ja.json` and `specs/015-japanese/word-list.md` (`npm run texts:list`) change from phase 4 on.
- **Endpoint lists**: `BUILT_ENDPOINTS` in `backend/tests/test_record_permissions.py` is `range(10, 51)` today. T031 adds
  51, T038 adds 52; the same in `PROTECTED_ENDPOINTS` in `test_access_rules.py`. This only adds cases: no old test
  becomes less strict and none is deleted.

## Rules for every task

Written once here; the tasks refer to the plan documents instead of repeating them.

- **Permissions**: always through the module (`permissions.require / can / visible_records`), with the
  Activity's **record** (the Account or Opportunity), never the Activity, as the `record` argument
  (research §2). No rule outside `backend/app/permissions.py` (FR-037, FR-038).
- **Order of checks**: contracts/api.md "Order of checks".
- **Every change of an Activity** (48, 49, 50, 53) uses `activity_service.get_locked`; the log (47) locks
  the record first (research §3).
- **Every new endpoint** goes into `PROTECTED_ENDPOINTS` (`backend/tests/test_access_rules.py`) and into
  `ENDPOINT_REQUESTS` and `BUILT_ENDPOINTS` (`backend/tests/test_record_permissions.py`) **in the task
  that adds it**; the route check fails otherwise.
- **Field rules and messages**: data-model.md columns and "Messages". Each constrained column is cited as
  data-model.md `activities.<column>` in the task that builds it. Wrong value types never give a 500.
- **Dates**: "today" only from `clock.today_jst()`; tests use the `clock` fixture, never the PC's date.
- **Tests** read data through the API or after `db.rollback()`. Concurrency tests clean up as 003
  research §9 (first session rolled back and closed, the `client` fixture's `get_db` override put back).
- SQLAlchemy only; no SQL from strings; **no new library**; no new `.env` setting.
- **Frontend**: the rules of 003 FR-038 (text ≥ 14 px, phone fields 16 px, one column on a phone), company
  style, keyboard and visible focus, for **375, 768 and 1280 px from the start** (FR-043).
- Our own wording only, exactly as in the spec (FR-044).

---

## Phase 1: Table, rules, permissions (build step 1)

**Goal**: the `activities` table, the field rules, the permission rule and the test fixture. Afterwards
the app works exactly as before.

- [X] T001 [US1] Create `backend/app/models/activity.py`: `ACTIVITY_TYPES`, the foreign key names as constants, and `Activity(OwnedMixin, TimestampMixin, Base)` with data-model.md `activities.type`, `activities.activity_date`, `activities.text`, `activities.next_action`, `activities.due_date`, `activities.is_done`, `activities.account_id`, `activities.opportunity_id` (both `ondelete="CASCADE"`, named) and `activities.owner_id`, the four named indexes, and the relationships `owner`, `account`, `opportunity`. No CHECK (Q1) and no `activities` collection on Account or Opportunity (research §1). Export `Activity` from `backend/app/models/__init__.py` (FR-001, FR-007)
- [X] T002 [US1] Create `backend/alembic/versions/0006_activities.py` (`revision="0006"`, `down_revision="0005"`): the same table, names and indexes; downgrade drops it; no other table changes (depends on T001)
- [X] T003 [US1] Extend `backend/app/schemas/fields.py`: checks for data-model.md `activities.type`, `activities.text`, `activities.next_action`, `activities.activity_date` (with "not in the future") and `activities.due_date` (real date, up to 2100). First take the date part of `expected_close_date` out into a small helper in this file and use it for all three dates; `expected_close_date` keeps its messages, and `test_opportunity_fields.py` passes unchanged (research §5; FR-003 to FR-006, US1-4, US1-5; depends on T001)
- [X] T004 [US4] In `backend/app/permissions.py`: object type `"activity"` in `can` and `visible_records`, exactly as research §2 (`create`, `edit` and `delete` without a record are refused; a record that is neither an Account nor an Opportunity, for example the Activity itself, raises `ValueError`, like an unknown action *(2026-12-24, developer, analyze review)*). The inner calls go through the module's own names, so `spy`, `refuse` and `hide` also reach them (FR-037; depends on T001)
- [X] T005 [US4] In `backend/tests/conftest.py`: `make_activity(owner=None, account=None, opportunity=None, **fields)` (values saved as given, also old dates, FR-045; a new Account when no record is given; an error when both are) and `ID_COLUMNS["activity"]` (depends on T001)
- [X] T006 [P] [US1] Write the unit part of `backend/tests/test_activity_fields.py`: every message of data-model.md "Messages" that needs one value; trimming; 4,000 / 4,001 and 255 / 256 characters; 1999-12-31, 2000-01-01, today, tomorrow (with `clock`, also just before and after midnight in Japan); 2100-12-31 and 2101-01-01; wrong value types (US1-4, US1-5, Edge Cases)
- [X] T007 [P] [US4] Start `backend/tests/test_activity_permissions.py` with the rule itself: `create`, `edit` and `delete` ask for `edit` on the record and `read` for `read`; `hide` of an Account or an Opportunity hides exactly its Activities; an Account with a visible and a hidden Opportunity; a visible Opportunity on a hidden Account; a deactivated user sees none (US4-3 to US4-7, FR-037, FR-042)

**pytest files**: `test_activity_fields.py`, `test_activity_permissions.py`, then the full suite.

**End of phase 1**: `uv run alembic upgrade head` first; `alembic current` = `0006 (head)`,
`uv run alembic check` finds no differences; then "End of every phase".

**Browser checks (developer)**:
1. Log in: Home looks as before.
2. An Account's page and the Opportunities board open and work as before.

---

## Phase 2: Activities section (build step 2) — largest 🎯 MVP

**Goal**: log, see and delete Activities on an Account's and an Opportunity's page, and the new delete
questions. No Done yet (phase 3). **Two stop points**: after 2a and after 2b.

### 2a. Backend: endpoints 46–48, locks, cascade

- [X] T008 [US1] Create `backend/app/db_errors.py` with `is_lock_conflict` and its constants (MySQL 1213 and 1205), moved from `backend/app/services/lead_convert.py`, which now imports it under the same name, because `test_lead_concurrency.py` calls `lead_convert.is_lock_conflict` (same behaviour, same code `convert_try_again`; the 004 tests pass unchanged). Add `try_again` to `backend/app/errors.py` (contracts "Errors") (research §3)
- [X] T009 [US1] Create `backend/app/schemas/activity.py`: `ActivityCreate` (contracts "47 log"; both ids or none → field `record`; `owner_id` and `is_done` are not fields), `ActivityOut` with `logged_by` and its own `record` with owner and `is_active`, and the answer of 46 (contracts "Objects"); field rules from T003 (US4-1, US4-2, FR-001, FR-002, FR-007)
- [X] T010 [US1] Create `backend/app/services/activity_service.py` (research §3, §4, §5, §7):
  - `list_for_record(db, user, record)`: visible Activities in the order of data-model.md "Orders", with people, records and owners loaded in a **fixed number of queries** (FR-009, FR-010, FR-045);
  - `add_activity`: gets one record, never two ids;
  - log (47): the record read without a lock (404), then locked `FOR SHARE` and fresh (404), then 403, the rules with two fields, insert. A hidden record is never locked (research §3). *(2026-12-24, developer, review before phase 2a:)* the answer is built after the flush and before the commit: after the commit the locks are gone, and someone else may delete the record and its Activities before the answer is read again, which would give a 500 (research §3);
  - `get_locked(db, user, activity_id, action)`: link (no lock; hidden → 404 here), record `FOR SHARE`, Activity `FOR UPDATE`, all through `visible_records` and with `populate_existing`;
  - delete (48); 1213 and 1205 → rollback and `409 try_again` (FR-014, FR-040)
- [X] T011 [US1] The deletes in `backend/app/services/account_service.py` (14) and `backend/app/services/opportunity_service.py` (28): 1213 and 1205 → rollback and `409 try_again` (Q2). 28 first reads the Opportunity without a lock (`get_opportunity`), then with `get_locked`, so a hidden one is never locked (research §3). `account_has_opportunities` and every other answer stay as today (FR-012, FR-040)
- [X] T012 [US1] Create `backend/app/routers/activities.py` with 46, 47, 48 and include it in `backend/app/main.py`. In `backend/tests/test_access_rules.py` and `backend/tests/test_record_permissions.py`: add 46–48; every request builder gets a fifth argument for `make_activity`; the list test gets a name without numbers (`test_endpoint_list_covers_every_built_endpoint`), so later phases only add entries (US4-10, FR-041, SC-007)
- [X] T013 [P] [US1] Write `backend/tests/test_activities.py`: US1-1 to US1-3, US1-8 to US1-13, US1-22 to US1-25 (46 sends all of them), US2-6 (the owner and `is_active` in the answer, also without Activities), US4-1, US6-1, US6-2; same date and time; the same text twice; an inactive person who logged. **46 has the same number of queries with 3 and with 30 Activities** on an Account with several Opportunities and several people who logged, and with more Opportunities, owners and people in the larger case (research §7; count as in `test_leads.py`)
- [X] T014 [P] [US1] Write `backend/tests/test_activity_cascade.py`: US1-17, US1-18 (Contacts kept), US1-21, US4-9 (Activities of others and hidden ones go too); the two foreign keys have the names of data-model.md and `ondelete="CASCADE"`; no Activity is left (FR-012, SC-008)
- [X] T015 [P] [US1] Write `backend/tests/test_activity_concurrency.py` (research §3): older-snapshot tests for delete (the Activity deleted by someone else → 404) and for log (the record deleted by someone else → 404, never 500); `at_once` for log against delete of the record; 1213 and 1205 → 409 and another number → 500 for 47, 48, 14 and 28; a hidden record (`hide`) that another open transaction has locked → 404 without waiting, for 47, 48 and 28. **Lock proof**: take the locks and `populate_existing` out of `activity_service.py` for one run; the older-snapshot tests must fail; put them back, they pass; report both results (US1-16, US6-3, FR-039, FR-040, SC-006)
- [X] T016 [P] [US4] Endpoints 46, 47, 48 with `spy`, `refuse` and `hide` in `backend/tests/test_activity_permissions.py`: US4-3 to US4-7; a hidden and an unknown id give the same answer. API part of `backend/tests/test_activity_fields.py`: US1-4 to US1-7, both ids or none (US4-2), a very large id → 404, wrong types → 422 (FR-038, FR-039, FR-042, SC-006)
- [X] T017 [P] [US1] Write `backend/tests/test_activity_timing.py` with `bulk_insert` and the data of SC-002; the SC-003 part: 46 for an Account with 10 Opportunities and 200 Activities in under 2 seconds
- [X] T018 [US1] Dated notes (research §11): `specs/002-accounts-contacts/contracts/api.md` (14), `specs/003-opportunities/contracts/api.md` (28, and the new question in its request list), `specs/004-leads/research.md` §5 ("Other actions … keep today's behaviour": no longer for 14 and 28), `specs/001-foundation/contracts/api.md` Errors (`try_again`)

**pytest files (2a)**: `test_activities.py`, `test_activity_cascade.py`, `test_activity_concurrency.py`,
`test_activity_permissions.py`, `test_activity_fields.py`, `test_activity_timing.py`,
`test_lead_concurrency.py`, then the full suite.

**Stop point 2a (safe)**: "End of every phase". The screens have not changed.

**Browser checks (developer)**:
1. Delete an Account without Opportunities and an Opportunity: as before, with Undo.
2. Delete an Account with an Opportunity: refused as before.
3. Convert one Lead: works as before.

### 2b. The section on both pages

- [X] T019 [P] [US1] Create `frontend/src/activityTypes.js` (the four types, research §8) and add `todayInJapan()` to `frontend/src/dates.js` (it only fills in the field)
- [X] T020 [US1] Create `frontend/src/components/ActivityForm.jsx`: type (Call chosen), date (today), text (focus here), next action, due date; field errors next to their fields, focus on the first one; Save and Cancel; a failed save keeps everything typed; on 404 a link to the Accounts list or the board. *(2026-12-24, developer, analyze review Q1:)* a failure without a field error (403, 404, 409, lost connection, 500 or above) shows its message inside the form, directly above "Save" and "Cancel", with `role="alert"` (the 404 link is part of it), and the focus goes back to "Save" when it can be used again; no focus change while the section is disabled (research §8) (US1-1 to US1-7, US1-15, US1-16, US5-3, US5-4, SC-001, FR-003 to FR-006, FR-011)
- [X] T021 [US1] Create `frontend/src/components/ActivitiesSection.jsx` (research §8), without Done:
  - loads by itself, with its own message and "No Activities yet."; the first 5 and "Show all (N)" (US1-9 to US1-14, US1-23 to US1-25, FR-008 to FR-010, FR-046);
  - "Log activity" opens the form; one form at a time; a load never closes or empties it (US1-26, FR-049);
  - after a save it loads again; if this fails, the text of Q3 (FR-008 note);
  - **a load never overwrites a newer save or delete** (research §8 "A load never overwrites a newer change");
  - Delete with "Delete this Activity?", and the messages and focus of FR-047 (US6-1, US6-3, US6-4, FR-014);
  - `disabled` during the 5-second wait: nothing can be used and the focus is never moved (US5-5, FR-013)
- [X] T022 [US1] In `frontend/src/pages/AccountDetailPage.jsx` (section above Contacts) and `frontend/src/pages/OpportunityDetailPage.jsx` (section after the details): add the section, with `disabled` from `delayedDelete.active`. "Its Activities will be deleted too." at the end of the Opportunity's question and of all four texts of the Account's `deleteQuestion`. Delete does not wait for the section (US1-17 to US1-20, FR-008, FR-012, FR-013)
- [X] T023 [US5] `frontend/src/styles.css`: the section and the form at 375, 768 and 1280 px; line breaks kept, long words wrap; the `h2` of the section without a ring when it gets the focus by code (US5-1, US5-2, research §12 no. 8)
- [X] T024 [US1] Dated notes with the new questions (research §11): `specs/002-accounts-contacts/quickstart.md` M5, `specs/003-opportunities/quickstart.md` M9 and M10, `specs/003-opportunities/research.md` §14, `specs/004-leads/quickstart.md` M12

**Stop point 2b, end of phase 2**: "End of every phase" (no new pytest file; the full suite).

**Browser checks (developer)**:
1. M1, with the timing of SC-001.
2. M2.
3. M3.
4. M4.
5. M5, only the Delete parts; with "Slow 4G": log an Activity and at once delete another one.
6. M9 and M10 for the section and the form (375, 768 and 1280 px; keyboard only).

---

## Phase 3: Done and Not done (build step 3)

**Goal**: finish a follow-up on the record's page, and see in the form in whose My Day it will appear.

- [X] T025 [US2] `activity_no_next_action` in `backend/app/errors.py`; Done and Not done in `backend/app/services/activity_service.py` through `get_locked(..., "edit")` (the same state again saves nothing); the answer is built after the flush and before the commit, as in T010 *(2026-12-24, developer, review before phase 2a; research §3)*; endpoints 49 and 50 in `backend/app/routers/activities.py`, and in both endpoint lists; the dated note for the new code in `specs/001-foundation/contracts/api.md` Errors (US2-1 to US2-5, FR-016)
- [X] T026 [P] [US2] Write `backend/tests/test_activity_done.py`: US2-1 to US2-5; Done on an Activity of an Opportunity seen from the Account; the next action emptied by someone else → 409; the record's "Last changed" stays (FR-016, FR-027)
- [X] T027 [P] [US2] Endpoints 49 and 50 in `backend/tests/test_activity_concurrency.py` (older-snapshot tests: the Activity deleted → 404, its next action emptied → 409; `at_once` for Done against delete of the record; 1213 and 1205; the **lock proof** of T015 again for these tests) and in `backend/tests/test_activity_permissions.py` (`spy`, `refuse`, `hide`) (US2-7, US2-8, US4-3, US4-6, FR-040)
- [X] T028 [US2] `frontend/src/components/ActivitiesSection.jsx`: "Done" / "Not done" and the "Done" mark, the focus on the button that takes its place, messages and focus of FR-047, and the rule "a load never overwrites a newer change" also for Done and Not done (US2-1 to US2-4, US2-7, US2-8, US5-4, FR-047)
- [X] T029 [US2] `frontend/src/components/ActivityForm.jsx`: "This follow-up will appear in <full name>'s My Day." with "(inactive)", only with a next action and another owner; when the section failed to load, the page's owner (US2-6, FR-019, research §8)

**pytest files**: `test_activity_done.py`, `test_activity_concurrency.py`,
`test_activity_permissions.py`, then the full suite.

**End of phase 3**: "End of every phase".

**Browser checks (developer)**:
1. M5, complete, with the new "Slow 4G" check.
2. M10 for Done and Not done (keyboard only).

---

## Phase 4: My Day (build step 4)

**Goal**: Home shows follow-ups due, overdue deals and quiet deals of the logged-in user.

- [X] T030 [US3] `jst_date()` in `backend/app/clock.py` (`today_jst()` uses it too) and create `backend/app/services/deals.py`: `QUIET_AFTER_DAYS`, `last_contact`, `quiet_deals(db, user)` with the order of data-model.md "Orders" (research §6; FR-026 to FR-028)
- [X] T031 [US3] Create `backend/app/schemas/my_day.py`, `backend/app/services/my_day.py` (the four queries of research §7; "own" added after `visible_records`; a hidden Account is `null`) and `backend/app/routers/my_day.py` with 51; include it in `backend/app/main.py` and in both endpoint lists (FR-018, FR-020 to FR-025, FR-039). *(2027-01-01, E8:)* each follow-up has `allowed` from `permissions.allowed(user, "activity", record)`; query (3) loads the record as an object, so there are still 4 queries (research §7). `BUILT_ENDPOINTS` becomes `range(10, 52)`
- [X] T032 [P] [US3] Write `backend/tests/test_quiet_deals.py`: US3-7 to US3-11; 13, 14 and 15 days; just before and after midnight in Japan; US6-5; a save or move without a change; a new deal; a changed owner (Edge Cases; FR-026 to FR-028, SC-004)
- [X] T033 [P] [US3] Write `backend/tests/test_my_day.py`: US3-2 to US3-6, US3-12, US3-14, US3-17, US6-6; due yesterday, today and tomorrow; equal places by name and id; an inactive owner's record; the same number of queries with 3 and with 30 rows (FR-017, FR-018, FR-021 to FR-025, SC-004). *(2027-01-01, E8:)* `allowed` of a follow-up: a Sales Rep, a Sales Manager and an Administrator get `edit` true on an own record, a CEO false (US3-20). The test of the number of queries also runs as a Sales Manager
- [X] T034 [P] [US4] Endpoint 51 in `backend/tests/test_activity_permissions.py` (`spy`, `refuse`, `hide`: US3-15, US4-8) and the My Day part of SC-002 in `backend/tests/test_activity_timing.py` (FR-038, FR-042)
- [X] T035 [US3] `frontend/src/pages/HomePage.jsx` becomes My Day (research §9): title and "Welcome, <full name>"; the three lists with links, "Late", Account names and "Account not available"; the empty texts; a failed load; loaded on every opening, also "Home" on Home; Done / Not done in the row with the messages and focus of FR-047; a load never overwrites a newer Done. *(2026-12-28, developer:)* also set `MY_DAY_EXISTS` in `frontend/src/components/ActivitiesSection.jsx` to `true`, so the form says "This follow-up will appear in <full name>'s My Day." again (research §8 (n); FR-019, US2-6; checked in M6) (US3-1 to US3-7, US3-12, US3-13, US3-15 to US3-17, US2-7, US2-8, US5-6, FR-020 to FR-025, FR-047). *(2027-01-01, E5 to E8:)* under the title the line "Only your own records are shown here."; My Day stands above `<ExpectedRevenue />`, and each works when the other is slow or fails; "Done" and "Not done" only with `allowed.edit`; the old sentence "This is Tecnos CRM Cloud. Use the menu to get started." goes away, also from `frontend/src/i18n/ja.json`. All texts of this page in English and Japanese, and 今日の予定 becomes 今日のやること in the sentence of the form (US3-18 to US3-20). *(2027-01-01, developer, analyze A2:)* when "Not done" succeeds and its row is gone, My Day loads again, once; a failed answer for a row that is gone shows nothing (research §9)
- [X] T036 [US5] `frontend/src/styles.css`: My Day as plain lists that wrap, at 375, 768 and 1280 px (US5-1, US5-2, FR-043). *(2027-01-01, developer, E9:)* "plain lists" is replaced by three cards side by side, or one column; also in `frontend/src/pages/HomePage.jsx` (research §9)
- [X] T037 [US3] Dated notes (research §11): `specs/001-foundation/quickstart.md` M4, `specs/003-opportunities/quickstart.md` M13 (c) and `specs/003-opportunities/research.md` §16 (c)

**pytest files**: `test_quiet_deals.py`, `test_my_day.py`, `test_activity_permissions.py`,
`test_activity_timing.py`, `test_clock.py`, then the full suite.

**End of phase 4**: "End of every phase".

**Browser checks (developer)**:

*(2027-01-01, developer: not valid any more. The five checks in T051 replace this list.)*
1. Make the "Quiet test" deals (quickstart "Test data"; once, they are used again in phases 5 to 8).
2. M6, complete, with the new "Slow 4G" check.
3. M9 and M10 for My Day.

---

## Phase 5: Quiet panel (build step 5) — second largest

**Goal**: the user's three quietest deals on every page except Home, fixed at the right. Nothing on any
page becomes unusable.

- [X] T038 [US7] Endpoint 52 in `backend/app/services/my_day.py`, `backend/app/schemas/my_day.py` and `backend/app/routers/my_day.py`: the first three of `deals.quiet_deals`, 2 queries; in both endpoint lists (US7-1, FR-028, FR-029). *(2027-01-01:)* `BUILT_ENDPOINTS` becomes `range(10, 53)`
- [X] T039 [P] [US7] Endpoint 52 in `backend/tests/test_quiet_deals.py` (US7-1, US7-11; the same three as My Day, SC-005; the same number of queries with 3 and with 30 rows), `backend/tests/test_activity_permissions.py` (US4-8, US7-12) and `backend/tests/test_activity_timing.py` (the panel part of SC-002)
- [X] T040 [US7] Create `frontend/src/components/QuietPanel.jsx` and put it in `frontend/src/components/Layout.jsx`, inside `<main>`, not on Home (research §10): loads on every page change, the newest answer counts, the old content stays until then; an error or no deals removes it; content tied to the login token; small / open with the remembered choice; small on every page on a phone; the focus is never lost and never taken (when the panel goes away: the page's `h1`, made focusable, or `<main>`) (US7-2 to US7-7, US7-11 to US7-13, US7-15 to US7-17, FR-029, FR-030, FR-032, FR-033, FR-035, FR-048). *(2027-01-01:)* its texts in English and Japanese. "Open" exists already as 対応中, so the button uses `tw("panel", "Open")` with 開く in `contexts` (spec, word table)
- [X] T041 [US7] The place of the panel and "nothing becomes unusable", in `frontend/src/components/QuietPanel.jsx` and `frontend/src/styles.css` (research §10): fixed at the bottom right of the page area; **at most about half of the window high, the deals scroll inside, the title line and its buttons always visible**; the measured height as free space at the end of the page, which follows when the panel is small or gone; the `focusin` rule; the layers; a message at an Activity is scrolled clear of the panel (US7-5, US7-8 to US7-10, US7-14, FR-031, FR-034). *(2027-01-01, E3; belongs together with T045 and T053:)* the free space at the end of the page follows the height of the panel **in every place**. **Layers** (research §10 "Layers"): the panel gets `z-index: 1`; `.undo-bar`, `.alert` and `.duplicate-warning` have no layer today and get `position: relative` and `z-index: 2`. Check that they stay below the dimmed page (9) and the phone menu (10)

**pytest files**: `test_quiet_deals.py`, `test_activity_permissions.py`, `test_activity_timing.py`, then
the full suite.

**End of phase 5**: "End of every phase".

**Browser checks (developer)**:

*(2027-01-01, developer: not valid any more. The five checks in T051 replace this list.)*
1. Check that the "Quiet test" deals are still quiet (quickstart "Before a later phase").
2. M7.
3. M8 on four pages only: the board, an Account's page, the Lead form and the Users list. (All pages: phase 8.)
4. M8, the other parts: dialogs and messages, "Slow 4G", quick page changes, another login, changing the width, and the three very long names.
5. M10 for the panel's button and links (keyboard only).

**Now decide about phases 6 and 7** (see "Time" above).
*(2027-01-01, developer: decided. Phase 6 is cut, phase 7 is built.)*

---

## Phase 6: Edit an Activity (build step 6) [E] — cut, 2027-01-01

*(2027-01-01, developer, E1.)* **Phase 6 (edit) cut.** T042 to T044 are not built and are not missing work, so they have no
checkbox. M11 and all **E** rows are cut too. Endpoint 53 does not exist. Editing an Activity is future work.

**Goal**: correct an Activity in its place.

**To cut this phase**: one dated note here, "Phase 6 (edit) cut". T042–T044, M11 and the **E** rows are
then left out, and endpoint 53 does not exist. Nothing else changes.

- T042 (cut, 2027-01-01) [E] [US8] `ActivityUpdate` in `backend/app/schemas/activity.py` (contracts "53 edit"; ids, `owner_id` and `is_done` are ignored), the edit in `backend/app/services/activity_service.py` through `get_locked(..., "edit")` (rules on the values after the edit; an emptied next action and due date set `is_done` to false; the answer is built after the flush and before the commit, as in T010 *(2026-12-24, developer, review before phase 2a; research §3)*), endpoint 53 in `backend/app/routers/activities.py` and in both endpoint lists (US8-1 to US8-7, FR-015)
- T043 (cut, 2027-01-01) [P] [E] [US8] Write `backend/tests/test_activity_edit.py`: US8-1 to US8-6, US8-9 (the owner in the answer), the "Last changed" of the record stays. Also: older-snapshot tests for edit in `backend/tests/test_activity_concurrency.py` (deleted → 404, US8-7; both fields emptied by someone else and only the next action sent → 422) with the lock proof of T015, 1213 and 1205; 53 in `backend/tests/test_activity_permissions.py` (US4-1, US4-3, US4-6); US8-8 in `backend/tests/test_quiet_deals.py`
- T044 (cut, 2027-01-01) [E] [US8] `frontend/src/components/ActivityForm.jsx` and `frontend/src/components/ActivitiesSection.jsx`: "Edit" opens the form in the Activity's place; "Logged by" and the record are not in it; the sentence names the owner of the Activity's own record; one form at a time; the form survives a load, also when its Activity is gone; after a save the right order, all shown if needed; the focus on "Edit"; a failed save without a field error as in T020: message above "Save" and "Cancel", focus back on "Save" *(2026-12-24, developer, analyze review Q1)*; in `frontend/src/styles.css` only what the edit form needs beyond T023 (US8-1 to US8-3, US8-5, US8-7, US8-9 to US8-11, US5-4, FR-015, FR-019, FR-046, FR-049)

**pytest files**: `test_activity_edit.py`, `test_activity_concurrency.py`,
`test_activity_permissions.py`, `test_quiet_deals.py`, then the full suite.

**End of phase 6**: "End of every phase".

**Browser checks (developer)**:
1. Check that the "Quiet test" deals are still quiet.
2. M11.
3. M9 and M10 for the edit form.

---

## Phase 7: Move and drag the panel (build step 7) [V] — built, not cut (2027-01-01)

**Goal**: one button moves the panel between bottom right and bottom left. Frontend only. *(2027-01-01, E2:)* and the user
can drag it anywhere in the page area.

**To cut this phase**: one dated note here, "Phase 7 (move) cut". T045, M12 and the **V** rows are then
left out, and the panel stays at the right. Nothing else changes.
*(2027-01-01, developer, E2: no longer valid. This phase is built.)*

- [x] T045 [V] [US9] `frontend/src/components/QuietPanel.jsx` and `frontend/src/styles.css`: the move button in the title line (tablet and PC only), the left place beside the shown or hidden menu, the remembered place in `localStorage`, the focus stays on the button (US9-1 to US9-4, FR-036, research §10). *(2027-01-01, E3:)* the place comes from the measured page area; the free space at the end of the page (T041) also follows in the left place. Names of the button: "Move to the left", "Move to the right", in English and Japanese
- [x] T053 [V] [US9] *(2027-01-01, E2, E3)* **Dragging**, after T045, exactly as research §10 "Dragging", "Free space and focus with a free place" and "Layers". `frontend/src/panelPlace.js`: small functions without React for the limits, the half of the page area and the saved value; `frontend/src/components/QuietPanel.jsx` and `frontend/src/styles.css`: pointer events on the title line (never from a button, not for a very small movement), always completely inside the measured page area (also after a new window size, the menu, opening, new content, and on a scrolled page), the remembered place (missing, damaged or refused: bottom right), the button from a free place, the `focusin` rule only in the two bottom corners, the free space in every place, the layers of T041 with the panel at the top of the page; nothing of this on a phone. Tests in `frontend/tests/panelPlace.test.js`: each limit, a window that is too small, damaged values, left or right half. *(2027-01-01, developer, analyze A3:)* in a window that is too small the top and left limits win (research §10) (US9-5 to US9-11, US7-5, US7-8 to US7-10, FR-031, FR-034, FR-036)
- [x] T054 [V] [US9] *(2027-01-01, developer)* **The one headless Edge run of part 2**, after T053: with the built page and invented answers, without login, password, database or real backend, at most 10 minutes. Red twice or stuck: stop and tell the developer. It is **extra**: it does not count for constitution V and does not replace the five checks. It checks:
  - My Day fails and the chart works, and the other way round (US3-19);
  - no "Done" when `allowed.edit` is false (US3-20);
  - a failed "Done" shows its message in the row (FR-047);
  - a page message and the undo bar are above a panel at the top (US9-10);
  - the panel stays inside the page area after a smaller window and a hidden menu (US9-7);
  - another login token: nothing of the old content (US7-17);
  - the sentence about My Day in the form (FR-019);
  - *(analyze A2)* "Not done", then at once "Home", with the old list arriving first: the follow-up is there again at the end (US3-4)

**pytest files**: none new; the full suite. *(2027-01-01: no pytest in this phase, only `npm test`, `npm run texts:check` and
`npm run build`.)*

**End of phase 7**: "End of every phase".

**Browser checks (developer)**:

*(2027-01-01, developer: not valid any more. The five checks in T051 replace this list.)*
1. Check that the "Quiet test" deals are still quiet.
2. M12.

---

## Phase 8: Polish, independent review, final checks (build step 8)

**Goal**: reviewed, fully tested and Converged. The two reviews **only report**, each in its own chat.

- [x] T046 Add to `REVIEW.md` "Always check": every change of an existing Activity uses `activity_service.get_locked` (the record first, then the Activity); an Activity's rights follow its record, never the user who logged it (research §11)
- [x] T047 Own check of the 009 backend: `git diff main -- backend/app/permissions.py` shows only `"activity"` *(2027-01-01, developer: in part 2 **no difference** in this file is expected, because `"activity"` is already in `main`; endpoint 53 does not exist)*; no permission rule elsewhere; no SQL from strings; every read through `visible_records`; every change through `get_locked`; the quiet rule only in `backend/app/services/deals.py`; wording as in the spec, no Salesforce names (FR-028, FR-037, FR-044)
- [x] T048 `/code-review high` on `009-activities` in a **new chat, report only**, area by area: (1) permissions and hidden records in 46–53; (2) locks and cascade; (3) quiet rule and dates; (4) section and open form; (5) panel and login change. *(2027-01-01, developer:)* on the branch **`009-my-day`**, **only part 2** (the difference to `main`). Areas: (1) rights and hidden records in 51 and 52; (2) the quiet rule and the dates; (3) the panel, the stored place and the login change. Findings: only what a user would notice, or what touches rights or data
- [x] T049 `/security-review` on `009-activities` in **another new chat, report only**, with the same five areas. *(2027-01-01, developer:)* on **`009-my-day`**, only part 2, with the three areas and the limit of T048
- [x] T050 The developer sorts the findings (fix / accept). Then **one** fix prompt: documents first (spec or research, if a rule changes), then the code and tests; the full suite (SC-011), `alembic current` = `0006 (head)`, `alembic check` and the build again. *(2027-01-01, developer:)* `alembic current` = **`0008 (head)`**. The full suite runs here, once, in the background, at most 30 minutes; also `npm test` and `npm run texts:check`
- [x] T051 Developer: check that the "Quiet test" deals are still quiet, then the **full browser round of quickstart M1–M10** over all pages and the three widths (SC-009, SC-010, SC-013, SC-014), **M11** if phase 6 was built and **M12** if phase 7 was built. **M13** (SC-012, first-time user) stays open for later, before Jan 5. *(2027-01-01, developer:)* **replaced**: run `demo.fill` again, then make the **five checks of part 2** in quickstart.md. No other round (M6 to M10, M12) is made, and M11 is cut. M13 stays open
- [x] T052 `PROJECT_CONTEXT.md` 009 row: tasks done, commits, number of tests, checks done and open (M13); then `/speckit-converge`

**End of phase 8**: 009 is merged into `main` only after a Converged result and when the developer says so.

---

## Results of part 2

| Task | Result |
|---|---|
| T030 to T037 | 2027-01-01: `test_quiet_deals.py`, `test_my_day.py`, `test_activity_permissions.py`, `test_activity_timing.py`, `test_clock.py`, `test_access_rules.py`, `test_record_permissions.py` and `test_texts.py` in one run: 376 passed (41.9 s). Two tests were red while the phase was built, both because of the test and not the app: an expired login token after the clock was moved, and the header of the login, whose own query was counted. My Day: 1 query for the login and 4 more, with 3 and with 30 rows. `npm test` 228 passed (0.3 s); `texts:check` OK, 0 texts without Japanese; `texts:prove` OK, 862 proofs; `texts:list` written; the build works (1.0 s). **Not made in this phase**: the full suite (T050), a browser check (T051), the headless Edge run (T054) |
| T036, new layout (E9) | 2027-01-01: `npm test` 228 passed (0.3 s); `texts:check` OK, 0 texts without Japanese (red once before: the new number needed its reason in `texts.mjs`); `texts:prove` OK, 862 proofs; the build works (1.2 s). No pytest, because only a comment changed in the backend. **The developer looked at it in a browser on 2027-01-01 and accepted it** |
| T038 to T041 | 2027-01-01: `test_quiet_deals.py`, `test_my_day.py`, `test_activity_permissions.py`, `test_activity_timing.py`, `test_access_rules.py`, `test_record_permissions.py` and `test_texts.py` in one run: 383 passed (47.3 s). One start before it ran no test, because of a wrong option in the command. The panel: 1 query for the login and 2 more, with 3 and with 30 quiet deals; 0.040 s with the data of SC-002. `npm test` 228 passed (0.5 s); `texts:check` OK, 0 texts without Japanese; `texts:prove` OK, 866 proofs; `texts:list` written; the build works (0.8 s). **Not made in this phase**: the full suite (T050), a browser check (T051), the headless Edge run (T054). The place, the focus, the free space and the layers of the panel have no automatic test: the developer looked at the panel in a browser (short look, 2027-01-01) and said it looks good; the five checks (T051) are still open |
| T045, T053 | 2027-01-01: `panelPlace.test.js` is new, 10 tests. `npm test` 238 passed; `texts:check` OK, 309 texts, 0 without Japanese (red once before: the words "left" and "right" in `panelPlace.js` needed their reason in `texts.mjs`); `texts:prove` OK, 870 proofs; `texts:list` written; the build works (0.9 s). No pytest, because the backend did not change. **Not checked**: dragging with a finger, `pointercancel`, a window that becomes a phone during a drag, the move button by mouse and keyboard, the title on one line in the small panel in both languages (only calculated), the `focusin` rule after a drop-down list, a refused storage |
| T054 | 2027-01-01: one headless Edge run, 11.4 s, with the built page and invented answers: **all eight points green at the first run**, none left out, no error in the page. "US9-10" was checked with the undo bar and the message of a failed delete on a Contact's page; not with a dialog, the message of the board or the warning about duplicates |
| T051 | 2027-01-01: demo.fill was run again, then the developer made the five checks with the demo data in a browser, in the short steps of the guide chat: all five OK. This includes dragging with the mouse, the move button by mouse and keyboard, and "Undo" above the panel. Check 4 was made with Sato and Taro, not with Mari. Not made: dragging with a finger. M13 (first-time user) stays open |
| T046 | 2027-01-01: both rules were already in `REVIEW.md`, "Always check" (Permissions; Changes at the same moment). Nothing changed |
| T047 | 2027-01-01, by reading and searching, for part 2: **OK**. `backend/app/permissions.py` has no difference to `main`; no permission rule elsewhere ("own records" in `deals.py` and `my_day.py` only makes the list shorter, after `visible_records`); no SQL from strings; every read of 51 and 52 goes through `visible_records`; Done, Not done and Delete use `activity_service.get_locked`, and part 2 adds no other change; the quiet rule is only in `services/deals.py`; no Salesforce names in `backend/app` and `frontend/src` |
| T048 | 2027-01-01: `/code-review high`, report only, five areas checked: **one finding, fixed** in T050. During the 5-second wait of a delete, a click in the quiet panel on the record that is already open did not end the wait, and the delete was sent. Fixed in `frontend/src/useDelayedDelete.js`: a new `location.key` ends the wait (004 research §13 (f); spec Edge Cases) |
| T049 | 2027-01-01: `/security-review`, report only, six areas checked: **no findings** |
| T050 | 2027-01-01: the one fix step. Full suite: **5823 passed in 14:43**, one run. `npm test` 238 passed; `texts:check` OK, 309 texts, 0 without Japanese; `texts:prove` OK, 870 proofs; the build works (0.8 s); `alembic current` = `0008 (head)`, `alembic check`: no changes. **Not checked**: the fix itself has no automatic test and the developer tried it in a browser on a Contact's page with the Back button (same record, new location.key): nothing was deleted. The click in the panel itself was not tried |
| T052 | 2027-01-01: `/speckit-converge`, by reading and searching, without pytest, browser or server: **Converged, no gaps**. Compared for part 2: 48 scenarios (US3: 20, US7: 17, US9: 11), 23 requirements (FR-017 to FR-036, FR-039, FR-047, FR-048), the decisions E1 to E10, the 21 finished tasks (T030 to T041, T045 to T051, T053, T054), the 7 points of plan.md "Valid now for part 2" and the 6 principles of the constitution. Part 1 only where part 2 touches it. Open: the merge and M13 |

---

## Dependencies

- Phase 1 blocks everything. Phase 2 needs 1 (2b needs 2a). Phase 3 needs 2. Phase 4 needs 3 (Done on My
  Day). Phase 5 needs 4 (the quiet rule). **Phase 6 needs 3 and 4 (the quiet
  rule in its test); phase 7 needs 5; no phase needs 6 or 7.**
  Phase 8 needs 1–5, and 6 and 7 if built.
  *(2027-01-01, developer: phase 6 is cut. The order is 4, 5, 7, 8. In phase 7: T045, then T053, then T054; T045 and T053 build on T041, and T054
  needs the finished screens of phases 4, 5 and 7. Phase 8
  needs 1 to 5 and 7.)*
- Inside a phase: schemas → services → routers with the endpoint lists → tests → components → pages →
  styles → notes in earlier documents.
- **Parallel**: phase 1 T006 and T007; phase 2 T013–T017, T019; phase 3 T026 and
  T027; phase 4 T032–T034; phase 5 T039; phase 6 T043.

## Coverage

T = task, M = quickstart manual check. **E** = phase 6 only, **V** = phase 7 only. Test files: short
names of quickstart.md "Coverage".

*(2027-01-01, developer.)* **For part 2** (T030 to T041, T045, T053): only "the five checks of part 2" in quickstart.md (check 1 to 5) are made by
hand. Where a row names M6 to M10 or M12, this is the old written check of the scenario: it stays written, but it is **not made** for part 2.
T054 (Edge) is extra and does not count as a check. The rows with **E** are cut: they are not missing work.

| Spec item | Tasks | Test file / check |
|---|---|---|
| US1-1, US1-2, US1-3 | T009, T010, T013, T020, T021 | act; M1 |
| US1-4, US1-5, US1-6, US1-7 | T003, T006, T010, T016, T020 | fields; M2 |
| US1-8, US1-9, US1-10, US1-11, US1-12 | T010, T013, T021 | act; M1 |
| US1-13, US1-14 | T013, T021 | act; M1, M3 |
| US1-15, US1-16 | T010, T015, T020 | conc; M3 |
| US1-17, US1-18, US1-19, US1-20, US1-21 | T011, T014, T022 | del; M4 |
| US1-22 | T010, T013, T026 | act, done |
| US1-23, US1-24, US1-25 | T010, T013, T021 | act; M1 |
| US1-26 | T021 | M3 |
| US2-1, US2-2, US2-3, US2-4, US2-5 | T025, T026, T028 | done; M5 |
| US2-6 | T010, T013, T029 | act; M5 |
| US2-7, US2-8 | T026, T027, T028, T035 | done, conc, perm; M5, M6 |
| US3-1, US3-13, US3-16 | T035 | check 1, check 4, check 5 |
| US3-2, US3-3, US3-4, US3-5, US3-6 | T031, T033, T035 | day; check 1; M6, not made |
| US3-7, US3-8, US3-9, US3-10, US3-11 | T030, T032, T035 | quiet; check 1; M6, not made |
| US3-12, US3-14, US3-17 | T031, T033, T035 | day; M6 |
| US3-15 | T031, T034, T035 | perm |
| US3-18 *(2027-01-01)* | T035 | check 1 |
| US3-19 *(2027-01-01)* | T035; extra: T054 | M6, not made by hand |
| US3-20 *(2027-01-01)* | T031, T033, T035; extra: T054 | day |
| US4-1, US4-2 | T009, T013, T016 | act, fields |
| US4-3, US4-4, US4-5, US4-6, US4-7 | T004, T007, T016, T027 | perm |
| US4-8 | T031, T034, T038, T039 | perm |
| US4-9 | T011, T014 | del |
| US4-10 | T012, T025, T031, T038 | access |
| US5-1, US5-2 | T023, T036 | M9 |
| US5-3, US5-4 | T020, T021, T028 | M10 |
| US5-5 | T021, T022 | M4 |
| US5-6 | T035 | M6 |
| US6-1, US6-2 | T010, T013, T021 | act; M5 |
| US6-3, US6-4 | T015, T021 | conc; M5 |
| US6-5, US6-6 | T030, T032, T033 | quiet, day |
| US7-1, US7-11, US7-12 | T038, T039, T040 | quiet, perm; check 2, check 4; M7, not made |
| US7-3, US7-4, US7-6, US7-7 | T040 | check 2, check 4, check 5; M7, not made |
| US7-2, US7-13 | T040 | M7, not made |
| US7-5, US7-8, US7-9, US7-10, US7-14 | T041 | M7, M8, not made; check 3 (US7-10, only the undo bar) |
| US7-15, US7-16 | T040 | M8, not made |
| US7-17 | T040; extra: T054 | check 4 |
| US8-1, US8-2, US8-3, US8-4, US8-5, US8-6 **E** | cut, 2027-01-01 (T042, T043, T044) | none |
| US8-7 **E** | cut, 2027-01-01 (T042, T043, T044) | none |
| US8-8 **E** | cut, 2027-01-01 (T043) | none |
| US8-9, US8-10, US8-11 **E** | cut, 2027-01-01 (T043, T044) | none |
| US9-1, US9-2, US9-3, US9-4 **V** | T045 | check 3, check 5 |
| US9-5, US9-6, US9-7, US9-8, US9-9 **V** *(2027-01-01)* | T053; extra: T054 (US9-7) | `panelPlace.test.js`; check 3 |
| US9-11 **V** *(2027-01-01)* | T053 | check 5 |
| US9-10 **V** *(2027-01-01)* | T041, T053; extra: T054 | check 3 (the undo bar); M8, M12, not made (the others) |
| Edge: trimming, lengths, date limits, midnight | T003, T006, T016 | fields |
| Edge: same date and time, same text twice, inactive person who logged | T010, T013 | act |
| Edge: double click, a message goes away, "Show all" after a delete, a reload keeps the form | T020, T021, T028 | M3, M5 |
| Edge: log against delete, an Activity logged during the wait, deadlock | T010, T011, T014, T015, T027 | conc, del |
| Edge: a link in the panel during the wait | T041 | M8 |
| Edge: the owner changes while a form is open (accepted) | — | accepted, no test |
| Edge: inactive owner, own Account against the Opportunity's owner | T031, T033 | day |
| Edge: next action emptied by someone else, Done by someone else | T025, T026, T027 | done, conc |
| Edge: a save without a change, a new deal, a changed owner | T030, T032 | quiet |
| Edge: a deleted record still shown on My Day or in the panel | T035, T040 | M6, M7 (not-found page of 002, 003) |
| Edge: quick page changes, expired login, "Page not found", focus, width | T040, T041 | M8; expired login: 001 M3 |
| Edge: database down | T021, T035 | M3, M6 |
| FR-001, FR-002, FR-003, FR-004, FR-005, FR-006, FR-007 | T001, T002, T003, T009, T010, T013, T016, T019, T020 | act, fields; M1, M2 |
| FR-008, FR-009, FR-010, FR-011 | T010, T013, T020, T021, T022 | act; M1, M3 |
| FR-012, FR-013 | T011, T014, T022 | del; M4 |
| FR-014 | T010, T013, T021 | act; M5 |
| FR-015 **E** | cut, 2027-01-01 (T042, T043, T044) | none |
| FR-016, FR-019 | T025, T026, T028, T029 | done, act; M5 |
| FR-017, FR-018, FR-020, FR-021, FR-022, FR-023, FR-024, FR-025 | T031, T033, T035 | day; M6 |
| FR-026, FR-027, FR-028 | T026, T030, T032, T038 | quiet, done |
| FR-029, FR-030, FR-032, FR-033, FR-035, FR-048 | T038, T039, T040 | quiet; M7, M8 |
| FR-031, FR-034 | T041, T045, T053 | M7, M8 |
| FR-036 **V** | T045, T053 | `panelPlace.test.js`; check 3 |
| FR-037, FR-038, FR-039, FR-042 | T004, T007, T016, T027, T034, T039 | perm |
| FR-040; a hidden record is never locked (FR-039, SC-006) | T010, T011, T015, T027 | conc |
| FR-041 | T012 and each task that adds an endpoint | access |
| FR-043 | T023, T036, T041 | M9, M10 |
| FR-044 | T008, T025, T047 | every T file |
| FR-045 | T005, T010, T013 | act |
| FR-046, FR-049 | T021, T013 | act; M1, M3 |
| FR-047 | T021, T028, T035, T041 | M5, M6 |
| SC-001 | T020, T021 | M1 |
| SC-002, SC-003 | T017, T034, T039 | timing |
| SC-004 | T032, T033 | quiet, day |
| SC-005 | T039 | quiet |
| SC-006 | T007, T016, T027, T034, T039 | perm |
| SC-007 | T012 and each task that adds an endpoint | access |
| SC-008 | T014, T022 | del; M4 |
| SC-009, SC-010, SC-013, SC-014 | T051 | M5, M6, M8, M9, M10 |
| SC-011 | every phase end, T050 | full suite |
| SC-012 | T051 | M13 (open, before Jan 5) |
| Q1 (no CHECK, exactly one record) | T001, T009, T010, T016 | fields |
| Q2 (`try_again` for 14 and 28) | T011, T015, T018 | conc |
| Q3 (saved, but the list could not be loaded) | T021 | M3 |
| Addition 1 (an older load never overwrites a newer change) | T021, T028, T035 | M5, M6 |
| Addition 2 (maximum height of the panel) | T041 | M8 |
| Addition 3 (46 with a fixed number of queries) | T010, T013 | act |
| Addition 4 ("Quiet test" deals used again) | not valid since 2027-01-01 | demo data of 010 |
| E1 to E10 (2027-01-01) | E1: no task; E2, E3: T041, T045, T053; E4: T038, T040; E5 to E7: T035; E8: T031, T033, T035; E9: T035, T036; E10: T040, T041, T045 | day; five checks |
| REVIEW.md, own check, independent review, status (plan phase 8) | T046, T047, T048, T049, T050, T052 | — |
| Dated notes in 001 to 004 (research §11) | T018, T024, T025, T037 | — |
