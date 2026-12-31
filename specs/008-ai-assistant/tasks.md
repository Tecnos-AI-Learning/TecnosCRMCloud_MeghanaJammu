---

description: "Task list for 008 AI Assistant"
---

# Tasks: AI Assistant

**Input**: `specs/008-ai-assistant/`: [spec.md](./spec.md), [plan.md](./plan.md), [research.md](./research.md), [data-model.md](./data-model.md),
[contracts/api.md](./contracts/api.md), [contracts/functions.md](./contracts/functions.md), [quickstart.md](./quickstart.md)

**Tests**: required (constitution V), written before the code they test.

**Organization**: the four phases of plan.md. The stories share the client, the count and one component, so each task names its story. "§" = a section of
research.md. "functions" = contracts/functions.md. Rounds 1 to 12, A1 to A17, B1 to B6, C1 to C19, D1 to D8 = quickstart.md.

**Format**: `- [ ] ID [P?] [Story] Description`. **[P]** = the files do not overlap with other open tasks. **(VS Code)** = an extra check in the built page in
headless Edge with invented answers; it does **not** count for constitution V. **(guide chat)** = the review by the other Claude chat. **(developer)** = done by the
developer; the rounds in the browser are the written manual browser checks of constitution V. Tasks for the whole feature have no story label.

## Rules

- **One phase = one VS Code chat**; only phase 1 is split into two chats: T002 to T021, then T022 to T028 *(2026-12-31, developer)*. At the start: read `CLAUDE.md`, `PROJECT_CONTEXT.md` (section 6, row 008), the constitution, the 008 documents and
  `specs/015-japanese/contracts/texts.md`. Check `git branch --show-current` = `008-ai-assistant`; never create or switch a branch.
- **Never open `backend/.env`, never name it in a shell command, never ask for the key.** Search only with the Grep, Glob and Read tools.
- **A commit is never a task.** No commit, push or merge without the developer.
- **No old test is changed, deleted or made less strict.** `test_access_rules.py` gets only new entries, and so does `test_hidden_no_wait.py` *(2026-12-31, developer)*. `conftest.py` gets only new fixtures and these lines: the three AI settings
  at its top, `env_file` = `None` after the first read in `pytest_configure` (T004), and `REAL_SEND` (T010). `test_activity_concurrency.py`,
  `test_opportunity_concurrency.py` and `test_lead_concurrency.py` stay unchanged. If an old test must change, also a list of exceptions in `test_texts.py`: **stop and ask**. The same when a
  file under "Not changed" in plan.md, a second package or a migration seems needed.
- **No test reaches the network**, also not on a PC with a real key. Nothing in this list calls the real AI except the developer's rounds.
- **New tests bring their own data**: they make it with the `make_…` fixtures or in the test, and never use data of the developer's database.
- **Red once**: new tests run before their code. Which were red, which were green and why goes into "Results".
- **Never two pytest runs at the same time**: they share one test database. The full suite runs alone, in the background, at the end of phases 1, 2 and 3 (they change `backend/app`) and
  once in phase 4.
- **New texts**: a task with new texts runs `npm run texts:check` once before it adds them to `frontend/src/i18n/ja.json` (red) and once after (green). A new technical word gets an exception
  with a reason in `frontend/scripts/texts.mjs`. Every other task in `frontend/src` ends with `texts:check` green.
- Trial pages and scripts of the (VS Code) checks are not kept in the project. PowerShell 5.1: one command per line.

---

## Phase 1: The summary on the Opportunity (US1, US2, US5)

**Goal**: "Prepare me for a visit" on the Opportunity page, with all rights, limits and failures. Without the Account page (phase 2) and the rough note (phase 3).

**Independent test**: the tests of T027, then rounds 1 to 4. Without a key the app works as before.

### Preparation

- [x] T001 **(developer)** Your key is in the settings file `backend/.env` under the exact name `AI_API_KEY` (quickstart, section 2, points 1 and 2). If it has another name, rename it. Only say "done"; never show the value (D1, D10, FR-034). Done by the developer 2026-12-31; the developer tests the key before phase 1
- [x] T002 `backend/pyproject.toml`, `backend/uv.lock`: `uv add "anthropic>=2.25,<3"`, with the quotes (without them the shell reads `>` and `<` as redirections). It is the only new direct package. Note the installed version in "Results". Also touches: nothing, no code uses it yet (plan, "Primary Dependencies"; research, "Sources")
- [x] T003 Read in the **installed** package: the exact names of its loggers and of those of its HTTP library, the class of its transport and how a client gets another one, how a key, an address and a header are given, and which error classes it has. Write them into `specs/008-ai-assistant/research.md` §4 ("Checked in the installed package", with the version). If something differs from §1, §4 or §10 so much that a decision changes: stop and ask (FR-036; plan, risk 5)
- [x] T004 `backend/tests/conftest.py`, the two safeties, always active (§21). (1) At the top, before anything of `app` is imported: `os.environ` gets `AI_API_KEY=""`, `AI_MODEL="claude-sonnet-5-6"` and `AI_EFFORT="medium"`, so a real key or another setting of the developer is never used. After the first read in `pytest_configure`: `Settings.model_config["env_file"] = None`, so no later read can get a value of the settings file. (2) `socket.getaddrinfo`, `socket.socket.connect` and `BaseEventLoop.create_connection` let through only this PC and the host of the test database. Every other try is refused, written down, and the test fails at its end. Also touches: **every old test** runs with it; run `tests/test_login.py`, `tests/test_config.py` and `tests/test_activity_concurrency.py` once to see that nothing changes (FR-043, SC-009, D14)
- [x] T005 New `backend/tests/test_ai_settings.py`, part 1, the proof of T004: a try on each of the three ways, only with `ai.invalid` and `192.0.2.1`, is refused and written down, and the check at the end of a test then fails. The real functions behind the safety are replaced by ones that only note a call, so nothing leaves the PC in this test, also when it is red. Also: this PC and the test database still work; the key in the settings is empty, and it is **still empty in newly read settings when the variable `AI_API_KEY` is removed**, because the settings file is not read any more (read them with `Settings()`: `load_settings()` would stop, because `DATABASE_URL` is missing then). (The field for the key comes in T007, so this one part is red until then and green after it.) Prove once that it can fail: take one of the three ways out of the list, run, note the red test, put it back. **`ai_client.py` (T010) is not begun before all of this is green** (FR-043, SC-009)

### Settings, client and count

- [x] T006 [US5] `backend/tests/test_ai_settings.py`, part 2. The settings are loaded with `_env_file=None` and with the three variables removed, as `test_config.py` does. No key, empty, only spaces, the placeholder = cannot be used; the three defaults of data-model.md §7 `AI_API_KEY`, `AI_MODEL`, `AI_EFFORT` when the line is missing; each of the five efforts is accepted, a wrong one stops the start with a clear message; an empty `AI_MODEL` and one with only spaces stop the start with a clear message too (D31); printing the settings never shows the key; the placeholder in `.env.example` and in `config.py` is the same. `"ai"`: `true` at the login and at `/api/me` with an invented key, and **not there** (not `false`) without one, for each role. Run, note the red ones (FR-034, FR-035, FR-037, D1, D10, D28, D31; US5-5)
- [x] T007 [US5] `backend/app/config.py`, `backend/.env.example`: the three settings of data-model.md §7. A wrong `AI_EFFORT` and an empty `AI_MODEL` (nothing or only spaces, D31) stop the start with a clear message; a missing line gives the default. Also touches: 001, the start of the app and of the setup command. `config.py` is already a file without screen texts in `test_texts.py`, so the new messages need no exception (FR-034, FR-037, D1, D31; §1, §4)
- [x] T008 [US5] New `backend/tests/test_ai_failures.py`, part 1, the client alone, with `_send` replaced: every stop reason of §1; every kind of error of the package, also one that we do not know; no JSON, a wrong form; the last `text` block is read, not the thinking; each of data-model.md §3 `situation`, `last_events`, `suggestions` missing, empty, with 4,000 and 4,001 characters and with **half of a character pair**; `last_events` is not looked at without an Activity; a slow and a silent answer with a small limit; `AiFailed` has no cause, no context and no text. `guarded` with an error that has a marker word. The **real package**, with the fixture `real_send` (T010), a stand-in for its transport through `ai_client._http_client`, and wrong values in all variables of §4: address, headers and body are right, no tools are sent, nothing of it is in the log with DEBUG on. Run, note the red ones (FR-027, FR-028, FR-036, FR-038, D12; US5-1, US5-2, US5-16)
- [x] T009 [US5] `backend/app/errors.py`: `ai_failed` and `ai_limit_reached` with their messages (§10); `frontend/src/i18n/ja.json`, part `server`: both texts of the table "New texts". Then `tests/test_texts.py` is green (FR-028, FR-030, FR-039)
- [x] T010 [US5] New `backend/app/services/ai_client.py`: `can_be_used`, `ask`, `guarded`, `AiFailed`, and the small function `_http_client()`, which only the test of the real package replaces (functions, sections C and E; §1 to §4, §11). First only `_send` that raises, and in the same step `backend/tests/conftest.py`: `REAL_SEND = ai_client._send` at import; an always active fixture replaces `_send`, writes an unprepared call down and lets the test fail at its end; the fixture `ai` for the tests (an invented key **in the loaded settings object, never in the variables**, a prepared answer, what was received); the fixture `real_send`, which runs after the always active one and puts `REAL_SEND` back, only for the test of the real package. The network safety of T004 is a separate fixture and stays on in this test too (§21). Then the real code: 28 seconds in total with an own event loop, no second try, no tools, the typed text only as data in the user message. T008 is green (FR-027, FR-028, FR-036, FR-037, FR-038, FR-043, D1, D9, D12)
- [x] T011 [US5] `backend/tests/test_ai_failures.py`, part 2, the count: 20 work and the 21st does not; exactly 60 minutes and 61 minutes later; two users; 5 at the same moment with 1 left give exactly 1; a failed call counts. Run, note the red ones (FR-030, D13, D20; US5-6, US5-7, US5-8, US5-9)
- [x] T012 [US5] New `backend/app/services/ai_limit.py`: `LIMIT`, `reserve`, `clear` (functions, section D; data-model.md §6; §7). `conftest.py` calls `clear()` before each test. T011 is green (FR-030, D13, D20)
- [x] T013 [US5] `backend/app/schemas/user.py`, `backend/app/services/auth_service.py`: `"ai": true` next to `allowed`, taken out when it is false. Also touches: 001 and 005, the login and `/api/me`; `test_login.py` and `test_user_roles.py` stay unchanged and green. T006 is green (FR-035, D28; §13)

### Tests of the summary

- [x] T014 [P] [US1] New `backend/tests/test_ai_summary.py`: the received JSON compared **exactly** for a full, an empty, a Won and a Lost Opportunity, with the keys of data-model.md §1; one with an amount and one with the amount 0, both as whole numbers, and dates as `YYYY-MM-DD` texts; empty values are left out; every limit of data-model.md §2 (text of an Activity, description, lost note, Activities, open next actions, Contacts) at the limit and one above, with `left_out`; 35 Activities and an old open next action; the order and `late` of the open next actions; done; no Activity gives `last_events: null` whatever the AI wrote; nothing of FR-014; the language `English` and `Japanese`; the instructions are the same every time, and name the rules of FR-004; their Japanese words are those of `ja.json`; the errors 422 of contracts/api.md for `record` (both ids, none, not a whole number; **no test for `account_id` alone**, see T019) and `language`, all in one answer; a GET of the page sends nothing (FR-003, FR-004, FR-006, FR-008, FR-009, FR-012, FR-013, FR-014, FR-045, FR-046, D3, D4, D19, D22, SC-001; US1-1, US1-3, US1-4, US1-5, US1-6, US1-7, US1-10, US2-11, US6-1)
- [x] T015 [P] [US2] New `backend/tests/test_ai_permissions.py`: one table for Sales Rep, Sales Manager, CEO and Administrator on own, team and other records; `spy` (the central check was asked, with the right action), `refuse`, `hide`; a hidden Account and none of its Contacts, also not an own one; the same result with and without hidden data; not who logged it; a new owner while the page is open; an Activity text with an instruction; after a refusal nothing is sent and nothing counted. New entry for endpoint 58 in `backend/tests/test_access_rules.py` (FR-010, FR-011, FR-016, FR-018, FR-038, FR-042, FR-045, D4, D6, SC-001, SC-002, SC-003; US2-1, US2-2, US2-3, US2-4, US2-5, US2-7, US2-8, US2-9, US2-10)
- [x] T016 [P] [US5] `backend/tests/test_ai_failures.py`, part 3, through endpoint 58: each failure gives the same 503, the login still works, no part of a summary; no key: 503 and nothing sent; the order of the errors of contracts/api.md. **The log**: marker words in key, record, next action and answer; after each success and failure the whole log with DEBUG on has none of them; the same when copying the values, building the data, making its JSON, building our answer or making its JSON raises an error with a marker word: 503, only the short code, nothing from `_unexpected_error_handler`; before the count nothing is counted. New `backend/tests/test_ai_waiting.py`: the test makes its data, ids and headers first, then calls `db.close()`, then sends the request. During the wait no connection of the pool of `test_engine` is checked out (§5) and another session locks and changes the same record at once; 10 requests wait, another user opens and changes a record. Then run T014 to T016 together once, note the red ones (FR-028, FR-033, FR-036, D9, SC-003, SC-004, SC-007; US5-1, US5-2, US5-5, US5-9, US5-15, US5-16, US5-17)

### Server

- [x] T017 [US1] New `backend/app/prompts/visit_summary.txt`: the instructions of FR-004, always the same, with "do not mention that an Account or Contacts are missing" and the Japanese words of the app for stages, types and lost reasons. Saved as UTF-8; T020 reads it (FR-002, FR-004, FR-011, FR-038; US2-11; §9, §24)
- [x] T018 [US1] New `backend/app/services/ai_data.py`: `opportunity_data`, `cut` (functions, section B; data-model.md §1 and §2: the first 1,000 characters, 30 Activities, 20 open next actions, 20 Contacts). Only plain values, no database. The amount is a whole number, the form of `schemas/opportunity.py` (`int | None`), made from the `Decimal` without losing digits, never a `Decimal` or a `float`; dates are `YYYY-MM-DD` texts (FR-008, FR-009, FR-012, FR-013, FR-014, FR-046; §9)
- [x] T019 [US1] New `backend/app/schemas/ai.py`: the request and the answer of 58 and the small model for the AI. The fields of the request are `Any` with our own checks, so `test_texts.py` finds no new kind of field. Both ids are read and checked from the start, so both together give 422 already in phase 1. In phase 1 `account_id` alone also gives 422 "Choose one Account or one Opportunity."; T035 then allows it. No test is written for `account_id` alone in phase 1, because phase 2 would have to change it. `ja.json`, part `server`: "Choose English or Japanese." (FR-039, FR-045; contracts/api.md, 58)
- [x] T020 [US1] New `backend/app/services/ai_service.py`: the order of §5: right → key → read → `guarded`(copy into plain values) → `db.close()` → `guarded`(build the data and its JSON) → count → `ask` → `guarded`(our answer and its JSON). It catches `AiFailed`, writes the one log line `ai_failed=<code>` and raises the 503 after the `except` block. It reads the prompt file once at import with `read_text(encoding="utf-8")`. Reads records only with `record_access.find`, `activity_service.list_for_record`, `permissions.require` and `visible_records`; no rule for a role. Also touches: nothing, `record_access.py`, `activity_service.py` and `permissions.py` do not change (FR-010, FR-016, FR-018, FR-033, FR-036, D6; §5, §8, §11)
- [x] T021 [US1] New `backend/app/routers/ai.py` with 58, `backend/app/main.py`: a normal `def` endpoint that sends the finished bytes as a `Response`, without `response_model` (§11). T014 to T016, `test_access_rules.py` and `test_texts.py` are green (FR-045; contracts/api.md, 58)

### Screen

- [x] T022 [P] [US5] New `frontend/tests/useAiRequest.test.js`: every line of the table of `failureOf` (functions, section F), also an `AbortError`, a `TypeError` and a successful answer without content. Run `npm test`, note the red ones. Extra, does not count for constitution V (FR-028)
- [x] T023 [US5] `frontend/src/api.js`: an optional `signal` in `apiFetch`, and `post: (path, body, options) => apiFetch(path, { method: 'POST', body, ...options })`, nothing else. Without options nothing changes; the body is still read outside the `try`. New `frontend/src/useAiRequest.js`: `failureOf`, and the hook with 30 seconds from the click, one request at a time (a ref, set at once), the number, `drop()` that shows nothing, and an end when the part is left. Every error that is not an `ApiError` gives the message of FR-028. Also touches: **every page** uses `api.js`; without a signal it behaves as before (FR-027, FR-028, FR-029, FR-031, D9; §2, §12, §16, §17)
- [x] T024 [US1] New `frontend/src/components/VisitSummary.jsx` (`kind`, `recordId`, `disabled`), `frontend/src/components/Icons.jsx`, `frontend/src/styles.css`, `frontend/src/i18n/ja.json`, `frontend/scripts/texts.mjs`: the button and "Try again" with `type="button"`, `aria-disabled` while working; the message directly above the button; the four parts, both hints, "Late", the two sentences of the app and the sentence about data that was not read; plain text with line breaks; `lang` only at the three parts of the AI; start, end and failure for a screen reader, no answer moves the focus; "Try again" puts it on the main button; the old summary stays until the new one is there. **13 new texts** in `texts` (with T009 and T019 16 in phase 1) (FR-001, FR-002, FR-003, FR-005, FR-006, FR-007, FR-013, FR-039, FR-040, FR-041, FR-046, FR-047, D2, D3, D5, D11, D16, D21, D22, D24; §16, §19, §20)
- [x] T025 [US1] `frontend/src/pages/OpportunityDetailPage.jsx`: the component between the messages of the page and the details, only when `user.ai` is there, `key` = record id, `disabled` = `delayedDelete.active` (the 5 seconds and the delete itself); when it becomes disabled, `drop()`. Also touches: 003 and 009 (the Activities section still comes directly after the details), 004 ("Undo" keeps the focus) (FR-001, FR-031, FR-032, FR-034, FR-035, D24, D28; §17, §19). *(2026-12-31, while building:)* **no `key`** on the component, see "Results"

### The stand-in and the proof

- [x] T026 First `backend/tests/test_ai_settings.py`, part 3: no file in `backend/app` imports `manual_ai` or anything of `tests`; the file patterns of pytest do not collect `manual_ai.py`. Then new `backend/tests/manual_ai.py` as in functions, section G: an invented key, the prepared answers for the words of a summary (quickstart, section 3), its own limit or `--calls-left`, only `127.0.0.1`, no import of `conftest.py`, nothing happens at an import. Start it once and stop it again (D29; §23)
- [x] T027 All commands, one after the other; numbers into "Results". `git status` shows no change in the three concurrency tests and in the files under "Not changed" of plan.md (FR-044, SC-009):

  ```powershell
  cd backend
  uv run pytest tests/test_ai_settings.py tests/test_ai_summary.py tests/test_ai_permissions.py tests/test_ai_failures.py tests/test_ai_waiting.py
  uv run pytest tests/test_texts.py
  cd ..\frontend
  npm test
  npm run texts:check
  npm run texts:list
  npm run build
  cd ..\backend
  uv run pytest
  ```

- [x] T028 (VS Code) Headless Edge: a summary, a failure, "Try again", a lost connection while the body is read, a double click, leaving the page, delete and "Undo", without `ai`; the focus and the screen reader texts; 375, 768 and 1280 px in both languages. What fails is fixed, and T027 runs again (FR-007, FR-029, FR-031, FR-032, FR-040, FR-041)
- [x] T029 (guide chat) Review of phase 1: the diff and "Results". Its findings are fixed one at a time; after a change in `backend/app` the full suite runs again
- [x] T030 **(developer)** Read the 16 new Japanese texts of phase 1 in the changed lines of `specs/015-japanese/word-list.md` (D25, FR-039)
- [x] T031 **(developer)** The data of quickstart section 4, then **rounds 1 to 4** (A1 to A17) (FR-001 to FR-007, FR-016, FR-028, FR-029, FR-031, FR-032, FR-034, FR-047, SC-004; US1-1, US1-2, US1-4, US1-5, US1-6, US1-7, US1-8, US1-9, US1-10, US1-11, US2-1, US2-4, US2-9, US2-11, US5-1, US5-2, US5-3, US5-5, US5-10, US5-11, US5-12, US5-14, US5-17, US5-18)

**Checkpoint**: the summary works on the Opportunity page. The feature could stop here.

---

## Phase 2: The Account (US3, rest of US2)

**Goal**: the same button and summary on the Account page.

**Independent test**: the tests of T037, then rounds 5 and 6.

### Tests

- [x] T032 [P] [US3] `backend/tests/test_ai_summary.py`, the Account: the received JSON exactly, with data-model.md §1 `opportunities` and the name of the Opportunity at Activities and open next actions; the newest 30 of both together in the order of the page; 25 Opportunities, 8 open, and more than 20 open ones; both orders of data-model.md §2; 20 and 21 Contacts; the order of Contacts and Opportunities is the one of the lists of the Account page; an empty Account (FR-008, FR-009, FR-012, FR-013, FR-046, SC-001; US3-2, US3-3, US3-4)
- [x] T033 [P] [US2] `backend/tests/test_ai_permissions.py`, the Account: the table of the four roles, `spy`, `refuse`, `hide`; hidden Contacts, Opportunities, Activities and next actions; the same result, list and `left_out` with and without them, also when only hidden data is above a limit. `test_a_record_that_someone_saves_is_answered_at_once` also runs with an Account. `backend/tests/test_hidden_no_wait.py`: the entry of `account_id` for 58 changes from 422 to `MISSING` (404), and its comment "Only in phase 1" goes. Run T032 and T033 once, note the red ones (FR-010, FR-011, FR-016, FR-018, FR-042, SC-001, SC-002, SC-003; US2-1, US2-5, US2-6, US2-7)

### Code

- [x] T034 [US3] `backend/app/services/ai_data.py`: `account_data`, with data-model.md §1 `opportunities` and §2 (20 Opportunities, first the open ones, then the newest closed ones) (FR-008, FR-009, FR-012, FR-013, FR-014)
- [x] T035 [US3] `backend/app/schemas/ai.py`, `backend/app/services/ai_service.py`: 58 takes exactly one of `account_id` and `opportunity_id`, so `account_id` alone is allowed now (T019), and an unknown one gives 404: the changed entry of T033 in `test_hidden_no_wait.py` is green; own small queries for Contacts and Opportunities through `visible_records`. T032 and T033 are green (FR-010, FR-016, FR-018, FR-045; §8)
- [x] T036 [US3] `frontend/src/components/VisitSummary.jsx`: the name of the Opportunity at an open next action, as typed; `frontend/scripts/texts.mjs`: the exception for this name, with its reason; `frontend/src/pages/AccountDetailPage.jsx`: the component as in T025, also with `disabled` = `delayedDelete.active`. **New part (D33, 2026-12-31):** in `VisitSummary.jsx`, so on both pages, one hint near "Made by AI. Please check." when `summary.language` is not the language of the app and no request is running; only from these values, without an own state or effect, without `lang`, not in the two places for the screen reader. **1 new text**, in `frontend/src/i18n/ja.json` (`texts`), `texts:check` red before it. *(2026-12-31:)* **no `key`** here either: `ActivitiesSection` beside it already has the key `account.id`. Also touches: 002 and 009; the pages of Contacts and Leads do not change; on the Opportunity page only the hint is new (FR-001, FR-002, FR-031, FR-032, FR-039, FR-046, D2, D33)

### Proof

- [x] T037 The commands of T027 again and `npm run texts:prove`, with the full suite at the end, alone; numbers into "Results" (FR-044, SC-009)
- [x] T038 (VS Code) Headless Edge: the Account page with a summary, a failure, names of Opportunities, delete and "Undo", 375, 768 and 1280 px in both languages. The hint of D33 on both pages: after a switch it is there and no request goes out, after switching back and while a request runs it is not there, and at once when the language was switched while the AI worked (FR-032, FR-039, FR-041, FR-046, D33)
- [x] T039 (guide chat) Review of phase 2, as T029
- [x] T040 **(developer)** `specs/015-japanese/word-list.md`: read the one new Japanese text of this phase, the hint of D33 (D25, FR-039)
- [x] T041 **(developer)** **Rounds 5 and 6** (B1 to B6) (FR-001, FR-011, FR-039, FR-046, D2, D33; US2-5, US2-6, US3-1, US3-2, US3-4, US3-5, US6-2)

**Checkpoint**: the summary is complete on both pages. The feature could stop here.

---

## Phase 3: The rough note (US4, rest of US5)

**Goal**: a rough note fills in the "Log activity" form. Saving stays as in 009.

**Independent test**: the tests of T052, then rounds 7 to 12.

### Tests

- [x] T042 [P] [US4] New `backend/tests/test_ai_note.py`: the received JSON is exactly data-model.md §4 `today`, `weekday`, `types`, `note`; 01:00 on 2027-01-01 in Japan gives Friday; data-model.md §5 `note`: missing, no text, empty, only spaces, 2,000 and 2,001 characters, line breaks, emojis, half of a character pair; each of data-model.md §4 `type`, `activity_date`, `text`, `next_action`, `due_date` valid and wrong by itself, the others stay; all five `null` is a success; a Japanese note gives the stored English type; the instructions say "language of the note" and "count from today in Japan"; nothing is saved (FR-015, FR-020, FR-021, FR-022, FR-023, FR-024, FR-045, D8, D13, D17; US4-2, US4-5, US4-6, US4-7, US4-10, US4-11, US6-5)
- [x] T043 [P] [US4] `backend/tests/test_ai_permissions.py`: endpoint 59 with the table of the four roles on an Account and an Opportunity, `spy`, `refuse`, `hide`; the CEO gets 403, Taro 404, nothing sent and nothing counted. `backend/tests/test_access_rules.py`: a new entry for 59. `backend/tests/test_hidden_no_wait.py`: two entries for the ids of 59 (`account_id`, `opportunity_id`), and the same no-wait test for 59 (`number` 59) in `test_ai_permissions.py`. `backend/tests/test_ai_failures.py`: 59 with each failure; 12 summaries and 8 notes count together; the log of T016 with a marker word in the note; a wrong note counts nothing (FR-017, FR-018, FR-020, FR-028, FR-030, FR-036, FR-042, D7, SC-001, SC-003, SC-004; US4-10, US4-12, US4-13, US4-14, US5-2, US5-6, US5-9, US5-16)
- [x] T044 [P] [US4] New `frontend/tests/roughNote.test.js`: the 20 cases of functions, section A, each with `lastPut` and unchanged inputs, and `isTyped`. Then run T042 to T044 once (first pytest, then `npm test`), note the red ones. Extra, does not count for constitution V (FR-022, FR-025, FR-026, D18, D26, D27)

### Server

- [x] T045 [US4] New `backend/app/prompts/rough_note.txt` and `note_data` in `backend/app/services/ai_data.py` (data-model.md §4 `today`, `weekday`, `types`, `note`). The file is UTF-8 and is read as the other one in T020: once at import, `read_text(encoding="utf-8")` (FR-015, FR-023, FR-024, FR-038, D17)
- [x] T046 [US4] `backend/app/schemas/ai.py`, `backend/app/services/ai_service.py`, `backend/app/routers/ai.py`: 59. The input is data-model.md §5 `note`. The answer: data-model.md §4 `type`, `activity_date`, `text`, `next_action`, `due_date`, each through its function of `schemas/fields.py`, a wrong one becomes `null`. The right is `find(…, "create", ask_as="activity")`. The same order and guards as in T020. The message for 2,001 characters is a whole sentence, not `length_message` (§18). `ja.json`, part `server`: "Rough note is required." and "Rough note must be at most 2,000 characters." T042 and T043 are green (FR-015, FR-017, FR-018, FR-020, FR-021, FR-022, FR-033, FR-036, FR-045, D7, D13)

### Screen

- [x] T047 [US4] New `frontend/src/roughNote.js`: `isTyped`, `applyAnswer` with the five steps of functions, section A. T044 is green (FR-022, FR-025, FR-026, D18, D26, D27; §15)
- [x] T048 [US4] New `frontend/src/components/RoughNote.jsx`, with `frontend/src/components/Icons.jsx`, `frontend/src/styles.css`, `frontend/src/i18n/ja.json`, `frontend/scripts/texts.mjs`: the field, its hint, "Fill in with AI" and "Try again", **both with `type="button"`, so they never save**; its messages directly above the button, and the hint "Made by AI. Please check." next to them, or alone when there is no message (D30). Working, message, hint and start are **props**; it does not call `useAiRequest`. A wrong note at the field with `FieldError` and `aria-describedby`; the rules for focus and screen reader as in T024. **5 new texts** in `texts` (with T046 7 in phase 3) (FR-005, FR-019, FR-020, FR-026, FR-028, FR-039, FR-040, FR-041, FR-047, D30; §16, §18)
- [x] T049 [US4] `frontend/src/components/ActivityForm.jsx`: `RoughNote` above the other fields, inside the `fieldset`, only when `user.ai` is there. It passes working, message, hint and start from `ActivitiesSection.jsx` on to `RoughNote`. The focus still goes to "Text", `FIELD_ORDER` and `formFailure` do not change. Also touches: 009 part 1, the form without the AI stays the same (FR-017, FR-019, FR-034, FR-044; US4-15)
- [x] T050 [US4] `frontend/src/components/ActivitiesSection.jsx`: calls `useAiRequest` for the note, so `save()` and `cancelForm()` can call `drop()`; `note`, `noteResult`, `lastPut` and `aiChanged` next to `form`, all new when the form opens, with `reset()` of the hook (no old message). The error of the note comes from `failure.note` of the hook. `aiChanged` becomes true with the first answer that changed the form and stays true until the form is closed, also after an answer without a change, a failure, `drop()` or a failed "Save" (D30). Working, message, hint and start go as props to `ActivityForm`. The answer is applied to the values of the moment it arrives: `onAnswer` belongs to the render of the click, so it must read the **current** `form`, `lastPut` and `note` (a ref or a functional update), never the old values of the click. Nothing watches the next action while the user types (D27 d). `drop()` in `cancelForm`, when `disabled` begins, and in `save()` **after** `if (disabled || savingRef.current) return` and **before** the early return for a half-typed date. `save()` still sends only `form`. Also touches: 009 part 1 (loading, messages, focus, `inert` stay) and 004 (after "Undo" note and values are there) (FR-005, FR-019, FR-021, FR-025, FR-026, FR-031, FR-032, FR-044, D8, D27, D30; §14, §15, §17; data-model.md §8)

### The stand-in and the proof

- [x] T051 `backend/tests/manual_ai.py`: the words for a note, also `[nodate]` and `[onlydate]` (quickstart, section 3). Start it once and stop it again (D29; §23)
- [x] T052 The commands of T027 again, with `tests/test_ai_note.py` in the first line and the full suite at the end, alone; numbers into "Results". `git status` shows no change in the three concurrency tests, `activity_service.py`, `routers/activities.py` and `schemas/activity.py` (FR-044, SC-009) *(2026-12-31, developer: the full suite and what did not run move to T065, before the merge; see "Results")*
- [x] T053 (VS Code) Headless Edge: the form with and without `ai`; each word of the stand-in as an invented answer; the hint "Made by AI. Please check." is not there before the first change, stays after an answer without a change, after a failure and after a failed "Save", and is gone in a form that is opened again (D30); Enter and both AI buttons never save; "Save" with a half-typed date while the AI works; typing in the form and in the note while the AI works: what was typed stays (T050); the request to endpoint 47 has the same fields as before; the focus; 375, 768 and 1280 px in both languages (FR-005, FR-019, FR-021, FR-022, FR-031, FR-040, FR-041, FR-044)
- [x] T054 (guide chat) Review of phase 3, as T029
- [x] T055 **(developer)** Read the 7 new Japanese texts of phase 3 in the changed lines of `specs/015-japanese/word-list.md` (D25, FR-039)
- [x] T056 **(developer)** **Rounds 7 to 12** (C1 to C19) (FR-005, FR-017, FR-019 to FR-022, FR-025, FR-026, FR-028, FR-030 to FR-032, FR-047, D26, D27, D30, SC-004; US4-1, US4-2, US4-3, US4-4, US4-5, US4-8, US4-9, US4-10, US4-11, US4-12, US4-14, US4-15, US4-16, US4-17, US4-18, US4-19, US5-4, US5-6, US5-13, US5-14, US5-18) *(2027-01-01, developer: short version, 5 checks; see "Results")*

**Checkpoint**: both functions work.

---

## Phase 4: Final phase (US6 complete)

**Goal**: measured, reviewed, documented, Converged.

**Independent test**: the full suite, D1 to D8, 6 summaries and 6 notes.

- [x] T057 (VS Code) The speed: with test data, 10 users wait in the stand-in of `backend/tests/test_ai_waiting.py`, and another user opens an Opportunity, an Account and its Activities. Each under 2 seconds; the times into "Results" (FR-033, SC-007; US5-15)
- [x] T058 **(developer)** The 12 checks with the real AI (quickstart, section 8, "The real AI"): first the 6 summaries, then the 6 notes, with `medium`. One line for each. If more than one is too slow: delete the 6 Activities of the notes, `low`, restart, all again in the same order. A screenshot of a good summary for the demo (FR-004, FR-023, FR-024, D14, D23, SC-005, SC-006) *(2027-01-01, developer: short version, 4 checks; see "Results")*
- [x] T059 The result of T058 into "Results" and `research.md` §1. Only if `low` is better: the default in `backend/app/config.py`, `backend/.env.example`, `data-model.md` §7 and its test of T006 (new in this feature) (FR-037, D1, SC-005)
- [x] T060 [P] `specs/009-activities/spec.md`, at FR-006: a dated note, "exception: the button "Fill in with AI" of 008 (D15)". Nothing else in it changes (D15)
- [x] T061 [P] `specs/001-foundation/contracts/api.md` and `specs/005-roles-access/contracts/api.md`: one line at the logged-in user, `"ai": true` only when the AI can be used, else it is not there, with a link to 008 contracts/api.md (FR-035, D28)
- [x] T062 [P] `/code-review high`, in its own chat, **report only**. Starts only when everything before it, also T057 to T061, is committed by the developer's order (a condition, not a task). It reads the committed state and the `REVIEW.md` of the working folder. Areas: `applyAnswer` and D27; late answers, `drop()` and "Save"; errors without a status; the own event loop and the 28 seconds; the count at the same moment; `api.js` for all other pages; what a test could pass by mistake
- [x] T063 [P] `/security-review`, in its own chat, **report only**. The same condition as T062; it also reads the committed state and the `REVIEW.md` of the working folder. Areas: the key; hidden data in what is sent, in the answer, in `left_out` and in messages; texts in the log; text as data; plain text on the screen; `manual_ai.py`
- [x] T064 Sort the findings with the developer, then **one** fix step: a test first where one is possible, the spec first if a rule changes. The checks of a changed screen are repeated *(2027-01-01: no fix step needed, no code changed; see "Results")*
- [x] T065 Everything once more after the fixes: the commands of T052, with the full suite **once**, alone. Numbers into "Results" (FR-042, FR-043, FR-044, SC-001, SC-002, SC-003, SC-009) *(2026-12-31, developer:)* this also covers what T052 and T053 left open for phase 3, see "Results"
- [x] T066 [US6] (VS Code) Headless Edge, both functions as a whole: English and Japanese, a switch at every moment (summary shown, message shown, form filled in, while waiting), 375, 768 and 1280 px, keyboard only (FR-039, FR-040, FR-041, SC-008) *(2027-01-01, developer: **not made**; the checks by hand in T069 replace it, see "Results")*
- [x] T067 (guide chat) Review of the fix step and of "Results"
- [x] T068 **(developer)** `specs/015-japanese/word-list.md`: read the lines that changed since T055, if there are any (D25)
- [x] T069 [US6] **(developer)** **D1 to D8**: first the round with the stand-in, then the one with the real AI, D8 last. Then the clean-up of quickstart section 8 (FR-028, FR-039, FR-040, FR-041, D11, D16, SC-004, SC-008; US5-2, US6-1, US6-2, US6-3, US6-4, US6-5, US6-6, US6-7, US6-8, US6-9) *(2027-01-01, developer: **short version**, the other checks were not made by hand and the clean-up is not done yet; see "Results")*
- [x] T070 Documents: `PROJECT_CONTEXT.md` (row 008 in section 6, at most 600 characters; **section 4: the 008 part and its point under "Connected effects" shorter**, 008 under "Finished features", the build order: 007 is next; section 7 if a start command is new), `PROJECT_HISTORY.md` (a few lines at the end, with the date), `README.md` (008 done, 007 next, the key and that the app works without it), `plan.md` where the code differs (D10, D15; plan, "Project Structure")
- [x] T071 `/speckit-converge`. New tasks are done and it runs again until it says Converged; then "Converged" goes into row 008 of `PROJECT_CONTEXT.md` (constitution V)

---

## Dependencies

- The phases run in their order. After phase 1 or 2 the feature can stop, and the app is complete in itself.
- **Phase 1**: T001 is done (2026-12-31); the developer tests the key before phase 1. T002 to T005 in this order, all before T010; the part of T005 about the removed variable is green after T007. T006 to T013 in this order. T014 to T016 before T017 to T021, these in their order. T022 before T023, then T024, T025. T026 to T031 in this order.
- **Phase 2**: T032 and T033 before T034 to T036, then T037 to T041 in this order.
- **Phase 3**: T042 to T044 first. T045 and T046, T047 to T050, then T051 to T056, each group in its order.
- **Phase 4**: T057 to T061 before the reviews. T062 and T063 start only when everything before them, also T057 to T061, is committed by the developer's order; this is a condition, not a commit task. Then T064, then T065 to T071 in this order.
- **Parallel** ([P]): only writing or reading, never two pytest runs. T014, T015 and T016 (own files; run together once). T022 beside the server tasks. T032 and T033. T042, T043 and T044. T060 and T061. T062 and T063 only read.
- **Stories**: US1 and US2 belong together (phase 1). US3 needs both. US4 needs the client, the count and the hook of phase 1, not US3. US5 is built with each function. US6 is built in every phase and checked in phase 4.
- **Smallest useful result**: phase 1.

## Coverage

Every scenario with its pytest file or the developer's check: quickstart.md, section 9 (73 scenarios, none without one). In this list:

| Story | pytest | Developer |
|---|---|---|
| US1 (11) | T014 | T031 |
| US2 (11) | T014, T015, T033 | T031, T041 |
| US3 (5) | T032 | T041 |
| US4 (19) | T042, T043 | T056 |
| US5 (18) | T006, T008, T011, T016, T043 | T031, T056, T069 |
| US6 (9) | T014, T042 | T069 |

## Results

Filled in while building.

**Red before the change**

| Task | Red | Already green, and why |
|---|---|---|
| T005 | 1: the key without the variable (planned, until T007). Proof: `create_connection` taken out of the list, 3 more red, put back | 9: T004 was already there |
| T006 | 32: no settings, no `ai_client`, no `"ai"` | 9 of T005, and "printing never shows the key" (an unknown setting is ignored) |
| T008 | the whole file: no `app.schemas.ai`, no `ai_client` | none |
| T009 | 1 in `test_texts.py`: two messages without Japanese | 17 others. `texts:check` too: it does not look for missing messages of the server, only `test_texts.py` does |
| T011 | 8, all: no `ai_limit` | none |
| T014 | 84 of 85: no endpoint | "opening the page sends nothing" |
| T015 | 57 of 74, and 2 new cases in `test_access_rules.py` | 17 that expect 404: a missing endpoint gives the same answer as a hidden record |
| T016 | 34 of 34 in part 3, 2 of 2 in `test_ai_waiting.py` | none |
| T019 | 1 in `test_texts.py`: "Choose English or Japanese." | as T009 |
| T022 | the whole new file: no `useAiRequest.js` | the 165 old Node tests |
| T024 | `texts:check`, 18 problems: 13 texts without Japanese, 5 values without an exception | none |
| T026 | 2 of 3: no `manual_ai.py` | "nothing in the app uses the stand-in": nothing used it yet |
| T032, T033 | 146 of 513 (the five files with `-k "ai_ or 58 or every_id"`): the whole Account part, 3 of them in `test_hidden_no_wait.py` (a too large `account_id`) | 367: the tests of phase 1, and 8 new cases of `test_not_one_account`, because phase 1 refused every Account |
| T036 | `texts:check`, 2 problems: the hint of D33 without Japanese, `action.opportunity` without an exception | none |
| T042, T043 | 275 new cases: 171 in `test_ai_note.py`, 64 in `test_ai_permissions.py`, 37 in `test_ai_failures.py`, 2 in `test_access_rules.py`, 1 in `test_hidden_no_wait.py` | cases that expect 404 or no waiting: a missing endpoint gives the same answer; and the calculation of the example in the instructions |
| T044 | the whole new file: no `roughNote.js` | the 183 old Node tests |
| T046 | 1 in `test_texts.py`: two messages without Japanese | as T009 |
| T048 | `texts:check`, 23 problems: 5 texts without Japanese, the others field names, an id and one shown value | none |

**Other results**

| Task | Result |
|---|---|
| T002 | `anthropic` 2.25.0, the only new direct package. With it: `docstring-parser`, `httpcore2`, `httpx2`, `jiter`, `sniffio`, `truststore` |
| T003 | No decision changes. The key goes as `Authorization: Bearer`; a header in `ANTHROPIC_CUSTOM_HEADERS` can replace it, so each call gives it again; traces are switched off (research §4) |
| T010 | The two small models for the AI's answer (`schemas/ai.py`) came here, not in T019, because T008 needs them. There are two: without an Activity the AI is not asked for `last_events` |
| T014, T015 | Proof, each put back: the hidden Account sent: 6 red; the Contacts of a hidden Account sent: 6 red; the id of the owner sent: 6 red |
| T016 | Proof, each put back: the data logged at DEBUG: 16 red; no `db.close()`: 1 red; `AiFailed` raised inside `except`: 40 red; the 503 raised inside `except`: 7 red. In these tests SQLAlchemy stays at INFO, because at DEBUG it prints every row that is read |
| T025 | **Differs from the plan: no `key`.** `ActivitiesSection` beside it already has `key={o.id}`. With two equal keys React left old copies on the page and built the Activities section again at every render, so an open form would lose its text. T028 found it. The page itself has `key={id}`, so another record still starts new |
| T026 | The unchanged script ran with invented data in the **test** database, with a guard in the process that refuses and notes every try to leave this PC: only local connections. No word 200 (English and Japanese), `[fail]` 503, `[slow]` 10 s, `[never]` 503 after 28 s, `[html]` and `[long]` 200, 25 more calls 200, `--calls-left 1`: 200, then 429. The guard was proved with `ai.invalid` and `192.0.2.1` |
| T027 | Five AI files **345 passed**; `test_texts.py` 18 passed; `npm test` 183 passed; `texts:check`, `texts:list`, `texts:prove` (818 proofs) and build OK, all npm commands again after the fixes of T028. **Full suite: 5050 passed, 1 failed**: `test_hidden_no_wait.py::test_every_id_of_the_app_has_an_entry`, because the two ids of endpoint 58 are not in its list. The developer allowed new entries there (next line) |
| T027, finished | `test_hidden_no_wait.py`: two new entries for the ids of 58, no existing line changed. New test in `test_ai_permissions.py`: another open transaction has locked the Opportunity; 7 cases (3 hidden: 404, 4 visible: 200), each answered in less than 1 second. These two files and `test_access_rules.py`: **1100 passed**. **Full suite, alone: 5066 passed** in 9:46. No change in the three concurrency tests and in the files under "Not changed" |
| T027, proof, put back | `record_access.find` replaced in the test by one that locks the row first (`FOR UPDATE`): 7 of 7 red, "the summary waited for the lock on the record" |
| T028 | Real build: 137 of 137 alone. In the last run, beside two other Edge processes, 134 of 135: "Undo" was not there in "delete and Undo". Cause not proved (probably the load); this check alone 40 times: 560 of 560. Development with StrictMode: 124 of 124, without the two cases "connection lost while the body is read", because the proxy of Vite keeps such an answer open |
| T028, faults found and fixed | The key (T025). After a double click on "Try again" the second click landed beside the button and took the focus away: this one second click is now stopped |
| T028, broken copies (built outside the project) | No `pointer-events: auto`: the double click loses the focus. No `drop()` at "Delete": "Undo" loses the focus and the answer appears. An old answer counts: a false failure message at "Delete", after "Undo" and after a failed delete. The key of T025: language, delete, leaving, new load, "Try again". Timer not cleared: "a late timer". No focus at "Try again": 11 red. Second click not stopped: 6 red. Double click not looked at: 1 red. No check of a running request: 2 red |
| T029, T030, T031 | 2026-12-31: review by the guide chat without findings; the 16 Japanese texts are OK (developer); rounds 1 to 4, A1 to A17, all passed (developer) |
| T034, the Opportunity did not change | `opportunity_data` against the version of phase 1, 3,000 random inputs: the same JSON, byte for byte. The old exact tests are green without a change |
| T032 to T035, broken copies (outside the project) | Hidden Opportunities sent: 8 red; hidden Contacts sent: 19 red; limit before the rights: Opportunities 2 red, Contacts 2 red; no right asked for Opportunities: 8 red; closed ones in the order of the page: 6 red; 21 Opportunities sent: 6 red; no name at an Activity: 8 red; a long lost note counts as left out: 1 red; no `db.close()`: 2 red |
| T037 | Five AI files 503 passed; `test_texts.py` 18 passed; `npm test` 183 passed; `texts:check`, `texts:list`, `texts:prove` (820 proofs) and build OK. **Full suite, alone: 5217 passed** in 10:53. No change in the three concurrency tests and in the files under "Not changed" |
| T038 | Both pages. Real build: 335 of 335. Development with StrictMode: 309 of 309, without "connection lost while the body is read" (as T028). "Undo" was never missing: "delete and Undo" and "a delete that fails" 20 times on each page, 680 of 680. So the cause of the one case in T028 is still not proved |
| T038, broken copies (built outside the project) | The key of `ActivitiesSection` on `VisitSummary`: 64 red on both pages. The hint also while a request runs: 4 red; the hint kept as a state: 8 red; the hint in a place for the screen reader: 18 red. No name of the Opportunity: 2 red. Not disabled on the Account: 6 and 9 red (two runs). No `drop()` at "Delete": 16 red |
| T039, T040, T041 | 2026-12-31: review by the guide chat without findings; the Japanese text of D33 is OK (developer); rounds 5 and 6, B1 to B6, all passed (developer) |
| T051 | The unchanged script ran in the **test** database with the guard of T026 (proved again with `ai.invalid` and `192.0.2.1`): nothing tried to leave this PC. No word and the 7 words for a note: each gives the values of quickstart, section 3. `[fail]` 503, `[slow] [full]` 10 s, `[never] [full]` 503 after 28 s, summaries as before, `--calls-left 2`: 200, 200, 429 |
| T052, what ran | After the server code: `test_ai_note.py`, `test_texts.py`, `test_access_rules.py`, `test_ai_settings.py` and `test_ai_waiting.py` **365 passed**; `test_hidden_no_wait.py` only `-k "58 or 59 or every_id"` **63 passed**; `test_ai_permissions.py` and `test_ai_failures.py` without a failure, in a run with `test_ai_note.py` (657 passed, 10 failed: all 10 were mistakes in the new `test_ai_note.py`, corrected). `npm test` 224 passed, before the last changes in `useAiRequest.js`. `texts:check` and build OK, also after the last fix. `texts:list` OK. No change in the files under "Not changed" |
| T052, what did **not** run | The full suite (**moved to T065, before the merge, decided by the developer**), `texts:prove`, `test_ai_summary.py`, `npm test` after the last changes, `test_ai_settings.py` after the change of `manual_ai.py`, `test_texts.py` after the 5 texts of the screen |
| T053 | Real build, last complete run: **366 passed, 2 failed** (on each page: a double click while the answer comes; one request, but the focus was lost). By mistake another test browser ran beside it. `RoughNote.jsx` was fixed after that. These 2 checks alone after the fix: green (8 of 8 with their neighbours). **The complete run was not repeated after the fix, decided by the developer.** Development with StrictMode, last complete run: **364 passed, 2 failed**, before the fixes of the double click; not repeated after them |
| T053, faults found and fixed | A message that comes or goes moves the buttons. The second click of a double click then landed beside the button (focus lost) or, at 320 to 390 px, on the label "Type" (focus in the select). `ignoreSecondClick()` stops it, for "Try again" of both functions and for "Fill in with AI", also while the AI works (cause found by the guide chat). 14 widths in both languages: 375 of 375 on the Opportunity, before the last change of the order in `press()` |
| T053, accepted | "Prepare me for a visit" has the same fault: with an answer between the two clicks (for example 429) the focus is lost. 2027-01-01: it stays as it is, accepted by the developer |
| T053, broken copies (built outside the project, before the last fix) | Old values in `onAnswer`: 6 red. No `drop()` in `save()`: 8. `drop()` after the early return: 4. No reset at opening: 6. A due date beside a typed next action: 2. No `drop()` in "Cancel": 4. No `drop()` at "Delete": 6. AI button without a type: 18. Hint ends without a change: 4. Second click not stopped: 12 (alone), 356 (beside another browser). Only the press stopped, not the click: 8. The good copy was green, except for the 2 checks above |
| T053, broken copies without a proof | "Double click not looked at" was red only in the 2 checks in which the good copy was red too. "Main button not protected" ran beside another browser. **After the last fix no copy ran**, decided by the developer |
| T054 | 2027-01-01: review by the guide chat, nothing to fix. The guide chat ran `npm test` (224 passed) and `texts:check` (OK) after the last change |
| T055 | 2027-01-01: the 7 Japanese texts are OK (developer) |
| T056 | 2027-01-01: **short version, decided by the developer.** 5 checks, all OK: a typed text stays and the rest is filled in with `[full]`, then "Save"; `[fail]` shows the message with "Try again"; the summary works as before; Sato has no "Log activity" and no rough note; the real AI with the note of C16. **The other checks of rounds 7 to 11 were not made by hand** |
| T057 | 2027-01-01: while 10 users wait for the AI (stand-in, test data), another user opens an Opportunity in 0.014 s, an Account in 0.012 s and its Activities in 0.017 s; each 200, and the 10 were still waiting. One run of `test_ai_waiting.py`, `test_ai_summary.py`, `test_ai_settings.py` and `test_texts.py`: **198 passed** in 31 s. No change in `backend/app` |
| T058 | 2027-01-01: **short version, decided by the developer: 4 checks with the real AI (`medium`) instead of 12, all OK.** Two summaries of "Checkup Deal", one English and one Japanese after a language switch: within 20 seconds, no invented fact, the hint after the switch was there. Two notes, one English and one Japanese: right type, date, language and due date. The forms were cancelled, not saved, so the 60 seconds of SC-006 were not measured. **The other 8 checks were not made.** "Lost Check" and the Account were not checked again |
| T059 | 2027-01-01: `medium` stays, no change in the code |
| T062 | 2027-01-01: `/code-review high`, one small finding: a red error of a failed "Save" stays after the AI filled in the field, until the next "Save", as when a user types. **Accepted by the developer.** The notes of the tool named two findings without describing them; the reviewer read all five areas again and found nothing else |
| T063 | 2027-01-01: `/security-review`, no findings. The guide chat read the central code again, no findings |
| T064 | 2027-01-01: no fix step needed, no code changed |
| T065 | 2027-01-01: `npm test` 224 passed; `texts:check` OK (0 texts without Japanese); `texts:prove` OK (830 proofs); build OK. **Full suite, once and alone: 5572 passed** in 16:39 (10:53 in phase 2; why it was slower was not looked into). This also covers what T052 left open for phase 3. Not run again: `texts:list`, because no text changed, and the headless Edge runs of T053 |
| T066 | 2027-01-01: **not made, decided by the developer.** The checks by hand in T069 replace it |
| T068 | 2027-01-01: no Japanese text changed since T055, so there was nothing to read |
| T069 | 2027-01-01: **short version, decided by the developer.** OK: D2 and D4 (in T058), the messages of the note in Japanese (part of D1), phone width 375 (part of D5). **The other checks of D1 to D8 were not made by hand.** The test data is kept for now |
| T070 | 2027-01-01: `PROJECT_CONTEXT.md`, `PROJECT_HISTORY.md`, `README.md` and `plan.md` |
| T067 | 2027-01-01: review by the guide chat. There was no fix step; commit d48714f changes only five documents, and the numbers in them agree; nothing to fix. The guide chat ran no tests |
| T071 | 2027-01-01: `/speckit-converge` says **Converged**, no findings: 47 FR, 9 SC, 73 scenarios, 25 edge cases, D1 to D33, the plan and the 6 principles of the constitution. Checked by reading; no test, browser, app or real AI was run. SC-005, SC-006 and SC-008 were checked only in the short versions above (T058, T069) |
