# API Contract: Leads and Lead Conversion (004)

Base path `/api`, JSON, `Authorization: Bearer <token>` on every endpoint (`get_current_user`).
Errors use 001's one format, with one optional part `matches` for `possible_duplicate` only
(see Errors). Times are UTC with a `Z`; dates `YYYY-MM-DD`; amounts whole yen. "Who" means any
active logged-in user as long as the central permission check allows it (as in 003). *(2026-12-28, 005 build
phase 2)* The role, the team and the owner of the record now decide it.

## Objects

**Lead** (36, 37, 38, 40, 41, 44)

```json
{ "id": 12, "first_name": "Aiko", "last_name": "Tanaka", "company": "Kobe Steel Works",
  "job_title": "Buyer", "email": "aiko@example.com", "phone": "078-123-4567",
  "source": "Exhibition", "description": "Met at the Osaka fair.",
  "stage": "Converted", "is_open": false,
  "not_a_fit_reason": null, "not_a_fit_note": null,
  "owner": { "id": 2, "full_name": "Ken Mori" },
  "created_at": "2026-12-23T01:00:00Z", "updated_at": "2026-12-23T02:00:00Z",
  "converted_at": "2026-12-23T02:00:00Z",
  "converted_by": { "id": 3, "full_name": "Aiko Sato" },
  "converted_account": { "available": true, "id": 7, "name": "Kobe Steel Works" },
  "converted_contact": { "available": false },
  "converted_opportunity": null }
```

Each `converted_*`: `null` = "—" (never created or deleted later); `{"available": false}` =
"Not available" (exists, the user may not see it; no id, no name); `{"available": true, "id",
"name"}` = a link (FR-022). For a Lead that is not converted all four `converted_*` are `null`.

*(2026-12-28, 005 build phase 3)* In the Lead, not in the summary and not in `converted_by`, `owner` also has
`is_active`: `false` when the owner is inactive.

**Lead summary** (35): `id, first_name, last_name, company, stage, email, phone, owner,
not_a_fit_reason, created_at, converted_at`.

**Account match** (42, `possible_duplicate` on 11): `{ "id", "name", "city", "owner": {"id",
"full_name"} }`. **Contact match** (16; 43 `email_elsewhere`): `{ "id", "first_name",
"last_name", "email", "account": {"id", "name"} | null }` (`account` only when visible). *(Corrected
2026-12-23, analyze:)* 43's `contacts` items have `is_match` instead of `account` (they all
belong to the chosen Account); see "Contact part" below. **Lead match** (36): `{ "id",
"first_name", "last_name", "company", "email" }`.

## Endpoints

Numbers continue from 003's 23–34.

| # | Method and path | Permission check | Success | Spec |
|---|---|---|---|---|
| 35 | `GET /api/leads?group=&q=` | `require(read, "lead")` + `visible_records` | 200 `[summary, …]` in the group's order | US1-10, US1-11, FR-006, FR-007 |
| 36 | `POST /api/leads` | `require(create, "lead")`; then the duplicate check (visible open Leads) | 201 Lead (owner = caller, stage New) | US1-1..6, US5-3, US6-1, FR-001..FR-003, FR-026 |
| 37 | `GET /api/leads/{id}` | `visible_records` (else 404) + `require(read, …, record)`; the three links through `visible_records` | 200 Lead | US1-9, US2-13, US2-14, FR-004, FR-022 |
| 38 | `PATCH /api/leads/{id}` | locked read (else 404) + `require(edit, …)`; `owner_id` check | 200 Lead | US1-7, US1-8, US3-4, US3-5, US6-2, FR-005, FR-019 |
| 39 | `DELETE /api/leads/{id}` | locked read (else 404) + `require(delete, …)` | 204 | US4-1, US4-2, FR-024 |
| 40 | `POST /api/leads/{id}/not-a-fit` | as 38, action `edit` | 200 Lead | US3-1, US3-2, FR-008 |
| 41 | `POST /api/leads/{id}/reopen` | as 38, action `edit` | 200 Lead | US3-3, FR-009 |
| 42 | `GET /api/leads/{id}/convert` | Lead: `visible_records` (else 404) + **`require(edit)`** (else 403; *corrected 2026-12-23*: was `read`); then Accounts: `visible_records("account")`; `permissions.hidden_account_named` | 200 Convert data | US2-1..3, US2-16, FR-012, FR-018, FR-023, FR-028 |
| 43 | `GET /api/leads/{id}/convert/contacts?account_id=` | Lead as 42 (`edit`); Contacts and their Accounts through `visible_records` | 200 Contact part | US2-4, US2-5, FR-013, FR-023 |
| 44 | `POST /api/leads/{id}/convert` | locked Lead + `require(edit, "lead")`; `require(create, …)` for each new kind; Account and Contact through locked `visible_records` (each lock only on its own table) | 200 Lead (converted) | US2-6..12, US2-17, US6-5, US6-7, FR-011..FR-018, FR-023 |
| 45 | `GET /api/choices/lead-lists` | logged in | 200 `{"stages": [{"name", "is_open"}], "sources": […], "not_a_fit_reasons": […]}` in the spec's order | FR-002, FR-008 |

**Changed 002 endpoints** (from build phase 5):

| # | Method and path | Change |
|---|---|---|
| 11 | `POST /api/accounts` | optional `save_anyway` (boolean); without it, a visible Account with the same name (comparison of research §7) or a hidden one gives `409 possible_duplicate` with `matches`; nothing saved |
| 16 | `POST /api/contacts` | optional `save_anyway`; a visible Contact with the same email, or the same full name in the same Account, gives `409 possible_duplicate`; hidden Contacts are never mentioned |

`save_anyway` is never stored. *(2026-12-23, plan review B:)* 11, 16 and 24 (`POST
/api/opportunities`) keep exactly their answers after the create split of build phase 4,
including `422 account_id` "Choose an Account from the list." when the chosen Account is deleted
between the check and the insert (16, 24).

*(2026-12-28, 005 build phase 2)* 38–41 and 44 look for the Lead twice: first without a lock, then locked
and with its fresh owner (each time 404, then 403). In 44 the chosen Account and Contact are read in the
same way, so a hidden one is never locked and never waited for. 11, 16, 19, 24, 36 and 38–41 have one more
answer, `409 try_again`.

*(2026-12-28, 005 build phase 5)* 44: the new records belong to the converting user when the Lead's owner is inactive
**or a CEO** (005 FR-032).

Endpoints 14, 19 and 28 (deletes) keep their answers; the database now also clears a converted
Lead's link (ON DELETE SET NULL). All of 35–45 go into `PROTECTED_ENDPOINTS`. Routes `/convert`
and `/convert/contacts` are below `/{lead_id}`, so no route order matters.

### Query parameters

- `group` (35): `open` (default), `not_a_fit`, `converted`, `all`; else `422` field `group`.
- `q` (35): as 002's search (trimmed, part of the text, any case, `%`, `_`, `/` literal) on first
  name, last name, "First Last" and company, inside the group, in its order. *(2026-12-30, from 015)* Also on "Last First",
  and both orders also with a full-width space typed between the names; the company as before (015 FR-014a, 015
  contracts/api.md).
- `account_id` (43): a whole number; missing = a new Account (only `email_elsewhere`). *(Corrected
  2026-12-23:)* unknown or hidden = **exactly the same answer as missing** (`contacts` empty,
  `email_elsewhere` with every visible Contact with the Lead's email), so `email_elsewhere` never
  shows that a Contact belongs to a hidden Account.

### Request bodies

- **36 create**: `{first_name, last_name, company, job_title, email, phone, source, description,
  save_anyway}`. Required: `last_name`, `company`, and `email` or `phone`. `stage`, `owner_id`
  and the `converted_*` fields are ignored.
- **38 edit**: `{opened_stage, …}` plus any of the fields of 36 (not `save_anyway`), `stage`,
  `owner_id`, `not_a_fit_reason`, `not_a_fit_note`. Only the fields sent change; the screen
  sends `stage` and `owner_id` only when changed. Reason and note are used only for a Not a fit
  Lead (rules on the values after the edit) and ignored otherwise.
- **39 delete**: no body; the screen asks "Delete <name>?" first.
- **40 not-a-fit**: `{not_a_fit_reason, not_a_fit_note}`.
- **41 reopen**: `{stage}` (an open stage).
- **44 convert**:
  ```json
  { "account_choice": "new" | "existing", "account_id": 7,
    "contact_choice": "new" | "existing", "contact_id": 15,
    "opportunity": null | { "name": "Kobe Steel Works", "expected_close_date": "2027-02-15",
                            "amount": "1,200,000" } }
  ```
  `account_id` only with `existing`; `contact_choice` `existing` only with an existing Account.
  `opportunity: null` = box not ticked: no Opportunity, its fields not checked.
  *(2026-12-24, developer, analyze A10:)* the combinations without a message so far:
  `account_choice` `existing` without `account_id` → `422` field `account_id` "Choose an Account
  from the list."; `contact_choice` `existing` without `contact_id`, or together with
  `account_choice` `new`, → `422` field `contact_id` "Choose a Contact from the list.". An
  `account_id` sent with `account_choice` `new`, or a `contact_id` sent with `contact_choice`
  `new`, is ignored.
  *(2026-12-24, developer, T076, security review S1:)* when the chosen Account is not found
  (deleted or hidden), a chosen existing Contact is always refused too: `422` with both
  `account_id` and `contact_id`, the same answer for a hidden and an unknown Account.

**Convert data** (42):

```json
{ "lead": { /* Lead */ },
  "account_matches": [ { "id": 7, "name": "Kobe Steel Works", "city": "Kobe",
                         "owner": { "id": 2, "full_name": "Ken Mori" } } ],
  "accounts": [ { "id": 7, "name": "Kobe Steel Works" }, … ],
  "hidden_account": false }
```

**Contact part** (43):

```json
{ "contacts": [ { "id": 15, "first_name": "Aiko", "last_name": "Tanaka",
                  "email": "aiko@example.com", "is_match": true }, … ],
  "email_elsewhere": [ { "id": 21, "first_name": "Aiko", "last_name": "Tanaka",
                         "email": "aiko@example.com", "account": null } ] }
```

`contacts`: matches first, then by last name, first name, id.

*(2026-12-23, analyze review:)* the API answers of 42 and 43 do not change for spec US2-18 and
US2-19: 42 and 43 answer `403 forbidden` without the right to edit the Lead (as above), and a
server failure is the normal `500 internal_error`. What the Convert page shows then is in
research.md §12.

## Errors

Nine new codes (all `409`, without `fields`; `possible_duplicate` has `matches`):

| HTTP | code | When | Message |
|---|---|---|---|
| 409 | `lead_converted` | edit, Not a fit, Reopen or Delete of a converted Lead | This Lead has been converted and can no longer be changed. |
| 409 | `lead_already_converted` | Convert (42, 43, 44) of a converted Lead | This Lead has already been converted. |
| 409 | `lead_not_a_fit` | edit opened open, Not a fit at the save; edit of a Not a fit Lead with `stage` | This Lead is already Not a fit. Reopen it to change its stage. |
| 409 | `lead_reopened_by_someone_else` | edit opened as Not a fit, open at the save | This Lead was reopened by someone else. Open it again to edit it. |
| 409 | `lead_already_not_a_fit` | Not a fit of a Not a fit Lead | This Lead is already Not a fit. |
| 409 | `lead_already_open` | Reopen of an open Lead | This Lead is already open. |
| 409 | `lead_reopen_before_convert` | Convert (42, 43, 44) of a Not a fit Lead | Reopen this Lead before converting it. |
| 409 | `convert_try_again` | Convert (44): MySQL 1213 (deadlock) or 1205 (lock wait timeout) at any statement, also the commit; rolled back, nothing saved; no automatic retry; other errors stay `500` *(decided 2026-12-23, spec FR-018)* | Someone else changed these records at the same moment. Please try again. |
| 409 | `try_again` | *(2026-12-28, 005 build phase 2)* 36, 38–41: MySQL 1213 or 1205; rolled back, nothing saved | Someone else changed these records at the same moment. Please try again. |
| 409 | `possible_duplicate` | create (11, 16, 36) without `save_anyway` and with a match | This Account may already exist: / This Contact may already exist: / This Lead may already exist: |

`possible_duplicate` is the **only** error with the extra part `matches`:

```json
{ "error": { "code": "possible_duplicate", "message": "This Account may already exist:",
             "matches": { "records": [ { "id": 7, "name": "Kobe Steel Works", "city": "Kobe",
                                         "owner": { "id": 2, "full_name": "Ken Mori" } } ],
                          "hidden_account": true } } }
```

`records` holds only visible matches (Account / Contact / Lead match objects above);
`hidden_account` is `true` only on 11 when an Account with that name exists that the user may
not see. The screen shows the fixed sentence for it. Everything else: as in 003 (401, 403
`forbidden`, 404 `not_found`, 422 `validation_error`, 500 `internal_error`).

### Order of checks

1. login → `401`;
2. simple field rules of the body → `422` (before the service runs; reveals nothing about
   matches);
3. the Lead through `visible_records` (locked read for 38–41, 44) → `404`;
4. `permissions.require` → `403`; for 42 and 43: `edit` on the Lead (nothing about Accounts or
   Contacts is read before); for 44: `edit` on the Lead, then `create` for each new kind; for
   creates (11, 16, 36): `create`. *(2026-12-28, 005 build phase 3)* For 38 then: another owner sent by a user who
   may not change owners → `403`;
5. state rules → `409`;
6. rules that depend on the record, another field or a chosen value → `422`: email or phone;
   Not a fit reason and "Other" note; `owner_id`; for 44 the locked, fresh Account and Contact;
   for 16 the chosen Account. *(2026-12-28, 005 build phase 3)* `owner_id` must be a user in the choice (21); the
   present owner sent again counts as "not changed";
7. for creates only: the duplicate check → `409 possible_duplicate` (skipped with
   `save_anyway: true`);
8. for 44 only, at any step from 3 to the commit: MySQL 1213 or 1205 → rollback, `409
   convert_try_again`. *(2026-12-28, 005 build phase 2)* The other saves give `409 try_again` in this case.

Creates have no step 3 or 5.
