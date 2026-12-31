# API Contract: Roles and Access (005)

Base path `/api`, JSON, `Authorization: Bearer <token>` on every endpoint. Errors use the one format of
[001](../../001-foundation/contracts/api.md#errors). Only what is new or changed is listed here.

## Changed objects

**User** (5–8, and `user` in 2 and 3): `user_type` is replaced by `role` and `manager`.

```json
{ "id": 4, "full_name": "Ken Mori", "email": "ken@example.com", "role": "Sales Rep",
  "manager": { "id": 2, "full_name": "Mari Abe" }, "is_active": true,
  "created_at": "2026-12-21T09:00:00Z", "updated_at": "2026-12-28T09:00:00Z" }
```

`manager` is `null` for every other role, and for a Sales Rep from before 005.

**The logged-in user** (2, 3): the User object and

```json
"allowed": { "manage_users": false,
             "create": { "lead": true, "account": true, "contact": true, "opportunity": true } }
```

*Note (2027-01-01, 008): also `"ai": true`, only when the AI can be used, else it is not there: [specs/008-ai-assistant/contracts/api.md](../../008-ai-assistant/contracts/api.md#changed-the-logged-in-user-2-3).*

**Records**: new field `allowed`, only about rights, never about the state. `owner` gets `is_active`.

| Object | Answers | `allowed` | `owner.is_active` |
|---|---|---|---|
| Lead | 36, 37, 38, 40, 41, 44, and `lead` in 42 | `edit`, `delete`, `change_owner`, `convert` | yes |
| Lead summary | 35 | — | — |
| Account | 10–13 | `edit`, `delete`, `change_owner`, `log_activity` | yes |
| Contact | 15–18 | `edit`, `delete`, `change_owner` | yes |
| Opportunity | 24, 26, 27, 29–32 | `edit`, `delete`, `change_owner`, `log_activity` | yes |
| Opportunity summary | 23, 25 | as Opportunity | — |
| Activity | 46, 47, 49, 50 | `edit` (Done, Not done), `delete` | as today, in `record` |

```json
"owner": { "id": 4, "full_name": "Ken Mori", "is_active": true },
"allowed": { "edit": true, "delete": false, "change_owner": false, "log_activity": true }
```

**Contact** also gets `account_hidden`:

| `account` | `account_hidden` | Meaning |
|---|---|---|
| object | `false` | the visible Account |
| `null` | `false` | no Account |
| `null` | `true` | linked to an Account the user may not see: "Account not available" |

**Unchanged on purpose**: the matches of `possible_duplicate` and of 42 and 43 (no `account_hidden`, no
`allowed`), `logged_by`, `converted_by`, and the choices 20 and 21.

## New endpoints

Numbers 51 to 53 are reserved by 009 part 2.

| # | Method and path | Permission check | Success | Spec | Phase |
|---|---|---|---|---|---|
| 54 | `GET /api/users/form-choices` | `can_manage_users` | 200 roles and active Sales Managers | US1-4, 1-20, FR-029 | 1 |
| 55 | `GET /api/users/access-overview` | `can_manage_users` | 200 rights and team tree | US7, FR-030 | 6 |
| 56 | `GET /api/users/licenses` | `can_manage_users` | 200 seats | US9-1, FR-046 | 8, can be cut |

All three are declared **before** `/users/{id}`, so their names are never read as an id. They go into
`PROTECTED_ENDPOINTS` and the list of administrator endpoints in the tests.

*(2026-12-29, developer)* Endpoint 56 and the code `no_free_license` are left for later and are not part of 005 (spec.md, User Story 9).

**54**

```json
{ "roles": [ { "name": "Sales Rep", "needs_manager": true },
             { "name": "Sales Manager", "needs_manager": false }, … ],
  "managers": [ { "id": 2, "full_name": "Mari Abe" } ] }
```

**55** (`rights` from the table in `permissions.py`; the words are made on the server)

```json
{ "roles": ["Sales Rep", "Sales Manager", "CEO", "Administrator"],
  "rights": [ { "record": "Account", "action": "Delete",
                "values": ["No", "Own and team", "No", "All"] },
              { "record": "Activity", "action": "Done and Not done",
                "values": ["On own records", "On own and team records", "No", "On all records"] }, … ],
  "teams": [ { "manager": { "id": 2, "full_name": "Mari Abe", "is_active": true },
               "sales_reps": [ { "id": 4, "full_name": "Ken Mori", "is_active": true } ] } ],
  "no_manager": [ … ], "ceos": [ … ], "administrators": [ … ] }
```

Values: "No", "Own", "Own and team", "All"; for Create "Yes" and "No". The row "Edit" names what belongs to it
(for an Opportunity: move, Won, Lost, reopen; for a Lead: Not a fit, reopen, convert).

*(2026-12-28, build phase 6)* The final words of `action` for this row, made on the server with the words of the buttons:
Lead "Edit, Not a fit, Reopen and Convert"; Opportunity "Edit, Move, Won, Lost and Reopen"; Account and Contact "Edit".

*(2026-12-28, developer:)* **Activity** has four rows: See, Log, Done and Not done, Delete. It has **no** row
"Change owner". Values: "On own records", "On own and team records", "No", "On all records". They are worked out
from the rights of its Account or Opportunity (See from See, the others from Edit), not written in a second table.

**56**: `[ { "license": "CRM Platform", "seats": 4, "used": 3 }, { "license": "Standard", "seats": 5, "used": 4 } ]`

## Changed endpoints

| # | Change |
|---|---|
| 2, 3 | the User object with `allowed` |
| 4, 9 | a new password that cannot be saved: 422 with the text of `saveable_text`; `409 try_again` |
| 5, 7 | `role`, `manager`; 7, 8, 9: a too large id is 404 |
| 6 create user | `{"full_name", "email", "password", "role", "manager_id"}`; the rules of [data-model.md](../data-model.md#rules-when-a-user-is-saved) under the one lock; password text as 4 |
| 8 edit user | any of `{"full_name", "email", "role", "manager_id", "is_active"}`; as 6. `user_type` is an unknown field now and ignored |
| 13, 14, 18, 19 | read the record locked and fresh; 404 and 403 before any waiting |
| 21 | only the users the asking user may choose (US4). A CEO gets `[]`, a Sales Rep only themselves |
| 27, 29–32, 38–41, 44 | 404 and 403 before any waiting; the present owner is read fresh after the lock |
| 28 | the present owner is read fresh after the lock |
| 13, 18, 27, 38 | `owner_id`: see below |
| 18 | a hidden `account_id` is refused, also the present one: 422 "Choose an Account from the list." |
| 44 | the new records belong to the converting user when the Lead's owner is inactive **or a CEO** |
| 47–50 | the right is checked before the first lock and again after it |
| 11, 13, 16, 18, 19, 24, 27, 29–32, 36, 38–41, 6, 8 | MySQL 1213 or 1205: `409 try_again`, nothing is saved. 14, 28, 47–50 and 44 as today |
| all with an id | larger than 2,147,483,647: as an unknown id |

**`owner_id` in an edit**

| Sent | Answer |
|---|---|
| nothing, or the present owner | not changed; the owner is not checked |
| another user, by a Sales Rep | 403 `forbidden`, whoever it is |
| a user in the choice of 21 | saved |
| anyone else (inactive, unknown, CEO, other team) | 422 `owner_id`: "Choose an owner from the list.", without waiting for a change of that user |

On create, `owner_id` is still ignored; the creator is the owner.

## Errors

`409 try_again` (009) is now the answer of every save when MySQL reports 1213 or 1205 (FR-049): "Someone else
changed these records at the same moment. Please try again." Convert keeps `convert_try_again` with the same text.
What the screens do: [research.md §8](../research.md#8-screens).

New codes, all `409`, without `fields`:

| code | When | Message |
|---|---|---|
| `manager_has_team` | 8: deactivate or another role for a Sales Manager with a team | This Sales Manager still has a team. Give the team another manager first. |
| `no_free_license` | 6, 8: no free seat *(phase 8)* | No &lt;license&gt; license is free (&lt;used&gt; of &lt;seats&gt; used). Deactivate other users with this license first. |

### Order of checks

**Records** (13, 14, 18, 19, 27–32, 38–41, 47–50):

1. login → 401
2. rules that need only one sent value → 422
3. without a lock: visible → 404, then the right → 403
4. with the lock and the fresh owner: visible → 404, then the right → 403
5. another owner sent, but no right to change owners → 403
6. state → 409
7. rules about other fields, chosen Account and new owner → 422, all together
8. deleting an Account that has Opportunities (14) → 409, by the database at the delete *(2026-12-28, checklist)*

**Creating a record** (11, 16, 24, 36), as today *(2026-12-28, checklist)*: 401, 422 single values, `create` → 403,
rules about other fields and the chosen Account → 422, possible duplicate → 409. So a CEO gets 403 and nothing about
duplicates (US6-6).

**Convert** (44): 401, 422 single values, then for the Lead 404 and 403, `create` for each new kind → 403, state →
409, chosen Account and Contact → 422.

**Users** (5 to 9, 54 to 56): 401, then 403 for everyone who is not an Administrator, also when a value is wrong or
the user does not exist; then 6 and 8 in the order of [data-model.md](../data-model.md#rules-when-a-user-is-saved).
