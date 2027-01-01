# Research: Leads and Lead Conversion (004)

Decisions for [plan.md](./plan.md). Where 004 repeats a pattern of 003, this file names the 003
section instead of explaining it again ([003 research.md](../003-opportunities/research.md)).
Endpoint numbers are those of [contracts/api.md](./contracts/api.md).

## 1. One new table, and its links

- **Decision**: one new table `leads` (migration `0005_leads.py`); **no change to existing
  tables**. Columns in [data-model.md](./data-model.md). Stages, Not a fit reasons and sources
  live once in `models/lead.py`, as 003's stages (003 research §3); the frontend gets them from
  one choices endpoint (45).
- **Links of a converted Lead**: `converted_account_id`, `converted_contact_id` and
  `converted_opportunity_id`, each `ON DELETE SET NULL` with its name written out in the model
  and in the migration (as 003 research §10): `fk_leads_converted_account_id_accounts`,
  `fk_leads_converted_contact_id_contacts`, `fk_leads_converted_opportunity_id_opportunities`.
  `converted_by_id` (→ users, no ON DELETE rule: users are never deleted) and `converted_at`
  (UTC, `UTCDateTime`) record who converted it and when (FR-015).
- **A Lead never blocks a delete** (FR-022): the database clears the link in the same
  statement as the delete, for every Lead, also Leads the user may not see. This is the same
  precedent as 002's Contacts (002 research §5): no Lead is read by the delete, so no business
  record is read outside the permission layer.
- **Checked against the code**: `account_service.is_opportunity_account_fk_error` answers 409
  only for MySQL **1451 naming `fk_opportunities_account_id_accounts`**. A SET NULL foreign key
  never raises 1451, so the Account delete (14) still recognises only the Opportunity key.
  Contact delete (19) and Opportunity delete (28) have no error handling of their own; SET NULL
  cannot make them fail. Tests: an Account, a Contact and an Opportunity each linked from a
  converted Lead (also with `hide("lead")`) are deleted, and the Lead shows "—" afterwards; an
  Account with an Opportunity and a converted Lead still answers `409
  account_has_opportunities`, with the Lead's link unchanged.
- **Alternatives**: links as plain ids without foreign keys (the Lead could point at a
  deleted record, and the page could not tell "deleted" from "hidden"); RESTRICT (spec forbids
  blocking).

## 2. Field rules and fixed lists

- **Decision**: Lead fields reuse `schemas/fields.py` (`last_name`, `first_name`, `job_title`,
  `email`, `phone`, `description`, `lost_note` for the note, `open_stage`-like checks). New small
  rules: `company` (required, 255, "Company is required."), `lead_source` (list or empty), the
  Lead stage checks, and the Not a fit reason check (Any, in the service after the state rules,
  as 003's lost reason, 003 research §2).
- **"Enter an email or a phone number."** needs two fields, and on edit the values after the
  edit (sent value, or the saved one when not sent). It is checked **in the service**, next to
  both `email` and `phone`, for create (after `require(create)`) and edit (after the state rules).
  The form checks it too before sending, so on the screen it appears together with the other
  field errors.
- **Lists in the backend, one request**: `GET /api/choices/lead-lists` (45) returns stages (with
  open / closed), sources and Not a fit reasons. One endpoint instead of three, because the Lead
  pages always need them together.
- **Unknown `?group=`** on the list (35) → 422 field `group` "Choose a group from the list." (API
  only; the screen always sends a valid one), as 003's board view. *(Accepted by the developer,
  2026-12-23.)*

## 3. Every change of a Lead: locked, fresh read

- **Decision**: `lead_service.get_locked(db, user, lead_id, action)`, a copy of
  `opportunity_service.get_locked` (003 research §9): `visible_records` (else 404),
  `with_for_update(of=Lead)`, `populate_existing`, then `require(action)` (else 403). Used by
  edit (38), delete (39), Not a fit (40), Reopen (41) and Convert (44). Not a fit, Reopen and
  Convert count as `edit` (FR-010, FR-023). The two Convert page reads (42, 43) use the normal
  read (`visible_records`, else 404) and also `require(edit)` (§6), without a lock.
  *(2026-12-28, 005 build phase 2)* It is no longer a copy: both functions call `services/record_access.py`.
- **The edit form sends `opened_stage`**, the stage it showed when it opened (as 003 research §8).
  `stage` and `owner_id` are sent only when the user changed them. State rules at the save
  (FR-019), all `409` without `fields`:

  | Stage now (locked read) | Request | Answer |
  |---|---|---|
  | Converted | edit, Not a fit, Reopen, Delete | `lead_converted` |
  | Converted | Convert (44, also 42 / 43) | `lead_already_converted` |
  | Not a fit, `opened_stage` open | edit | `lead_not_a_fit` ("…Reopen it to change its stage.") |
  | Not a fit, `opened_stage` Not a fit, `stage` sent | edit | `lead_not_a_fit` |
  | open, `opened_stage` Not a fit | edit | `lead_reopened_by_someone_else` |
  | Not a fit | Not a fit | `lead_already_not_a_fit` |
  | open | Reopen | `lead_already_open` |
  | Not a fit | Convert (44, also 42 / 43) | `lead_reopen_before_convert` |
  | deleted or hidden | any | `404 not_found` |

  Delete checks only "converted or not" (spec Edge Cases). `opened_stage` must be one of the five
  stages ("Choose a stage from the list.", API only).
  *(2026-12-24, developer:)* for an edit, `opened_stage` is compared with the Lead now in this
  order: (1) the Lead now Converted → `lead_converted`; (2) the Lead now Not a fit and
  `opened_stage` is anything except "Not a fit", or `stage` was sent → `lead_not_a_fit`; (3) the
  Lead now open and `opened_stage` is not an open stage → `lead_reopened_by_someone_else`. This
  also covers `opened_stage` "Converted" (API only): on a Not a fit Lead it gives
  `lead_not_a_fit`, on an open Lead `lead_reopened_by_someone_else`.
- **Tests**: the older-snapshot test of 003 research §9 (same setup and the same cleanup: first
  session rolled back and closed, the `client` fixture's `get_db` override put back, also when
  the test fails) for edit, Not a fit, Reopen, Convert and Delete. Without `FOR UPDATE` or
  `populate_existing` they fail.

## 4. Convert: one transaction, one commit

- **Split "check and build" from "commit"** without changing 002 / 003 behaviour. Each existing
  create gets a small `add_…` function that builds the row, `db.add()`s and `flush()`es it, and
  never commits; the create endpoint keeps its own `require`, checks and commit and calls it:
  - `account_service.add_account(db, values, owner_id) -> Account`;
  - `contact_service.add_contact(db, values, owner_id) -> Contact`;
  - `opportunity_service.add_opportunity(db, *, name, account_id, stage, amount,
    expected_close_date, description, owner_id) -> Opportunity` (currency JPY). *(Corrected
    2026-12-23, plan review A:)* the **stage is an argument**: `POST /api/opportunities` accepts
    any open stage today (`OpportunityCreate.stage`), so `create_opportunity` passes
    `data.stage` and Convert passes `"New"`; a fixed "New" would change 003.
  `create_account`, `create_contact` and `create_opportunity` keep their answers, checks and
  order. The **field rules are not written twice**: the Convert body's `opportunity` part is a
  small request model whose fields use the same `fields.opportunity_name`, `fields.amount` and
  `fields.expected_close_date` validators as 003's `OpportunityCreate`.
- *(Added 2026-12-23, plan review B.)* **The create endpoints keep exactly today's answer when
  the chosen Account is deleted in between.** Today the INSERT runs at `commit()`, and
  `contact_service._commit` (any `IntegrityError` while `account_id` was sent) and
  `opportunity_service._commit` (MySQL 1452 naming `ACCOUNT_FK_NAME`) turn it into `422
  account_id` "Choose an Account from the list.". After the split the INSERT runs at `flush()`
  inside `add_contact` / `add_opportunity`, so the error comes **before** `_commit`. Decision:
  in both files the mapping moves into one small helper, `_account_gone_or_raise(db, exc,
  account_id_sent)` (rollback, then the same test as today, then 422 or re-raise unchanged);
  `_commit` keeps its signature and calls it, and `create_contact` / `create_opportunity` call
  `add_…` and `db.commit()` inside **one** `try … except IntegrityError` that uses the same
  helper. `update_contact` / `update_opportunity` are unchanged. `create_account` has no such
  handling today (an Account has no parent row) and gets none. **Tests**: the existing
  `test_contacts.py::test_account_deleted_between_check_and_save_is_refused[POST]` and
  `test_opportunities.py::test_account_deleted_between_check_and_save_is_refused[POST]`, which
  really delete the Account in another session between `_check_account` and the insert, pass
  unchanged (now through `flush()`); one new unit test per file: an `IntegrityError` raised by
  the flush step (a fake session whose `flush` raises) gives the same answer as one raised by
  `commit` (422 when ours, re-raised otherwise); the existing `_commit` unit tests stay.
- **Values from the Lead at the save** (spec Edge Cases): the new Account's name, and the new
  Contact's names, job title, email and phone are taken from the locked, fresh Lead row and used
  **as they are**. *(Corrected 2026-12-23, plan review G:)* they are **not** checked a second
  time with the field rules during Convert: they passed the same rules (same lengths: company
  255 = Account name; names, job title, email, phone as 002's Contact) when the Lead was saved,
  and a `ValueError` there would be a 500. Test: a Lead with every field at its maximum length
  (company 255, names and job title 100, email 254, phone 40, description 4,000) converts into a
  new Account, Contact and Opportunity with the same values.
- **Owner** (FR-017): the Lead's owner is read **inside the transaction** with a locking read
  (`select(User).where(id == lead.owner_id).with_for_update(read=True, of=User)`,
  `populate_existing`), so
  "active" is the latest committed value and the owner cannot be deactivated before the commit.
  Active → the owner; inactive → the converting user.
  *(2026-12-28, 005 build phase 2)* The owner is now locked and read fresh right after the Lead, by
  `lead_service.get_locked`, so there is no second read here.
  *(2026-12-28, 005 build phase 5)* **A CEO now counts like an inactive owner**: the records belong to the Lead's
  owner when that owner may create such records (`permissions.may_own_new`), else to the converting user (005 FR-032).
- **Existing Account and Contact** are read again inside the transaction, **locked and fresh**
  (`visible_records(...)` + `with_for_update(read=True, of=Account)` or `of=Contact` +
  `populate_existing`; *corrected 2026-12-23, plan review F:* each locked read locks only its
  own table, as 003's `of=Opportunity`, also when 005 adds joins to `visible_records`), never from the
  Convert page's earlier answer. Not found (deleted, hidden) → `422 account_id` "Choose an
  Account from the list."; a Contact that is missing, hidden, or **no longer in the chosen
  Account** → `422 contact_id` "Choose a Contact from the list." Both are reported together.
  *(2026-12-24, developer, T076, security review S1:)* when the chosen Account is not found
  (deleted or hidden), a chosen existing Contact is **always** refused too, so both errors come
  together. The answer is the same for a hidden and for an unknown Account, and it never shows
  that a Contact belongs to a hidden Account (before this fix the `contact_id` error was missing
  exactly when the visible Contact belonged to the hidden Account, so trying ids revealed it).
  A shared lock (`read=True`) is enough because Convert never changes them (FR-016); it keeps
  them from being deleted or moved until the commit, and two conversions using the same Account
  do not wait for each other.
  *(2026-12-28, 005 build phase 2)* Each is now first read **without** a lock, so a hidden one is never
  locked and never waited for; after the lock its owner is read fresh and the right to see it is asked
  again. When the Account is refused, the Contact is not read at all. `services/record_access.py` does
  this (005 research §5). The answer of 44 is built before the commit.
- **Order of checks** (contracts/api.md): 401 → 422 simple fields of the body → 404 (Lead) →
  403 (`edit` on the Lead, then `create` for each new kind: Account if new, Contact if new,
  Opportunity if asked) → 409 state → 422 chosen values (Account, Contact) → write. **All
  permissions are checked before anything is written.**
- **Field errors reach the right field**: the body is `{account_choice, account_id,
  contact_choice, contact_id, opportunity}` where `opportunity` is `null` (box not ticked) or
  `{name, expected_close_date, amount}`. Pydantic's error location of a nested field is
  `("body", "opportunity", "name")`, which 001's handler turns into `"opportunity.name"`; the
  Convert page maps `opportunity.name`, `opportunity.expected_close_date`, `opportunity.amount`,
  `account_choice` / `account_id` and `contact_choice` / `contact_id` to its fields. Because the
  box not ticked sends `opportunity: null`, the Opportunity fields are not checked at all then
  (FR-014).
- **Failure in any part** (FR-018): everything is written with `flush()` only, and there is one
  `commit()` at the end. Any exception before or during the commit → `rollback()`: no Account,
  Contact or Opportunity, and the Lead unchanged. The Convert page keeps every choice and value.
  *(Added 2026-12-23, Q1 decided:)* a `DBAPIError` whose MySQL error number is **1213**
  (deadlock) or **1205** (lock wait timeout), raised by **any** statement of Convert from the
  Lead's locked read to the commit → `rollback()` and `409 convert_try_again`; every other error
  stays as it is (`500`); no automatic retry (§5).
- **Alternatives**: calling the existing create functions (each commits: a later failure would
  leave earlier records); SAVEPOINTs (more moving parts, same result); a "convert" flag inside
  each create function (mixes two features).

## 5. Lock order of Convert, and deletes at the same moment

- **One fixed order**: **Lead (`FOR UPDATE`) → existing Account (`FOR SHARE`) → existing Contact
  (`FOR SHARE`) → the Lead's owner in `users` (`FOR SHARE`)**, then the inserts (Account,
  Contact, Opportunity), the Lead update, one commit. The inserts' foreign key checks take shared
  locks on rows Convert already holds (the Account, the owner) or on rows it created.
  *(Corrected 2026-12-23, analyze:)* with one exception: the converting user's `users` row gets
  a shared lock from the foreign key check of `converted_by_id` (and of every `owner_id` when the
  Lead's owner is inactive; *2026-12-28, 005 build phase 5:* or a CEO), which Convert did not lock before. This cannot form a cycle, for
  the reason under "Against user changes" below; if MySQL still reports one, the safety net
  answers `convert_try_again`.
  *(2026-12-28, 005 build phase 2)* **The order is now Lead → its owner → Account → its owner → Contact → its
  owner**, then the inserts: each owner's row is locked right after its record, not last (005 research §4,
  "The full lock order after 005").
- **Against an Account delete (14)**: the delete takes the Account first, then (in the same
  statement) the Account's Contacts (SET NULL), the converted Leads that link to it (SET NULL)
  and the Opportunity check. The Lead being converted is not converted yet (its links are empty),
  so the delete never needs it. Both take the Account **before** the Contact, so there is no
  cycle:
  - **the delete is first**: Convert waits on the Account; after the delete's commit its locking
    read finds no row → `422 account_id` "Choose an Account from the list." next to the Account
    choice; **nothing is saved**, the page keeps everything; the user chooses again or "Create
    new";
  - **Convert is first**: the delete waits; after Convert's commit it runs on the new state: with
    a new Opportunity on the Account it is refused (`409 account_has_opportunities`); without
    one, the Account is deleted, the new Contact keeps no Account, and the Lead shows "—" for
    the Account.
- **Against a Contact delete (19)**: it locks the Contact, then clears the links of converted
  Leads to it; it never needs the Lead or the Account Convert holds. Delete first → Convert gets
  `422 contact_id`; Convert first → the delete runs after the commit, the Lead shows "—".
- **Against an Opportunity delete (28)**: Convert never reads an existing Opportunity; no lock in
  common except converted Leads' links, which the Lead being converted does not have.
- **Against a second Convert of the same Lead**: both lock the Lead first; the second waits, then
  reads Converted → `409 lead_already_converted`, nothing created (US2-12). Of the same Account /
  Contact by two Leads: shared locks, no wait, no cycle.
- **Against user changes** (001 lock order `login_attempts` → `users` →
  `password_change_attempts`): those transactions never take a Lead, Account or Contact lock, so
  Convert taking `users` last cannot form a cycle. *(2026-12-28, 005 build phase 2)* `users` is no longer
  last, but the reason stays: whoever waits for a `users` row exclusively holds no record. A ring with three
  or more transactions is possible and accepted; the safety net answers it (005 research §4).
- **Safety net** *(decided 2026-12-23, was Q1)*: if MySQL still reports a deadlock (1213) or a
  lock wait timeout (1205) at any statement of Convert, also in the commit, the transaction is
  rolled back (nothing saved) and the answer is `409 convert_try_again` "Someone else changed
  these records at the same moment. Please try again." The Convert page shows it at the top and
  keeps everything chosen and typed. Only these two error numbers; any other database error
  stays `500 internal_error`. No automatic retry. Other actions (edit, delete, the 002 / 003
  creates) keep today's behaviour (spec FR-018, Edge Cases). *(2026-12-24, from 009: no longer for
  the deletes of an Account (14) and an Opportunity (28): they now also delete Activities, and
  answer both errors with `409 try_again`; 009 research.md §3. `is_lock_conflict` moved to
  `app/db_errors.py`.)* *(2026-12-28, 005 build phase 2: no longer for any save: all others answer both errors
  with `409 try_again`.)* **Tests**: raise each error once
  (a `pymysql` `OperationalError(1213, …)` and `(1205, …)` wrapped in SQLAlchemy's
  `OperationalError`), once from the Lead's locked read or an `add_…` step and once from
  `db.commit()`: each gives 409 `convert_try_again`, nothing created, the Lead unchanged; another
  error number (for example 2013) gives 500 and saves nothing.
- **Tests**: two Converts of the same Lead at once (`at_once`): exactly one 200, one 409, one set
  of records. A Convert and an Account delete at once, and a Convert and a Contact delete at once:
  in either order the result is one of the two outcomes above, never a 500 and never part of a
  conversion; no thread hangs (`PARALLEL_TIMEOUT_SECONDS`).

## 6. The Convert page's data

- **Decision: two read endpoints**, both with the Lead through `visible_records` (404), then
  **`require(edit, "lead")`** (403), then `409` when it is converted or Not a fit (spec Edge
  Cases). *(Corrected 2026-12-23, plan review D: was `require(read)`.)* Only a user who may
  convert (44 needs `edit`) may see the matches, the Account and Contact lists and the
  hidden-Account yes / no; nothing of that is read before the 403. Tests: `refuse("lead",
  "edit")` → 42 and 43 answer 403, and `spy` shows no `visible_records("account")` /
  `("contact")` call and no call of `hidden_account_named`; `hide("lead")` → 404.
  - **42 `GET /api/leads/{id}/convert`**: the Lead, `account_matches` (visible Accounts whose name
    matches the Lead's company: id, name, city, owner), `accounts` (every visible Account, id and
    name, by name, for "Use existing"; empty → no "Use existing", "Create new" chosen) and
    `hidden_account` (yes / no, §9).
  - **43 `GET /api/leads/{id}/convert/contacts?account_id=`**: for the chosen existing Account,
    `contacts` (all its visible Contacts, matches first, each with `is_match`; empty → no "Use
    existing") and `email_elsewhere` (visible Contacts outside that Account, or with no Account,
    with the Lead's email; for the information line, their Account only if visible). Without
    `account_id` (a new Account): `contacts` is empty and `email_elsewhere` holds every visible
    Contact with the Lead's email. *(Corrected 2026-12-23, plan review E:)* an unknown or
    hidden `account_id` gives **exactly the same answer as without `account_id`** (`contacts`
    empty, `email_elsewhere` with every visible Contact with the Lead's email). Otherwise the
    Contacts of a hidden Account would be missing from `email_elsewhere`, and anyone could find
    out that a Contact belongs to a hidden Account. Test: with `hide("account", ids=[A])`, the
    answer for `?account_id=A` and for `?account_id=999999` equals the answer without
    `account_id`, and a visible Contact of A with the Lead's email is in `email_elsewhere` with
    `account: null`.
- Every list goes through `visible_records` ("account", "contact"); a Contact's Account through
  `visible_records("account")` in one query, as `contact_service._visible_account_names`.
- **Why a second endpoint**: the Contact part is worked out again whenever the Account choice
  changes (FR-013); asking only for that part keeps it small and fast.

## 7. Duplicate comparison: one helper

- **Decision** (developer's proposal kept): new module **`app/matching.py`** with
  `match_key(text) -> str`: NFKC (full-width → half-width), `casefold()` (upper / lower case),
  every run of white space → one space, trimmed. Two values match when their keys are equal and
  not empty. It is used by the three create forms, the Convert page and the hidden-Account
  function (§9), so there is exactly one comparison. *(2026-12-24, developer:)* `matching.py`
  also has `same(a, b)` (the keys are equal and not empty), so the rule "empty never matches" is
  written once. Not in `services/`, because
  `permissions.py` imports it and services import `permissions`.
- **Not the database collation**: `utf8mb4_0900_ai_ci` also ignores accents and treats some kana
  as equal (ハ, バ and パ; は and ハ), which the spec does not allow, and it does not merge repeated
  spaces inside. So the comparison is made in Python.
- **How**: `services/duplicates.py` reads **only the needed columns** of the visible records
  (`visible_records(...)` on `select(Account.id, Account.name)`, Contacts `id, first_name,
  last_name, email, account_id`, open Leads `id, first_name, last_name, company, email`),
  compares keys in Python, then loads the shown details (owner, city, Account name) only for
  the matches, in one query each.
- **Rules** (FR-026, spec Edge Cases): Account: same name. Contact: same email, or same first
  and last name with the same Account (a Contact without an Account: email only; an empty first
  name matches only an empty one). Lead: open Leads only; same email, or same first name, last
  name and company. Empty values never match.
- **When** *(corrected 2026-12-23, plan review H)*: the Account comparison (42) **and** the
  Contact comparison (email, full name; 43) are both needed by the Convert page, so both are
  built in **phase 4** with their tests. Phase 5 adds the Lead comparison and the warning on the
  three create forms.
- **SC-003 (2 seconds)**: one query per kind over at most a few thousand short rows (003 measured
  0.035–0.071 s for full lists of 500 / 1,000 rows) plus NFKC on each value (well under 10 ms
  for 1,000 values). The SC-003 timing test (§14) measures the Convert page and the create checks
  with 500 Accounts, 1,000 Contacts and 1,000 Leads.
- **What NFKC also makes equal (accepted)**: ㈱ and (株); ① and 1; ™ and TM; ﬁ and fi; ² and 2;
  Ⅳ and IV; ㍻ and 平成; half-width katakana and full-width (ｶﾞ and ガ); the full-width space
  and a space. `casefold` also makes ß and ss equal. Still different: ハ / バ / パ, é / e.
- **Alternatives**: a stored "match key" column (changes existing tables, migration for 002);
  the collation (wrong matches, above).

## 8. The duplicate warning in the API

- **Decision: the server decides.** Create (11 Accounts, 16 Contacts, 36 Leads) without
  `save_anyway` and with a match: nothing is saved, **`409 possible_duplicate`**. With
  `"save_anyway": true` the record is saved without the check (spec Edge Cases). `save_anyway`
  is a new optional body field (boolean, default false) of the three create bodies; it is never
  stored. Edits never check (US5-8). *(Added 2026-12-23, plan review C:)* `save_anyway` must
  **never reach the model**: `create_account` and `create_contact` build the row with
  `Account(**data.model_dump())` and `Contact(**data.model_dump())`, which would fail (500) on
  an unknown column. Both pass `data.model_dump(exclude={"save_anyway"})` as the values for
  `add_account` / `add_contact`; the Lead create builds its row field by field. Tests in
  `test_duplicates.py`: an Account and a Contact create with `save_anyway: true` and with
  `false`, each with no match, answer 201 and save the record.
- **One small extension of 001's error format**: only for `possible_duplicate`, the error object
  has one more part, `matches`:
  `{"error": {"code": "possible_duplicate", "message": "This Account may already exist:",
  "matches": {"records": [...], "hidden_account": true}}}`. Every other error stays exactly as
  it is. `AppError` gets one optional argument for it; `error_body` adds it only when given.
  Dated note in [001 contracts/api.md](../001-foundation/contracts/api.md#errors); explained in
  the Constitution Check.
- **Order**: 401 → 422 simple fields (FastAPI reads the body first, as in 002 and 003; this
  reveals nothing about matches) → **403** `require(create)` → 422 the other field rules
  (a Contact's chosen Account; email or phone for a Lead) → **409** duplicates → save. A refused
  user gets the normal 403 and nothing about matches (US5-9): the duplicate helpers and the
  hidden-Account function are never called before `require(create)` passed.
- **Only visible records are listed**; hidden Contacts and Leads are not mentioned at all; a
  Contact match carries its Account only when visible (FR-027). `hidden_account` is `true` only
  on Account creates (and on the Convert page, §6).
- **The screen**: shows the heading (the `message`) and the list when `records` is not empty, and
  the fixed sentence of FR-027 when `hidden_account` is true; "Save anyway" sends the same body
  with `save_anyway: true`.
- **Dated notes** in [002 contracts/api.md](../002-accounts-contacts/contracts/api.md) for
  endpoints **11** (`POST /api/accounts`) and **16** (`POST /api/contacts`).
- **Two saves at the same moment** may both be saved (spec Edge Cases, accepted): no lock.

## 9. The hidden-Account function

- **Decision: exactly one new function in `permissions.py`**:
  `hidden_account_named(db, user, name) -> bool`. It reads `Account.id, Account.name` of **all**
  Accounts (the one written exception, FR-028), keeps those whose `match_key` equals the given
  name's, then asks `visible_records(user, "account", select(Account.id).where(id in those))`
  and answers `True` when at least one is not visible. It returns only yes / no: no count, id,
  owner or name. It is called only by the Account create (11) and the Convert page (42), each
  after the permission checks.
- **It is the only code that looks at Accounts the user may not see.**
- **Tests with `hide`**: the function calls `visible_records` through the module's own name,
  which `monkeypatch.setattr(permissions, "visible_records", …)` replaces, so `hide("account",
  ids=[…])` makes those Accounts "hidden" for it too: a hidden same-name Account → `True`; a
  visible one → `False`; both → `True` and the visible one listed. `spy` records its
  `visible_records("account")` call.
- **005 does not change it**: 005 changes only who `visible_records` lets through; this function
  follows automatically.

## 10. A converted Lead's three links

- **Decision**: the Lead object has `converted_account`, `converted_contact` and
  `converted_opportunity`, each:
  - `null` → the screen shows "—" (never created, or deleted later: the column is empty);
  - `{"available": false}` → "Not available", no name, no link (the column holds an id, but
    `visible_records` does not return it);
  - `{"available": true, "id": 7, "name": "Kobe Steel Works"}` → the name as a link.
  The id and name of a hidden record never leave the server. One `visible_records` query per
  kind. "Not available" only shows that a link exists, as 003's "Account not available"; it is
  written in the spec (FR-022).

## 11. Frontend: reuse before new

- **Dialogs**: `LostDialog` and `ReopenDialog` contain Opportunity texts, loaders and the Lost
  warning. **Decision: two small Lead dialogs on the unchanged `ActionDialog`**:
  `NotAFitDialog.jsx` and `LeadReopenDialog.jsx` (each about 60 lines). Making the 003 dialogs
  general would change 003's tested screens for no gain.
- **Duplicate warning**: one shared `components/DuplicateWarning.jsx` for the Account, Contact
  and Lead create forms. The form keeps everything typed; changing a compared field removes
  "Save anyway" (the next save checks again). The form's own Cancel stays the only Cancel; it
  is the Cancel of FR-027 (decided by the developer, 2026-12-23).
- **Reused unchanged**: `ActionDialog`, `OwnerSelect`, `RecordNotFound`, `SearchBox`,
  `FieldError`, `dates.js`, `money.js`, `contactName.js` (a Lead's name follows the same rule),
  the table box / phone card CSS. `api.js`: `ApiError` also keeps `matches` (one line).
- **List group and search**: as the lists of 002 and 003 today, they are kept only while the list
  is open; coming back from a Lead opens "Open" with an empty search (simple default).
- **FR-025 (phase 2)**: the Account and Contact pages get the Opportunity page's delete handling:
  404 → the not-found page; anything else → the message at the top and the focus on the page
  heading (`tabIndex={-1}` heading ref).
  *Note (2026-12-28, 005 stop 4a): after a 403 both pages also fetch the record again (005 §8).*
- *(2026-12-24, developer.)* **Not a fit edit form before phase 3**: until phase 3 (T039), the
  edit form of a Not a fit Lead shows the stage as text and has no reason or note fields (it
  edits the other fields and the owner only). Phase 3 adds the reason and note.

## 12. Focus and late answers

- **Duplicate warning**: when it appears, the focus moves to the warning box (`tabIndex={-1}`),
  which also has `role="alert"`, so screen readers announce it. Its links and "Save anyway" are
  next in the tab order.
- **Convert page**: changing the Account choice keeps the focus on that choice (nothing is
  focused by code); the Contact part shows "Loading Contacts…" in an `aria-live="polite"` area.
  Every request of the Contact part gets a number; an answer whose number is not the latest is
  ignored (as 003's board, 003 research §13 (c)). "Convert" is disabled while the Contact part
  loads.
- **Refusals** follow FR-019: on the Convert page the message stays at the top with a link to the
  Lead's page; field errors put the focus on the first field with an error.
- *(Added 2026-12-23, developer, analyze review; spec US2-18, US2-19, FR-013, FR-023.)*
  **Opening the Convert page**: 42 answers `403` (no right to edit the Lead) → the page shows
  "You do not have permission to do this." with a link to the Lead's page, and no form. 42 fails
  with a lost connection or a status of 500 or above → the page shows the message ("Something
  went wrong, please try again.") with a link to the Lead's page, and no form. (`404` → the
  not-found page with a link to the Leads list; `409` → the message of FR-019 with a link to the
  Lead's page, as before.)
- *(Added 2026-12-23, developer, analyze review.)* **The Contact part cannot be loaded** (43
  fails with a lost connection or a status of 500 or above, when the page opens or after an
  Account change): only the Contact part shows the message and a "Try again" button; the Account
  choice and the Opportunity fields keep what was chosen and typed. "Convert" stays disabled
  until the Contact part has loaded, so a conversion never runs without the Contact matches.
  "Try again" sends 43 again for the Account chosen now, with a new request number (older
  answers are ignored as above). **Focus**: "Try again" is removed while the Contact part loads,
  so before it is removed the focus moves to the Contact part's heading (`tabIndex={-1}`); it is
  not moved again when the answer comes (and stays there if the part fails again and shows
  "Try again" anew). The focus is never left on a removed element. *(2026-12-24, developer:
  confirmed, analyze review.)*
- *(2026-12-24, developer, analyze A12.)* **Focus after a message at the top of the Convert
  page**: after a message at the top (403, 404, 409, lost connection, status 500 or above) the
  focus goes to the page heading (`tabIndex={-1}`). Field errors still put the focus on the
  first field with an error.
- *(2026-12-24, developer, analyze A11, accepted.)* After `422 account_id` (the chosen Account
  was deleted or became hidden), the Account list on the page may still show that Account; the
  page is not reloaded. The user chooses another Account or "Create new".
- *(2026-12-24, developer.)* **No Account chosen yet**: while no Account is chosen (a match
  exists and nothing is chosen, or "Use existing" is chosen without an Account from the list),
  the Contact part shows "Choose an Account first.", endpoint 43 is not called, and "Convert"
  can be used. "Convert" then sends nothing and shows "Choose an Account." (nothing chosen) or
  "Choose an Account from the list." ("Use existing" without an Account) next to the Account
  choice, with the focus there. "Convert" is disabled only while the Contact part is loading,
  after its loading failed, or while the conversion runs (spec FR-013).
- *(2026-12-24, developer.)* **Loading the Contact part (43) refused because the Lead changed
  meanwhile** (403, 404 or 409): everything chosen and typed is kept, the message is shown at
  the top and the focus goes to the page heading. 403 and 409: with a link to the Lead's page.
  404: with a link to the Leads list. "Convert" stays disabled, because the Contact part has not
  loaded. "Try again" is only for a lost connection or a status of 500 or above.
- *(2026-12-24, developer, before phase 5.)* **Duplicate warning and Convert page links**:
  - (a) **New tab**: the links in the duplicate warning, and the links in the Convert page's
    line about a Contact with the same email, open in a new tab (`target="_blank"`,
    `rel="noopener noreferrer"`), so nothing typed is lost. Each link says so in its text, so
    a screen reader reads it too: "(opens in a new tab)".
  - (b) **The warning belongs to the values that were checked**: the screen remembers the
    compared values it sent. If a compared field (Account: name; Contact: first name, last
    name, email, Account; Lead: first name, last name, company, email) was changed while the
    request was running, the answer's warning is not shown, so "Save anyway" is never offered
    for values that were not checked; the next save checks again. Changing a compared field
    while the warning is shown removes it; changing another field keeps it.
  - (c) **"Save anyway" fails**: `422` → the warning goes away, the field errors are shown and
    the focus goes to the first field with an error. `403`, a lost connection or a status of
    500 or above (and any other refusal) → the message is shown at the top, the warning and
    everything typed stay, and the focus goes back to the warning, so it is never lost. While
    any save runs, "Save anyway" and the form's save button are both disabled; the form's save
    button always checks again.

## 13. Undo (User Story 8, phase 6)

- **Decision**: one shared hook `useDelayedDelete.js` plus a small `UndoBar.jsx`, used by the four
  record pages. Frontend only; the server's delete is unchanged.
  - Confirm → a 5-second `setTimeout`; the bar "Deleting <name>… Undo" gets the focus; the
    page's other actions are disabled.
  - "Undo" → `clearTimeout`, the bar goes away, focus back on "Delete".
  - **Exactly one delete**: a ref marks "sent" before the request; the timer is the only sender;
    the bar is removed when sending starts, so "Undo" cannot race it.
  - **Leaving the page**: the effect's cleanup clears the timer on unmount: another page, logging
    out (the router leaves the page) and a login that ends (`goToLogin` reloads the whole page,
    so no timer survives). Refresh or closing the tab ends the page's scripts; nothing is sent.
  - *(Added 2026-12-23, plan review I.)* **The browser's `pagehide` event also clears the
    timer** (and ends the wait, so the bar is gone): a page left through the address bar (or
    another site) can be kept by the browser (back / forward cache) with its timer paused, and
    the timer would go on when the user comes back with Back. Leaving must mean nothing is
    deleted, so after `pagehide` nothing is sent, also when the page is shown again. The
    listener is added when the wait starts and removed when it ends. Checked by hand in M12.
  - **Tab in the background or phone locked**: browsers slow down or pause timers then. The
    delete is sent when the timer runs, which can be later than 5 seconds (never earlier); if
    the browser discards the page, nothing is sent. Accepted: the record stays until the delete
    is really sent, which matches "nothing is stored about the wait".
- **Account page** (FR-039): "Delete" is enabled only when both sections have loaded or failed;
  with at least one Opportunity shown, the 409 message is shown at once and the focus goes to
  the heading.
- The phase starts with the dated notes of FR-041; it can be cut without touching phases 1–5
  and 7 (they never use the hook). *(2026-12-24, developer: phase 6 is built, so it can no
  longer be cut.)*
- *(2026-12-24, developer, before the code of phase 6.)*
  - (a) **When the wait ends**: when the delete is sent, "Undo" is removed. Before it is removed,
    the focus moves to the page heading, so it is never lost. The page's buttons stay disabled
    until the answer comes.
  - (b) **Leaving after the delete was sent**: the record is deleted, but the answer must not
    move the user to another page (no navigation and no page change after the page was left).
  - (c) **"The page's other action buttons"** (FR-038) also means "New Contact" and "New
    Opportunity" on the Account's page. Normal links (the back link, the sidebar, the names in
    the lists) stay usable; using one means leaving the page, so nothing is deleted.
  - (d) **The Account's question** keeps its sentence about the Contacts that are kept. Only the
    Contact's question changes (FR-040).
  - (e) *(2026-12-24, developer, T076, security review S2.)* **The login is remembered when the
    wait starts.** `start()` keeps the stored token (`getToken()`) on the wait. When the wait
    ends, directly before the delete would be sent, the stored token is read again; if it is
    different (logged out, or another user logged in from a second tab), nothing is sent and the
    page is loaded again (`window.location.reload()`), so it shows the view of the user who is
    logged in now, or the login page. The buttons stay disabled until the page has loaded again.
  - (f) *(2027-01-01, developer, code review of 009 part 2.)* **A navigation that stays on the same
    record also ends the wait**, and nothing is sent. The id is the same, so the page is not
    unmounted; the hook sees the navigation by the new `location.key`. Reason: the quiet panel of
    009 has links on every record page, also to the record that is open. The bar goes away, the
    buttons work again and the focus stays on the link; if it was on "Undo", it goes to "Delete".
    A delete that was already sent is not touched. `location.key` is not part of the page's `key`:
    a half-written Activity form would be lost.

## 14. Tests

- **Every new endpoint (35–45) in `PROTECTED_ENDPOINTS`**, phase by phase (003 research §17).
- **Spy, refuse and hide** (shared fixtures in `conftest.py`; `ID_COLUMNS` gets `"lead"`) for
  every Lead endpoint, for **each part of Convert** (Lead edit; create Account, Contact,
  Opportunity; existing Account and Contact hidden) and for the duplicate check on all three
  create forms (hidden Account, hidden Contact, hidden Lead, visible and hidden together, a
  visible Contact whose Account is hidden, refused create revealing nothing).
- **Two users at the same moment**: two Converts; Convert with Account delete and with Contact
  delete (§5); the older-snapshot tests for edit, Not a fit, Reopen, Convert, Delete (§3).
- **A failure in each part of Convert**: `add_account`, `add_contact`, `add_opportunity` and the
  Lead update each made to raise in turn (monkeypatch), and a failing commit: afterwards (after
  `db.rollback()`) no new Account, Contact or Opportunity, the Lead unchanged (SC-004).
- *(Added 2026-12-23, plan review.)* **Tests of the corrections**: B — the two existing "Account
  deleted between check and save" POST tests pass after the split, plus one flush unit test per
  file (§4); C — creates with `save_anyway` true and false (§8); D — 42 and 43 with `refuse`
  (§6); E — 43 with a hidden and an unknown `account_id` (§6); G — a Lead with every field at
  its maximum length converts (§4); J — 1213 and 1205 each raised once, and another error number
  (§5).
- **Dates** only with the `clock` fixture (`converted_at`, created times, order of the groups).
- **New fixture** `make_lead(owner=None, **fields)` (defaults: last name, company, email, stage
  New), saving values as given, so tests can create Not a fit and Converted Leads directly.
- **SC-003 timing test**: `bulk_insert` of 500 Accounts, 1,000 Contacts and 1,000 Leads; each
  group, a search, 42, 43 and a create with the duplicate check under 2 seconds.
- **Existing 001–003 tests that change** (only lists of endpoints, sidebar, duplicates, deletes):

  | File | Change | Why |
  |---|---|---|
  | `tests/test_access_rules.py` | 35–45 added to `PROTECTED_ENDPOINTS` (added entries only) | new endpoints |
  | `tests/test_record_permissions.py` | `ENDPOINT_REQUESTS` gets 35–45 and a `make_lead` argument; `test_endpoint_list_covers_10_to_34` → `…_10_to_45`; `LOGIN_ONLY_ENDPOINTS` + 45 | new endpoints |
  | `tests/conftest.py` | `make_lead`; `ID_COLUMNS["lead"]` | new table |
  | `tests/test_accounts.py`, `test_contacts.py` | new tests for the duplicate warning and `save_anyway`; new delete tests with a converted Lead. **No existing test is expected to change**: each starts with empty tables and creates no matching record. If one fails because of a match, it gets `save_anyway: true` and the reason is written here | duplicates, deletes |
  | `tests/test_contacts.py`, `test_opportunities.py` | one new unit test each: an `IntegrityError` from the flush step is answered as one from the commit (§4, correction B); the existing tests stay unchanged | create split |

  *(2026-12-23, plan review:)* the added entries in these endpoint lists are accepted by the
  developer.

  *(2026-12-24, phase 5, T061:)* the 002 tests of `test_accounts.py` and `test_contacts.py`
  pass unchanged: none fails because of a real match. One test of 004 phase 4a changed:
  `test_contacts.py::test_create_answers_an_error_from_the_flush_as_one_from_the_commit` calls
  `create_contact` with a fake session that cannot run queries, so its `ContactCreate` now has
  `save_anyway=True` (the duplicate check is skipped; the test is about the flush / commit
  error only, its asserts are unchanged).

  No 001–003 test changes for the sidebar (it is checked by hand) or for the undo (frontend only,
  checked by hand).

## 15. REVIEW.md (last phase)

In phase 7, before the independent review, `REVIEW.md` "Always check" gets: every change of an
existing Lead uses its locked, fresh read (`lead_service.get_locked`); the hidden-Account
sentence (`permissions.hidden_account_named`, 004 FR-028) is the one written exception to
"Hidden records"; and "Not available" on a converted Lead is named as allowed by FR-022 (it
shows only that a link exists, as 003's "Account not available"). *(Decided by the developer,
2026-12-23.)*

## 16. Later features and libraries

- **005**: every Lead list, the Convert lists, the duplicate check and the hidden-Account function
  go through `visible_records`; Not a fit, Reopen and Convert are `edit`. Nothing to change here.
- **010 demo data**: `created_at`, `converted_at` and the links are plain columns; the script can
  insert converted Leads directly.
- **012 stage bar** (planned, only if time is left): uses endpoints 38, 40, 41 and the Convert
  page; no change to this plan.
- **Libraries**: none new. `unicodedata` is in Python's standard library (constitution IV).
