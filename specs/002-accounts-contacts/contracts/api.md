# API Contract: Accounts and Contacts (002)

Base path `/api`, JSON bodies, `Authorization: Bearer <token>` on every endpoint (all of them
depend on `get_current_user`). Errors use 001's one format
(`{"error": {"code", "message", "fields"}}`, [001 contracts/api.md](../../001-foundation/contracts/api.md#errors)).
No new error codes. Times are UTC with a `Z` (001's format); the screen shows them in JST.

"Who" below means: any active logged-in user **as long as the central permission check allows
it**. In 002 it allows everything for active users; 005 / 006 restrict it in `permissions.py`
only. *(2026-12-28, 005 build phase 2)* It no longer allows everything: the role, the team and the
owner of the record decide ([005 research.md §2](../../005-roles-access/research.md#2-one-source-of-the-rules)).

## Objects

**Account**

```json
{ "id": 7, "name": "Kobe Steel Works", "industry": "Manufacturing",
  "phone": "078-123-4567", "website": "https://kobe-steel.example.com",
  "street": "1-2-3 Minatojima", "city": "Kobe", "prefecture_state": "Hyogo",
  "postal_code": "650-0045", "country": "Japan", "description": null,
  "owner": { "id": 2, "full_name": "Aiko Tanaka" },
  "created_at": "2026-12-22T01:00:00Z", "updated_at": "2026-12-22T01:00:00Z" }
```

**Contact**

```json
{ "id": 12, "first_name": "Ken", "last_name": "Tanabe", "email": "ken@kobe-steel.example.com",
  "phone": "078-123-4568", "job_title": "Purchasing Manager",
  "account": { "id": 7, "name": "Kobe Steel Works" },
  "owner": { "id": 2, "full_name": "Aiko Tanaka" },
  "created_at": "2026-12-22T01:05:00Z", "updated_at": "2026-12-22T01:05:00Z" }
```

`account` is `null` when the Contact has no Account, or (from 006) when the user may not see
that Account. Empty optional fields are `null`.

*(2026-12-28, 005 build phase 3)* In both objects `owner` also has `is_active`: `false` when the owner is
inactive ([005 contracts/api.md](../../005-roles-access/contracts/api.md#changed-objects)).

## Endpoints

| # | Method and path | Permission check | Success | Spec |
|---|---|---|---|---|
| 10 | `GET /api/accounts?q=` | `require(read, "account")` + `visible_records` | 200 `[Account, ...]` sorted by name | US1-4, US4, FR-005, FR-013 |
| 11 | `POST /api/accounts` | `require(create, "account")` | 201 Account (owner = caller). *(2026-12-23, from 004 build phase 5)* Without `"save_anyway": true`, a visible Account with the same name, or one the user may not see, gives `409 possible_duplicate` with `matches` and nothing is saved; checked after the 403 and 422 checks (004 FR-026–FR-028, 004 contracts/api.md) | US1-1..3, FR-001, FR-014 |
| 12 | `GET /api/accounts/{id}` | `visible_records` (else 404) + `require(read, "account", record)` | 200 Account | US1-6, FR-002 |
| 13 | `PATCH /api/accounts/{id}` | `visible_records` (else 404) + `require(edit, "account", record)` | 200 Account | US1-5, US6-2, FR-003, FR-014 |
| 14 | `DELETE /api/accounts/{id}` | `visible_records` (else 404) + `require(delete, "account", record)` | 204; its Contacts get `account: null`. *(2026-12-23, from 003)* 409 `account_has_opportunities` when any Opportunity uses the Account; nothing changes (003 FR-015, 003 contracts/api.md "Changed 002 endpoint"). *(2026-12-24, from 009)* Its Activities are deleted too; when the delete is refused, none is. A database deadlock or lock wait timeout gives 409 `try_again`, nothing changes (009 FR-012, FR-040) | US5-3, US5-4, FR-004 |
| 15 | `GET /api/contacts?q=&account_id=` | `require(read, "contact")` + `visible_records` | 200 `[Contact, ...]` sorted by last name, first name | US2-4, US3-1, US4, FR-010, FR-011 |
| 16 | `POST /api/contacts` | `require(create, "contact")`; `account_id` through `visible_records("account")` | 201 Contact (owner = caller). *(2026-12-23, from 004 build phase 5)* Without `"save_anyway": true`, a visible Contact with the same email, or the same full name in the same Account, gives `409 possible_duplicate` with `matches` and nothing is saved; hidden Contacts are never mentioned; checked after the 403 and 422 checks (004 FR-026, FR-027, 004 contracts/api.md) | US2-1..3, US3-3, FR-006 |
| 17 | `GET /api/contacts/{id}` | `visible_records` (else 404) + `require(read, "contact", record)` | 200 Contact | FR-007 |
| 18 | `PATCH /api/contacts/{id}` | `visible_records` (else 404) + `require(edit, "contact", record)`; `account_id` as in 16 | 200 Contact | US2-5, US2-6, US6-2, FR-008 |
| 19 | `DELETE /api/contacts/{id}` | `visible_records` (else 404) + `require(delete, "contact", record)` | 204 | US5-1, FR-009 |
| 20 | `GET /api/choices/accounts` | `require(read, "account")` + `visible_records` | 200 `[{"id", "name"}, ...]` sorted by name | FR-012 |
| 21 | `GET /api/choices/owners` | `visible_records("user")`, active users only | 200 `[{"id", "full_name"}, ...]` sorted by full name. *(2026-12-28, 005 build phase 3)* Only the users whom the asking user may choose as a new owner: a Sales Rep gets only themselves, a CEO `[]`; never a CEO in the list (005 FR-021 to FR-023) | US6-8 |
| 22 | `GET /api/choices/industries` | logged in | 200 `["Manufacturing", ...]` in the spec's order | FR-022 |

The column lists the calls each endpoint MUST make. Endpoints may make extra `visible_records`
calls for values they show or check: `visible_records("account")` for a Contact's account
(15–18) and `visible_records("user")` for a chosen owner (13, 18).
*(2026-12-28, 005 build phase 2)* 13, 14, 18 and 19 make the two checks twice: first without a lock,
so a hidden record or a refused user never waits for another save, then on the locked, fresh record
with its fresh owner ([005 research.md §5](../../005-roles-access/research.md#5-hidden-records-without-waiting)).

Numbers continue from 001's endpoints 1 to 9. All of 10 to 22 are added to
`PROTECTED_ENDPOINTS` in `backend/tests/test_access_rules.py`.

### Query parameters

- `q` (10, 15): search text. Trimmed; empty or missing = no filter. Matches any part of the name,
  ignoring upper/lower case; `%`, `_` and `/` are matched literally. Accounts: `name`. Contacts:
  first name, last name or "First Last". *(2026-12-30, from 015)* Contacts: also "Last First", and both orders also with
  a full-width space typed between the names (015 FR-014a, 015 contracts/api.md). Accounts: no change.
- `account_id` (15): only Contacts linked to that Account (the Account's Contacts section). Still
  limited by `visible_records`. An unknown id gives an empty list.

### Request bodies

- **11 create Account**: `{"name", "industry", "phone", "website", "street", "city",
  "prefecture_state", "postal_code", "country", "description"}`. Only `name` is required; the
  others may be missing, `null` or `""` (stored as null). An `owner_id` in the body is ignored.
- **13 edit Account**: any of the fields of 11, plus `owner_id`. Only the fields sent change.
  `name` and `owner_id` may not be `null`.
- **16 create Contact**: `{"first_name", "last_name", "email", "phone", "job_title",
  "account_id"}`. Only `last_name` is required. An `owner_id` in the body is ignored.
- **18 edit Contact**: any of the fields of 16, plus `owner_id`. Only the fields sent change.
  `account_id: null` removes the Account. `last_name` and `owner_id` may not be `null`.

Field rules and messages: [data-model.md](../data-model.md#messages-spec-fr-022-and-scenarios).
Full-width input in email, website, phone and postal code is converted (NFKC) before checking;
the response shows the converted value.

## Errors used by these endpoints

| HTTP | code | When |
|---|---|---|
| 401 | `not_authenticated` / `session_expired` / `session_ended` | as in 001 |
| 403 | `forbidden` | the central permission check refused the action ("You do not have permission to do this.") |
| 404 | `not_found` | unknown id, or a record the user may not see, or an unknown path / method ("The requested item was not found.") |
| 409 | `try_again` | *(2026-12-28, 005 build phase 2)* 11, 13, 14, 16, 18, 19: a deadlock or lock wait timeout of the database; nothing is saved ("Someone else changed these records at the same moment. Please try again.") |
| 422 | `validation_error` | field rules; fields `account_id` ("Choose an Account from the list.") and `owner_id` ("Choose an active user as owner."; *(2026-12-28, 005 build phase 3)* now "Choose an owner from the list.", for every refused owner) |
| 500 | `internal_error` | anything unexpected, including the database being down |

Order of checks: login (401) → the field rules of the body, checked while the request is read
(422) → find the record through `visible_records` (404) → `require` (403) → the chosen
`account_id` / `owner_id` (422). For create there is no 404 step. A field error before the
permission check reveals nothing, because the rules are the same for everyone.
*(2026-12-28, 005 build phase 3)* After `require`, another owner sent by a user who may not change owners gives
403. A wrong `account_id` and a wrong `owner_id` are answered together. The present owner sent again
counts as "not changed" ([005 contracts/api.md](../../005-roles-access/contracts/api.md#changed-endpoints)).
