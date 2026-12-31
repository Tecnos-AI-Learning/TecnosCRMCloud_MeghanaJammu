# Implementation Plan: AI Assistant

**Branch**: `008-ai-assistant` | **Date**: 2026-12-31 | **Spec**: [spec.md](./spec.md)

## Summary

"Prepare me for a visit" on the Opportunity and the Account page, and a rough note that fills in the "Log activity" form.

- **Two endpoints**, 58 and 59 ([contracts/api.md](./contracts/api.md)). Nothing is saved, no table.
- **The server decides what is sent**: only what this user may see, built by one function that the tests compare exactly (research §8, §9).
- **The database connection is given back before the wait** for the AI (§5). The wait is 28 seconds in total, and 30 in the browser (§2).
- **Every failure is the one message**, and nothing of it is in the log (§10, §11).
- **Late answers change nothing**: one small hook for both functions (§17).
- **What the user typed always wins**, and a due date of the AI only stands next to the next action of the same answer (D27): pure functions ([contracts/functions.md](./contracts/functions.md)).

Reasons, sources and rejected choices: [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.13, FastAPI, SQLAlchemy 2.0; React 19, Vite 8, plain JavaScript

**Primary Dependencies**: **one new package, `anthropic` (`>=2.25,<3`)**, only in the backend. Reason: research, "Sources"

**Storage**: MySQL, **no migration**; the count of the calls is in the memory of the server ([data-model.md](./data-model.md))

**Testing**: pytest with a stand-in for the AI, `npm test`, `texts:check`, checks by hand in [quickstart.md](./quickstart.md)

**Target Platform**: as 015 (localhost, Chrome and Edge, 375 / 768 / 1280 px)

**Project Type**: web application, backend and frontend

**Performance Goals**: a page opens in under 2 seconds while 10 users wait for the AI (SC-007); 5 of 6 summaries within 20 seconds (SC-005)

**Constraints**: no old test changes; endpoint 47 does not change; no test reaches the network; only invented data

**Scale/Scope**: 2 endpoints, 2 pages, 1 form, 24 new texts (22 of the spec, 2 messages for wrong input)

## Constitution Check

*GATE: checked before the research and again after the design.*

| Principle | How this plan complies | Result |
|---|---|---|
| I. Always working, in slices | Each phase ends with a working app. Without a key it works as today. Merged once, after Converged. | Pass |
| II. Spec first | Spec clarified (D1 to D31). No code before tasks.md is reviewed. | Pass |
| III. Security by default | Both endpoints need a login and use the central permission check. The key is only in `.env`, is never shown or logged; placeholders in `.env.example`. | Pass |
| IV. Keep it simple | One new package, with its reason. No table, no queue, no new state library. | Pass |
| V. Tested against the spec | Every scenario has a pytest test or a check by the developer (quickstart, section 9). Node tests and checks in headless Edge are extra and do not count. | Pass |
| VI. Original product | Our own words. No name of an AI function of another product. | Pass |
| Technical constraints | Standard error format. One command per line. | Pass |
| Workflow | `/speckit-clarify` done. **`/speckit-checklist` is left out**: optional by the constitution *(2026-12-31, developer)*. `/speckit-analyze` is run. | Pass |

**After the design**: still Pass.

## Project Structure

### Documentation (this feature)

```text
specs/008-ai-assistant/
├── plan.md, research.md, data-model.md, quickstart.md
├── contracts/api.md         # endpoints 58 and 59, errors in their order
├── contracts/functions.md   # the pure functions
├── checklists/requirements.md
└── tasks.md                 # /speckit-tasks
```

### Source Code (repository root)

All files that change. (n) = phase.

```text
backend/
├── pyproject.toml, uv.lock                      # anthropic (1)
├── .env.example                                 # three settings (1)
├── app/config.py                                # the settings (1)
├── app/errors.py                                # ai_failed, ai_limit_reached (1)
├── app/main.py                                  # the new router (1)
├── app/routers/ai.py                            # new: 58 (1), 59 (3)
├── app/schemas/ai.py                            # new (1), note (3)
├── app/schemas/user.py, services/auth_service.py  # "ai": true (1)
├── app/services/ai_client.py                    # new: the only file that knows the package (1)
├── app/services/ai_limit.py                     # new (1)
├── app/services/ai_data.py                      # new: Opportunity (1), Account (2), note (3)
├── app/services/ai_service.py                   # new: rights, reading, order of the checks (1, 2, 3)
├── app/prompts/visit_summary.txt, rough_note.txt  # new: the instructions (1), (3)
├── tests/conftest.py                            # three AI settings at the top, no settings file after the first read, new fixtures: no network, stand-in (1)
├── tests/manual_ai.py                           # new: start script for the checks by hand, not part of the app (D29) (1, 3)
├── tests/test_access_rules.py                   # only new entries: 58 (1), 59 (3)
├── tests/test_hidden_no_wait.py                 # only entries for the ids of 58 (1, 2) and 59 (3)
└── tests/test_ai_summary.py (1, 2), test_ai_permissions.py (1, 2, 3), test_ai_failures.py (1, 3),
    test_ai_waiting.py (1), test_ai_settings.py (1), test_ai_note.py (3)   # new

frontend/
├── src/api.js                                   # optional signal (1)
├── src/useAiRequest.js                          # new: one request, 30 seconds, drop, failureOf (1)
├── tests/useAiRequest.test.js                   # new: Node test of failureOf (1)
├── src/components/VisitSummary.jsx              # new (1), name of the Opportunity (2)
├── src/pages/OpportunityDetailPage.jsx          # (1)
├── src/pages/AccountDetailPage.jsx              # (2)
├── src/roughNote.js, tests/roughNote.test.js    # new: pure functions (3)
├── src/components/RoughNote.jsx                 # new: the field, its button and messages (3)
├── src/components/ActivityForm.jsx, ActivitiesSection.jsx  # (3)
├── src/components/Icons.jsx, src/styles.css     # (1, 3)
├── src/i18n/ja.json                             # (1, 2, 3)
└── scripts/texts.mjs                            # only new exceptions with reasons (1, 2, 3)

specs/009-activities/spec.md                     # dated note at FR-006 (D15) (4)
specs/001-foundation, 005-roles-access contracts # one line: "ai" (4)
specs/015-japanese/word-list.md                  # written by texts:list (1, 2, 3)
PROJECT_CONTEXT.md, PROJECT_HISTORY.md, README.md  # status, the key (4)
```

**Not changed**: `permissions.py`, `record_access.py`, `activity_service.py`, `routers/activities.py`, `schemas/activity.py`, all models, `useDelayedDelete.js`,
`auth.jsx`, the pages of Contacts and Leads.

**Structure Decision**: the layout of 001 to 015, plus `backend/app/prompts/`.

## Phases

| # | Phase | Contains | Ends with |
|---|---|---|---|
| 1 | **The summary on the Opportunity** (US1, US2 without 6 and the Account's part of 5, 7; US5 without the rough note) | settings, package, safeties for the tests, client, count, rights, failures, endpoint 58, the hook and the component | new tests, `test_texts.py`, `npm test`, `texts:check`, build, full suite; checks A1 to A17 (rounds 1 to 4) |
| 2 | **The Account** (US3, the rest of US2) | its data, limits and names of the Opportunities; the button on the page; the hint about the language on both pages (D33) | the same; checks B1 to B6 (rounds 5 and 6) |
| 3 | **The rough note** (US4, the rest of US5) | endpoint 59, the pure functions, the field in the form | the same; checks C1 to C19 (rounds 7 to 12) |
| 4 | **Final phase** (US6 complete) | speed, `low` or `medium`, two report-only reviews, one fix step, full suite once more, documents, `/speckit-converge` | full suite; checks D1 to D8, 6 summaries, 6 notes |

This is the proposed order, without a change. After phase 1 or 2 the feature can stop and the app is complete in itself. Both languages are built in every phase; US6 is
checked in phase 4. Within phase 1 the safeties for the tests come **before** the client.

## Tests

- **`test_ai_summary.py`**: what is sent, compared exactly, for full, empty, Won and Lost records; every limit at the limit and one above; both orders of the Opportunities; 35
  Activities; done; late; `left_out`; the instructions are the same each time; Japanese words as in `ja.json`.
- **`test_ai_permissions.py`**: the four roles on own, team's and other records, both endpoints, with `spy`, `refuse`, `hide`; hidden Account; the same result with and without hidden
  data; nothing sent and nothing counted after a refusal.
- **`test_ai_note.py`**: what is sent; 01:00 in Japan; the note's rules; each of the five values valid and wrong.
- **`test_ai_failures.py`**: every stop reason, every kind of error, broken answers, an empty part; the total time with a small limit; the count (20, 21, 5 at once, 60 minutes, two users);
  the log with marker words, also when building the data, its JSON or our answer fails (research §11); half of a character pair in each of the three texts; the real package without a network, with
  wrong values in the environment.
- **`test_ai_waiting.py`**: no connection and no lock during the wait; 10 waiting, one works.
- **`test_ai_settings.py`**: the four kinds of "no key", a wrong effort, an empty model, `"ai"` there and not there, the safety that stops a test from reaching the network; nothing in `backend/app` imports
  `manual_ai.py` and pytest does not collect it.
- **`roughNote.test.js`** (Node): the 20 cases of [contracts/functions.md](./contracts/functions.md). **`useAiRequest.test.js`** (Node): the table of `failureOf`.

**No old test is changed, deleted or made less strict.** `test_access_rules.py` gets two entries. `conftest.py` gets new fixtures and the lines
of research §21 (the AI settings at the top, no settings file after the first read, the real `_send` kept). If an old test must change, the work stops and the developer is asked.

## What each change also affects

| Change | Also touches |
|---|---|
| **`"ai": true` at the logged-in user** | 001 and 005: the login and `/api/me`. Not there without a key (D28), so their tests stay (research §13). A key put in later shows after a restart and F5. |
| **New settings** | 001: the start and `.env.example`. A wrong `AI_EFFORT` or an empty `AI_MODEL` (D31) stops the start with a clear message, as the other settings. |
| **`signal` in `api.js`** | every page uses `apiFetch`; without a signal its behaviour is the same. `api.post` gets optional third `options`; without them nothing changes. It still reads the body outside its `try`; only `useAiRequest.js` handles the errors from there (research §12). |
| **`db.close()` in the middle of a request** | only in the two new endpoints. `get_db` closes again without harm. |
| **28 seconds in a thread** | 001 to 013: all endpoints use the same 40 threads (research §6). |
| **The summary above the details** | 003 and 009: the Activities section still comes directly after the details. The message area of the page and "Undo" (004) stay above it. |
| **`ActivityForm` and `ActivitiesSection`** | The section calls the hook for the note, so its `save()` and `cancelForm()` can call `drop()` (data-model.md §8). 009 part 1: focus, messages, saving and `inert` stay; checks C1 and C13. The new buttons in the form have `type="button"`; `drop()` stands before the early return of `save()` (research §16, §17). |
| **005** (rights) | read only. A new rule in `permissions.py` applies here by itself. |
| **007** (Forecast) | its spec decides whether the Forecast is sent. The one place is `ai_data.py`, and the test that compares exactly must then change on purpose. |
| **009 part 2** (edit an Activity, My Day) | the edit form can use `RoughNote.jsx`; its spec decides. "Late" gets its Japanese here and is used again there. |
| **010** (demo data) | needs deals with a real history, one old open next action and one deal with more than 30 Activities. |
| **014** (automatic entries) | they would be in the list of the Activities, so also in what is sent; its spec decides. |
| **015** (languages) | `ja.json`, `test_texts.py` (new texts only), the word list. The AI's words for the stages follow `ja.json` by a test. |

## Largest risks

1. **Hidden data is sent** → one function builds everything, exact comparison for each role, the same record with and without hidden data.
2. **The note or an answer gets into the log** → no error leaves `ai_client.py` with a cause, and building the data and our answer has the same guard; a test with marker words and DEBUG on.
3. **The AI is too slow or its thinking uses up the answer** → both give the one message; measured in phase 1 (A2) and phase 4; `AI_EFFORT` and `AI_MODEL` are settings. A screenshot is the backup
   for the demo.
4. **A late answer changes a new form** → the table of research §17, checks A12, A13, C12 to C14.
5. **The package differs from its documentation** → the names of the loggers and of the transport for the test are checked in the installed package first, before the client is written.

## Where the plan makes the spec more exact

- The message of a slow AI comes between 28 and 30 seconds after the click (research §2).
- Two more texts for wrong input: "Rough note must be at most 2,000 characters." = 下書きメモは2,000文字以内で入力してください。 and, only for direct requests, "Choose English or Japanese." =
  英語または日本語を選択してください。 (both Proposed).
- Only spaces count as an empty field (FR-025), because saving removes them.
- "Try again" puts the focus on the main button, because the message with "Try again" goes away.
- Accepted: when 40 users wait for the AI at the same moment, others wait too (research §6).

**Decided by the developer after the review of the plan (2026-12-31)**; the full text is in the spec:

- **D27**: a due date of the AI only stands next to the next action of the same answer. A new answer with only a due date changes nothing (case 16). A new next action without a valid due date empties an
  earlier due date of the AI (cases 17, 18, 20). A typed due date always stays (case 19).
- **D28**: `"ai": true` only when the AI can be used, else it is not there (research §13).
- **D29**: `tests/manual_ai.py` is built as a start script for the developer's checks, not as a part of the app (research §23).

**Decided by the developer after `/speckit-analyze` (2026-12-31)**:

- **D30**: in the form, "Made by AI. Please check." stays from the first change by the AI until the form is closed (research §15).
- **D31**: an empty `AI_MODEL` stops the start; a missing line gives the default (research §1).

**Decided by the developer after phase 1 (2026-12-31)**:

- **D33**: one hint at a summary that is not in the language of the app. Built in phase 2 in `VisitSummary.jsx`, worked out from the values that are there, without an own state or effect.

**Where the code differs from this plan (2027-01-01)**:

- `VisitSummary` has no `key` of its own: the Activities section beside it already has the same one (research §19).
- `test_hidden_no_wait.py` also got entries, for the ids of 58 and 59. This was not planned; the developer allowed it.
- `useAiRequest.js` also has `ignoreSecondClick()`: the second click of a double click does not move the focus (research §16).
- Phase 4 was shorter, decided by the developer: 4 checks with the real AI instead of 12, no run in headless Edge, and only a part of D1 to D8 (tasks.md, "Results").

No question is open.

## Complexity Tracking

No exceptions.
