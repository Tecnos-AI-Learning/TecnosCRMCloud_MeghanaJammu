# Research: AI Assistant (008)

**Date**: 2026-12-31. The numbers §1 to §22 are the points of the developer's request. Everything about the AI service was looked up on
this day; nothing is from memory. Nothing about this project was sent to a website, and the AI was not called.

## Sources

All pages were read on 2026-12-31. `docs` = `https://platform.claude.com/docs/en`.

| Name | Page | Used for |
|---|---|---|
| S1 | https://pypi.org/project/anthropic/ and https://pypi.org/pypi/anthropic/json | version, licence, packages it needs |
| S2 | docs/models/sonnet-5-6/overview | model name, thinking, default effort |
| S3 | docs/about-claude/pricing | price |
| S4 | docs/build-with-claude/effort | effort, thinking and `max_tokens` |
| S5 | docs/build-with-claude/structured-outputs, with `/schema-rules` and `/troubleshooting` | JSON answers |
| S6 | docs/build-with-claude/handling-stop-reasons | stop reasons |
| S7 | docs/api/errors | error codes |
| S8 | docs/cli-sdks-libraries/sdks/python | timeout, retries, log |
| S9 | the source of the package on GitHub (`anthropic-sdk-python`, main: `_client.py`, `_base_client.py`, `_utils/_logs.py`) | what it reads from the environment |
| S10 | docs/build-with-claude/prompt-engineering/prompting-claude-sonnet-5-6 | typed text as data |
| S11 | docs/manage-claude/api-and-data-retention | what happens with sent data |

**The new package** (constitution IV): `anthropic` 2.25.0 (Dec 22, 2026; Python 3.10 or newer; Apache 2.0; S1). Reason: it is the official
package. It sends the right version header and gives named errors, so we do not write and maintain this ourselves. It is the only direct new
package. It brings `httpx2` (its HTTP library), `docstring-parser`, `jiter`, `sniffio` and `truststore`; `anyio`, `pydantic` and
`opentelemetry-api` are already there. Rejected: our own HTTP requests (we would write the errors and headers ourselves).

## §1 The call: model, thinking, answer format, stop reasons, errors, price

**Facts**

- `claude-sonnet-5-6`. Thinking is always on; to turn it off gives an error 400. The default effort is `medium` (S2, S4).
- **Thinking counts toward `max_tokens`** and is paid as output (S3, S4). Too small a number gives a cut answer.
- Effort levels: `low`, `medium`, `high`, `xhigh`, `max`. "Start with `medium` … Set it explicitly" (S4). `temperature` gives a 400.
- Structured outputs: `output_config.format` with a JSON schema. The length of a text is **not** enforced (S5).
- Stop reasons: `end_turn`, `max_tokens`, `stop_sequence`, `tool_use`, `pause_turn`, `refusal`, `model_context_window_exceeded`,
  `schema_enforcement_failed` and, in a beta, `server_timeout` (S6). A refusal is an HTTP 200.
- Errors: 400, 401, 402, 403, 404 (also a wrong model name), 409, 413, 429, 500, 504, 529 (overloaded). All errors of the package belong to
  `APIError`; a timeout is a kind of connection error (S7, S8).
- Price: $2 for 1 million tokens of input, $10 for output. No free use; at least $5 of credits must be bought (S3).
- *(2027-01-01, T058, T059:)* `medium` stays. Short check with the real AI, 4 of the 12 checks (2 summaries, 2 notes, English and Japanese): all OK, the summaries within 20 seconds.

**Decision**

| Setting | Value |
|---|---|
| `AI_API_KEY` | secret type; empty, only spaces or the placeholder = no key |
| `AI_MODEL` | default `claude-sonnet-5-6` when the line is missing; empty or only spaces = the app does not start, with a clear message (D31) |
| `AI_EFFORT` | default `medium`; one of the five levels, else the app does not start (as the other settings of 001) |
| `max_tokens` | 4,096 for both functions, a constant. The visible answer needs well under 1,000, the rest is room for thinking. |

- `messages.create()` with a schema made from a small Pydantic model: every field required, no other field, `str` or `null`.
- The type of the Activity is a normal text in the schema and is checked by us. So one unknown type is left out and does not spoil the rest.
- The schema never has data of a customer, because the service keeps it for up to 24 hours (S5).
- `low` and `medium` are measured by hand in phase 4, with the 12 checks with the real AI. Only the setting changes.

**Cost (our estimate, not measured)**: a normal call 1 to 3 cents. The largest possible summary has about 75,000 characters: under 20 cents. The
12 checks together: under 1 dollar.

**Rejected**: `messages.parse()` (on a cut answer it raises an error of Pydantic that contains the text and hides the stop reason, §11). An own
name for the settings `ANTHROPIC_API_KEY` (a key of another program on the PC would be used by accident). The `fallbacks` function, which asks
another model after a refusal (D1 names one model; the time is short; a refusal has its message).

## §2 30 seconds in total

**Facts**: the package waits up to 10 minutes and tries three times (S8). Measured on this PC with a small server on localhost, and with
`httpx`, from which `httpx2` comes:

| Test | Result |
|---|---|
| Limit of 1 s in the normal client, the server sends one byte every 0.4 s | the answer came after **5.1 s**: the limit is for each step, not in total |
| `asyncio.timeout(1)` around an async client, slow server | stopped after 1.02 s |
| the same, silent server | stopped after 1.01 s, the connection was closed |
| the same with `asyncio.run`, the name lookup (DNS) hangs for 5 s | stopped only after **5.04 s** |
| the same with an own event loop that is closed at the end | stopped after **1.01 s** |

**Decision**

- **Server: 28 seconds in total.** `max_retries=0`. The normal endpoint function makes an own event loop, runs the async client in it under
  `asyncio.timeout(28)` and closes the loop. The time includes the name lookup, connecting, waiting and reading.
- **Browser: 30 seconds from the click**, with an `AbortController`. `apiFetch` gets an optional `signal`; without it nothing changes. The
  signal also covers the reading of the body.
- 28 is chosen so that normally the server's answer arrives before the browser stops. So the message comes between 28 and 30 seconds after
  the click.
- **A stopped or late request changes nothing**: every request has a number, and only the newest number may change the screen (§17).

**Rejected**: only a limit in the browser (the server would hold a thread for up to 30 minutes). `asyncio.run` (see the table). `async def`
endpoints (our database code would block the one event loop for everybody).

## §3 Checking the answer

**Decision**, in this order:

1. The stop reason must be `end_turn`. Every other one is a failure.
2. The text is taken from the last `text` block (the first block can be thinking) and read as JSON.
3. **Summary**: `situation`, `last_events` and `suggestions` must be texts with something in them. An empty or missing one is a failure of the
   whole answer. Exception: without a visible Activity `last_events` is not looked at, and the answer has `null` (FR-003). A part longer than
   4,000 characters is a failure too, so a wrong answer cannot fill the page. **Half of a character pair** (for example `\ud83d` alone) in one of the
   three texts is a failure too (`bad_answer`, 503 `ai_failed`): JSON lets it through, and it would fail only later, when our answer is turned into
   bytes. Each text goes through `fields.saveable_text`.
4. **Rough note**: each of the five values alone is checked with the functions of `schemas/fields.py` that also check a typed value. A wrong one
   becomes `null`. The rules about two values are checked in the browser, because only the browser knows what is typed (§15).

## §4 What the package reads by itself

**Facts** (S9): with a key given in the code it does not read a key or a profile from the environment. It does read `ANTHROPIC_BASE_URL` (when no
address is given), `ANTHROPIC_CUSTOM_HEADERS` and `ANTHROPIC_LOG`. With `ANTHROPIC_LOG=debug` it logs what is sent. It uses the proxy settings of
the PC. Whether a custom header can replace the header with the key could not be settled from the source.

**Decision**

- `AI_API_KEY` is a `SecretStr`: printing the settings shows `**********`. It is opened in one place only, `ai_client.py`.
- Key, address (`https://api.anthropic.com`) and the header with the key are all given explicitly. What is given explicitly wins.
- After the import the loggers of the package and of its HTTP library are set to WARNING, whatever `ANTHROPIC_LOG` says. The exact logger names
  are read from the installed package.
- The proxy settings stay: a company network may need them.
- A test uses the **real package** without a network (a stand-in for its transport), sets all these variables to wrong values, and checks the
  address, the headers and the body. `ai_client.py` has a small function `_http_client()` for this, which only this test replaces. The fixture
  `real_send` gives this test the real `_send` back (§21).

**Checked in the installed package** (T003, 2026-12-31, `anthropic` 2.25.0 with `httpx2` 2.18.4 and `httpcore2` 2.18.4). No decision changes.

- **Loggers**: `anthropic` with its children (`anthropic._base_client`, `anthropic._response`, `anthropic._tracing`), `httpx2`, and `httpcore2.connection`, `.http11`, `.http2`, `.proxy`, `.socks`.
  `ANTHROPIC_LOG` is read once, at the import, and sets only `anthropic` and `httpx2`. With DEBUG, `anthropic._base_client` logs the whole request with the texts. So `anthropic`, `httpx2` and
  `httpcore2` are set to WARNING, after the import and again before each call.
- **Transport**: `httpx2.AsyncHTTPTransport`; the stand-in is `httpx2.MockTransport`. A client gets another one with `AsyncAnthropic(http_client=DefaultAsyncHttpxClient(transport=...))`.
- **Key**: `api_key=` is sent as `Authorization: Bearer <key>`, no longer as `X-Api-Key`. **Address**: `base_url=`. **Headers**: `default_headers=` of the client, `extra_headers=` of one call.
- **The open question above is settled**: a header in `ANTHROPIC_CUSTOM_HEADERS` **does** replace the header with the key, and can add a wrong `X-Api-Key`. `extra_headers` of the call wins over it, whatever
  the letter case. So each call gives `Authorization` there and takes `X-Api-Key` out (`anthropic.Omit()`).
- **New**: the package can add the texts to OpenTelemetry traces (`ANTHROPIC_OPEN_TELEMETRY_TRACES_CONTENT_MODE=content`). The client gets `open_telemetry=False`, so it reads none of these variables.
- **Errors**: all are `APIError`; with a status `APIStatusError` (`.status_code`), without one `APIConnectionError` and its child `APITimeoutError`. The stop reasons are those of §1, without the beta one.

## §5 No connection and no lock while waiting

**Fact**: `get_current_user` reads the user and so opens a transaction. After a commit or rollback the next access to an object reads it again.

**Decision**: the one order in the service, for both endpoints ("guarded" = §11):

right → key (none: 503) → read → guarded(copy into plain values, also `user.id`) → **`db.close()`** → guarded(build the data and its JSON) → count →
ask → guarded(our answer and its JSON)

The JSON text is made before the count, so an error in it counts nothing. After the close no database object is used. `get_db` closes again at
the end, which does no harm. No read has a lock.

**Test**: first the test makes its data, the ids and the headers, then it calls `db.close()` on its own session, then it sends the request. Else the
test itself would hold a connection. Inside the stand-in for the AI, at the moment of the wait, `test_engine.pool.checkedout()` is 0 (the pool of
`test_engine`, because the tests never use the engine of the app), and another session locks and changes the same Opportunity at once.

**Rejected**: `db.rollback()` (one later access to an object would read it again and so open a new transaction, without anybody seeing it). After `close()`
only an access to a value that was **not loaded** fails; a loaded value can still be read. So a missing error proves nothing. The proof is that no
connection is checked out.

## §6 Threads and connections

| | Total | 10 users wait for the AI | Free |
|---|---|---|---|
| Threads for our endpoints (anyio, measured in the code) | 40 | 10 | **30** |
| Database connections (5 + 10 more) | 15 | 0 | **15** |

So SC-007 is met. When 40 users wait at the same moment, the 41st request waits for a thread. **Accepted**: the app is for a small team, and each
wait ends after 28 seconds. Test: 10 requests wait in one started `TestClient` (one group of threads), another user opens and changes a record.

## §7 The count of 20

**Decision**: `ai_limit.py` has one dictionary (user id → times of the calls) and one `threading.Lock`. `reserve(user_id)` does everything under
the lock: remove times that are 60 minutes old or older, refuse when there are still 20, else add `clock.utcnow()`. It is called directly before
sending, after `db.close()`. A failed call stays in the list (D20).

**Order of the checks**: login → input (422) → hidden or unknown (404) → no right (403) → no key (503) → limit (429) → send.

A call also counts when the browser stopped waiting for it, because it was sent. Memory: at most 20 times for each user.

**Rejected**: the table of 001 for login attempts (D13: only in the memory).

## §8 Rights

**Decision**

- Summary: `record_access.find(db, user, kind, id, "read")`. Rough note: `find(db, user, kind, id, "create", ask_as="activity")`. Both without a
  lock. A hidden record is a 404 before any 403.
- Activities: `activity_service.list_for_record`. The newest 30 and the open next actions are both taken from this one list.
- Account of an Opportunity: read with `visible_records(user, "account", …)`. If it is not visible, there is no Account **and no Contacts**.
- Contacts and Opportunities of an Account: `permissions.require(user, "read", …)` and `visible_records`, with the order of the Account page. Own
  small queries, because the answers of the list functions have no currency and no lost reason. A test compares the order with the lists of the Account page.
- No rule for a role anywhere in this feature.

## §9 What is sent

**Decision**: `ai_data.py` has functions without a database. They get plain values and give one dictionary, which is sent as JSON. The tests compare
this dictionary exactly. Details: [data-model.md](./data-model.md).

- **Open Opportunities**: expected close date, name, id (as on the Account page). **Newest closed**: closed date from new to old, then id from high to low.
- **Open next actions**: due date, then the order of the section.
- **Amounts and dates**: an amount is a `Decimal` in the database. It is sent as a whole number, the form that `schemas/opportunity.py` gives to the screen
  (`int | None`), never as a `Decimal` and never through a `float`, so no digit is lost. Dates are `YYYY-MM-DD` texts.
- **Empty values and empty lists are left out**, always. So a missing list says nothing about hidden data.
- **"Something was left out"** (`left_out`) is true when a visible text was cut or a visible record is above a limit. It is worked out from
  lists that already have only visible data.
- The Contact's first and last name are two values, so the AI can use the order of the language.
- The instructions are two text files in `backend/app/prompts/`, always the same for every request. `ai_service.py` reads them once at import with
  `read_text(encoding="utf-8")`, because Windows would else use another encoding for the Japanese words. They are not in `*.py`, so `test_texts.py`, which
  reads all sentences in Python files, needs no exception.
- The summary's file has the app's Japanese words for the stages, types and lost reasons, so the AI writes 提案 as the page does. A test
  compares them with `ja.json`.

## §10 Status and codes

**Decision**

| Case | Status, code | Message |
|---|---|---|
| every failure of the AI, also no key | **503 `ai_failed`** | The AI could not answer. Please try again. |
| more than 20 in 60 minutes | **429 `ai_limit_reached`** | You can use the AI 20 times per hour. Please try again later. |

A wrong key gives 401 from the AI, but our server never passes on a status of the AI. So the browser never ends the login. 429 is already used
in 001 for "too many attempts". **Rejected**: 502 and 504 (a proxy also uses them, and the user can do nothing different).

## §11 Nothing in the log

**Fact**: `_unexpected_error_handler` writes the whole traceback, with all causes. An error of Pydantic contains the wrong text. `raise … from None`
hides the cause only when printing; the error object still has it.

**Decision**

- `ai_client.ask()` catches **every** `Exception` around the call and the reading. The `except` block only puts a short code in a variable. The
  app's own error is raised **after** the block, so it has no cause and no context.
- The checking of the values is inside the same guard.
- **The steps outside the call** can fail with a text too: an error of Pydantic or of Python can have a text of a record, a note or an answer in its message, and
  `_unexpected_error_handler` would log it. So three more steps run in the same kind of guard, `ai_client.guarded` ([contracts/functions.md](./contracts/functions.md), section E):
  - copying the records into plain values, before `db.close()` (`ai_failed=data`),
  - building the data and turning it into JSON, after `db.close()` and before the count (`ai_failed=data`),
  - building our answer **and turning it into JSON** (`ai_failed=answer`). The router sends these finished bytes as a `Response`. If FastAPI did it with `response_model`, an error there would
    come after the guard, with the text in it.
  The user gets the one message (503 `ai_failed`). The checks of the rights and the reading from the database are not in the guard: 404 and 403 stay as they are, and an error of the database has
  no values (`hide_parameters`).
- `ai_service.py` catches `AiFailed`, writes the one log line and raises the 503 **after** the `except` block, so the 503 has no cause and no context either.
- The only log line: `ai_failed=<code>`, for example `ai_failed=http_529`, `ai_failed=timeout`, `ai_failed=stop_max_tokens`, `ai_failed=bad_answer`, `ai_failed=data`, `ai_failed=answer`. The
  code comes from a fixed list; a stop reason or status that we do not know becomes `other`.
- The loggers of the package: §4. The database engine already hides values (`hide_parameters`).
- Test: the key, the note, the texts and the answer have marker words. After each kind of success and failure the whole log, with DEBUG on, has none
  of them. The same when each of the three steps above is replaced by one that raises an error with a marker word in its message: 503, only the short code in the log, nothing of
  `_unexpected_error_handler`.

## §12 The browser cannot reach our server

**Decision**: `useAiRequest.js` decides the message by the status:

| What happened | Message | "Try again" |
|---|---|---|
| no connection (status 0), 500 or more, 30 seconds over | The AI could not answer. Please try again. | yes |
| 429, 403, 404 | the message of the server | no |
| 422 with the field `note` | at the note (§18) | no |
| 401 | the login page, as everywhere (`api.js`) | |

**An error without a status**: `api.js` reads the body outside its `try`. When the request is stopped or the connection is lost while the body is read, the error is not an `ApiError` and has no
status. `useAiRequest.js` treats **every** such error as the first line of the table. The same for a successful answer without content (a cut body, from which `api.js` makes `null`). The one
exception is the hook's own `drop()`, which shows nothing: it raises the number first, so the error belongs to an old request.

`api.js` gets only the optional `signal`: `apiFetch` takes it, and `post: (path, body, options) => apiFetch(path, { method: 'POST', body, ...options })` passes it on. Without
options nothing changes. For all other pages it behaves as before, with its own sentence.

## §13 "The AI can be used" (D28)

**Fact, found while planning**: the new value must be outside `allowed`, as asked. But `test_login.py` compares all keys of `user` exactly, and
`test_user_roles.py` compares the login with `/api/me`. A value that is **always** there (`"ai": false`) breaks `test_login.py`.

**Decision** (D28): `"ai": true` stands next to `allowed` only when the AI can be used. Without a key it is **not there**, and the screen reads "not there"
as no. In the tests there is no key (§21), so no old test changes. Technically: a small serializer in `LoggedInUser` that takes the value out when it is
false. `exclude_none` cannot be used, because `manager: null` must stay.

**Rejected**: an own endpoint 60, `GET /api/ai`. One more request at each start of the app, for one yes or no.

## §14 The rough note is never saved

**Decision**: the note is an own state (`note`) in `ActivitiesSection.jsx`, next to `form`. The section also calls `useAiRequest` for the note, so `save()` and `cancelForm()` can call
`drop()`. Working, message, hint and start go as props through `ActivityForm.jsx` to `RoughNote.jsx`. `save()` still sends only `form`. The note is emptied when the
form opens. Test by hand and in headless Edge: the request to endpoint 47 has the same fields as today.

## §15 "Typed", all values together, D26, D27

**Decision**

- `lastPut` (next to `form`) has the five values that the app put in last: at the opening the start values, later each value of the AI that was taken.
- **Typed** = after removing spaces at both ends not empty, and different from `lastPut`. So a field with only spaces counts as empty, because saving removes them.
- `frontend/src/roughNote.js` has `isTyped` and `applyAnswer`, both without React. The rules are in [contracts/functions.md](./contracts/functions.md), with
  Node tests.
- The answer is applied to the values of the moment it arrives (a ref), not to those of the click.
- **A due date of the AI only stands next to the next action of the same answer** (D27). So `applyAnswer` looks at one thing: was the next action of this answer put in? Yes: its
  due date, or empty. No: the field stays. When the due date is emptied, `lastPut` is emptied too; else a user who types the same date again would not count as "typed".
- Nothing happens while the user types (D27 d): there is no effect that watches the next action.
- **The hint "Made by AI. Please check."** (D30) has an own state `aiChanged`, next to `form`: false when the form opens, true from the first answer with `changed`. Nothing sets it back to
  false while the form is open: not a later answer without a change, not a failure, not `drop()`, not a failed "Save". The hint stands next to the message, or alone when there is none.

**Rejected**: a mark "the user touched this field" (a field made empty again would stay marked, against D18).

## §16 The button while the AI works

**Decision**: `aria-disabled="true"`, and the click does nothing (a ref, set at once, so a double click sends one request). The button keeps the focus.
The style for `.btn[aria-disabled="true"]` exists. The real `disabled` / `inert` is used only during a delete or a save, as today.

**In the form both buttons need `type="button"`**: "Fill in with AI" and its "Try again" are inside the `<form>`, and a button without a type would press "Save". The summary's buttons get it too.

"Try again" is inside the message, and the message goes away when it is pressed. So this press puts the focus on the main button. It is a press of the user,
not an answer, so FR-040 is kept.

*(2026-12-31, while building phase 3:)* A message that comes or goes moves the buttons, so the second click of a double click can land on something else: beside the button (the focus is
lost) or on the label "Type" (the focus goes into the select; seen at 320 to 390 px). `ignoreSecondClick()` of `useAiRequest.js` stops this one click. "Fill in with AI" needs it too, because
"Rough note is required." can come between the two clicks.

## §17 Late answers

**Decision**: one hook for both functions. `drop()` stops the request, raises the number and ends "The AI is working…" at once.

| What the user does while waiting | What happens | "The AI is working…" ends | The button works again |
|---|---|---|---|
| leaves the page, or logs out | the part is gone, the request is stopped | at once | on the next page at once |
| opens another record | the same (key = record id) | at once | at once |
| "Cancel" in the form | `drop()` | at once | in the form opened again, at once |
| "Save", works | `drop()` before the save | at once | in the next form |
| opens the form again | `reset()`: also the message of the old form is gone | – | at once |
| "Save", fails (also a half-typed date) | `drop()` before the save; the old answer never comes | at once | when the form can be used again |
| "Delete" | `drop()` when the 5 seconds start | at once | after "Undo", or after a failed delete |
| logs an Activity, marks one as Done, scrolls | nothing: the summary comes | with the answer | with the answer |
| switches the language | nothing: the answer comes in the language of the click | with the answer | with the answer |
| the page loads the record again | nothing | with the answer | with the answer |
| waits 30 seconds | `drop()` and the message | at once | at once |

*(2026-12-31, while building:)* "key = record id" is the key of the **page** (`<OpportunityDetail key={id}>`). `VisitSummary` has no key of its own, see §19.

**Where `drop()` stands in `save()`** (`ActivitiesSection.jsx`): after `if (disabled || savingRef.current) return`, so a press that does nothing drops nothing, and **before** the early
return for a half-typed date. Else the late answer would still change the form after "Save" was pressed (US5-13).

The server does not notice a stopped request. It finishes its wait and throws the answer away. The call counts.

## §18 A wrong note

**Decision**: the hook gives it as `failure.note` (from `error.fields.note`), shown with `FieldError` under the note and linked with `aria-describedby`. *(2026-12-31, while building: no own
state `noteError`; the hook already has it, and a second copy could be out of step.)* It never
goes through `formFailure`. The focus stays on the button, and a screen reader reads the message. Only the server checks the note, so there is one rule.
The message for 2,001 characters is a whole sentence in the code. `length_message("Rough note", …)` would add a 19th label, and `test_texts.py` expects
exactly 18.

## §19 One component for both pages

**Decision**: `VisitSummary.jsx` with `kind`, `recordId` and `disabled`, between the messages of the page and the details card, `key` = record id only.

*(2026-12-31, while building:)* `VisitSummary` has **no key of its own**. `ActivitiesSection` beside it already has the key `o.id`, and with two equal keys React left old copies on the page
and built the Activities section again at every render. The page has the key (`<OpportunityDetail key={id}>`), so another record still starts new.

When the page loads the record again (Won, Edit in a dialog, a 409), the old page stays, so the summary stays too. It then shows the state of the moment it was made, for
example the old stage. This is the rule of the spec for every change ("Edge Cases"). When the page itself shows "not found", the summary is gone with it.

## §20 Language

**Decision**: the answer has `language`. The three parts of the AI are shown as they are, inside elements with `lang={summary.language}`, never through `t`, `tm`
or `tw`. The open next actions are shown as typed, without `lang`. Titles, hints, "Late" and the two sentences of FR-003 go through `t`, dates through `formatDate`.

## §21 No test reaches the network

**Decision**, two safeties in `conftest.py`, both always active:

1. The key in the settings is empty and the function that sends is replaced: a call that a test did not prepare fails. So a real key on the PC is never used.
   A call that was not prepared is written down too, as in point 2.
   - **Settings**: at the top of `conftest.py`, before anything of `app` is imported, `os.environ` gets `AI_API_KEY=""`, `AI_MODEL="claude-sonnet-5-6"` and `AI_EFFORT="medium"`: the
     environment wins over the settings file, so the developer's own values never change a test. After the first read in `pytest_configure`, `Settings.model_config["env_file"]` is set
     to `None`, so no later read can get a value of the settings file, also when a test removes a variable.
   - Tests that need a key use the fixture `ai`. It puts an invented key into the loaded settings object, never into the variables.
   - **The real `_send`**: `conftest.py` keeps it at import as `REAL_SEND = ai_client._send`. The fixture `real_send` runs after the always active one and puts it back, only for the test of the real
     package (§4). Point 2 is a separate fixture and stays on in this test too.
2. `socket.getaddrinfo`, `socket.socket.connect` and `BaseEventLoop.create_connection` let through only this PC and the host of the test database. Any other
   address is refused, **written down, and the test fails at its end**. Without the writing down, our own `except` (§11) would hide the try.

Measured: an async call with a name is caught at `getaddrinfo`, one with an IP address only at `create_connection`. So all three are needed. One test tries it
on purpose and proves that the safety works. It uses only a name and an address that lead nowhere (`ai.invalid`, `192.0.2.1`), and in this test
the real functions behind the safety are replaced by ones that only note the call. So nothing leaves the PC, even if the safety is broken.

**Order**: the empty key and point 2 come before `ai_client.py` exists. The replaced `_send` comes together with that file, before `_send` gets its real code.

## §22 Tests for each role

**Decision**: the same table of cases for Sales Rep, Sales Manager, CEO and Administrator, with `spy` (the central check was asked, with the right action), `refuse`
(403, nothing sent, nothing counted) and `hide` (what is sent = the same record without the hidden data).

## §23 A stand-in for the checks by hand

**Problem**: many scenarios cannot be caused with the real AI, for example a text of 4,001 characters, a slow answer or D26. They are about the screen, so pytest
cannot prove them, and Node tests do not count.

**Decision** (D29): `backend/tests/manual_ai.py`, a start script for the developer. It starts the normal app on the same port with prepared answers, and needs
no key of the developer and no network. It chooses its answer by a word in the note or in the newest Activity, for example `[slow]` or `[fail]` (list: quickstart, section 3). It is in `tests`,
so the app itself has no switch for a false AI.

To replace only `_send` is not enough: without a key the server answers 503 before it, and after 20 calls 429. So the script also puts in an **invented key** (never the real one) and
**its own limit** (none, or `--calls-left`). It listens only on `127.0.0.1`, because everybody who reaches it works with the normal data. It does not import `conftest.py`. Nothing in `backend/app`
imports it and pytest does not collect it; a test proves these two. Details: [contracts/functions.md](./contracts/functions.md), section G.

**Rejected**: a setting for another address of the AI (a switch in the app only for tests, and a risk for the key).

## §24 Text is data

**Decision** (S10): the rules are in the system prompt, everything typed is in one JSON text in the user message. No tools are given. What the AI writes is shown as
text by React, never as HTML. S11: what is sent is not used for training without permission. Still only invented data is sent.
