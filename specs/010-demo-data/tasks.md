---

description: "Task list for 010 Demo Data"
---

# Tasks: Demo Data and a Full Check of the App

**Input**: `specs/010-demo-data/`: [spec.md](./spec.md), [plan.md](./plan.md), [research.md](./research.md),
[data-model.md](./data-model.md), [contracts/commands.md](./contracts/commands.md), [quickstart.md](./quickstart.md)

**Tests**: required (constitution V), written before the code they check.

**Organization**: the 3 phases of plan.md. US1 and US4 are one command, so they are built together; US2 and US5 share phase 2. "R" = a section of
research.md, "DM" = a section of data-model.md, "C" = a section of contracts/commands.md. F1 to F9 and G1 = the messages there.

**Format**: `- [ ] ID [P?] [Story] Description`. **[P]** = the files do not overlap with other open tasks. **(developer)** = done by the
developer, not by the chat. Tasks for the whole feature have no story label.

## Rules

- **One phase = one chat.** At the start: read `CLAUDE.md`, `PROJECT_CONTEXT.md`, the constitution and the 010 documents. Check
  `git branch --show-current` = `010-demo-data`.
- **Chats never run `demo.fill` or `demo.run`**, and never open the demo database. Both commands belong to the developer. A chat runs only pytest,
  which uses the test database, and the frontend commands.
- **Never read `backend/.env`, never ask for a password.** Search only with the Grep, Glob and Read tools.
- **The safety check comes first**: no code that removes data is written before T002 and T003 are done and green.
- **Commit, push and merge only when the developer says so.** A commit is never a task.
- **Tests during the build**: only the commands named in the tasks, each at most 10 minutes. Never two pytest runs at the same time. Red twice for
  the same cause, or stuck: stop and tell the developer. (A new test that is red because its code does not exist yet does not count.) The full suite runs once, in T022.
- **No** change of an old test, new package, migration, new setting, headless browser run or extra proofs. If one seems necessary: stop and ask.
- PowerShell 5.1: one command per line.

---

## Phase 1: Fill the database (US1, US4)

**Goal**: one command fills `tecnos_crm_demo` with the eight users and 228 records, or only with the users. Every other database is refused.

**Independent test**: both new test files pass; the developer's first run shows the numbers of C1, and the normal database has not changed.

### The names

- [x] T001 [US1] The web search of D18, **before any code, at most 10 minutes**: each of the 36 names in DM 4 once, and only the name itself, nothing about the project. Without the legal form (株式会社) it counts as the same name. A name that a real company uses is replaced by a reserve name, which is searched first too. Replace it **everywhere** in `data-model.md` (sections 3, 4 and 7 to 9, with the reading and the website) and in `quickstart.md` (also the search words of TC-02 and TC-03). A company of a Lead that belongs to an Account (L11, L14 to L16) changes with it. No reserve name is left, or the 10 minutes are over: stop and tell the developer which names are open. Result into "Results" (FR-011; D18; DM 3, 4, 7)

### The safety check

- [x] T002 [US1] New `backend/tests/test_demo_target.py`, part 1, as in plan.md, "Tests": every refusal of R2 (another host, a host inside the options, the demo database as normal or as test database, other upper and lower case); `tecnos_crm_demo2` as the name that the open connection reports; a password with `@ / : % #` stays the same and only the name differs; the key (at least 32 characters, not the normal one, the same each time, a token of one key is refused with the other, both ways); `check_connection` refuses the test database; no message contains the password or the key. The tests never call `use_demo_database` (FR-002, FR-003, FR-008, FR-026; US1-2, US2-2; SC-002; R2, R4)
- [x] T003 [US1] New `backend/demo/__init__.py` and `backend/demo/target.py`: `Refused`, `demo_values`, `use_demo_database`, `check_connection`, with the exact reasons of F2. It reads the settings with `load_settings()` and changes the environment before anything else of the app reads them. Then run `uv run pytest tests/test_demo_target.py`: **green before T004 starts** (FR-002, FR-003, FR-008, FR-026; US1-2; R1 to R4; C1 messages, C3)

### Tests of the data

- [x] T004 [US1] New `backend/tests/test_demo_data.py`, part 1, on the three days 2027-01-15 10:00, 2027-03-01 00:05 and 2026-12-31 10:00 (Japan), with `replace_all` and the test database: the numbers and owners of DM, the users of DM 2, each row of DM 9, the chart of DM 10 through `get_expected_revenue` for Ken, Mari, Sato and Aiko, and not empty for each Sales Rep; no time in the future, the order of times, exactly one Account or Opportunity for each Activity. The expected values are written by hand from DM, not read from `records.py` (FR-009, FR-010, FR-013 to FR-021, FR-023; US1-1, US1-7, US1-8; SC-003; R7)
- [x] T005 [US1] [US4] Same file, part 2, once each: the field rules through the existing create forms and rules (R8); L11 matches A02 and C04 through `duplicates.py`, and no other open Lead matches; emails and websites only with example.com; a second run after changes by hand gives the same records, and `app_locks` keeps its row (the fixture `db` empties this table too, so the test first adds the row `user_changes` itself; `conftest.py` does not change); only the users, then all data; an owner who is the CEO, and an error in the middle: the old data is still there (FR-001, FR-006, FR-011, FR-012, FR-017, FR-022; US1-3, US1-6, US1-9, US4-1, US4-3; SC-004; R6, R8)

### The data

- [x] T006 [US1] New `backend/demo/records.py`: the values of DM 2 to 8 with the numbers A01, O01 … as names, and the day rules as values (for example "today + 10 (E)"), not as dates. Also the short Japanese texts that DM only describes: the descriptions of Accounts, Opportunities and Leads, the job titles of the Leads, the notes of O32 and L19. O07, O20 and O30 take the description of their Lead (FR-009 to FR-018, FR-022; DM 2 to 8)
- [x] T007 [US1] New `backend/demo/notes.py`, a task of its own: **118 short, polite Japanese notes**, one for each Activity of DM 8, and the 18 next actions. Each fits its type (call, visit, email, note), its day and its place in the story: O01 to O04 follow their outlines exactly, with the visit together with Mari where DM 8 has a `*`, and the 32 notes of O04 make one long project without repeating each other. **No fixed date, month, weekday, season or public holiday, because all dates move**; words such as 来週 only when they fit the days of the next Activity and the due date. Names of people and companies only from DM. Nothing sensitive about a person, no real product or company. At the end: count them for each record against DM 8, and search the file with Grep for 月, 曜 and 年 and read each place (FR-011, FR-012, FR-015, FR-016, FR-022; D9, D17; DM 8)

### The command

- [x] T008 [US1] [US4] New `backend/demo/build.py`: the day rules and `min(time, now)` from one `now`; `remove_all` with `DELETE` in the order of DM 11, never `TRUNCATE`; `add_all` with `users_only`: it asks `permissions.py` for every record before it is sent to the database (D16), gives `created_at` and `updated_at` for every record and updates nothing after the insert, then does the checks of R8, "The command itself". No commit (FR-006, FR-009 to FR-023; US1-7 to US1-9, US4-1; R6 to R8; DM 1, 11; C3)
- [x] T009 [US1] `backend/tests/test_demo_target.py`, part 2, the questions of command 1 with stand-ins for the typing and for the database: `Yes`, `y` and an empty answer end it; two different passwords and a too short one, with their messages; in each of these cases neither the migrations nor `replace_all` are called. For an empty database, also one without tables, Q1 is not asked and the run goes on. One short check: the session of step 2 is closed when the migrations are called (no real lock test). An error of MySQL gives F3, F6 or F7 without user, computer or password (FR-004 to FR-008; US1-4, US1-5; C1)
- [x] T010 [US1] [US4] New `backend/demo/fill.py`: `replace_all` (commit, or rollback and the same error again) and the steps, questions, messages, result and exit codes of C1, with `--users-only`. `use_demo_database()` is the first call; `check_connection` and the count (a table that does not exist counts as 0) in a first session, which is **closed before the questions**; the migrations as in R5, while no session is open; then a **new session**, with `check_connection` again in the same transaction directly before `replace_all`. The password only through `getpass`, checked with the rule of 001 and stored as a hash (FR-001, FR-002, FR-004 to FR-008; US1-1 to US1-6, US4-1; R3, R5, R6; C1)

### Checks

- [x] T011 [US1] [US4] In `backend`, at most 10 minutes: `uv run pytest tests/test_demo_target.py tests/test_demo_data.py`. `git status` shows only files of this feature. Numbers into "Results" (SC-002 to SC-004, SC-007)
- [x] T012 [US1] **(developer)** **Before the first run**: stop the normal app with Ctrl+C and leave it stopped until T013 is finished. Then write down the six numbers and times of the normal database with the command in "The numbers of the normal database" below. **T013 does not start before this is done** (FR-002; SC-002)
- [x] T013 [US1] [US4] **(developer)** The first run, in the folder `backend`, exactly as in "The first run" below: first `--users-only`, then the full command. After it, the command of T012 again: **all six numbers and times are the same as before**. If not: stop, do not run the command again, and tell the chat. Result into "Results" (FR-001, FR-004, FR-005, FR-007, FR-008; SC-002; US1-1, US1-2, US4-1, US4-3)

**The numbers of the normal database** (T012, T013). One line; the password of `tecnos_app` is typed in the terminal, never in the command:

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u tecnos_app -p tecnos_crm -e "SELECT 'opportunities' AS name, COUNT(*) AS number, MAX(updated_at) AS latest FROM opportunities UNION ALL SELECT 'accounts', COUNT(*), MAX(updated_at) FROM accounts UNION ALL SELECT 'contacts', COUNT(*), MAX(updated_at) FROM contacts UNION ALL SELECT 'leads', COUNT(*), MAX(updated_at) FROM leads UNION ALL SELECT 'activities', COUNT(*), MAX(updated_at) FROM activities UNION ALL SELECT 'users', COUNT(*), MAX(updated_at) FROM users"
```

Expected: six lines, each with a name, a number and a time.

**The first run** (T013):

```powershell
uv run python -m demo.fill --users-only
```

Expected: no question about removing, because the database is empty. The password is asked twice and not shown. Some lines `INFO [alembic…]`. Then
`Demo database filled (tecnos_crm_demo), today is <today>.`, Users 8, all other numbers 0, and the eight email addresses with their roles. No password.

```powershell
uv run python -m demo.fill
```

Expected: `The demo database has 8 users and 0 records. All of them will be removed. Type yes to continue:` → `yes`, the password twice. Then 8 users,
20 Accounts, 30 Contacts, 40 Opportunities, 20 Leads, 118 Activities, and the eight email addresses. Remember the password for phases 2 and 3.

**Checkpoint 1**: the tests of T011 are green, the demo database is filled, and the normal database is unchanged. **Stop and report.**

---

## Phase 2: The demo app (US2, US5)

**Goal**: one command shows the app with the demo data, and the normal command works as always.

**Independent test**: the change from the normal app to the demo app and back.

- [x] T014 [US2] `backend/tests/test_demo_target.py`, part 3, the check before the start, with a stand-in for the answers of the database: no tables, an old version of the tables, no users → G1 and the app is not started; a refused address → F2; all right → the line "DEMO DATABASE" and the start at `127.0.0.1:8000` without `--reload` (the start itself is a stand-in too), and the session of the checks is closed by then (FR-024, FR-025; US2-1, US2-4; R5, R10; C2)
- [x] T015 [US2] New `backend/demo/run.py`: `use_demo_database()` first, `check_connection`, the version of the tables only **compared**, at least one user, then this session is **closed** (R5), the line of C2, then `uvicorn.run`. `app.main` is imported inside the function, after the database is chosen. It changes nothing in the database. In `README.md`: both commands, how to change back to the normal app, and that the normal start command stays as it is (FR-024 to FR-026; US2-1 to US2-4; R3, R5, R10; C2)
- [x] T016 [P] [US5] `frontend/src/api.js`: `cache: 'no-store'` in the one `fetch`, nothing else. The text check reads this file: when it stops at `no-store`, add the value to the entry "fixed words of HTTP" of `api.js` in `frontend/scripts/texts.mjs`, and nothing else there (FR-027; US5-1; D14; R11)
- [x] T017 One after the other, each at most 10 minutes. In `backend`: `uv run pytest tests/test_demo_target.py tests/test_demo_data.py`. In `frontend`: `npm test`, `npm run texts:check`, `npm run texts:prove`, `npm run build`. Numbers into "Results" (SC-007)
- [x] T018 [US2] **(developer)** The change, 3 steps. (1) Log in to the normal app, stop it with Ctrl+C, start `uv run python -m demo.run`, refresh the page. → The line "DEMO DATABASE" in the terminal; the login page, no data. (2) Log in as Ken. → The Japanese demo data. (3) Ctrl+C, start `uv run uvicorn app.main:app --reload`, refresh. → The login page again; after the login your normal data. TC-01 to TC-08 come only in phase 3. Result into "Results" (FR-024 to FR-026; US2-1 to US2-3)

**Checkpoint 2**: both apps start with their own command, and no login is valid in the other one. **Stop and report.**

---

## Phase 3: The full check and the end (US3)

**Goal**: the whole app is checked once with the demo data; reviewed, documented, Converged and merged.

**Independent test**: each of TC-01 to TC-08 has a written result.

- [x] T019 [US3] **(developer)** TC-01 to TC-08 in their order, as in quickstart.md, at most about 30 minutes. Write OK, or what was wrong, for each one; the chat puts it into the table "TC-01 to TC-08" below. Also write down the minutes from the start of the fill command in TC-01 step 3 to the login in step 4, without the typing of the password (SC-001). For a wrong result the developer decides: fixed before the merge, or only written down (FR-005, FR-024 to FR-027; US1-1, US2-1 to US2-3, US3-1, US3-2, US4-2, US5-1; SC-001, SC-005, SC-006)
- [x] T020 `/code-review high` and `/security-review`, **each in its own chat, report only**. Only findings that a user would notice, or that touch rights, data or the key. Areas: can any way reach another database (`backend/demo/target.py`, `fill.py`); the order of check, `DELETE` and commit; a password, key or address in a message; the key of the demo app; the question to `permissions.py` for every record; `no-store`. Result into "Results"
- [x] T021 One fix task, only for the findings of T020 and the wrong results of T019 that the developer chose: a test first where one is possible, the spec first if a rule changes. Run only the tests of the touched files. When the demo data or a checked screen changes, the developer runs the fill command and only the touched TC again (US3-2)
- [x] T022 The full suite **once**, in the background, with a time limit of 30 minutes: `uv run pytest` in `backend`. After it, in `frontend`: `npm test`, `npm run texts:check`, `npm run texts:prove`, `npm run build`. `git diff --stat main -- backend/tests frontend/tests` shows only the two new files. Numbers into "Results" (SC-007)
- [x] T023 Documents. `PROJECT_CONTEXT.md`: in "Still open" tick the closed points ("No Accounts yet", SC-003 of 003, SC-003 of 004, `Cache-Control`), but **"Run 010 again" stays open**; the 010 row (at most 600 characters), and the "Open" points in the rows of 003, 004 and 007 that are closed; section 4 (the build order, and 010 moves to "Finished features"). `PROJECT_HISTORY.md`: a few lines at the end, with the date. `README.md`: 010 done, what is next. Dated notes, one line each, where a point is closed: `specs/003-opportunities/quickstart.md` (M2, SC-003), `specs/004-leads/quickstart.md` (SC-003), `specs/007-expected-revenue/spec.md` (SC-005), `specs/013-activities-page/tasks.md` (one new line at the end of its results: note B of the security review, the copy of answers in the browser; until now it stands only in `PROJECT_CONTEXT.md`). A point whose TC was not OK stays open. Check that the results of TC-01 to TC-08 stand below (US3-1)
- [x] T024 `/speckit-converge`. New tasks are done, and it runs again until it says Converged; then "Converged" goes into the 010 row of `PROJECT_CONTEXT.md`
- [x] T025 **(developer)** The pull request and the merge into `main`

**Checkpoint 3**: 010 is merged and the app works. The fill command is run again after 009 part 2 and on January 4 or 5 (quickstart.md, "The morning
of January 5"). **Stop and report.**

---

## Dependencies

- The phases run in their order, and the tasks of a phase run in the order of their numbers.
- T001 before every code. T002 and T003 green before T004 to T010. T011 before T012, T012 before T013, T013 before phase 2.
- T018 before T019. T019 and T020 before T021. T022 after T021.
- **Parallel** ([P], writing only, never running tests): T016 beside T014 and T015. T020: the two chats may run at the same time, because they only read.
- **Smallest useful result**: phase 1 (the filled database) together with phase 2 (the app that shows it). All is merged once, after Converged.

## Results

Filled in while building.

| Task | Result |
|---|---|
| T001 | 2027-01-01: 36 names searched once each, under 1 minute. No company with the same name was found, only similar names. Nothing replaced; no reserve name used |
| T011 | 2027-01-01: `test_demo_target.py` and `test_demo_data.py` together: 77 passed, 0 failed, 6.19 seconds. 118 notes and 18 next actions counted; no date words found in `notes.py` |
| T013 | 2027-01-01, by the developer: `--users-only` gave 8 users and 0 records; the full command gave 8 users, 20 Accounts, 30 Contacts, 40 Opportunities, 20 Leads, 118 Activities. The six numbers and times of the normal database were the same before and after. |
| T017 | 2027-01-01: `test_demo_target.py` and `test_demo_data.py` together: 83 passed, 0 failed, 7.99 seconds. `npm test`: 228 passed, 0 failed. `texts:check`: first stopped at `no-store` (1 problem), after the entry in `texts.mjs` OK (74 files). `texts:prove`: OK (846 proofs). `build`: OK. The last three ran at the same time |
| T018 | 2027-01-01, by the developer: all 3 steps OK. (1) The line DEMO DATABASE in the terminal, and the login page without data after the refresh. (2) Logged in as Ken: the Japanese demo data. (3) Back with the normal start command: the login page again, then the normal data. |
| T020 | 2027-01-01: /security-review: no findings. /code-review high: 1 very low finding, only in the tests: test_demo_target.py used the PC's real date. Fixed in T021 with the fixture clock. T019 had no wrong results. |
| T022 | 2027-01-01: full suite `uv run pytest`: 5753 passed, 0 failed, 9 minutes 31 seconds. `npm test`: 228 passed, 0 failed. `texts:check`: OK (74 files). `texts:prove`: OK (846 proofs). `build`: OK. Changed test files against `main`: only `test_demo_data.py` and `test_demo_target.py` |
| T024 | 2027-01-01: Converged, no findings: 27 FR, 7 SC, 19 scenarios, 11 edge cases, D1 to D19 |
| T025 | 2027-01-01, by the developer: pull request #12, branch `010-demo-data`, merged into `main` (merge commit 21c2cc5) |

**TC-01 to TC-08** (T019)

| No. | Result (OK, or what was wrong) | Date |
|---|---|---|
| TC-01 | OK | 2027-01-01 |
| TC-02 | OK | 2027-01-01 |
| TC-03 | OK | 2027-01-01 |
| TC-04 | OK | 2027-01-01 |
| TC-05 | OK | 2027-01-01 |
| TC-06 | OK | 2027-01-01 |
| TC-07 | OK | 2027-01-01 |
| TC-08 | OK | 2027-01-01 |

Time from the fill command to the login (SC-001): About 2 minutes with typing the password, under 2 minutes without it (estimated by the developer, 2027-01-01). SC-001 met.

## Coverage

| Requirement | Tasks | Requirement | Tasks |
|---|---|---|---|
| FR-001 | T005, T010, T013 | FR-015 | T004, T006 to T008 |
| FR-002 | T002, T003, T010, T012 | FR-016 | T004, T006 to T008 |
| FR-003 | T002, T003 | FR-017 | T004 to T006, T008 |
| FR-004 | T009, T010, T013 | FR-018 | T004, T006, T008 |
| FR-005 | T009, T010, T013, T019 | FR-019 | T004, T008 |
| FR-006 | T005, T008 to T010 | FR-020 | T004, T008 |
| FR-007 | T009, T010, T013 | FR-021 | T004, T008 |
| FR-008 | T002, T003, T009, T010, T013 | FR-022 | T005 to T008 |
| FR-009 | T004, T006, T008 | FR-023 | T004, T008 |
| FR-010 | T004, T006, T008 | FR-024 | T014, T015, T018, T019 |
| FR-011 | T001, T005 to T008 | FR-025 | T014, T015, T018, T019 |
| FR-012 | T005 to T008 | FR-026 | T002, T003, T015, T018, T019 |
| FR-013 | T004, T006, T008 | FR-027 | T016, T019 |
| FR-014 | T004, T006, T008 | | |

| Scenario | Tasks | Scenario | Tasks |
|---|---|---|---|
| US1-1 | T004, T010, T013, T019 | US2-2 | T002, T015, T018, T019 |
| US1-2 | T002, T003, T010, T013 | US2-3 | T015, T018, T019 |
| US1-3 | T005, T010 | US2-4 | T014, T015 |
| US1-4 | T009, T010 | US3-1 | T019, T023 |
| US1-5 | T009, T010 | US3-2 | T019, T021 |
| US1-6 | T005, T010 | US4-1 | T005, T008, T010, T013 |
| US1-7 | T004, T008 | US4-2 | T019 |
| US1-8 | T004, T008 | US4-3 | T005, T013 |
| US1-9 | T005, T008 | US5-1 | T016, T019 |
| US2-1 | T014, T015, T018, T019 | | |

| Success criterion | Tasks | Success criterion | Tasks |
|---|---|---|---|
| SC-001 | T019 | SC-005 | T019 |
| SC-002 | T002, T011 to T013 | SC-006 | T019 |
| SC-003 | T004, T011 | SC-007 | T011, T017, T022 |
| SC-004 | T005, T011 | | |
