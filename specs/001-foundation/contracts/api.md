# API Contract: Foundation (001)

Base path: `/api`. Request and response bodies are JSON. Every endpoint except
`POST /api/auth/login` and `GET /api/health` needs `Authorization: Bearer <token>`.

## User object (returned by several endpoints)

```json
{ "id": 1, "full_name": "Aiko Tanaka", "email": "aiko@example.com",
  "user_type": "admin", "is_active": true,
  "created_at": "2026-12-21T09:00:00Z", "updated_at": "2026-12-21T09:00:00Z" }
```

The password hash and `token_version` are never returned.

*Note (2026-12-28, 005, phase 1): `user_type` is replaced by `role` and `manager` (`{"id", "full_name"}` or `null`). The
user of the login (2) and of `GET /api/me` (3) also has `allowed`: what the menu and the buttons ask for. Details:
[specs/005-roles-access/contracts/api.md](../../005-roles-access/contracts/api.md#changed-objects).*

*Note (2027-01-01, 008): the user of 2 and 3 also has `"ai": true`, only when the AI can be used, else it is not there: [specs/008-ai-assistant/contracts/api.md](../../008-ai-assistant/contracts/api.md#changed-the-logged-in-user-2-3).*

## Endpoints

| # | Method and path | Who | Success | Spec |
|---|---|---|---|---|
| 1 | `GET /api/health` | anyone | 200 `{"status":"ok","database":"ok"}`, or 200 `{"status":"degraded","database":"unreachable"}` | FR-021 |
| 2 | `POST /api/auth/login` | anyone | 200 `{"access_token","token_type":"bearer","expires_at","user":User}` | US1, FR-001..004 |
| 3 | `GET /api/me` | logged in | 200 User | US3 |
| 4 | `PUT /api/me/password` | logged in | 204 | US6, FR-016 |
| 5 | `GET /api/users` | administrator | 200 `[User, ...]` sorted by full_name | US5 |
| 6 | `POST /api/users` | administrator | 201 User | US5 |
| 7 | `GET /api/users/{id}` | administrator | 200 User | US5 |
| 8 | `PATCH /api/users/{id}` | administrator | 200 User | US5, FR-012, FR-025 |
| 9 | `PUT /api/users/{id}/password` | administrator | 204 | US5, FR-003, FR-025 |

### Request bodies

- **2 login**: `{"email": "...", "password": "..."}`
  *(Added 2026-12-23, T069, research.md §18 (f) 6)* An `email` longer than 254 characters,
  also when it becomes longer only after trimming and lower-casing (for example "İ" becomes
  two characters), is refused with `422 validation_error`, field `email`: "String should have
  at most 254 characters" (the message a too long email already had). Never a `500`; not
  counted as a failed attempt.
- **4 own password**: `{"current_password": "...", "new_password": "..."}`. The "type it twice"
  confirmation is checked on the screen only.
  *(Added 2026-12-23, review fix (b), research.md §18)* Answers, in this order: `422
  validation_error` for missing fields or a new password that is too short or too long (does
  not count as a wrong try); `429 password_change_blocked` while the user is blocked, without
  checking the current password (also a correct one); `422 validation_error` with field
  `current_password` for a wrong current password (counted; the try that reaches
  `LOGIN_MAX_FAILURES` still gets this answer); `429 password_change_blocked` if the user became
  blocked while the password was being checked; `204` otherwise, which also clears the count.
  This limit never changes `login_attempts`, and a login block never refuses this endpoint.
  *(Changed 2026-12-23, T069, research.md §18 (f) 1 and 2)* The full order of answers is now:
  1. `422 validation_error` for missing fields or a new password that is too short or too long
     (not counted);
  2. `429 password_change_blocked` while the user is blocked, without checking the current
     password;
  3. `422 validation_error`, field `current_password`, for a wrong current password (counted);
  4. for a correct current password, after locking the user's row:
     `401 session_ended` if an administrator set a new password, changed the email or
     deactivated the user while it was being checked (nothing saved; the administrator's change
     wins); `422 validation_error`, field `current_password`, if the user's password was
     changed in another window meanwhile (nothing saved, not counted);
     `429 password_change_blocked` if the user became blocked while it was being checked;
  5. `204` otherwise, which also clears the count. The new password is hashed only at this
     step, so a correct guess during a block takes no longer than a wrong one.
- **6 create user**: `{"full_name", "email", "password", "user_type": "admin" | "standard"}`.
  The screen asks for the starting password twice and checks that both match; the API receives
  it once.
  *Note (2026-12-28, 005, phase 1): the body is now `{"full_name", "email", "password", "role", "manager_id"}`. A Sales Rep
  needs a manager who is an active Sales Manager; every other role has none.*
- **8 edit user**: any of `{"full_name", "email", "user_type", "is_active"}`. Deactivation and
  reactivation are `{"is_active": false}` and `{"is_active": true}`. A changed `email`, or
  `is_active` changing from true to false, increases `token_version` (both together increase it
  once). Reactivation does not change it. A changed `email` also deletes the `login_attempts`
  row for the **old** email. Deactivating or changing to `standard` is refused with
  `cannot_remove_own_access` on one's own account, and with `last_admin` if it would leave no
  active administrator.
  *Note (2026-12-28, 005, phase 1): any of `{"full_name", "email", "role", "manager_id", "is_active"}`; `user_type` is an
  unknown field now and ignored. "Changing to `standard`" is now "changing to any other role". A changed role or manager
  does not change `token_version`. All rules and their order:
  [specs/005-roles-access/data-model.md](../../005-roles-access/data-model.md#rules-when-a-user-is-saved).*
- **9 set password**: `{"new_password": "..."}`. The screen asks for the new password twice
  and checks that both match; the API receives it once. It increases `token_version` and deletes
  the `login_attempts` row for the user's email *(2026-12-23)* and the user's
  `password_change_attempts` row.
- **8 and 9 on one's own account**: allowed (except the self-protection rule above). Because
  `token_version` increases, the administrator's own current token stops working; the response
  is still a success, and the frontend then goes to the login page.
- Passwords in every request are used exactly as sent: never trimmed. Passwords never appear in
  any response, error or log.

There is **no** DELETE endpoint for users, and no registration endpoint.

## Errors

Every error uses this one shape:

```json
{ "error": { "code": "<code>", "message": "<text for the user>", "fields": { "<field>": "<text>" } } }
```

`fields` is present only for `validation_error`. Error responses never contain technical details
(stack traces, SQL or database messages, internal exception names).

A known `/api` path called with a method it does not have (for example `DELETE /api/users/1`)
returns `404 not_found`, the same as an unknown path.

| HTTP | code | When | Message |
|---|---|---|---|
| 401 | `invalid_credentials` | unknown email, wrong password, or inactive user (even with the correct password) at login; counts as a failed attempt; takes about the same time in all cases | Email or password is incorrect. |
| 401 | `not_authenticated` | no token, or a broken token | Please log in. |
| 401 | `session_expired` | token older than 8 hours | Your session has expired. Please log in again. |
| 401 | `session_ended` | user inactive, or token_version changed (admin set password, changed email, or deactivated). *(2026-12-23, T069)* Also endpoint 4 when this happened while the current password was being checked | You have been logged out. Please log in again. |
| 403 | `forbidden` | permission check refused (e.g. a standard user calling /api/users) *(2026-12-28, 005: a standard user is now a Sales Rep, a Sales Manager or a CEO)* | You do not have permission to do this. |
| 404 | `not_found` | unknown user id or unknown /api path | The requested item was not found. |
| 409 | `email_taken` | create or edit with an email already used | This email is already used by another user. |
| 409 | `cannot_remove_own_access` | an administrator deactivating or demoting themselves | Administrators cannot remove their own access. |
| 409 | `last_admin` | the change would leave no active administrator | At least one active administrator must remain. |
| 422 | `validation_error` | missing or invalid fields; wrong current password (field `current_password`: "Current password is incorrect."); password too short ("Password must be at least 8 characters.") or too long ("Password must be at most 72 bytes (fewer if it has non-English characters).") on `password` / `new_password` | Some fields are not valid. |
| 429 | `login_blocked` | email is blocked after `LOGIN_MAX_FAILURES` failures (default 5; real or unknown email); the attempt is not counted and does not extend the block. *(2026-12-23)* Also when the email became blocked while this attempt's password was being checked (wrong or correct password) | Too many failed attempts. Login is blocked for N minutes; please try again later. (N = `LOGIN_BLOCK_MINUTES`, default 15; built from the settings) |
| 429 | `password_change_blocked` *(2026-12-23)* | endpoint 4: the user entered `LOGIN_MAX_FAILURES` wrong current passwords within `LOGIN_WINDOW_MINUTES`; refused without checking the password, not counted, does not extend the block; also when the user became blocked while this try's password was being checked | Too many wrong attempts. Changing your password is blocked for N minutes; please try again later. (N = `LOGIN_BLOCK_MINUTES`) |
| 500 | `internal_error` | anything unexpected, including the database being down | Something went wrong, please try again. |

*Note (2026-12-23): 003 Opportunities adds nine `409` codes (`already_closed`,
`reopened_by_someone_else`, `already_won`, `already_lost`, `already_open`, `reopen_before_won`,
`reopen_before_lost`, `amount_required_for_won`, `account_has_opportunities`), in this same
error format, without `fields`. They are listed with their messages in
[specs/003-opportunities/contracts/api.md](../../003-opportunities/contracts/api.md#errors).*

*Note (2026-12-23, 004 Leads, from its build phase 5): one small extension of this format. Only
the code `409 possible_duplicate` (a create that may duplicate an existing record) carries one
more optional part next to `code` and `message`: `"matches": {"records": [...],
"hidden_account": true | false}`. `fields` stays only for `validation_error`, and every other
error keeps exactly the shape above. 004 also adds eight `409` codes without `fields` (seven
Lead states and `convert_try_again`), so nine new codes in all.
Details in [specs/004-leads/contracts/api.md](../../004-leads/contracts/api.md#errors).*

*Note (2026-12-24, 009 Activities, from its build phase 2): one more `409` code without `fields`,
`try_again` "Someone else changed these records at the same moment. Please try again.": the
database reported a deadlock or a lock wait timeout, and nothing was saved. Used by the Activity
endpoints and by the deletes of an Account (14) and an Opportunity (28). Convert keeps its own
`convert_try_again`. Details in
[specs/009-activities/contracts/api.md](../../009-activities/contracts/api.md#errors).*

*Note (2026-12-28, 009 Activities, from its build phase 3): one more `409` code without `fields`,
`activity_no_next_action` "This Activity has no next action.": Done (49) or Not done (50) on an Activity
without a next action. Nothing is changed. Details in the same file.*

*Note (2026-12-28, 005 Roles and access, from its build phase 1): one more `409` code without `fields`,
`manager_has_team` "This Sales Manager still has a team. Give the team another manager first.": 8, when a Sales Manager with
a team is deactivated or gets another role. `try_again` is now also the answer of 4, 6, 8 and 9. Details in
[specs/005-roles-access/contracts/api.md](../../005-roles-access/contracts/api.md#errors).*

*Note (2026-12-28, 005 Roles and access, from its build phase 2): `try_again` is now the answer of every save of
a record too: also of 11, 13, 16, 18, 19, 24, 27, 29 to 32, 36 and 38 to 41. Only Convert (44) keeps
`convert_try_again`.*

## Setup command (not HTTP)

```powershell
uv run python -m app.seed --name "Full Name" --email admin@example.com
```

It asks for the password twice, without showing it. Results:
- `Administrator created: admin@example.com` (exit code 0)
- `Setup was already done: users already exist. Nothing was changed.` (exit code 1)
- a validation message, for a bad email, a password shorter than 8 characters, or a password over
  72 bytes ("Password must be at most 72 bytes (fewer if it has non-English characters).")
  (exit code 1)
- `Full name must be 1 to 100 characters.` for an empty (after trimming) or too-long name
  (exit code 1)
- `The two passwords do not match. Nothing was changed.` when the two typed passwords differ
  (exit code 1)
- `JWT_SECRET` is missing, shorter than 32 characters, or the placeholder: the command (like the
  server) refuses to start, with a message saying how to fix `.env` (exit code 1)
- *(2026-12-23)* `JWT_EXPIRE_MINUTES`, `LOGIN_MAX_FAILURES`, `LOGIN_WINDOW_MINUTES` or
  `LOGIN_BLOCK_MINUTES` below 1: the command (like the server) refuses to start with
  `<SETTING> in backend/.env must be at least 1.` (exit code 1)
