# Data Model: Roles and Access (005)

Migration `0007_roles.py`. Only `users` changes, and one small technical table is new. Leads, Accounts,
Contacts, Opportunities and Activities do not change.

## users (changed)

| Column | Type | Null | Rule |
|---|---|---|---|
| `role` (new) | VARCHAR(20) | no | one of `ROLES`: `Sales Rep`, `Sales Manager`, `CEO`, `Administrator` |
| `manager_id` (new) | INT → users.id | yes | only for a Sales Rep: an active Sales Manager |
| `user_type` | | | **removed**, replaced by `role` |

- Foreign key `fk_users_manager_id_users`, no ON DELETE action (users are never deleted). Index
  `ix_users_manager_id`. Names are written out in the model and in the migration.
- `ROLES` and the four constants are in `models/user.py`. Relationship `User.manager` (many-to-one). There is
  **no** collection `team`: a team is always asked for with a query.
- **The database does not check** that the manager is an active Sales Manager, or that only a Sales Rep has one.
  `user_service` does, under the lock. A Sales Rep without a manager is possible only for users from before 005.

## app_locks (new)

| Column | Type | Rule |
|---|---|---|
| `name` | VARCHAR(50), primary key | one row: `user_changes` |

Only locked, never changed ([research.md §4](./research.md#4-one-lock-for-user-changes)). It holds no business data.

## Migration 0007

| Step | Upgrade | Lost if it stops after this step |
|---|---|---|
| 1 | create `app_locks` with its row | nothing |
| 2 | add `role` (null) and `manager_id`, index, foreign key | nothing |
| 3 | `admin` → Administrator, everything else → Sales Rep; no manager | nothing |
| 4 | `role` not null | nothing |
| 5 | drop `user_type` | nothing: `role` is filled |

**Downgrade**: add and fill `user_type` (Administrator → `admin`, all others → `standard`), then drop the new
columns and the table. **Lost for good**: the difference between Sales Rep, Sales Manager and CEO, and all
managers. Records, emails and passwords stay.

Half-finished: restore the backup ([quickstart](./quickstart.md#1-back-up-the-development-database-first)).

## Roles and rights

The table is in [research.md §2](./research.md#2-one-source-of-the-rules); in the code it is only in
`permissions.py`.

## Rules when a user is saved

Checked for the **result** of the whole request. The first broken rule gives the answer; nothing is saved.
Before all of them: login (401), then only an Administrator (403), also when a sent value is wrong (US1-17)
*(2026-12-28, checklist)*.

| Order | Rule | Answer |
|---|---|---|
| 1 | simple field rules, also the role | 422 at the field |
| 2 | the user exists | 404 |
| 3 | details are saved: a Sales Rep has a manager who is an active Sales Manager and not themselves; another role has none | 422 `manager_id` |
| 4 | not the own access | 409 `cannot_remove_own_access` |
| 5 | one active Administrator stays | 409 `last_admin` |
| 6 | an active Sales Manager who is deactivated or gets another role has no Sales Rep, active or not | 409 `manager_has_team` |
| 7 | the email is free | 409 `email_taken` |
| 8 | a seat is free *(license phase)* | 409 `no_free_license` |

- **"Details"** = the request has `full_name`, `email`, `role` or `manager_id`. A request with only
  `is_active`, and a new password, are not (FR-009).
- Another role removes the manager without being asked. `manager_id: null` is fine for every other role.
- A changed role or manager does not change `token_version`: the login stays (FR-005).
- An inactive Sales Manager cannot have a team, so rule 6 also covers a changed role of an inactive user.
- *(2026-12-29, developer)* Rule 8, the rows "license" and "used seats" and the message "No Standard license is free ..."
  below are left for later and are not part of 005 (spec.md, User Story 9).

## Not stored, worked out

| Value | Rule |
|---|---|
| team | the Sales Reps with `manager_id` = this Sales Manager, active or not |
| visible | the reach of `read` in the table of rights |
| license | CRM Platform (4): Administrator, CEO, Sales Manager. Standard (5): Sales Rep |
| used seats | active users whose role has this license |

## Orders

| List | Order |
|---|---|
| owner choice, manager choice | full name, id |
| team tree | Sales Managers (each with their Sales Reps), "No manager", CEO, Administrators; in each group full name, id |
| rights: Lead, Account, Contact, Opportunity, in this order | in each: See, Create, Edit, Change owner, Delete |
| rights: Activity, last *(2026-12-28, developer)* | See, Log, Done and Not done, Delete. **No "Change owner"**: its rights come from its Account or Opportunity and are worked out from them ([research.md §2](./research.md#2-one-source-of-the-rules)) |

## Messages

| Where | Message |
|---|---|
| `role` | Choose a role. |
| `manager_id` | Choose an active Sales Manager as manager. / Only a Sales Rep has a manager. |
| `owner_id` | Choose an owner from the list. *(replaces "Choose an active user as owner.")* |
| `password`, `new_password` | This text contains a character that cannot be saved. |
| top (409) | This Sales Manager still has a team. Give the team another manager first. |
| top (409) | No Standard license is free (5 of 5 used). Deactivate other users with this license first. |
| user form | There is no active Sales Manager yet. Create one first. |
| top (409 `try_again`), now for every save *(FR-049)* | Someone else changed these records at the same moment. Please try again. |
| pages | No manager / No Sales Reps yet. / Account not available / Standard: 4 of 5 used |

Unchanged: "Administrators cannot remove their own access.", "At least one active administrator must remain.",
"You do not have permission to do this.", "The requested item was not found."
