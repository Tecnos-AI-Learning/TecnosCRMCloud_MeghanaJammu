---

description: "Task list for 007 Expected Revenue"
---

# Tasks: Expected Revenue

**Input**: `specs/007-expected-revenue/`: [spec.md](./spec.md), [plan.md](./plan.md), [research.md](./research.md),
[data-model.md](./data-model.md), [contracts/api.md](./contracts/api.md), [quickstart.md](./quickstart.md)

**Tests**: required (constitution V), written before the code they check.

**Organization**: the 3 phases of plan.md. US2 and US3 share one endpoint and one chart, so they are built together. "§" = a section of
research.md. B1 to B5 = the browser steps in quickstart section 3.

**Format**: `- [ ] ID [P?] [Story] Description`. **[P]** = the files do not overlap with other open tasks. **(developer)** = done by the
developer, not by the chat. Tasks for the whole feature have no story label.

## Rules

- **One phase = one chat.** At the start: read `CLAUDE.md`, `PROJECT_CONTEXT.md`, the constitution, the 007 documents and
  `specs/015-japanese/contracts/texts.md`. Check `git branch --show-current` = `007-expected-revenue`.
- **Never read `backend/.env`, never ask for the MySQL password.** Search only with the Grep, Glob and Read tools.
- **Commit, push and merge only when the developer says so.** A commit is never a task.
- **Tests during the build**: only the commands in quickstart section 2, each run at most 10 minutes. Never two pytest runs at the same time.
  The full suite runs once, in T025.
- **Old tests** change only as in the spec, "Tests and checks" (D17). Any other one: stop and ask.
- **No** extra proofs, "broken copies", measuring series or rare timing cases.
- PowerShell 5.1: one command per line.

---

## Phase 1: The field Forecast (US1)

**Goal**: every Opportunity has a Forecast, on the form and on the page, in both languages. Home is as before.

**Independent test**: create and edit an Opportunity with each choice and read it on its page.

### Database

- [X] T001 [US1] **(developer)** Stop the backend, then the first block of commands in quickstart section 1, in a terminal: the backup `before-0008.sql` (outside the project), its last line says "Dump completed", and the two numbers of `opportunities` (count, latest `updated_at`) are written down. **No later task starts before the developer says that this is done** (US1-8; §1)
- [X] T002 [US1] The model and the migration together. `backend/app/models/opportunity.py`: `FORECASTS`, `DEFAULT_FORECAST` and the column, as in `data-model.md`, `Opportunity.forecast`, with `default` and `server_default`. New `backend/alembic/versions/0008_forecast.py`: one step, the server default stays; the way back removes the column. Then, in `backend`, one after the other: `uv run alembic upgrade head`, `uv run alembic current` (0008, head), `uv run alembic check` (no differences) (FR-001; US1-8; §1, §2)
- [X] T003 [US1] **(developer)** The last command of quickstart section 1: the same two numbers as in T001, and every Opportunity has "By stage". If not: stop and restore the backup. T004 starts after it (FR-001; US1-8)

### Tests

- [X] T004 [US1] New `backend/tests/test_forecast_field.py`, part 1, create and edit: each choice and a missing one; only the Forecast changed, and nothing else has changed; an edit without it; unknown, `""` and `null` give 422 with the field and the exact message, and nothing changes, for an open and for a closed deal (FR-001, FR-003; US1-1 to US1-4, US1-10; §3)
- [X] T005 [US1] Same file, part 2: a closed deal with a valid Forecast and a new name (the name is saved, the Forecast stays); a form opened as open and saved after the close, with only the Forecast changed (409, nothing saved); Won, Lost and Move keep the value, reopen sets "By stage"; Convert gives "By stage"; a CEO reads it and gets 403 for a change; the list and the board do not have the field (FR-001, FR-004, FR-005, FR-021; US1-5 to US1-7, US1-9, US1-10; §3)
- [X] T006 [P] [US1] The allowed changes in two old tests, nothing else. `backend/tests/test_opportunities.py`: "forecast" in `OUT_KEYS`. `backend/tests/test_texts.py`: the line `"forecasts": opportunity.FORECASTS` in `LISTS`, and 47 to 50 in `test_the_code_was_really_read` (FR-020; D17, SC-006)

### Code

- [X] T007 [US1] `backend/app/schemas/fields.py`: the check `forecast` and its message. `backend/app/schemas/opportunity.py`: the field (`data-model.md`, `Opportunity.forecast`) in create, edit and `OpportunityOut`, not in `OpportunitySummary`. The message in the group `server` of `frontend/src/i18n/ja.json` (FR-003, FR-020, FR-021; §3, §8)
- [X] T008 [US1] `backend/app/services/opportunity_service.py`: create; `add_opportunity` with an optional argument, so that Convert does not change; edit saves it only when it was sent and the deal is open; `to_out`. `backend/app/services/opportunity_stages.py`: only reopen sets the default. No new right, `permissions.py` does not change (FR-001, FR-003, FR-004, FR-005; §3)
- [X] T009 [P] [US1] The choices on the screen: new `frontend/src/forecasts.js` (the three choices and the default; this file and the model name each other in a comment); the group `forecasts` in `frontend/src/i18n/ja.json`; in `frontend/scripts/texts.mjs` the entry for `forecasts.js` and `forecast` in `FIXED_LIST_FIELDS`; the group in the table of `specs/015-japanese/contracts/texts.md` with all three choices (FR-020; §2, §8)
- [X] T010 [US1] `frontend/src/pages/OpportunityFormPage.jsx`: the field Forecast **directly after Stage**, the hint under it, its error message at the field. New: "By stage" is chosen, and it is always sent. Edit: sent only when it was changed. For a closed Opportunity the field is not there. "Forecast" and the hint in `ja.json` (FR-002, FR-003, FR-004, FR-020, D20; US1-1, US1-2, US1-4, US1-5; §3)
- [X] T011 [US1] `frontend/src/pages/OpportunityDetailPage.jsx`: Forecast **directly after Stage**, only for an open Opportunity, shown with `tw("forecasts", …)` (FR-002, FR-004, FR-020; US1-1, US1-2, US1-5, US1-9)

### Checks

- [X] T012 [US1] One after the other, as in quickstart section 2: `test_forecast_field.py`; `test_opportunities.py` and `test_texts.py`; then `npm run texts:check`, `texts:prove`, `texts:list` and `build`. Numbers into "Results" (SC-006)

**Checkpoint 1**: the Forecast can be chosen, saved and read; the tests of T012 are green; Home is as before. Show the developer the default in the
model and in migration 0008 side by side: the two texts are compared by eye, because `alembic check` does not do it. **Stop and report.**

---

## Phase 2: The chart on Home (US2, US3)

**Goal**: Home shows the expected revenue by month, and each role sees its own sum.

**Independent test**: the deals of the example: every bar for Ken (US2), and February for each role (US3).

### Tests

- [X] T013 [US3] New `backend/tests/test_expected_revenue.py`, part 1, with the `clock` fixture: the example of the spec as **one test** with Ken, Mari, Sato, Taro and the Administrator: every bar, part, total and both numbers, written by hand from the table; Taro also has a deal without an amount and one after June, which Ken's numbers do not count. Then the owner of H changes from Rin to Taro, and Mari's bars follow (FR-006, FR-008, FR-009, FR-011 to FR-013, FR-019; US2-1, US2-2, US3-1 to US3-3; SC-001, SC-002)
- [X] T014 [US2] Same file, part 2. Rounding: ¥5 at 50% = ¥3, two such deals = ¥6, an amount of 12 digits stays exact. Borders: yesterday, today, first and last day of the months, the day after the sixth month, the change of the year, midnight in Japan. Won last month, Lost, "Not counted"; without an amount, ¥0, overdue without an amount, after the last month without an amount (both numbers, D18). No deals: six months of 0. Rights: 403 with `refuse`, the calls with `spy` (FR-006 to FR-009, FR-011 to FR-013, FR-019; US2-3 to US2-6; §4, §5)

### Backend

- [X] T015 [US2] New `backend/app/schemas/expected_revenue.py` (the answer of contracts/api.md) and new `backend/app/services/expected_revenue_service.py`: `require`, then `visible_records`, then one query; `clock.today_jst()` once for each request. The amount comes from the database as `Decimal(18, 2)`: **make it an `int` before the calculation**, then only whole numbers, rounded for each deal (FR-006 to FR-009, FR-011 to FR-013, FR-019; §4 to §6)
- [X] T016 [US2] Endpoint 60 `GET /api/expected-revenue`, one task with its test line: first the one line in `PROTECTED_ENDPOINTS` of `backend/tests/test_access_rules.py`, then new `backend/app/routers/expected_revenue.py` and the router in `backend/app/main.py` (FR-019; D17; contracts/api.md)

### Frontend

- [X] T017 [P] [US2] The names of the months: first new `frontend/tests/dates.test.js` (both languages, the change of the year, empty for a missing value), then `formatMonth` in `frontend/src/dates.js` and `frontend/src/i18n/language.jsx`. In `frontend/scripts/texts.mjs`: `SAFE_FUNCTIONS`, `ONLY_FOR_LANGUAGE_FILE` and `long` for `dates.js`. Rules 5 and 9 of `specs/015-japanese/contracts/texts.md` also name `formatMonth` (FR-008, FR-020; US2-8; §8)
- [X] T018 [US2] New `frontend/src/components/ExpectedRevenue.jsx`, and under the welcome in `frontend/src/pages/HomePage.jsx`: heading, key, one list entry for each bar with name, total and the parts above ¥0 as text, then the two lines. An Overdue of 0 and lines of 0 are hidden; the one text when every total is 0; "Loading…"; the message with "Try again", and the focus on the heading. Loaded each time Home is opened; no links; no new request after a language switch; `MY_DAY_EXISTS` stays `false`. The new texts in `ja.json`; an entry in `texts.mjs` only if the code needs it (FR-008, FR-011 to FR-016, FR-018, FR-020; US2-1, US2-2, US2-6 to US2-8; §6 to §8)
- [X] T019 [US2] `frontend/src/styles.css`: the bars with the three different parts (full, striped, with a border), only with the variables that exist. No amber for a part; burnt orange only at "Overdue". The bar has its own line at 375 px, and long amounts wrap inside the card (FR-015, FR-017; US2-9; §7)

### Checks

- [X] T020 One after the other, as in quickstart section 2: `test_forecast_field.py` and `test_expected_revenue.py`; `test_opportunities.py`, `test_access_rules.py` and `test_texts.py`; then `npm test`, `texts:check`, `texts:prove`, `texts:list` and `build`. Numbers into "Results" (SC-001, SC-002, SC-006)
- [X] T021 [US2] **One** headless Edge run with the built page and invented answers, **at most 10 minutes**: 375, 768 and 1280 px with long amounts; no expected revenue, with a line above 0; a failed load, then "Try again"; a language switch without a new request. Stuck or red twice: stop and tell the developer. Result into "Results" (FR-014 to FR-017, FR-020; US2-6 to US2-9)
- [X] T022 **(developer)** First read the 6 texts that are still "Proposed" in the spec, "New texts". Then B1 to B5. After it the chat sets the 6 texts to "Decided" with the date in `spec.md` (FR-002, FR-004, FR-014, FR-017, FR-019, FR-020; US1-1, US1-2, US1-5, US2-1, US2-7 to US2-9, US3-1; SC-003 to SC-005)

**Checkpoint 2**: the chart is on Home in both languages, each role sees its own sum, and B1 to B5 are correct. **Stop and report.**

---

## Phase 3: Last phase

**Goal**: reviewed, proved, documented, Converged and merged.

- [X] T023 `/code-review high` and `/security-review`, **each in its own chat, report only**. Only findings that a user would notice, or that touch rights, data or the key. Areas: hidden money in a bar or a number; the rounding and the borders; the default in the model and in migration 0008 (by eye); a closed deal; the form sends the Forecast only when it was changed; "Try again"
- [X] T024 One fix task, only for the findings that the developer chose: a test first where one is possible, the spec first if a rule changes. Run only the tests of the touched files
- [X] T025 The full suite **once**, in the background, with a time limit of 30 minutes (11 to 17 are normal): `uv run pytest` in `backend`. After it, in `frontend`: `npm test`, `npm run texts:check`, `npm run texts:prove`, `npm run build`. `git diff --stat main -- backend/tests` shows two new files and the three old ones with only the allowed changes. Numbers into "Results" (FR-010, FR-021; SC-006)
- [X] T026 Documents. Dated notes in 003: `spec.md` (out of scope, FR-001, FR-003, FR-018), `contracts/api.md` and `data-model.md` (the field); in 001: `spec.md` (FR-019). `PROJECT_CONTEXT.md` (the 007 row, at most 600 characters; the build order), `PROJECT_HISTORY.md` (a few lines at the end, with the date), `README.md` (007 done, what is next)
- [X] T027 `/speckit-converge`. New tasks are done, and it runs again until it says Converged; then "Converged" goes into the 007 row of `PROJECT_CONTEXT.md`
- [X] T028 **(developer)** The pull request and the merge into `main`. After the merge: delete the backup file `before-0008.sql`

**Checkpoint 3**: 007 is merged and the app works. **Stop and report.**

---

## Dependencies

- The phases run in their order, and the tasks of a phase run in the order of their numbers.
- T001 before everything. T003 before T004. T012 before phase 2. T022 before T023. T025 after T024.
- **Parallel** ([P], writing only, never running tests): T006 beside T004 and T005; T009 beside T007 and T008, but both write into `ja.json`, so
  one after the other there; T017 beside T013 to T016. T023: the two chats may run at the same time, because they only read.
- **Smallest useful result**: US1 (phase 1). US2 and US3 come together with phase 2. All is merged once, after Converged.

## Results

Filled in while building.

| Task | Result |
|---|---|
| T012 | 2027-01-01: `test_forecast_field.py` 56 passed (4.7 s); `test_opportunities.py` and `test_texts.py` 71 passed (5.3 s). `texts:check` OK, 0 texts without Japanese; `texts:prove` OK, 835 proofs; `texts:list` written; the build works |
| T020 | 2027-01-01: `test_forecast_field.py` and `test_expected_revenue.py` 96 passed (8.0 s); `test_opportunities.py`, `test_access_rules.py` and `test_texts.py` 199 passed (11.1 s). Before that, `test_texts.py` was red once (10 tests, one cause: how a line of the new service built "2027-01"); with the developer's yes only that line was changed, no old test. `npm test` 228 passed; `texts:check` OK, 0 texts without Japanese; `texts:prove` OK, 846 proofs; `texts:list` written; the build works |
| T021 | 2027-01-01: one headless Edge run with the built page and invented answers, 18 of 18 checks OK in 5.1 s. Checked: long amounts at 375, 768 and 1280 px in both languages (nothing outside the card, no scrolling to the side, all names, amounts and lines as text); no expected revenue, with a line above 0; a failed load, then "Try again" (the focus is on the heading); a switch of the language in both directions without a new request. Not checked: real data, the two-second goal, leaving Home during the load |
| T022 | 2027-01-01: the developer accepted the 6 texts without a change and did B1 to B5 by hand: all correct. SC-005 (2 seconds) was not measured; it needs the demo data (010). |
| T023 | 2027-01-01, both report only, `main...HEAD` at 95a95ab: `/code-review high` no findings (its tool named "one finding" for the chart component without any content; the chat and the guide chat each read that file and found no bug); `/security-review` no findings. So T024 had nothing to fix |
| T025 | 2027-01-01: the full suite once, 5670 passed in 9:44. `npm test` 228 passed; `texts:check` OK, 0 texts without Japanese; `texts:prove` OK, 846 proofs; the build works. `backend/tests` against `main`: 5 files, two new and the three old ones with only the allowed changes |
| T027 | 2027-01-01: **Converged**, no findings. The code was read against 21 FR, 6 SC, 22 scenarios, 7 edge cases, D1 to D21, the plan, `contracts/api.md`, `data-model.md` and the constitution. No test was run again: the code is the same as in T025. SC-003 and SC-004 rest on T022; SC-005 is not measured until the demo data exists (010) |

## Coverage

| Requirement | Tasks | Requirement | Tasks |
|---|---|---|---|
| FR-001 | T002 to T005, T008 | FR-012 | T013 to T015, T018 |
| FR-002 | T010, T011, T022 | FR-013 | T013 to T015, T018 |
| FR-003 | T004, T007, T008, T010 | FR-014 | T018, T021, T022 |
| FR-004 | T005, T008, T010, T011, T022 | FR-015 | T018, T019, T021 |
| FR-005 | T005, T008 | FR-016 | T018, T021 |
| FR-006 | T013 to T015 | FR-017 | T019, T021, T022 |
| FR-007 | T014, T015 | FR-018 | T018 |
| FR-008 | T013 to T015, T017, T018 | FR-019 | T013 to T016, T022 |
| FR-009 | T013 to T015 | FR-020 | T006, T007, T009 to T011, T017, T018, T021, T022 |
| FR-010 | T025 (the old tests of board, lists, filters and sorting) | FR-021 | T005, T007, T025 (the old tests of 008) |
| FR-011 | T013 to T015, T018 | | |

| Scenario | Tasks | Scenario | Tasks |
|---|---|---|---|
| US1-1 | T004, T010, T011, T022 | US2-2 | T013, T018 |
| US1-2 | T004, T010, T011, T022 | US2-3 | T014 |
| US1-3 | T004 | US2-4 | T014 |
| US1-4 | T004, T010 | US2-5 | T014 |
| US1-5 | T005, T010, T011, T022 | US2-6 | T014, T018, T021 |
| US1-6 | T005 | US2-7 | T018, T021, T022 |
| US1-7 | T005 | US2-8 | T017, T018, T021, T022 |
| US1-8 | T001 to T003 | US2-9 | T019, T021, T022 |
| US1-9 | T005, T011 | US3-1 | T013, T022 |
| US1-10 | T004, T005 | US3-2 | T013 |
| US2-1 | T013, T018, T022 | US3-3 | T013 |

| Success criterion | Tasks | Success criterion | Tasks |
|---|---|---|---|
| SC-001, SC-002 | T013, T020 | SC-006 | T006, T012, T020, T025 |
| SC-003 to SC-005 | T022 | | |
