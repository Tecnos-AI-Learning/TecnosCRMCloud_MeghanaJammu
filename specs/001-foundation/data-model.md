# Data Model: Foundation (001)

All times are stored in UTC. Table names are plural and lower-case.

## users

| Column | Type | Rules |
|---|---|---|
| id | integer, primary key, auto-increment | |
| full_name | varchar(100), not null | trimmed; 1 to 100 characters |
| email | varchar(254), not null, **unique** | trimmed and lower-cased before saving; must be a valid email |
| password_hash | varchar(60), not null | bcrypt hash; the plain password is never stored or returned |
| user_type | varchar(20), not null | `admin` or `standard` (shown as "Administrator" / "Standard User") |
| is_active | boolean, not null, default true | shown as "Active" / "Inactive" |
| token_version | integer, not null, default 0 | increased to end all of this user's logins |
| created_at | datetime, not null | set on insert |
| updated_at | datetime, not null | set on insert and on every update |

*Note (2026-12-28, 005, phase 1): migration 0007 replaces `user_type` by `role` (`Sales Rep`, `Sales Manager`,
`CEO`, `Administrator`) and adds `manager_id` (only for a Sales Rep: an active Sales Manager). `admin` became
Administrator, `standard` became Sales Rep without a manager. In the rest of this file "admin" means the role
Administrator, and a changed role or manager behaves as "user type" does in the table below: the logins continue, and it
counts from the next request. Details: [specs/005-roles-access/data-model.md](../005-roles-access/data-model.md).*

**Password rule** (create, admin set, own change, setup command): at least 8 Unicode characters
and at most 72 bytes in UTF-8 (a Japanese character is 3 bytes); used exactly as typed, never
trimmed. Messages: "Password must be at least 8
characters." / "Password must be at most 72 bytes (fewer if it has non-English characters)."
See [research.md](./research.md) §13.

**Never deleted**: there is no delete endpoint, service function or screen (FR-011).

### State changes

```text
            create (admin) / setup command
                       │
                       ▼
   ┌──────────── Active ◄──────────┐
   │ deactivate (admin, not self)  │ reactivate (admin)
   ▼                               │
 Inactive ─────────────────────────┘
```

| Event | is_active | token_version | Logins |
|---|---|---|---|
| Admin deactivates | → false | +1 | all end; login refused while inactive; login_attempts row unchanged |
| Admin reactivates | → true | unchanged | tokens from before the deactivation stay invalid; user must log in again; login_attempts row unchanged |
| Admin sets password | unchanged | +1 | all end; login_attempts row for the email deleted (block lifted); *(2026-12-23)* password_change_attempts row for the user deleted (My Password block lifted) |
| Admin changes email | unchanged | +1 | all end; login_attempts row for the **old** email deleted; password_change_attempts row unchanged |
| Admin changes full name / user type | unchanged | unchanged | continue; new type applies at the next request |
| User changes own password | unchanged | unchanged | continue (FR-016); *(2026-12-23)* password_change_attempts row for the user deleted; login_attempts row unchanged |

*(2026-12-23)* Deactivation and reactivation leave the password_change_attempts row unchanged
too.

The rows above also apply when an administrator acts on their **own** account on the Users page
(setting their own password or changing their own email ends their own logins, including the
current one). Only "My Password" keeps the user logged in.

**Self-protection** (FR-012): an administrator cannot set their own `is_active` to false, or their
own `user_type` to `standard` (`409 cannot_remove_own_access`).
*Note (2026-12-28, 005, phase 1): now "or give themselves another role".*

**Last active administrator** (FR-028): no change may leave zero users with `user_type = admin`
and `is_active = true` (`409 last_admin`). The check is a simple count just before the change,
with no row locking; two administrators removing each other at the same moment is an accepted
risk ([research.md](./research.md) §14).
*Note (2026-12-28, 005, phase 1): the rule now looks at `role` = Administrator. The accepted risk has ended: creating and
editing a user take one lock first, so the count is also right when two administrators save at the same moment
([specs/005-roles-access/research.md](../005-roles-access/research.md) §4).*

## login_attempts

| Column | Type | Rules |
|---|---|---|
| email | varchar(254), primary key | normalised email as typed at login (may not belong to any user) |
| failed_count | integer, not null | failures in the current window |
| window_started_at | datetime, not null | first failure of the current window |
| blocked_until | datetime, null | set to now + `LOGIN_BLOCK_MINUTES` (default 15) when failed_count reaches `LOGIN_MAX_FAILURES` (default 5); null otherwise |

The rules are in [research.md](./research.md) §5. Summary:

- The window is fixed: `LOGIN_WINDOW_MINUTES` (default 15) from `window_started_at` (the first
  failure).
- A failure is: unknown email, wrong password, or an inactive user (even with the correct
  password).
- Attempts while `blocked_until` is in the future change nothing in the row.
- A row is deleted when a login succeeds, when an administrator sets a new password for the user
  with that email, or when an administrator changes a user's email away from it (the old email).
- *(2026-12-23, review fixes (a) and (e), research.md §18)* The row is made with one
  `INSERT ... ON DUPLICATE KEY UPDATE` that changes nothing, and counted under
  `SELECT ... FOR UPDATE`. Expired rows (window passed AND no block or block ended) are deleted
  after a counted failure, at most 100 per table each time.

The three columns `failed_count`, `window_started_at` and `blocked_until` are defined once, in
`AttemptWindowMixin` (`app/models/base.py`), and shared with `password_change_attempts`
*(2026-12-23)*.

## password_change_attempts

*(Added 2026-12-23, review fix (b), task T065, migration 0004; research.md §18 (b).)*

| Column | Type | Rules |
|---|---|---|
| user_id | integer, primary key, foreign key → users.id (`fk_password_change_attempts_user_id_users`) | the user whose wrong current passwords on "My Password" are counted; not auto-increment |
| failed_count | integer, not null | wrong current passwords in the current window |
| window_started_at | datetime, not null | first wrong try of the current window |
| blocked_until | datetime, null | set to now + `LOGIN_BLOCK_MINUTES` when failed_count reaches `LOGIN_MAX_FAILURES`; null otherwise |

- The same rules and settings as `login_attempts` (one shared implementation,
  `app/services/attempt_limits.py`): a fixed `LOGIN_WINDOW_MINUTES` window from the first wrong
  try; tries during a block change nothing; the same locked re-check; the same deletion of
  expired rows.
- A wrong try is a wrong current password only. A new password refused for its length is
  refused before the check and does not count.
- The row is deleted when the user changes their own password successfully, and when an
  administrator sets a new password for the user.
- Never read or changed by a login, and a login never reads or changes it.
- Users are never deleted, so the foreign key needs no `ON DELETE` rule.

## OwnedMixin (for business tables from feature 002)

Not a table. A shared column definition that every business table must use:

| Column | Type | Rules |
|---|---|---|
| owner_id | integer, not null, foreign key → users.id | the user who owns the record (constitution III) |

## Relationships

- In 001: none between tables (`login_attempts` is linked by email text, not a foreign key, because
  it must also cover emails that do not exist).
  *(2026-12-23)* `password_change_attempts.user_id` → `users.id` (one row at most per user).
- From 002: each business record → one owner user. Users are never deleted, so owners never
  disappear.
