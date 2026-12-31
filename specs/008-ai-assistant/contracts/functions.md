# Contract: the Pure Functions (008)

No database, no network, no React, no clock inside. So the tests can compare the results exactly.

## A. `frontend/src/roughNote.js`

`form`, `lastPut` and `answer` each have the five keys of the form: `type`, `activity_date`, `text`, `next_action`, `due_date`. In `form` and `lastPut` every
value is a text (empty = `''`). In `answer` it is a text or `null`; the server has checked each one alone.

### `isTyped(value, lastPutValue)` → true or false (FR-025)

True when `value` without spaces at both ends is not empty **and** `value` is different from `lastPutValue`.

### `applyAnswer(form, lastPut, answer)` → `{ form, lastPut, changed }` (FR-022, FR-025, FR-026, D26, D27)

It never changes its inputs. "Kept" = the field has what it had. "Taken" = the field and its `lastPut` get the value of the AI. "Emptied" = the
field and its `lastPut` are `''`. It is called only when an answer arrives, never when the user types (D27 d).

| Step | Field | Rule |
|---|---|---|
| 1 | `type`, `text` | taken, when the AI has a value and the field is not typed |
| 2 | `next_action` | the same. "Taken" also counts when the AI gives the same text as its earlier one. |
| 3 | `activity_date` | kept, when it is typed, the AI has none, or a **typed** due date is before the date of the AI. Else taken for now. |
| 4 | `due_date` | Typed: kept. Not typed, and the **next action was not taken in step 2** (the AI has none, or it is typed, also with the same text): kept (D26, D27 b). Not typed, and the next action was taken in step 2: taken, when the AI has a due date that is not before the date after step 3; else **emptied** (D27 a). |
| 5 | `activity_date` again | when it was taken in step 3, the due date was kept in step 4 and is not empty, and this due date is before it: the field and its `lastPut` go back to what they had. There is no further round. |

`changed` is true when at least one of the five fields has another value than before. The same value again is no change. An emptied due date is a
change when the field had a date. After the first answer with `changed` = true the screen shows "Made by AI. Please check." until the form is closed (D30, research §15); this is not
part of the function.

Step 5 is for a due date that an earlier answer of the AI put in and that stays, because the new answer put in no next action: together the two
dates would not be valid, so the new date is left out.

### Cases that the Node tests must have

Start: type Call, date 2026-12-31, the rest empty. AI = Visit, 2026-12-30, "T", "Call Tanaka", 2027-01-08, if nothing else is said.

| # | Given | Result |
|---|---|---|
| 1 | nothing typed | all five taken, changed |
| 2 | text typed | text kept, four taken |
| 3 | after 1 the text corrected, new values for all | text kept, four new |
| 4 | after 1 the text made empty, or only spaces | five new |
| 5 | next action "Send the quote" typed, no due date | next action kept, due date stays empty, three taken |
| 6 | next action "Call Tanaka" typed (the same text) | due date stays empty |
| 7 | after 1 the next action corrected, new values | next action kept, due date keeps 2027-01-08 (D27 b, d) |
| 8 | due date 2026-12-29 typed | date kept, due date kept, type, text and next action taken |
| 9 | due date of the AI 2026-12-29 | date taken, due date left out |
| 10 | date 2026-12-28 typed, due date of the AI 2026-12-27 | date kept, due date stays empty, type, text and next action taken |
| 11 | nothing typed; the AI has a due date, no next action | due date left out |
| 12 | AI has a next action, no due date | next action taken, due date empty |
| 13 | AI has only `null`; or only values for typed fields; or the same values as before | not changed |
| 14 | an earlier answer put in the date 2026-12-15, "Call Tanaka" and the due date 2026-12-20; the AI now has only the date 2026-12-30, **no next action** and no due date | date keeps 2026-12-15 (step 5), due date keeps 2026-12-20, not changed |
| 15 | the type chosen again as Call | taken (accepted in the spec) |
| 16 | after 1, the AI has only a new due date | left out: next action and due date keep what they had, not changed (US4-19) |
| 17 | after 1, the AI has the next action "Send the quote" and no due date | next action taken, due date emptied, its `lastPut` is empty, changed (US4-18) |
| 18 | after 1, the AI has the next action "Send the quote", the date 2026-12-30 and the due date 2026-12-29 | next action taken, due date emptied, changed |
| 19 | after 1 the due date 2027-01-15 typed; the AI has the next action "Send the quote" and no due date | next action taken, due date keeps 2027-01-15 |
| 20 | after 1, the AI has "Call Tanaka" again and no due date | due date emptied, changed |

In every case the test also compares `lastPut`, and that the inputs did not change.

## B. `backend/app/services/ai_data.py`

| Function | Gives |
|---|---|
| `opportunity_data(…)`, `account_data(…)` | the dictionary of [data-model.md](../data-model.md), section 1, the list of the open next actions for the page, and `left_out` |
| `note_data(note, today)` | the dictionary of section 4 |
| `cut(text)` | the first 1,000 characters, and whether something was cut |

They get plain values (no database objects), already only the visible ones, in the order of the page. The amount is already a whole number (data-model.md, section 1). They are called only
inside the guard of section E.

## C. `backend/app/services/ai_client.py`

The only file that knows the package `anthropic`.

- `can_be_used()` → true when there is a key.
- `ask(instructions, data, answer_model)` → the checked JSON as `answer_model`, or it raises `AiFailed` with a short code. `data` is the finished JSON text. `AiFailed` has no cause, no context
  and no text of the AI. It runs the small async function `_send` under the 28 seconds. The tests replace only `_send` (and put in an invented key), so the time limit, the reading and the
  checking are always the real code.
- `_http_client()` → the HTTP client that `_send` gives to the package. Only the test of the real package replaces it, with a stand-in for the transport.
- In the tests: `conftest.py` keeps `REAL_SEND = ai_client._send` at import. An always active fixture replaces `_send`; the fixture `real_send` runs after it and puts `REAL_SEND` back, only for
  the test of the real package. The network safety is a separate fixture and stays on (research §21).
- Rules for the call: research §1 to §4 and §11.

## D. `backend/app/services/ai_limit.py`

- `LIMIT` = 20. `reserve` reads it at each call, so the stand-in (section G) can use another number.
- `reserve(user_id)` → true and counted, or false. One step under one lock (research §7).
- `clear()` → for the tests, so that no test depends on another one.

## E. The guard: `ai_client.guarded(code, step)`

Runs `step()` and gives its result. Any `Exception` from it becomes `AiFailed(code)`, raised after the `except` block, so without a cause and a context (research §11).
`ai_service.py` uses it for the three steps with texts outside `ask`, in this one order (research §5):

right → key → read → **guarded**(`data`: copy into plain values) → `db.close()` → **guarded**(`data`: build the dictionary and its JSON) → count → `ask` → **guarded**(`answer`: our answer and its JSON)

The steps have no check of a right inside, so 404 and 403 never go through it. `ai_service.py` catches `AiFailed`, writes the one log line `ai_failed=<code>` and raises the 503 after the
`except` block.

## F. `frontend/src/useAiRequest.js`

- `failureOf(error)` → what the screen shows, without React, so a Node test can compare it (research §12):

| Error | Message | "Try again" |
|---|---|---|
| an `ApiError` with 403, 404 or 429 | the message of the server | no |
| an `ApiError` with 422 and the field `note` | goes to the note | no |
| an `ApiError` with 401 | nothing, `api.js` goes to the login page | – |
| **everything else**: `ApiError` with status 0 or 500 and more, any other status, an error that is **not an `ApiError`** and has no status, a successful answer without content | The AI could not answer. Please try again. | yes |

- The hook gives `working`, `failure`, `start(send, onAnswer)`, `drop()` and `reset()`. `onAnswer(answer)` is called once, only for a successful answer with content that still counts
  (not dropped, not too late, the part is still there), in the same step in which `working` ends. `drop()` raises the number first and then stops the request, so the error of its own stop is an old one and shows nothing.
  When the 30 seconds are over, the hook stops the request too, but shows the message.
- *(2026-12-31, while building phase 3:)* `drop()` keeps a message that is already there. `reset()` is `drop()` and clears `failure` too. `ActivitiesSection.jsx` calls it when the form opens,
  so a new form never shows the message of an old one. `VisitSummary.jsx` does not use it.
- `ignoreSecondClick()`, for "Try again" of both functions and for "Fill in with AI": the second click of a double click does nothing, until the next single press (research §16).

## G. `backend/tests/manual_ai.py`, the stand-in for the checks by hand (D29)

A start script for the developer, not a part of the app: `uv run python -m tests.manual_ai [--calls-left N]`. To replace `_send` is not enough: without a key the server answers 503 before
`_send`, and the 20 calls would also stop the checks. So `main()` does this, in this order, and nothing happens when the file is only imported:

1. Put an **invented key** into the environment of this process, before the app is imported. It wins over the settings file, so the real key is never used.
2. Import the app and replace `ai_client._send` with the prepared answers (quickstart, section 3).
3. Set `ai_limit.LIMIT`: without `--calls-left` a number that nobody reaches, else N.
4. Start the app on port 8000, **only on `127.0.0.1`**, without `--reload`.

Rules: it does not import `conftest.py` (that is for the tests and the test database). Nothing in `backend/app` imports it, and pytest does not collect it; a test in `test_ai_settings.py` proves
these two.
