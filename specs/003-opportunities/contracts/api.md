# API Contract: Opportunities and Pipeline Board (003)

Base path `/api`, JSON bodies, `Authorization: Bearer <token>` on every endpoint (all depend on
`get_current_user`). Errors use 001's one format (`{"error": {"code", "message", "fields"}}`,
[001 contracts/api.md](../../001-foundation/contracts/api.md#errors)). Times are UTC with a `Z`;
dates are `YYYY-MM-DD`; amounts are whole yen as JSON numbers.

"Who" means: any active logged-in user **as long as the central permission check allows it**. In
003 it allows everything for active users; 005 restricts it in `permissions.py` only.
*(2026-12-28, 005 build phase 2)* It no longer allows everything: the role, the team and the owner of
the record decide ([005 research.md §2](../../005-roles-access/research.md#2-one-source-of-the-rules)).

## Objects

**Opportunity** (endpoints 24, 26, 27, 29–32)

```json
{ "id": 31, "name": "Kobe Steel renewal",
  "account": { "id": 7, "name": "Kobe Steel Works" },
  "stage": "Proposal", "probability": 50, "is_closed": false,
  "amount": 1200000, "currency_code": "JPY",
  "expected_close_date": "2027-01-20", "closed_date": null, "is_overdue": false,
  "lost_reason": null, "lost_note": null,
  "description": "Three-year renewal.",
  "owner": { "id": 2, "full_name": "Aiko Tanaka" },
  "created_at": "2026-12-23T01:00:00Z", "updated_at": "2026-12-23T01:00:00Z" }
```

**Opportunity summary** (list 23, board cards 25): the same without `currency_code`,
`lost_reason`, `lost_note`, `description`, `created_at`, `updated_at`:

```json
{ "id": 31, "name": "Kobe Steel renewal", "account": { "id": 7, "name": "Kobe Steel Works" },
  "stage": "Proposal", "probability": 50, "is_closed": false, "amount": 1200000,
  "expected_close_date": "2027-01-20", "closed_date": null, "is_overdue": false,
  "owner": { "id": 2, "full_name": "Aiko Tanaka" } }
```

- `account` is `null` **only** when the user may not see that Account (every Opportunity has
  one); the screen shows "Account not available", with no link.
- *(2026-12-28, 005 build phase 3)* In the Opportunity, not in the summary, `owner` also has `is_active`: `false`
  when the owner is inactive.
- *(2027-01-01, 007)* The Opportunity, not the summary, also has `"forecast": "By stage"` (or `"Commit"`, `"Not counted"`);
  see [007 contracts/api.md](../../007-expected-revenue/contracts/api.md).
- `amount` is `null` when empty; `0` is a real amount.
- `is_overdue` is decided by the server with today in JST.

**Board** (endpoint 25)

```json
{ "view": "all",
  "columns": [
    { "stage": "New", "probability": 10, "is_closed": false,
      "count": 3, "total": 1250000, "cards": [ /* Opportunity summary, … */ ] },
    …,
    { "stage": "Lost", "probability": 0, "is_closed": true,
      "count": 0, "total": 0, "cards": [] } ] }
```

Always six columns in stage order. `count` and `total` are calculated from exactly the `cards`
of that column (empty amounts count as 0). Won and Lost hold only cards closed in the last 30
days (today and the 30 days before, JST).

## Endpoints

Numbers continue from 002's 10–22.

| # | Method and path | Permission check | Success | Spec |
|---|---|---|---|---|
| 23 | `GET /api/opportunities?q=&account_id=` | `require(read, "opportunity")` + `visible_records`; Accounts through `visible_records("account")` (one query) | 200 `[summary, …]`: open first, then closed, each by expected close date, name, id | US1-12, US1-13, US5-1, FR-005, FR-006, FR-027, FR-030 |
| 24 | `POST /api/opportunities` | `require(create, "opportunity")`; `account_id` through `visible_records("account")` | 201 Opportunity (owner = caller) | US1-1..8, US6-1, FR-001, FR-008..FR-011, FR-014 |
| 25 | `GET /api/opportunities/board?view=all\|mine` | `require(read, "opportunity")` + `visible_records`; Accounts as in 23 | 200 Board | US2-1..5, US2-15, FR-020..FR-022, FR-025, FR-030 |
| 26 | `GET /api/opportunities/{id}` | `visible_records` (else 404) + `require(read, …, record)` | 200 Opportunity | US1-11, FR-002 |
| 27 | `PATCH /api/opportunities/{id}` | locked read through `visible_records` (else 404) + `require(edit, …, record)`; `account_id` / `owner_id` checks | 200 Opportunity | US1-9, US3-9..13, US3-17, US3-18, US6-2, US6-3, FR-003, FR-019 |
| 28 | `DELETE /api/opportunities/{id}` | locked read through `visible_records` (else 404) + `require(delete, …, record)`. *(2026-12-24, from 009)* Before it the same read without a lock, so a hidden Opportunity gives 404 at once and is never locked | 204. *(2026-12-24, from 009)* Its Activities are deleted too. A database deadlock or lock wait timeout gives 409 `try_again`, nothing changes (009 FR-012, FR-040) | US4-1, US4-7, FR-004 |
| 29 | `POST /api/opportunities/{id}/move` | as 27, action `edit` | 200 Opportunity | US2-6..8, FR-023 |
| 30 | `POST /api/opportunities/{id}/won` | as 27, action `edit` | 200 Opportunity | US3-1, US3-2, US3-14, FR-016 |
| 31 | `POST /api/opportunities/{id}/lost` | as 27, action `edit` | 200 Opportunity | US3-3, US3-4, US3-14, FR-017 |
| 32 | `POST /api/opportunities/{id}/reopen` | as 27, action `edit` | 200 Opportunity | US3-6, US3-7, US3-15, FR-018 |
| 33 | `GET /api/choices/stages` | logged in | 200 `[{"name", "probability", "is_closed"}, …]` in stage order | FR-007 |
| 34 | `GET /api/choices/lost-reasons` | logged in | 200 `["Price", …]` in the spec's order | FR-017 |

**Changed 002 endpoint**:

| # | Method and path | Change |
|---|---|---|
| 14 | `DELETE /api/accounts/{id}` | after the 404 and 403 checks the Account is deleted as in 002; when any Opportunity uses it (visible to the user or not), the foreign key `fk_opportunities_account_id_accounts` (ON DELETE RESTRICT) refuses the delete and the answer is `409 account_has_opportunities`; nothing changes, the Contacts stay linked (FR-015). Only that foreign key's error (MySQL 1451 naming that constraint) gives this 409; any other database error stays a `500` |

The board route (25) is declared before `/{id}` (26), so `board` is never read as an id. The
column "Permission check" lists the calls each endpoint MUST make; endpoints may make extra
`visible_records` calls for values they show or check (`"account"` for the Account,
`"user"` for a chosen owner). Endpoints 23–34 are all added to `PROTECTED_ENDPOINTS` in
`backend/tests/test_access_rules.py`.

### Query parameters

- `q` (23): search text; trimmed; empty or missing = no filter; part of the name, any case;
  `%`, `_` and `/` match literally (002's helper). Results keep the list order.
- `account_id` (23): only that Account's Opportunities (the Account's section). An unknown
  Account, or one the user may not see, gives `[]`.
- `view` (25): `all` (default) or `mine` (owner = the caller). Anything else → 422 field `view`:
  "Choose All or My Opportunities." The board asks for the same view again on every reload
  (spec FR-025).

### Request bodies

- **24 create**: `{"name", "account_id", "stage", "amount", "currency_code",
  "expected_close_date", "description"}`. Required: `name`, `account_id`,
  `expected_close_date`. `stage` missing → New (open stages only). `currency_code` missing or
  `"JPY"`. `owner_id` and `closed_date` are ignored. *(2027-01-01, 007)* `forecast` may be sent too; missing → "By stage".
- **27 edit**: `{"opened_stage", …}` plus any of `name`, `account_id`, `stage`, `amount`,
  `currency_code`, `expected_close_date`, `description`, `owner_id`, `lost_reason`,
  `lost_note`. **`opened_stage` is required**: the stage the form showed when it was opened.
  Only the fields sent change. `name`, `account_id`, `stage`, `expected_close_date` and
  `owner_id` cannot be `null`. `lost_reason` / `lost_note` are used only when the Opportunity
  is Lost, and ignored otherwise. `closed_date` is ignored. The screen sends `stage`,
  `account_id` and `owner_id` only when the user changed them, so a colleague's change to one
  of them is kept unless the user changed that field (spec Edge Cases); while the Account
  shows "Account not available", `account_id` is not sent. `opened_stage` not one of the six
  stages → 422 "Choose a stage from the list." (API only; the screen always sends a valid one).
  *(2027-01-01, 007)* `forecast` may be sent too; missing → unchanged. The screen sends it only when the user changed it. For a
  closed Opportunity a valid value is ignored and the rest is saved.
- **28 delete**: no body. The screen asks "Delete <name>?" first (spec FR-004). *(2026-12-24, from 009:)*
  the question is now "Delete <name>? Its Activities will be deleted too." (009 FR-012; the screen
  changes in 009 phase 2b).
- **29 move**: `{"stage"}` (an open stage). The stage the board showed is not sent: between
  open stages only open / closed is checked, and of two moves the later one wins.
- **30 won**: no body (an empty body or `{}`).
- **31 lost**: `{"lost_reason", "lost_note"}`; `lost_note` optional except for "Other".
- **32 reopen**: `{"stage"}` (an open stage). Which closed stage the screen showed is not sent
  or checked: a now-Lost Opportunity shown as Won is reopened, and its reason and note are
  cleared (accepted, spec Edge Cases). *(2027-01-01, 007)* It also sets `forecast` to "By stage"; the value is not sent.

Amount input: a JSON whole number, or text with digits only or correct groups of three with
commas; full-width digits and commas are converted first. Field rules and messages:
[data-model.md](../data-model.md#messages).

## Errors

| HTTP | code | When | Message |
|---|---|---|---|
| 401 | `not_authenticated` / `session_expired` / `session_ended` | as in 001 | as in 001 |
| 403 | `forbidden` | the central permission check refused | You do not have permission to do this. |
| 404 | `not_found` | unknown id, an Opportunity the user may not see, or one deleted by someone else | The requested item was not found. |
| 409 | `already_closed` | move or edit-with-stage on a closed Opportunity; edit opened as open, closed at the save | This Opportunity is already closed. Reopen it to change its stage. |
| 409 | `reopened_by_someone_else` | edit opened as Won / Lost, open or in the other closed stage at the save | This Opportunity was reopened by someone else. Open it again to edit it. |
| 409 | `already_won` | Won on a Won Opportunity | This Opportunity is already Won. |
| 409 | `already_lost` | Lost on a Lost Opportunity | This Opportunity is already Lost. |
| 409 | `already_open` | reopen on an open Opportunity | This Opportunity is already open. |
| 409 | `reopen_before_won` | Won on a Lost Opportunity | Reopen this Opportunity before marking it as Won. |
| 409 | `reopen_before_lost` | Lost on a Won Opportunity | Reopen this Opportunity before marking it as Lost. |
| 409 | `amount_required_for_won` | Won on an open Opportunity with no amount | Enter an amount before marking this Opportunity as Won. |
| 409 | `try_again` | *(2026-12-28, 005 build phase 2)* 24, 27–32: a deadlock or lock wait timeout of the database; nothing is saved | Someone else changed these records at the same moment. Please try again. |
| 409 | `account_has_opportunities` | delete of an Account (14) that any Opportunity uses (refused by the foreign key) | This Account has Opportunities. Delete them or move them to another Account first. |
| 422 | `validation_error` | field rules (fields and messages in data-model.md) | Some fields are not valid. |
| 500 | `internal_error` | anything unexpected, including the database being down | Something went wrong, please try again. |

All 409s have **no `fields`**: the message is shown at the top of the board, the Opportunity's
page or the edit form. A Lost or Reopen dialog closes on a 403, 404 or 409 and the board or page
shows the message; it stays open only for a 422, a lost connection or any status of 500 or
above (spec FR-024). *(2026-12-28, 005 stop 4b)* It also stays open for `409 try_again`, with the message
inside it (005 FR-049). On
the board, `amount_required_for_won` reloads the board only when the card showed an amount
(research §13).

### Order of checks

1. login → `401`;
2. simple field rules of the body (the request model) → `422`;
3. the record through `visible_records` (locked read for 27–32 and 28) → `404`;
4. `permissions.require` → `403`;
   *(2026-12-28, 005 build phase 2)* for 27–32 steps 3 and 4 are done twice: first without a lock, so a
   hidden Opportunity or a refused user never waits, then on the locked row with its fresh owner;
   *(2026-12-28, 005 build phase 3)* then, for 27, another owner sent by a user who may not change owners → `403`;
5. state rules → `409`;
6. rules that depend on the record or on another field, and chosen values → `422`:
   - 24 / 27: `currency_code` (field `amount`), a Won Opportunity's emptied amount (field
     `amount`), a Lost one's reason and "Other" note (checked against the values after the
     edit: the value sent, or the saved one when not sent), `account_id` (visible Account),
     `owner_id` (active, visible user); and the Account deleted before the commit → `422`
     `account_id`. *(2026-12-28, 005 build phase 3)* `owner_id` must be a user in the choice (21), else "Choose
     an owner from the list."; the present owner sent again counts as "not changed";
   - 30: the amount → `409 amount_required_for_won` (a state-like refusal, top-level message);
   - 31: `lost_reason` → `422` "Choose a lost reason."; "Other" without a note → `422`
     `lost_note`.

For create (24) there is no 404 step. For Account delete (14): 401 → 404 → 403 → the delete
itself, where the foreign key's refusal becomes 409 (no Opportunity is read by the service).
