---

description: "Task list for 013 Activities Page"
---

# Tasks: Activities Page

**Input**: `specs/013-activities-page/`: [spec.md](./spec.md), [plan.md](./plan.md), [research.md](./research.md),
[data-model.md](./data-model.md), [contracts/api.md](./contracts/api.md), [quickstart.md](./quickstart.md)

**Tests**: required (constitution V), written before the code they test.

**Organization**: the phases of plan.md. The three stories share one endpoint and one page, so they are built together; each
task names its story. "§" = a section of research.md. A1, B1 to B8, C1 to C6 = checks of quickstart.md. EC = Edge Cases of the spec.

**Format**: `- [ ] ID [P?] [Story] Description`. **[P]** = the files do not overlap with other open tasks. **(developer)** = done by
the developer, not by the chat. Tasks for the whole feature have no story label.

## Rules

- **One phase = one VS Code chat.** At the start: read `CLAUDE.md`, `PROJECT_CONTEXT.md`, the constitution, `REVIEW.md`, the 013
  documents and `specs/015-japanese/contracts/texts.md`. Check `git branch --show-current` = `013-activities-page`. Never read
  `backend/.env`.
- **A commit is never a task.** The finished phase is committed as step 0 of the next prompt, after the review of the developer. No
  commit, push or merge without the developer.
- **Never two pytest runs at the same time**: they share one test database.
- **The full suite** runs once in phase 1 and once in phase 3, in the background. In phase 2 it runs only if `backend/app` changed.
  *(2026-12-30)* It also runs once in phase 2b, because `backend/app` changes there.
- **No old test is changed, deleted or made less strict.** `test_activity_concurrency.py`, `test_opportunity_concurrency.py` and
  `test_lead_concurrency.py` stay unchanged. New cases in `test_access_rules.py` and `test_role_matrix.py` are allowed.
- **Stop and ask the developer** if an old test must change, if the timing test fails, or if a migration or a new package seems needed.
- PowerShell 5.1: one command per line.

---

## Phase 1: Backend, tests first (US1, US2, US3)

**Goal**: endpoint 57 `GET /api/activities/recent` works, with rights, filters and "Show more".

**Independent test**: `uv run pytest tests/test_recent_activities.py`, then A1.

### Tests

- [X] T001 [US1] New `backend/tests/test_recent_activities.py`, part 1, the list: the order date, time, id; the exact fields, no `allowed`; an inactive person who logged; an Opportunity whose Account is hidden: neither its name nor its id is in the answer; the empty answer, also when hidden ones exist; the same number of queries for 3 and 50 entries, the second with more records, owners and people (FR-002, FR-003, FR-004, FR-007, FR-008; US1-2, US1-3, US1-5, US1-8, US1-10; §5, §6)
- [X] T002 [US3] Same file, part 2, "Show more": the trap (more than 50 of the same date and second, some with other microseconds, some with exactly the same time, on both sides of the 50th entry); exactly 50, 51 and 120 entries, also with a filter; hidden ones before, between and after: every answer, with `next`, equals the answer after the hidden ones are deleted; between two steps: logged, deleted, hidden, the last entry deleted, the last entry hidden, all older ones gone (FR-008, FR-013, FR-014; US3-1 to US3-6, SC-002, SC-003, EC "same time"; §2, §3)
- [X] T003 [US2] Same file, part 3, the filters: each `view` with each `type`; "mine" after a change of the owner; "mine" of a CEO is empty (FR-010, FR-011, FR-012; US2-2, US2-3, US2-5, US2-6, US2-7)
- [X] T004 Same file, part 4, refusals: 403 with `refuse` for `account` and for `opportunity`; the calls with `spy`; an inactive user gets 401. 422 with the exact field and message: unknown and empty `view` and `type`; `after` empty, very long, not ASCII; each part (date, time, id) in a wrong form and with an impossible value (2026-02-30, hour 25, id 0 and 2147483648); all wrong values together. Also: the earliest and the latest possible date and time give 200, never a server error; **one changed but correct place as a Sales Rep: 200, and only visible entries**; a wrong value of a user whom the check refuses gives 422, not 403 (FR-021, D9, D15; US1-11; §2, §4; contracts/api.md "Errors")
- [X] T005 [P] New `backend/tests/test_recent_activities_timing.py` in the style of `test_activity_timing.py`, which does not change: 5,000 Activities, as Sales Manager who sees 2,000 of them and as CEO who sees all; the first 50, the next 50 and a new filter, each under 2 seconds (SC-005; §7)
- [X] T006 [P] `backend/tests/test_access_rules.py`: only a new entry for `GET /api/activities/recent` in `PROTECTED_ENDPOINTS` (FR-021)
- [X] T007 [P] [US1] `backend/tests/test_role_matrix.py`: only new cases, with "recent" in their names: every person of `SEES`, with every `view` and `type`. The fixture `world` does not change, and its data is not enough: all its Activities are Calls, and "mine" would be empty for everyone. So the new case logs its own Activities: all four types, on Accounts and on Opportunities, some by the viewer on a visible record and some by the viewer on a hidden one (the CEO and the Administrator have none). The expected results are written by hand from the table, never taken from the answer (FR-007, FR-009, FR-011; US1-7, US2-2, US2-3, SC-001)
- [X] T008 Run the new files and the new cases once, one after the other, before any code. Write into "Results" which tests were red, which were already green, and why:

  ```powershell
  cd backend
  uv run pytest tests/test_recent_activities.py
  uv run pytest tests/test_recent_activities_timing.py
  uv run pytest tests/test_access_rules.py -k "recent or listed"
  uv run pytest tests/test_role_matrix.py -k recent
  ```

  Expected: `test_every_api_route_is_listed` is green, because the route does not exist yet. The two cases of the new entry are red, with 405 instead of 401: today the address matches only `DELETE /api/activities/{activity_id}`. Every other new test is red; one that is green needs a reason

### Code

- [X] T009 `backend/app/schemas/fields.py`: the message "This place in the list is not valid. Please open this page again." In the group `server` of `frontend/src/i18n/ja.json`: 「一覧の位置が正しくありません。このページを開き直してください。」. For `view` and `type` use the two messages that exist (FR-018, FR-021; §11)
- [X] T010 [US3] New `backend/app/services/activity_places.py`: make a place from an Activity, and read one. First the exact form (only ASCII digits, fixed lengths, the id 1 to 10 digits), then a real date and time, then `is_id`. Rules of the three parts: data-model.md, "The place in the list". No signature, and `security.py` does not change (FR-014, FR-021, D15; §2)
- [X] T011 [US1] `backend/app/schemas/activity.py`: the answer with `activities` (`ActivityValues`, without `allowed`) and `next`. `backend/app/services/activity_service.py`: move the order and the loading from `list_for_record` into one small helper that both lists use; endpoint 46 gives the same answers. Then the new list: first the three values are checked, all wrong ones together (422), then `require(user, "read", "activity")`, `visible_records`, then `view` and `type`, then the place; read 51, send 50, `next` only when there was a 51st (FR-002, FR-003, FR-004, FR-007, FR-008, FR-011 to FR-014; §1 to §6)
- [X] T012 [US1] `backend/app/routers/activities.py`: endpoint 57; `view`, `type` and `after` come as plain text, so our own messages are given (FR-021; contracts/api.md)

### Proof

- [X] T013 One after the other, then the times into "Results" (SC-005, SC-007, FR-020):

  ```powershell
  cd backend
  uv run pytest tests/test_recent_activities.py
  uv run pytest tests/test_recent_activities_timing.py -s
  uv run pytest tests/test_texts.py
  uv run pytest
  ```

  The last one once, in the background. Expected: no failed test. `git diff --stat -- backend/tests` shows only the two old files with new cases
- [X] T014 [US3] **(developer)** The data of Ken (quickstart section 2), then A1. (2026-12-30) A1 checked by the developer

**Stop 1**: report and stop.

---

## Phase 2: The page (US1, US2, US3)

**Goal**: "Activities" in the menu opens the page, with cards, filters and "Show more", in both languages.

**Independent test**: B1 (US1), B2 (US2), B3 (US3).

The project has no test tool for the frontend, so the page itself has no automatic test. The check of the texts is red first, in
each task that brings new texts. `npm run build` runs this check by itself, so **each of T015 to T020 ends with `npm run texts:check`
and `npm run build` green**. A task with new texts runs `texts:check` once before it adds them, and writes the texts that it names into
"Results". Then it adds them to `texts` in `frontend/src/i18n/ja.json`, and its own technical words, each with a reason, to
`frontend/scripts/texts.mjs`.

- [X] T015 [US1] First the card: new `frontend/src/components/ActivityCard.jsx` with the read-only part of `ActivityItem` and `TYPE_ICONS`; `ActivityItem` in `frontend/src/components/ActivitiesSection.jsx` uses it and gives its messages and buttons as `children`. The HTML of the section stays the same, element for element; `load`, `runOnActivity`, `clickMark` and the focus effect do not change. In `frontend/scripts/texts.mjs` the three entries for `activity.record.name`, `activity.text` and `activity.next_action` move to the new file; the reason of `activity.record.name` now names an Account or an Opportunity (FR-003, FR-020; §8)
- [X] T016 [US1] New `frontend/src/pages/ActivitiesPage.jsx`, the first load: the cards with the line "Account:" or "Opportunity:" and the link, without `fromAccountId`; "Loading…"; the two sentences of the empty page; a failed load shows only the message. No button that changes data, no rule for a role. `frontend/src/App.jsx`: the address `/activities`. `frontend/src/nav.js`: "Activities" with `mark` and `ActivitiesIcon`, after Opportunities and before Users. New text: "Activities are logged on the page of an Account or an Opportunity." (FR-001 to FR-006, FR-009, FR-015, FR-016; US1-1 to US1-5, US1-9 to US1-12; §10)
- [X] T017 [US2] Same page, the filters: the buttons "All" / "Logged by me" with `aria-pressed` in a named group, and the list "Type". One counter for all requests: only the latest answer counts. A change at once clears the entries, `next` and both messages, also after a failed load. The text for an empty list follows the filters of the answer shown. New texts: "Logged by me", "All types", "Which Activities", "No Activities match the filters." (FR-010, FR-012, FR-015, FR-017; US2-1 to US2-4, US2-7 to US2-9; §10)
- [X] T018 [US3] Same page, "Show more": sends `next` unchanged; a ref against the double click; an id already on the page is not added again; `aria-disabled` while it runs; the message with `role="alert"` directly above the button; the focus on the first new entry, or on the last entry when nothing new came, but only when the focus is still on the button or nowhere. New text: "Show more" (FR-013, FR-014, FR-016, FR-017, D10, D13, D16; US3-1, US3-7 to US3-9, EC "double click"; §10)
- [X] T019 [US1] `frontend/src/styles.css`: at most 3 lines, only for `.activities-page .activity__text`; long names and texts without spaces wrap; the filters fit at 375 px (FR-005, FR-019; US1-6, EC "very long name"; §9)
- [X] T020 The texts as a whole: the 6 texts in `ja.json` are exactly those of the table "New texts" in the spec, every new exception in `texts.mjs` has a reason, and no `useEffect` of the page depends on the language (FR-018; §11)
- [X] T021 All commands, results into "Results". `git status` shows no change in `backend/app`; if there is one, the full suite runs too (FR-018, SC-006, SC-007):

  ```powershell
  cd frontend
  npm run texts:check
  npm run texts:prove
  npm run texts:list
  npm run build
  cd ..\backend
  uv run pytest tests/test_texts.py
  ```

- [X] T022 **(developer)** Read the new lines of `specs/015-japanese/word-list.md`: the 6 texts and the message of the server. Lines that only moved from `ActivitiesSection.jsx` to another heading are not new (FR-018). (2026-12-30) The developer read the 7 texts and confirmed them
- [X] T023 **(developer)** B1 to B7, in Japanese; before B6 step 1 of Rin (quickstart section 2). What the checks find is fixed one point at a time, and the developer repeats that check. (2026-12-30) B1 to B7 correct

**Stop 2**: report and stop.

---

## Phase 2b: The total number (US1, US2, US3)

*(2026-12-30, added after the browser check B2: D17, D18.)*

**Goal**: "Total: {count}" above the cards says how many visible Activities match the filters.

**Independent test**: B8.

- [X] T031 The documents first: spec.md (D17, D18, the note at D4, US3-1, Edge Cases, FR-008, FR-012 to FR-014, "New texts", SC-002, SC-005), plan.md, research.md, data-model.md, contracts/api.md, quickstart.md (B8, C2, C6), this file
- [X] T032 Tests, red once, reasons into "Results". `backend/tests/test_recent_activities.py`: the answer has exactly `activities`, `next` and `total`; 0, 1, 50, 51 and 120 entries; each `view` with each `type`; hidden ones on an Account and on an Opportunity, also when all are hidden; after a change of the owner; `null` with `after`; the same number of queries for 3 and 50 entries, one less with `after`. `test_role_matrix.py`, only the "recent" cases: the number is the size of the expected set written by hand. `test_recent_activities_timing.py`: the first request with the number for 2,000 and 5,000 visible Activities, under 2 seconds (FR-008, FR-012, FR-013, FR-014; SC-001, SC-002, SC-005; §3, §5)
- [X] T033 `backend/app/services/activity_service.py`: in `recent_activities` count from the same query, after `visible_records`, `view` and `type`, before the place, the order, the joins and the limit, and only without `after`. `backend/app/schemas/activity.py`: `total`. Comments that say no number is sent (FR-008, FR-012 to FR-014; §3, §5)
- [X] T034 `frontend/src/pages/ActivitiesPage.jsx`: `total` of the first answer in the same state as the entries; one small muted line between the filters and the cards, only when there are entries. The focus, the counter, the double click and the messages do not change. New text "Total: {count}" in `ja.json`, after `texts:check` was red once. `frontend/scripts/texts.mjs`: put back the space in the entry of `ActivityForm.jsx` that was lost by accident (FR-012 to FR-014, FR-018; US3-1; §10, §11)
- [X] T035 Proof, one after the other: the three test files (`test_role_matrix.py` with `-k recent`), `test_texts.py`, `texts:check`, `texts:prove`, `texts:list`, the build, then the full suite once in the background. Numbers and times into "Results" (SC-005, SC-007)
- [X] T036 **(developer)** B8, and read the new line "Total: {count}" in `specs/015-japanese/word-list.md` (FR-018). (2026-12-30) B8 correct, the new text read

**Stop 2b**: report and stop.

---

## Phase 3: Final phase

**Goal**: reviewed, proved, documented, Converged and merged.

- [X] T024 `/code-review high` and `/security-review`, **each in its own chat, report only**. Areas: the place and the trap; the shared helper and endpoint 46; hints about hidden records (`next`, the total number, messages, Account of an Opportunity); the total number: counted from the same query as the list, only visible ones, not again with "Show more"; wrong `after` values; the counter, double click and focus of the page; the section of 009 unchanged; the tests: what could pass by mistake. (2026-12-30) `/security-review`: no findings; accepted: the answer time and note A. `/code-review high`: six small findings, all to be fixed in T025
- [X] T025 Sort the findings with the developer, then one fix prompt: a test first where one is possible, the spec first if a rule changes. The developer looks again where a screen changed. (2026-12-30) Findings 1 to 6 are fixed; the rest is accepted (research.md §10: the message stays above the button). Checked again by the developer in C3
- [X] T026 Everything once more: the full suite once, in the background; after it `npm run texts:check`, `npm run texts:prove` and `npm run build` in `frontend`. Numbers into "Results". `git diff --stat main -- backend/tests` shows only two new files and two old ones with new cases (FR-020, SC-007)
- [X] T027 **(developer)** C1 to C6, with C6 as the very last one; before it steps 2 and 3 of Rin (quickstart section 2), after it "Clean up" (FR-005, FR-012, FR-014, FR-017, FR-021; US1-6, US2-8, US2-9, US3-5, US3-8). (2026-12-30) C1 to C6 correct, also the way back in B4. The check of the empty page with Rin (B6) was done on the same evening before C6, because Rin was created only then
- [X] T028 Documents: `PROJECT_CONTEXT.md` (the 013 row, at most 600 characters; build order: 013 done, 011 now; "Finished features"), `PROJECT_HISTORY.md` (a few lines at the end, with the date), `README.md` (013 done, 011 next), a dated note at the end of `specs/009-activities/spec.md` that 013 is built. `specs/015-japanese/contracts/texts.md` only if something in it is no longer right
- [X] T029 `/speckit-converge`. New tasks are done and it runs again until it says Converged; then "Converged" goes into the 013 row. (2026-12-30) Converged: 21 FR, 7 SC, 30 scenarios, 11 edge cases, no gaps, no new tasks
- [X] T030 **(developer)** The pull request and the merge into `main`. 011 starts only after it. (2026-12-30) pull request #8, merge commit 1906d37

---

## After the merge: the cards side by side

*(2026-12-30, decided by the developer: D19. Built on the branch of 011, between its phases 3 and 4.)*

- [X] T037 The documents first: spec.md (D19, the note at FR-019), the note in "Connected effects" of `specs/011-opportunity-filters/spec.md`, this file. Then only `frontend/src/styles.css`: a grid for the cards under `.activities-page`; `.activity-list` and `.activity` do not change, so the pages of an Account and an Opportunity stay as they are. Proof: `npm test`, `texts:check`, the build, and the built page in headless Edge. Numbers into "Results" (FR-019, D19, SC-006). (2026-12-30) done. Browser check of the developer (2026-12-31): all correct

---

## Dependencies

- The phases run in their order: 1, 2, 2b, 3.
- T001 to T007 before T008, and T008 before T009. Then T009, T010, T011, T012, T013 in this order.
- T015 before T016, then T017, T018, T019, T020 in this order. T021 before T022 and T023.
- T031 before T032, then T033, T034, T035, T036 in this order. T023 and T036 before T024.
- T024 before T025, T025 before T026 and T027, T028 before T029, T029 before T030.
- **Parallel** ([P]): T005, T006 and T007, beside each other and beside T001 to T004 (writing, not running). T024: the two chats
  may run at the same time, because they only read and run no tests.
- **Smallest useful result**: US1 (T001, T004, T006 to T016, T019 to T023). Phase 2b adds only the number. US2 and US3 share its endpoint and page, so all three are
  merged together.

## Results

Filled in while building.

**Red before the change**

| Task | Red | Already green, and why |
|---|---|---|
| T008 | 142: all 131 of `test_recent_activities.py`, both timing tests, the 2 cases of the new entry in `test_access_rules.py`, the 7 "recent" cases in `test_role_matrix.py`. All because the address did not exist: 404 `not_found`. T008 expected 405 for the 2 access cases, but `errors.py` answers every 405 as 404 | 1: `test_every_api_route_is_listed`, because the route did not exist yet, so nothing was missing in the list |
| T016 | 1 text: "Activities are logged on the page of an Account or an Opportunity." | The other texts of the page were already in the app |
| T017 | 4 texts: "Logged by me", "Which Activities", "All types", "No Activities match the filters." Also the technical words `all`, `mine`, `type` | "All" and "Type" were already in the app |
| T018 | 1 text: "Show more". Also the technical word `after` | |
| T032 | 85, all because the answer had no `total`: 76 of `test_recent_activities.py`, the 7 "recent" cases in `test_role_matrix.py`, both timing tests | 77 of `test_recent_activities.py`: all are refusals of part 4 (401, 403, 422) and the two that only look at the status or at the calls of the central check. No entry list is read there, so `total` changes nothing |
| T034 | 1 text: "Total: {count}" | |

**Other results**

| Task | Result |
|---|---|
| T013 | `test_recent_activities.py` 131 passed; timing 2 passed; `test_texts.py` 18 passed; full suite 4631 passed in 8:07 (4489 before + 142 new), none failed. After it only a docstring in `routers/activities.py` changed; the list and text tests were run again: 149 passed |
| T013, times (limit 2 s) | Sales Manager, 2,000 visible: first 50 0.140 s, next 50 0.026 s, Visit 0.018 s, Logged by me 0.016 s. CEO, 5,000 visible: 0.022 s, 0.021 s, 0.019 s, 0.011 s |
| T013, extra checks | `npm run texts:check` OK (86 messages of the server). Five mistakes made on purpose, only in memory (place with whole seconds, place without the id, last entry again, order without the id, who logged it may see it): each found by 7 to 23 tests |
| T015, extra check | The old card (from git) and the new one were rendered with the same data: 1,920 combinations of type, record, next action, Done, rights, message and language. The HTML is the same in all of them |
| T021 | `texts:check` OK (65 files, 251 texts, 86 messages of the server); `texts:prove` 750 proofs, 254 texts; `texts:list` written; build OK; `test_texts.py` 18 passed. No change in `backend/`, so no full suite |
| T021, extra check | The built page in headless Edge with invented answers, without login and without the real backend: 35 checks passed (menu, filters, "Show more", focus, double click, late answers, failures, change of language, 3 lines, 375 / 768 / 1280 px in both languages). It does not replace B1 to B7 |
| T035 | `test_recent_activities.py` 153 passed; timing 2 passed; "recent" cases 7 passed; `test_texts.py` 18 passed; `texts:check` OK (65 files, 252 texts, 86 messages of the server); `texts:prove` 752 proofs, 255 texts; `texts:list` written; build OK; full suite 4653 passed in 13:37 (4631 before + 22 new), none failed |
| T035, times (limit 2 s) | Sales Manager, 2,000 visible: first 50 with the total 0.283 s, next 50 0.059 s, Visit 0.062 s, Logged by me 0.056 s. CEO, 5,000 visible: 0.065 s, 0.057 s, 0.062 s, 0.030 s |
| T035, corrected | In the first run after the code 1 test was red, by a mistake in the test: it compared a request directly after a commit (the test session reads the user once more) with one directly after another request. Now both are directly after another request: "Show more" needs exactly one query less |
| T035, extra check | The built page in headless Edge with invented answers: 15 checks passed (the number at the start, after "Show more", after a failure, at the end, in English without a request, with a filter, while loading, with an empty list, after a failed load, when nothing more is found; focus; 375 / 768 / 1280 px). It does not replace B8 |
| T025, before the fixes | The built page in headless Edge with invented answers. (a) Double click, then the request fails: 1 request, but the focus is lost (on the body), and Enter does nothing. (b) The first request fails before the second click, which hits the button (also on a retry, where the message is already there): 2 requests |
| T025, after the fixes | (a) 1 request, the focus is on the button, Enter tries again. (b) 1 request, the focus is on the button, Enter tries again. Also correct: a normal click, Enter, Space, the focus after success, a double click with success, D13, D16 |
| T025, accepted | (b2) At the first failure the new message moves the button down by 59 px, and the button is 38 px high. A second click at the same place then hits the message, not the button: 1 request, but the focus is lost. A stopped backend answers in 5 to 56 ms through the proxy of Vite, so the new step of C3 can meet this. Decision of the developer (2026-12-30): accepted, the message stays directly above the button; one more click tries again (research.md §10) |
| T026 | Full suite 4653 passed in 9:59, none failed; `texts:check` OK (65 files, 252 texts, 86 messages of the server); `texts:prove` 752 proofs, 255 texts; `texts:list` written, no change; build OK. `git diff --stat main -- backend/tests`: two new files, and `test_access_rules.py` and `test_role_matrix.py` with new cases only (971 lines added, none removed) |
| T037 | `npm test` 160 passed; `texts:check` OK (68 files, 272 texts, 86 messages of the server); build OK; no backend change, so no pytest. The built page in headless Edge with invented answers: 4270 checks passed. Columns: 375 px 1; 768 px 1 (2 with the menu hidden); 1280 and 1920 px 3. Every width from 320 to 1920 px in steps of 5, menu shown and hidden: never more than 3, never fewer than at a smaller width of the same layout, never sideways. The pages of an Account and an Opportunity: HTML and picture the same as before in 16 comparisons. Found and fixed: with one column the ring after "Show more" was cut off at the bottom edge of the window, also before this change (`scroll-margin`) |

*Note (2027-01-01, 010): note B of the security review (the browser may keep a copy of answers) is closed by `cache: 'no-store'` in `frontend/src/api.js` (010, FR-027, TC-08).*

## Coverage

| Requirement | Tasks, checks | Requirement | Tasks, checks |
|---|---|---|---|
| FR-001 | T016; B6 | FR-012 | T003, T011, T017, T032 to T034; B2, B3, B8, C3 |
| FR-002 | T001, T011 | FR-013 | T002, T011, T018, T032 to T034; B3, B8 |
| FR-003 | T001, T011, T015, T016; B1 | FR-014 | T002, T010, T011, T018, T032 to T034; B8, C2, C6 |
| FR-004 | T001, T011; B1 | FR-015 | T016, T017; B2, B6 |
| FR-005 | T019; B1, C1 | FR-016 | T016, T018; B3, B7 |
| FR-006 | T016; B1 | FR-017 | T017, T018, T025; B3, C3, C4, C6 |
| FR-007 | T001, T007, T011; B2 | FR-018 | T009, T016 to T018, T020 to T022, T034 to T036; B5, B7, B8 |
| FR-008 | T001, T002, T011, T032, T033; B8 | FR-019 | T019, T037; B5 |
| FR-009 | T007, T016; B2 | FR-020 | T013, T015, T025, T026, T035; B4 |
| FR-010 | T003, T017; B2 | FR-021 | T004, T006, T009, T010, T011, T012; C5 |
| FR-011 | T003, T007, T011; B2 | | |

| Scenario | Tasks, checks | Scenario | Tasks, checks |
|---|---|---|---|
| US1-1 | T016; B6 | US2-4 | T017; B3 |
| US1-2 | T001; B1 | US2-5 | T003 |
| US1-3 | T001, T015; B1 | US2-6 | T003; B2 |
| US1-4 | T016; B1 | US2-7 | T003, T017; B2 |
| US1-5 | T001; B1 | US2-8 | T017; C3 |
| US1-6 | T019; B1, C1 | US2-9 | T017; C4 |
| US1-7 | T007; B2 | US3-1 | T002, T018, T032 to T034; B3, B8 |
| US1-8 | T001 | US3-2, 3-3, 3-4 | T002 |
| US1-9 | T016; B1 | US3-5 | T002; C2 |
| US1-10 | T001, T016; B6 | US3-6 | T002 |
| US1-11 | T004, T016; B7 | US3-7 | T018; B3 |
| US1-12 | T016; B7 | US3-8 | T018; C3 |
| US2-1 | T017; B2 | US3-9 | T018; B3 |
| US2-2, 2-3 | T003, T007; B2 | | |

| Edge case, success criterion | Tasks, checks | Edge case, success criterion | Tasks, checks |
|---|---|---|---|
| Same date and same time | T002 | Language switched | T020; B5, B7 |
| All older ones gone (D13) | T002, T018; C6 | SC-001 | T007, T032 |
| Wrong value sent directly | T004 | SC-002 | T002, T032 |
| Date changed between two steps | T018 (by reading in T024: no screen can change a date before 009 part 2) | SC-003 | T002; C2 |
| Double click, also when it fails | T018, T025; C3 | SC-004 | B1, B5 |
| Very long name or text | T019; B5 | SC-005 | T005, T013, T032, T035 |
| The way back of a record's page (D12) | T016; B4 | | |
| Changed elsewhere, page open | T016 (no live update; seen in C2) | SC-006 | T021; B5 |
| Inactive or logged out | T004; C5 | SC-007 | T013, T026, T035 |
| Number and cards differ after a change by others (D18) | T032 (`null` with `after`), T034; C2, C6 | Empty list without a number (D17) | T032, T034; B8 |
