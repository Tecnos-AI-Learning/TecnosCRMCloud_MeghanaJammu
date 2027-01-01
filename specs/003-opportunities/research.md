# Research: Opportunities and Pipeline Board (003)

Each decision lists what was chosen, why, and what else was considered. Everything not listed
here is reused from 001 and 002 unchanged: the error format and `AppError`
([001 research.md](../001-foundation/research.md) §6), `get_current_user`, UTC storage, Alembic,
the test-database guard, `api.js`, and from 002 the permission pattern, the owner rules, the
search helper, the JST time formatter and the shared field rules
([002 research.md](../002-accounts-contacts/research.md) §1–§13).

## 1. Permissions: the 002 pattern, object type `"opportunity"`

- **Decision**: `permissions.py` does not change. Every module uses `from app import permissions`
  and calls `permissions.can / require / visible_records` through the module (002 research §1),
  so tests can replace them and 005 changes only `permissions.py`.
  - **One record** (read, edit, delete, move, Won, Lost, reopen): load it with
    `permissions.visible_records(user, "opportunity", select(Opportunity).where(id == …))`. No
    row → `404 not_found`. Then `permissions.require(user, action, "opportunity", record)` →
    `403 forbidden`. **Move, Won, Lost and reopen use the action `"edit"`** (spec FR-029); read
    uses `"read"`, delete `"delete"`.
  - **Create**: `permissions.require(user, "create", "opportunity")`.
  - **Every list** (the list, its search, an Account's section through `?account_id=`, and the
    board in both views): `permissions.require(user, "read", "opportunity")`, then the `select`
    goes through `permissions.visible_records(user, "opportunity", query)` **before** the
    account filter, "My Opportunities", search and sort are added. The board uses `"read"`.
  - **The Account shown on an Opportunity**: always taken from
    `visible_records(user, "account", select(Account.id, Account.name).where(Account.id.in_(ids)))`,
    **one query per list or board** (not per card), and one for a single Opportunity, exactly as
    002 does for a Contact's Account. Every Opportunity has an Account (NOT NULL), so
    `"account": null` in an answer always means "the user may not see it", and the screen shows
    "Account not available" with no link (spec FR-014, US6-7).
  - **`?account_id=` of an Account the user may not see** answers `[]`, like an unknown one
    (002 research §1).
  - **Chosen values**: `account_id` must be found by `visible_records(user, "account", …)`;
    `owner_id` goes through 002's `owners.check_new_owner` (active, visible user). Both give
    `422` field errors, not permission errors.
- *(2026-12-28, 005 build phase 2)* **The rules are no longer "everything for active users"**: the role, the
  team and the owner of the record decide, still only in `permissions.py` (005 research §2). One record is
  now loaded by `services/record_access.py`, with the same two questions in the same order; for a change
  they are asked again after the lock (005 research §5).
- *(2026-12-28, 005 build phase 3)* **The chosen owner**: another owner needs the right `change_owner` (else
  `403`, before the state rules) and must be in the choice of the user (else `422` "Choose an owner from the
  list."). The present owner sent again is not checked (005 research §3, §7).
- **No `Account.opportunities` collection**: an Account's Opportunities are always read with a
  query through `visible_records` (as 002 did for Contacts).
- **Rationale**: spec FR-029 to FR-031, US6, SC-006; constitution III.
- **Alternatives**: a new action such as `"move"` (would change `permissions.py` now and give 005
  one more thing to decide; the spec says these count as edits).

## 2. Order of checks, and where each rule lives

- **Decision**: every endpoint checks in this order:
  1. login (`401`);
  2. **simple field rules of the body** (`422`), in the Pydantic request model: rules that need
     only the one value that was sent (name, amount format and range, date format and years,
     "an open stage" for create / edit / move / reopen, lengths);
  3. find the record through `visible_records` (`404`);
  4. `permissions.require` (`403`);
  5. **state rules** (`409`): open / closed, FR-019;
  6. **rules that depend on the record or on another field, and chosen values** (`422`), in the
     service.
- **In the service, not in a Pydantic model validator**: a model validator reports its error under
  the field name `"body"`, so the message would not land next to the right field. These go in
  the service so the error names the right field:
  - the note when the lost reason is "Other" (field `lost_note`);
  - a Won Opportunity whose amount is emptied by an edit (field `amount`);
  - a currency other than JPY (field `amount`, because the currency is shown next to the amount);
  - the chosen `account_id` and `owner_id` (as in 002).
- **Mark as Lost**: the lost reason is checked in the service **after** the state rules, so an
  already closed Opportunity gets the state message ("This Opportunity is already Lost." or
  "Reopen this Opportunity before marking it as Lost."), not "Choose a lost reason." The note's
  length (1,000) is a simple field rule and is checked in step 2.
- **Spec messages, never Pydantic's own text**: `account_id`, `stage`, `expected_close_date`,
  `amount` and `lost_reason` (and `name`) are declared with type `Any` and checked by a
  `mode="before"` validator from `schemas/fields.py`, so Pydantic never converts them or adds
  its own text. A missing, `null` or wrong-type value gives the spec's message:

  | Field | Missing | `null` / wrong type |
  |---|---|---|
  | `name` (create) | "Opportunity name is required." | same |
  | `account_id` (create) | "Choose an Account from the list." | same (a JSON whole number only; `true` / `"5"` are refused; a whole number below 1 or above 2,147,483,647, the largest id MySQL's `INT` column holds, cannot be an Account and gets the same message) |
  | `stage` (create) | taken as New (FR-001) | "Choose an open stage." |
  | `stage` (move, reopen) | "Choose an open stage." | same |
  | `expected_close_date` (create) | "Expected close date is required." | `null` / `""`: same; a number or other text: "Enter a valid date." |
  | `amount` | empty (allowed) | `null` / `""`: empty; `true` / `false`, a decimal, a list: "Amount must be a whole number of yen, 0 or more." |
  | `lost_reason` (Lost, checked in the service) | "Choose a lost reason." | same |

  **"Wrong type" means any JSON value of another kind**: a number, `true` / `false`, a list or
  an object. The checks in `schemas/fields.py` (`opportunity_name`, `amount`,
  `expected_close_date`, `open_stage`, `any_stage`, `account_id`) handle every one of them
  without crashing and raise `ValueError` with the message in this table (for example a name
  sent as `5` or `[]` gives "Opportunity name is required."; `opened_stage` of the wrong type
  gives "Choose a stage from the list."); the two helpers `is_lost_reason` and
  `check_currency` return `False`. **A wrong value type never gives a 500.**

  **`description` and `lost_note` are not of type `Any`**: they stay declared as
  `str | None` with a normal validator, exactly as 002's `schemas/account.py` does for its text
  fields. Pydantic checks the type first, so a number or a list there gives a `422` with
  Pydantic's own "Input should be a valid string" on that field, as in 002 (never a 500).

  In create models the required fields use `validate_default=True`, so "missing" reaches the
  validator. In the edit model a missing field means "not changed" and is not validated.
- **Ignored fields**: `closed_date` in any request is ignored (there is no such field in any
  request model; Pydantic ignores unknown fields). `owner_id` on create is ignored (002). In an
  edit of an Opportunity that is not Lost, `lost_reason` and `lost_note` are ignored.
- **Rationale**: spec FR-036 (errors next to their fields); a stable order makes the
  permission tests meaningful (a field error before the permission check reveals nothing,
  because the rules are the same for everyone, 002 contracts).

## 3. Stages and lost reasons: one list in the backend

- **Decision**: `app/models/opportunity.py` holds `STAGES` (name, probability, open/closed, in
  the spec's order), `OPEN_STAGES`, `CLOSED_STAGES`, `PROBABILITY` and `LOST_REASONS`. The stage
  and the lost reason are stored as their text (`VARCHAR`), like 002's industry. **Probability is
  not stored**: it is looked up from the stage when an answer is built. The frontend gets both
  lists from `GET /api/choices/stages` and `GET /api/choices/lost-reasons` (login only, like
  002's industries), so it never keeps its own copy. `src/opportunityChoices.js` loads each list
  once and keeps the request's promise; **a failed load is not remembered**: when the request
  fails, the kept promise is cleared, so the next use asks again (otherwise one lost connection
  would leave the stage and reason choices empty until the page is refreshed).
- **Alternatives**: a `stages` table (needs an editor, out of scope); a MySQL `ENUM` (a later
  change of the list would need a table change); a copy of the lists in the frontend (two lists
  to keep the same).

## 4. Amount

- **Decision**: stored as `DECIMAL(18,2)`, nullable, with `currency_code CHAR(3) NOT NULL` =
  `"JPY"`. DECIMAL keeps exact values and leaves room for currencies with cents later; the API
  still sends **whole yen as a JSON number** (`1200000`, not `"1200000.00"`), converted with
  `int()` when the answer is built. An empty amount is `null`.
- **Input rule** (new function `fields.amount()` in `schemas/fields.py`):
  1. JSON `true` / `false` → refused (Python counts `bool` as a number, so this is checked
     first). A JSON float (`5.5`, also `5.0`) → refused. A JSON whole number → used as is.
  2. Text: NFKC (full-width digits and the full-width comma become half-width), trim; empty →
     `null`.
  3. The text must be **digits only** (`^[0-9]+$`) **or correct groups of three with commas**
     (`^[0-9]{1,3}(,[0-9]{3})+$`). So "1,200,000" and "１，２００，０００" are accepted, while
     "1,5", "12,00", "1,,000", "-5", "1.5", "¥100" and "1e6" are refused with "Amount must be a
     whole number of yen, 0 or more."
  4. Commas removed; leading zeros removed; **more than 12 digits → "Amount must be at most
     999,999,999,999 yen."** This is decided on the text, before `int()`, so a very long
     number never reaches Python's limit on converting long text to a number (which would
     be a technical error).
  5. The number must be 0 to 999,999,999,999 (the same messages).

  These are the spec's amount rules (Edge Cases, decided 2026-12-23): commas only between
  correct groups of three, "¥" (also full-width "￥", which NFKC turns into "¥") refused, leading
  zeros allowed ("007" → 7), spaces at the start and end ignored.
- **Frontend**: one helper, `formatYen(amount)` in `src/money.js`, shows every amount and every
  total as "¥1,200,000" (built with `Intl.NumberFormat('en-US')`), and "—" for `null`. `0` shows
  as "¥0".
- **Number size in the browser**: one amount is at most 999,999,999,999 (about 10^12); a column
  total of 1,000 cards is at most about 10^15, below JavaScript's exact-number limit
  (about 9×10^15). Totals are added up on the server with Python integers.
- **Alternatives**: `BIGINT` (simplest for yen, but multi-currency would need a table change);
  sending amounts as text (the frontend would need to parse them).

## 5. Currency

- **Decision**: every Opportunity is saved with `currency_code = "JPY"`. A request may leave
  `currency_code` out (the normal case) or send `"JPY"`. Anything else, including `null`, is
  refused in the service with `422` on the field `amount`: "JPY is the only currency
  available." (spec Edge Cases). There is no currency choice on screen. The answer includes
  `currency_code`.
- **Rationale**: PROJECT_CONTEXT §5 (Currency), confirmed by spec FR-010. Multi-currency later
  needs no table change.

## 6. Dates: "today in Japan", overdue, the 30-day window

- **Decision (backend)**: one new helper in `app/clock.py`: `today_jst()` returns
  `(utcnow() + 9 hours).date()`, using `utcnow()` from the same module, so a test that replaces
  `clock.utcnow` also moves "today". Japan has **a fixed offset of UTC+9** (no daylight saving),
  so `timezone(timedelta(hours=9))` is exact; `zoneinfo("Asia/Tokyo")` would need the extra
  `tzdata` package on Windows (constitution IV).
  - **closed date** = `clock.today_jst()` when marked Won or Lost (00:30 JST on Dec 23 = 15:30
    UTC on Dec 22 → Dec 23).
  - **overdue** = open and `expected_close_date < today_jst()`. The backend sends `is_overdue`
    in every Opportunity answer (list, page, board, Account section).
  - **30-day window** = `closed_date >= today_jst() - 30 days` (Nov 22 to Dec 22 on Dec 22,
    inclusive). Only the board uses it.
  - The **browser never uses its own date** for any of these.
- **Expected close date input**: only `YYYY-MM-DD` text is accepted (`^\d{4}-\d{2}-\d{2}$`, then
  `date.fromisoformat`), because Pydantic's own date parsing also accepts other forms, such as
  a number of seconds. **Spaces at the start and end are ignored** (`" 2026-12-25 "` is
  accepted). A date that does not exist (Feb 30) or a year outside 2000–2100 → "Enter a valid
  date."; empty, only spaces or `null` → "Expected close date is required."
- **Frontend**:
  - `formatDate("2026-12-25")` in `dates.js` → "25 Dec 2026". It builds the date with
    `Date.UTC(y, m - 1, d)` and formats it with `timeZone: 'UTC'`, so a date-only value never
    moves by a day, whatever the computer's time zone. The form keeps the `YYYY-MM-DD` text
    from `<input type="date">` and sends it as is; it never turns it into a `Date`.
  - **Half-typed or impossible dates**: the browser's date field gives an empty value for them.
    Before sending, the form checks `input.validity.badInput`: if it is true, the form shows
    "Enter a valid date." next to the field and does not send; otherwise an empty value is sent
    as empty and the server answers "Expected close date is required."
- **Alternatives**: computing overdue in the browser (would use the computer's date and time
  zone; spec says JST); a date library (not needed).

## 7. Stage changes: separate actions, each with its own rule

- **Decision**: besides the edit, four actions, each its own endpoint (`POST`), so each rule
  stays small and testable:

  | Action | Allowed when | Result | Refused (409) |
  |---|---|---|---|
  | **move** `{stage}` (open stage) | open | stage = the new open stage | closed → `already_closed` |
  | **won** (no body) | open, with an amount (0 allowed) | stage Won, closed date today | Won → `already_won`; Lost → `reopen_before_won`; open without amount → `amount_required_for_won` |
  | **lost** `{lost_reason, lost_note}` | open | stage Lost, closed date today, reason and note | Lost → `already_lost`; Won → `reopen_before_lost` |
  | **reopen** `{stage}` (open stage) | closed | stage = the open stage; closed date, reason, note cleared | open → `already_open` |

- **"Move" can never reopen or close**; only "reopen" reopens and only Won / Lost close (spec
  FR-019, Edge Cases). A move to the stage the Opportunity already has changes nothing (no
  save, `updated_at` unchanged) and answers 200.
- **Between open stages only "open or closed" is checked** (spec Edge Cases): the move request
  does not send the stage the board showed, and the server does not compare it. When two users
  move the same open card to different open stages, both moves are accepted and the later one
  wins; a board that shows a card in an older open stage can still move it to any open stage.
- **Reopen checks only "closed"** (spec Edge Cases, accepted): the reopen request does not send
  the closed stage the screen showed. A screen that showed Won, while the Opportunity is now
  Lost (or the reverse), still reopens it, and the reopen clears the closed date, lost reason
  and note, even though the warning shown mentioned only the closed date.
- **State refusals are `409`** in the standard error format, **each with its own fixed error
  code** and the spec's exact message (codes in [contracts/api.md](./contracts/api.md#errors)).
  A missing amount for Won is also a `409` with its own code (`amount_required_for_won`) and a
  **top-level** message, not a field error, so the board (which has no amount field) and the
  page can both show it.
- **Rationale**: spec FR-016 to FR-019, User Story 3; the codes let the board decide whether to
  reload (§13) without reading message text, and a later Japanese screen can translate by code.
- **Alternatives**: one `PATCH` with `stage` for everything (the rules for move, Won, Lost and
  reopen would all hide in one function); a `version` counter (the spec only compares the stage,
  §8).

## 8. The edit form and FR-019: "the stage it was opened with"

- **Decision**: the edit request **always** sends `opened_stage`: the stage the form showed when
  it was opened. The server compares it with the stage at the save (read under a lock, §9):

  | Opened as | At the save | Result |
  |---|---|---|
  | open | open | accepted; last save wins |
  | open | Won or Lost | `409 already_closed`, nothing saved (also if the stage was not touched) |
  | Won | Won | accepted (also after Won → reopened → Won in between) |
  | Lost | Lost | accepted (likewise) |
  | Won or Lost | open, or the other closed stage | `409 reopened_by_someone_else`, nothing saved |

  A `stage` sent for an Opportunity that is closed at the save → `409 already_closed` (FR-003).
  `opened_stage` must be one of the six stages ("Choose a stage from the list." otherwise; it is
  not a field the user sees, so this message is **API only** and is not in the spec: the screen
  always sends the stage it showed). **No version counter**: the spec compares only these two
  stages.
- **What the edit form sends**: `opened_stage` always; `name`, `amount`,
  `expected_close_date`, `description` always; **`stage`, `account_id` and `owner_id` only when
  the user changed them**. So:
  - editing the description never moves back a deal that a colleague moved in the meantime;
  - an Account the user may not see (shown as "Account not available") is left untouched;
  - a deactivated owner is kept (002 research §9).
  This is the spec's field-by-field "last save wins" (Edge Cases): when the Opportunity stayed
  open, a colleague's change to the stage, Account or owner is kept unless the user changed
  that same field; name, amount, expected close date and description are saved as shown in the
  form.
  For a Lost Opportunity the form also sends `lost_reason` and `lost_note`; for open and Won
  ones it has no such fields.
- **Editing a Lost Opportunity: the reason and note rules use the values after the edit**. For
  each of the two fields the server takes the value sent, or the saved one when the field was
  not sent, and then checks: the reason must be in `LOST_REASONS` ("Choose a lost reason."),
  and when it is "Other" the note must not be empty ("Write a note to explain the reason.").
  So a request that sends only `lost_reason: "Other"` while the saved note is empty is refused
  on `lost_note`, and one that sends only `lost_note: ""` while the saved reason is "Other" is
  refused too. A test covers the first case. (The screen always sends both, but the API must
  not rely on that.)
- **002's rule of always sending an unchanged Account is not needed here**: in 002 a Contact's
  Account could disappear (ON DELETE SET NULL), so the form re-sent it to catch that. An
  Account with Opportunities cannot be deleted (§10), so an Opportunity's Account never
  disappears under it.
- **Rationale**: spec FR-019 and the developer decisions in its Clarifications.

## 9. Two users at the same time: a locked, fresh read

- **Decision**: edit, move, Won, Lost, reopen **and delete** read the row with
  `SELECT … FOR UPDATE`, check the current state, and save **in the same transaction**:
  - the query is `visible_records(user, "opportunity", select(Opportunity).where(id == …))`
    with `.with_for_update(of=Opportunity)`: it locks **only the `opportunities` row**, not a
    joined table (the owner is loaded afterwards with a normal query; a later
    `visible_records` from 005 may add joins, which `of=` keeps unlocked);
  - with `.execution_options(populate_existing=True)`, so SQLAlchemy overwrites any copy of the
    row it already holds in the session with the values just read;
  - a second request on the same row waits for the first one's commit, then reads the
    committed state and applies the rules to it.
- **Why both are needed (MySQL REPEATABLE READ)**: the login check (`get_current_user`) already
  read the user, which **started the transaction and fixed its snapshot**. A normal `SELECT`
  later in the request would read that snapshot, which may be older than another user's change.
  A locking read (`FOR UPDATE`) always reads the latest committed row. `populate_existing`
  makes sure the ORM object really carries those values and not an older copy from the
  identity map.
- *(2026-12-28, 005 build phase 2)* **Two things changed.** (1) The owner is no longer loaded with a normal
  query: right after the Opportunity the owner's row is read fresh with a shared lock, and the right is
  asked again, because it now depends on the owner's role and manager. (2) Before the locked read there is
  one without a lock, so a hidden Opportunity gives 404 without waiting. Both are in
  `services/record_access.py`, which `get_locked` calls. The answer is built before the commit, and MySQL
  1213 or 1205 gives `409 try_again` (005 research §3 to §5).
- **Delete** uses the same locked read, so a row deleted by someone else in the meantime gives
  `404`, not a silent "0 rows deleted".
- **Test**: one test gives the API a session whose snapshot is older than another user's change:
  the test opens a session, reads the Opportunity in it (snapshot and identity map now hold
  "open"), a second session marks it as Won and commits, then the API request (edit with
  `opened_stage` open, and move) runs **on the first session** (a `get_db` override for that
  test). Expected: `409 already_closed`, and the row is still Won. Without `FOR UPDATE` or
  without `populate_existing`, this test fails. **Cleanup**: after the request the first
  session still holds the row lock (its transaction is still open), so the test rolls it back,
  closes it and **puts back the `get_db` override that was there before** (the `client`
  fixture's, kept in a variable before the test replaces it) at its end, in a `try/finally` or
  a fixture teardown that also runs when the test fails; otherwise the next test waits for the
  lock. The earlier override is put back, not just removed: without any override, a later
  request in the same test would use the real database from `DATABASE_URL`.
- **Won, Lost and reopen use the same test** *(added 2026-12-23, before phase 3)*: in
  `backend/tests/test_opportunity_concurrency.py`, with the same setup and the same cleanup as
  the edit test (the first session rolled back and closed, and the `client` fixture's `get_db`
  override put back, also when the test fails):
  - **Won**: the first session holds the Opportunity as open, another user marks it Won and
    commits; Mark as Won on the first session → `409 already_won`, the closed date unchanged;
  - **Lost**: the first session holds it as open, another user marks it Lost and commits; Mark
    as Lost on the first session → `409 already_lost`, the reason and note unchanged;
  - **Reopen**: the first session holds it as Won, another user reopens it and commits; Reopen
    on the first session → `409 already_open`, the stage unchanged.
  Without `FOR UPDATE` or without `populate_existing` in `get_locked`, these tests fail too.
- **Tests read rows again** through the API, or after `db.rollback()` (002 research §5): a test
  session keeps its snapshot until its transaction ends.
- **Alternatives**: a version column with optimistic locking (the spec compares stages, not
  versions; §8); `SERIALIZABLE` isolation (affects every query).

## 10. Deleting an Account that has Opportunities

- **Decision: the foreign key alone decides.** In `account_service.delete_account`, after 002's
  404 (`visible_records`) and 403 (`require(delete)`) checks, the service deletes the Account
  exactly as in 002 and commits. `opportunities.account_id` is `ON DELETE RESTRICT`, so MySQL
  refuses the delete while **any** Opportunity uses the Account, whether the user may see it or
  not. The service then rolls back and answers `409 account_has_opportunities`: "This Account
  has Opportunities. Delete them or move them to another Account first." The Contacts' ON
  DELETE SET NULL is part of the same refused statement, so nothing changes: the Account, its
  Contacts (still linked to it) and its Opportunities stay as they were.
- **Only this foreign key gives the 409**: the service answers `409` only when the
  `IntegrityError` is MySQL error **1451** ("cannot delete or update a parent row") **and** its
  message names the constraint **`fk_opportunities_account_id_accounts`**. Any other
  `IntegrityError` is raised unchanged (`500`), because 004 and 009 may add their own links to
  Accounts, each with its own rule and message. The constraint name comes from the naming
  convention in `models/base.py` (`fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s`)
  and is written **explicitly with the same name** in the model and in migration 0003, so the
  test database (`create_all`) and the real database (Alembic) use the same name. The name is
  kept in one constant next to the model, used by the model and the service.
- **No Opportunity is read outside the permission layer**: the service never looks at the
  Opportunities; only the database enforces the rule (the same precedent as 002's ON DELETE SET
  NULL, which also reaches Contacts the user may not see). The answer never says how many there
  are or whose they are (FR-015, US4-4).
- **Order**: 404 and 403 first, then the delete and the foreign key (spec Clarifications,
  US4-5).
- **Test**: an Account with a Contact and an open and a closed Opportunity → `409`; read again
  after `db.rollback()`: the Account still exists, the Contact's `account_id` is still the
  Account, both Opportunities are unchanged. A second test with `hide("opportunity")` gives the
  same 409 and message. The check "is this our foreign key?" is one small function; a unit test
  gives it error 1451 with another constraint name, and another error number with our
  constraint name, and expects "no" for both (so those are raised unchanged, `500`).
- **Alternatives**:
  - **A yes/no read before the delete** (`select(exists().where(Opportunity.account_id == …))`,
    the first version of this plan): rejected. To catch Opportunities the user may not see, it
    would have to read business records without `visible_records`, which constitution III
    forbids; and it would still need the foreign key as the final guard against an Opportunity
    added between the read and the commit, so it adds a rule without removing one.
  - Deleting the Opportunities with the Account (spec forbids).
  - Counting only visible Opportunities (would let the delete go ahead while hidden ones exist;
    the foreign key refuses it anyway).

## 11. Create or edit with an Account deleted in between

- **Decision**: as in 002 (research §9): the chosen `account_id` is checked through
  `visible_records`; if the Account is deleted before the commit, the foreign key makes the
  commit fail with `IntegrityError`. Saving a row that points at a missing parent is MySQL
  error **1452** ("cannot add or update a child row"), not 1451 (which is the Account delete's
  "cannot delete or update a parent row", §10). The create (24) and the edit (27) answer `422`
  field `account_id`: "Choose an Account from the list." **only** when the error is **1452
  and its message names `ACCOUNT_FK_NAME`** (`fk_opportunities_account_id_accounts`), **and**
  `account_id` was sent in that request; the service then rolls back. Any other
  `IntegrityError` is raised unchanged (`500`). This is tested for both the create and the
  edit, like 002's test of the same name, plus unit tests of the check: 1452 with our name is
  ours; 1452 with another constraint name is not; 1451 with our name is not. (The Account
  delete's `is_opportunity_account_fk_error` of §10 stays for 1451 only.) With RESTRICT, the
  opposite order also holds: an Opportunity saved first makes the Account delete fail (§10).
  Never both (spec Edge Cases).

## 12. Board, list, Account section, search

- **Board** (`GET /api/opportunities/board?view=all|mine`): **one** query for the cards:
  `visible_records(...)` first, then `stage IN open stages OR closed_date >= today − 30 days`,
  then `owner_id = me` for `view=mine`, the owner loaded with `joinedload`, sorted by
  `expected_close_date, name, id`. **One** query for the visible Account names of all cards.
  The server groups the cards into the six columns in stage order and **adds up count and
  total from exactly the cards it returns**, so they can never disagree (SC-004). No query per
  card or per column. `view` other than `all` / `mine` → `422` field `view`: "Choose All or My
  Opportunities." (spec FR-025). "All" is the default.
- **List** (`GET /api/opportunities?q=&account_id=`): every visible Opportunity, **open first,
  then closed** (`CASE WHEN stage IN ('Won','Lost') THEN 1 ELSE 0 END`), then
  `expected_close_date, name, id`. `?q=` uses 002's `name_contains([Opportunity.name], q)`
  (contains, any case, wildcards escaped). `?account_id=` gives the Account's section (same
  order); an unknown or hidden Account gives `[]`: the service first looks the Account up
  through `visible_records(user, "account", …)` and answers `[]` when it is not found, as
  002's Contacts list does.
- **Ties**: name ignoring case comes from the database collation (`utf8mb4_0900_ai_ci`, as in
  002); `id` keeps creation order.
- **The board route** is declared **before** `/{opportunity_id}` in the router, so
  `/api/opportunities/board` is never read as an id. A test checks that it answers the board.
- **Size**: no paging (spec Assumptions). SC-003 (1,000 Opportunities, 500 Accounts, under 2
  seconds) is checked with a bulk-insert timing test, as 002's SC-002.

## 13. Frontend: board behaviour

- **"Move to"**: a button on each card ("Move to…") that opens a small list of **stage buttons**
  (every other stage). Not a `<select>` that acts on change: arrow keys in a select would move
  the card by accident. Escape or a second press closes the list and returns the focus to the
  button.
- **Drag and drop**: the browser's built-in drag and drop (`draggable`, `dragstart`,
  `dragover`, `drop`); the drop calls **the same function** as "Move to"
  (`requestMove(card, targetStage)`). Dropping on its own column does nothing. Touch screens use
  "Move to" (spec FR-023, FR-038). Three browser details: the name link on a card gets
  `draggable={false}`, because browsers drag links by themselves (the link would be dragged
  instead of the card); `dragstart` calls `dataTransfer.setData(...)`, because some browsers
  start no drag without data; each column's `dragover` calls `preventDefault()`, otherwise the
  browser never fires `drop`.
- **`requestMove`** decides, from the card's stage as the board shows it:
  - open → open stage: `POST …/move`;
  - open → Won: `window.confirm("Mark this Opportunity as Won?")`, then `POST …/won`;
  - open → Lost: the shared **LostDialog**, then `POST …/lost`;
  - closed → open stage: the shared **ReopenDialog** with that stage, then `POST …/reopen`;
  - **Won → Lost or Lost → Won**: the board shows "Reopen this Opportunity before marking it as
    Lost." (or "… as Won.") **at once**, with no question, no request and no reload; the server
    enforces the same rule anyway (§7).
- **No optimistic move**: the card stays in its column, marked "Moving…" and **blocked** (no
  drag, "Move to" disabled) until the answer, so it cannot be moved twice. After a success the
  **board is loaded again**. After a refusal, a failure or a cancel the card is simply still
  where it was ("returns to its old column", FR-024).
- **Reload after a refusal only when someone else changed the Opportunity**: `404 not_found`
  and the state codes `already_closed`, `already_won`, `already_lost`, `already_open`,
  `reopen_before_won`, `reopen_before_lost`. The message is shown and the board reloaded.
  **`amount_required_for_won` depends on the card**: when the card showed an amount (its
  `amount` was not `null`), someone else emptied it, so the board is reloaded (the card then
  shows "—"); when the card showed no amount, there is no reload. `403`, a `422` or a lost
  connection only show the message; the card stays.
- **What a reload keeps**: every reload (after a success or a refusal) asks for the same view
  (`?view=all` or `?view=mine`) that was chosen, and on a phone keeps the shown stage. Only
  opening the board again (from the menu, a link or a browser refresh) starts on "All" and, on
  a phone, on New.
- **How a reload runs**: the old board **stays visible** while the reload runs (no "Loading…"
  in its place), so the scroll position and the focus are not lost. Each load gets a number;
  an answer that arrives after a newer request was sent is **ignored** (for example after
  switching quickly between "All" and "My Opportunities", the slower "All" answer must not
  overwrite "My Opportunities"). If the reload itself fails, the old board stays and the
  message area at the top shows "Something went wrong, please try again." (after the refusal
  message, if there is one). Only the first load of the board shows "Loading…", and if that
  first load fails, the message is shown without a board.
- **Where the message appears**: a message after a refused or failed move is shown in one
  message area at the top of the board (above "All" / "My Opportunities"), with
  `role="alert"`. It stays visible through the reload, and is cleared when the user starts the
  next action on the board (a move by "Move to" or drag and drop, or a change between "All" and
  "My Opportunities") or another page opens. Choosing another stage on the phone does not clear
  it. A message inside an open Lost or Reopen dialog is shown in the dialog instead (§14).
- **Moves that need a question (Won, Lost, reopen)**: Won uses `window.confirm`. Lost and reopen
  use the shared dialogs (§14), which decide by the answer:
  - **`422` field errors, a lost connection and every status of `500` or above**: the dialog
    **stays open**, shows the message inside, and keeps everything typed (reason, note, stage).
    The card has not moved.
    The user can correct, try again or cancel.
  - **`403`, `404` and `409`**: the dialog **closes**; the board shows the message and then
    follows the reload rule below (reload for `404` and the state codes; no reload for `403`).
    *Note (2026-12-28, 005 stop 4b): not after `409 try_again`. Then the dialog stays open, as after a lost
    connection (005 FR-049).*
- **Focus after a keyboard move (tablet and PC)**: after the reload, the focus goes to the moved
  card's "Move to…" button in its new column; if that card is no longer on the board (for
  example deleted), to the heading of the column it was moved to. After a cancel or a refusal
  without reload, the focus returns to the card's own "Move to…" button.
- **Phone**: one column at a time, chosen with a row of stage buttons ("New 3", "Discovery 1",
  …, `aria-pressed`), starting with New; the counts come from the same board answer. **After a
  move on a phone the board stays on the stage that was shown** (no reload switches stages,
  spec US9-5, FR-038) and the **focus goes to that stage's heading**, because the moved card is
  now in a column that is not shown. After a cancel or a refusal without reload, the focus
  returns to the card's "Move to…" button, as on a PC. These focus rules after a move stay as
  they are; the dialogs' own focus rules are in §14.
- **Added 2026-12-23, before phase 4** (developer decisions; they make the rules above more
  exact and do not change them):
  - **(a) "New Opportunity" on the board**: the board has a "New Opportunity" button that
    opens `/opportunities/new`, as the list does.
  - **(b) One move at a time**: from the start of a move request (move, Won, Lost or reopen)
    until its answer, and until the end of the reload if there is one, **every** card's
    "Move to…" and the "All" / "My Opportunities" buttons are disabled. Only the moving card
    shows "Moving…".
  - **(c) Switching views quickly**: while a view change loads, every "Move to…" is disabled,
    but the "All" / "My Opportunities" buttons still work, so the user can switch again at
    once. An answer older than the newest request is ignored (the load numbers above).
  - **(d) A view that cannot be loaded**: if loading the other view fails, the board shown
    stays, the message is shown in the message area at the top, and the pressed view button
    goes back to the view of the board that is shown. A later reload asks for that view.
  - **(e) The "Move to…" list**: it opens **inside the card, in the normal page flow**, not
    as a floating box, because the board's `overflow-x: auto` would cut a floating box off.
    Only one list is open at a time (opening another card's list closes the first). Its stages
    come from the board answer (the columns' `stage` and `is_closed`), not from a list kept in
    the frontend.
  - **(f) Focus, in detail**: the stage button in the list disappears when the list closes, so
    the `returnFocus` given to a Lost or Reopen dialog is always the card's "Move to…" button.
    After any reload no saved element is used: the card is found again **by its id** after the
    new board is shown. If the card is still on the board, its "Move to…" button gets the
    focus; otherwise the heading of the target column. When the user chose another stage in
    the Reopen dialog, the target is the stage in the saved answer. The focus is set only
    after the button is enabled again (after the end of the move and its reload). If a move
    was saved but the reload failed, the card's button on the old board gets the focus. On a
    phone, after a reload, the heading of the shown stage gets the focus. The column headings
    can receive the focus (`tabIndex={-1}`).
    *Note (2026-12-28, 005 stop 4a): a card without "Move to…" after a reload gives the focus to the heading of its own column.*
  - **One function for every move**: all moves go through `requestMove(card, targetStage)`,
    so phase 5 calls it from a drop. A reload always asks for the view chosen at that moment
    (read when the reload starts), never a value kept in an older function.
- **Added 2026-12-23, before phase 5** (developer decisions for drag and drop and two small
  board fixes; they make the rules above more exact and do not change them):
  - **(a) The message area stays visible**: on the board only, the message area at the top
    stays visible while the page scrolls (`position: sticky` at the top), so a refusal is seen
    also when the card was far down the page. It must not cover the card or button that gets
    the focus: the focused element keeps a top scroll margin of the message area's height
    (`scroll-margin-top`, plus a small gap), and when the board sets the focus it scrolls the
    element into view with that margin.
  - **(b) Equally tall columns**: all columns shown next to each other are equally tall, so an
    empty or short column can be dropped on over its full height.
  - **(c) When a card can be dragged**: only when no move runs, no view loads and the screen is
    not a phone (on a phone cards are moved with "Move to", FR-023, FR-038).
  - **(d) Only our own cards can be dropped**: `dragstart` keeps the dragged card's id in a
    ref (and calls `dataTransfer.setData(...)`). `dragover` calls `preventDefault()` only when
    that ref is set, so files, text and links dragged from elsewhere are ignored (no drop
    target, no drop).
  - **(e) The drop-target mark**: the column under the pointer is marked as the drop target,
    but not the card's own column (a drop there is not accepted, so it does nothing, US2-17).
    The mark must not flicker while the pointer passes over the cards inside the column: on
    each `dragover` the column is found from the element under the pointer, instead of
    counting `dragenter` / `dragleave`. `dragend` always clears the mark and the ref, also
    after Escape or a drop outside the board.
  - **(f) The drop**: it finds the card **by its id on the board now shown** and calls the
    existing `requestMove(card, columnStage)`. It starts just after the drop event has ended
    (`setTimeout(…, 0)`), because opening a question (`window.confirm`) or a dialog during a
    drop can leave the browser's drag unfinished. If the page was left meanwhile, nothing
    happens. A drop copies no move rule: `requestMove` decides everything, and "Move to…"
    works exactly as before with the mouse, the keyboard and touch. After a question or dialog
    opened by a drop, the focus follows the existing rules (the card's "Move to…" button, §14).

## 14. Frontend: pages, dialogs, forms

- **Routes**: `/opportunities` (board), `/opportunities/list`, `/opportunities/new`
  (`?accountId=` from the Account page), `/opportunities/:id`, `/opportunities/:id/edit`.
  `NavLink` to `/opportunities` marks "Opportunities" as current on all of them. Until the board
  exists (build step 4), `/opportunities` redirects to `/opportunities/list`.
- **An id that is not a whole number** (`/opportunities/abc`, `/opportunities/abc/edit`): the
  page shows `RecordNotFound` at once without a request, with the same `ID_PATTERN` check as
  002's pages (the backend would answer a `422` for such a path, which is not the not-found
  page the spec asks for).
- **Reused**: `SearchBox`, `FieldError`, `RecordNotFound` (link back to the board), `dates.js`
  (`formatDateTime`, plus the new `formatDate`), and the owner drop-down with "(inactive)". The
  owner drop-down logic exists twice in 002 (Account and Contact forms); 003 moves it into one
  component, `components/OwnerSelect.jsx`, used by the Opportunity form. The 002 forms keep
  their own copy (unchanged), so 002 is not touched for this.
  *Note (2026-12-28, 005): since 005 phase 3 all four edit forms use `OwnerSelect`; there is no copy.*
- **Dialogs**: one shared **LostDialog** (reason drop-down, none chosen at first, and a note) and
  one shared **ReopenDialog** (open stage choice; the warning "Reopen this Opportunity in
  <stage>? Its closed date will be cleared." / "… closed date, lost reason and note will be
  cleared." appears **once a stage is chosen**; on the board the stage is already chosen), both
  built on the native `<dialog>` element with `showModal()`. Escape (the dialog's `cancel`
  event) counts as Cancel. Used by the board and the Opportunity's page. **Won uses
  `window.confirm`**, like Delete in 002. **Delete asks `window.confirm("Delete <name>?")`**
  with the Opportunity's name (spec FR-004).
  *Note (2026-12-28, from 009): the question is now "Delete <name>? Its Activities will be deleted
  too.", always and without a number (009 FR-013, 009 research.md §11). Delete does not wait for
  the Activities section.*
- **Focus in the dialogs** (spec FR-023 keyboard use):
  - when a dialog opens, the focus goes to its **first field**: the lost reason drop-down in the
    LostDialog, the stage choice in the ReopenDialog (also on the board, where a stage is
    already chosen);
  - when it closes **without changing the page** (Cancel, Escape, or a `403` with no reload),
    the focus returns to **the button that opened it**: on the page "Mark as Lost" or "Reopen";
    on the board the card's "Move to…" button (also when the question came from a drag, §13);
  - after a success or a reload the existing rules apply: on the board those after a move
    (§13); on the Opportunity's page, where the opening button is gone after a success (for
    example "Mark as Lost" is replaced by "Reopen") or a reload, the focus goes to the page's
    heading (the Opportunity's name).
- **What the dialogs do with each answer** (same on the board and the page; spec FR-024):
  - **`422`** (`lost_reason`, `lost_note`, `stage`), **a lost connection** (`network_error`)
    and **every status of `500` or above** (not only exactly 500; for example also 502 or
    503): the dialog stays open, the message is shown inside it (field errors next to
    their field, the others at the top of the dialog), and everything typed is kept.
  - **`403`, `404`, `409`**: the dialog closes. The board shows the message and follows its
    reload rule (§13). The page shows the message, fetches the record again and keeps the
    message visible; for `404` it shows only the not-found page.
    *Note (2026-12-28, 005 stop 4b): a `409` with the code `try_again` belongs to the first point: the dialog
    stays open with the message at its top and everything typed. Every other `409` still closes it (005
    FR-049, 005 research §8).*
- **While a request runs** *(added 2026-12-23, before phase 3)*: while a Won, Lost, Reopen or
  Delete request is running, the page's action buttons and the dialog's Confirm and Cancel are
  disabled, and Escape does not close the dialog. This prevents double clicks, and a
  "cancelled" action that is still saved.
- **The dialogs' own lists** *(added 2026-12-23, before phase 3)*: if the lost reasons (Lost
  dialog) or the stages (Reopen dialog) cannot be loaded, the dialog shows the message inside
  ("Something went wrong, please try again."); opening the dialog again asks again (the failed
  load is not remembered, §3).
- **The Opportunity's page after a refused action** (Won, Lost, Reopen): it fetches the record
  again and keeps the message visible above it. If the record is gone (`404`), it shows only
  the not-found page (so the message is not shown twice: the not-found page itself says "The
  requested item was not found."). *(Added 2026-12-23, before phase 3:)* while the record is
  fetched again, **the old page stays visible** (no "Loading…" in its place). If that fetch
  fails with a lost connection or a server error, the old page and the refusal message stay,
  and "Something went wrong, please try again." is added below the refusal message; a `404`
  shows only the not-found page. **If Mark as Won itself fails** with a lost connection or a
  status of `500` or above, the message is shown at the top and the record is **not** fetched
  again (nothing was refused, so there is nothing new to show). **Where the message appears** (spec FR-024, US3-19): in one
  message area at the top of the page, above the Opportunity's name, with `role="alert"`; it
  stays through the reload and is cleared when the user starts the next action on the page
  (Mark as Won, Mark as Lost, Reopen, Delete, Edit) or another page opens. Delete: after success, go to the
  board, or back to the Account's page when the page was opened from the Account's section
  (router state `{ fromAccountId }`, as 002's Contacts); a delete that fails because the
  Opportunity is already gone shows the not-found page.
  *Note (2026-12-28, 005 stop 4a): a refused Delete (403, 409) now also fetches the record again.*
- **The edit form after a refusal**: `already_closed` / `reopened_by_someone_else` → the message,
  everything typed kept, a link to the Opportunity's page; `404` → the message, everything
  typed kept, a link to the board. The form never reloads by itself.
- **Closed Opportunity's edit form**: the stage as text, no closed date field; for a Lost one
  the reason and note fields; the amount required for Won (server-checked).
- **An Account the user may not see, in the edit form** (spec US6-7, FR-014): the answer has
  `"account": null`, so the Account drop-down gets one extra first entry, "Account not
  available", which is **chosen** when the form opens (no name, no id shown). The other entries
  are the Accounts the user may see, as on create. As long as that entry is chosen, the Account
  counts as **unchanged** and `account_id` is **not sent** (§8). Choosing another Account sends
  it, as for any change; choosing "Account not available" again makes it unchanged again.
- **Added 2026-12-23, before phase 6** (developer decisions for the Account's Opportunities
  section and `?accountId=`):
  - **(a) The Account's Opportunities section loads by itself**: its own request
    (`GET /api/opportunities?account_id=`), its own "Loading…". If it fails, its message is
    shown **inside the section**; the rest of the Account's page still works, including the
    Contacts section and Delete (Delete waits only for the Contacts section, as in 002).
  - **(b) `?accountId=` on the new Opportunity form** works as `returnAccountId` in 002's
    `ContactFormPage.jsx`: it counts **only when that Account is in the loaded Account list**
    (`GET /api/choices/accounts`). Then that Account is chosen, and Save, Cancel and the back
    link go to that Account's page. Otherwise (unknown, not a whole number, not in the list) it
    is ignored and the form works as when opened from the board. After Save the user returns
    to the Account they came from, **even if they chose another Account in the form**.
- **Added 2026-12-23, phase 8 review** (focus after a failure on the Opportunity's page): when
  **Mark as Won** fails with a lost connection or a status of `500` or above, or **Delete**
  fails with anything except `404`, the focus goes to **the page's heading** (the
  Opportunity's name). The page's buttons were disabled while the request ran, so the browser
  may have lost the focus; without this, the next Tab would start again at the top of the
  page. The other rules do not change: a `404` shows only the not-found page, and Cancel or
  Escape in a dialog puts the focus back on the button that opened it.

## 15. Hide / show menu (spec US8, FR-034, FR-035, US9-8..10)

- **Two separate states**, held in `Layout`:
  - **`menuHidden`** (tablet and PC): the remembered choice, read from and written to
    `localStorage` (`tecnos_crm_menu_hidden`). Reading and writing are wrapped in `try/catch`:
    if the browser refuses storage, the button still hides and shows the menu for that page
    visit; only the remembering is lost. No remembered value → shown.
  - **`phoneMenuOpen`**: only on a phone; **never saved**; the menu then opens over the page. It
    is closed on every page change, with Escape, and **whenever a menu entry is chosen, also the
    entry of the page that is already open** (where the address does not change, so "on page
    change" alone would leave it open): each entry's click closes it.
- **Focus of the phone menu** (same rule as the dialogs, §14): when it opens, the focus goes to
  its **first entry** ("Home"); when it closes **without changing the page** ("Hide menu",
  Escape, or the entry of the page that is already open), the focus returns to the header's menu
  button. When an entry opens another page, the menu simply closes and that page opens.
- **The header button's label follows the state that applies at the current width**: on a phone
  "Hide menu" when `phoneMenuOpen`, otherwise "Show menu"; on tablet / PC "Show menu" when
  `menuHidden`, otherwise "Hide menu". The width is read with
  `window.matchMedia('(max-width: 767.98px)')` and its `change` event (a small helper in
  `src/screen.js`); the CSS uses **the same limit** (§16). It is a real `<button>` with
  `aria-expanded` and `aria-controls`, so Enter and Space work.
  *Note (2026-12-23, 001 T063, 001 research.md §17): the button now shows a three-lines icon
  without visible text; the label above is its accessible name (`aria-label`) and tooltip
  (`title`), with the same rules. The phone menu now starts with the user's full name as plain
  text above "Home"; the focus still goes to its first entry, "Home".*
- **A hidden menu cannot be reached with the keyboard**: when hidden it is not displayed
  (`display: none`), not just moved off screen.
- **Added 2026-12-23, before phase 6** (developer decisions; they make the rules above more
  exact and do not change them):
  - **(c) The page behind an open phone menu**: while the phone menu is open, the page behind
    it cannot be used or reached with Tab (`inert` on the main area); the header stays usable
    (its menu button and Log out). A tap outside the menu (on the dimmed page) closes it, and
    the focus goes back to the menu button.
  - **(d) Widening the window**: if the window becomes wider than a phone while the phone menu
    is open, `phoneMenuOpen` is set to closed, so the menu is not still open when the window
    becomes narrow again.
  - **(f) "The entry of the page already open"** means the same address (pathname). On
    `/opportunities/5`, choosing "Opportunities" opens the board (`/opportunities`), so it is a
    page change, not the same page: the menu simply closes and the board opens.
  - **(g) No flash of a hidden menu**: the remembered choice is read before the first display
    (the state's first value, not an effect after it), so a hidden menu never appears for a
    moment when a page opens. The phone check (`useIsPhone`) is also read before the first
    display.
- **Alternatives**: one shared state for all widths (opening the menu on a phone would change
  the tablet / PC choice, which US9-10 forbids); saving the choice on the server (spec says
  per browser).

## 16. Phone, tablet and PC (spec US9, FR-038, SC-011)

- **Breakpoints (plain CSS, fixed)**: **phone up to 767 px**, **tablet 768–1023 px**, **PC from
  1024 px**. So 375 px is a phone, 768 px a tablet and 1280 px a PC (spec Assumptions). The
  narrowest tablet width is then exactly the width we test. The CSS uses
  `@media (max-width: 767.98px)` and `@media (max-width: 1023.98px)`, and `src/screen.js` uses
  the same phone limit (§15); the two limits are written once in each file, with a comment
  pointing to the other. *(Note 2026-12-23, `/speckit-converge`:)* `styles.css` has only the
  phone limit (`max-width: 767.98px`). No rule needs the tablet limit `1023.98px`, because the
  tablet behaviour (tables wrap or scroll in their own box, the board scrolls inside itself)
  comes from rules for every width. M14 at 768 px passed.
- **The board at 1280 px with the menu shown**: all six columns are visible **without
  scrolling**. The page column is 1280 − 220 (menu) − 64 (page padding) ≈ 996 px, minus a
  scrollbar ≈ 980 px; with six columns of `minmax(140px, 1fr)` and 0.5 rem gaps each column
  gets about 156 px. On a narrower PC window (1024–1279 px, or 1280 px with a wider scrollbar)
  or a tablet, the board may scroll sideways inside itself (spec FR-038, US9-6).
- **One shared list solution for 001, 002 and 003**: every list keeps its one `<table
  className="data-table">`, and every cell gets a `data-label` attribute ("Stage", "Amount",
  …). On a phone, CSS turns each row into a small card: the header row is hidden for the eye
  (kept for screen readers), each `<tr>` becomes a block, and each cell shows its label from
  `td::before { content: attr(data-label) }`. Same values, order, links and "Overdue" mark; **no
  second copy of any screen**. The card rules use the selector **`.table-box .data-table`**, not
  every `.data-table`: the 001 and 002 tables get `data-label` and the table box only in build
  step 7, and until then they keep their normal table look on a phone instead of becoming cards
  without labels.
- **A cell of a phone card** *(corrected 2026-12-23, phase 2 review)*: each cell is a **flex
  row**: the label (`td::before`) is a normal flex item with a fixed width (`flex: 0 0 7rem`)
  and may wrap onto two lines; the value sits next to it; the cell grows with the taller of the
  two. The label is **never positioned absolutely**: a long label such as "Expected close date"
  would then run over the label of the next cell. Long values still wrap inside the card, and
  "Overdue" stays next to the date or wraps below it without covering anything (only the cell
  that holds "Overdue" may wrap onto a second line, `td:has(> .overdue-mark)`; every other cell
  keeps its value next to the label).
- **Temporary phone layout (build steps 2 to 5)**: the phone menu over the page comes only in
  build step 6. Until then, on a phone, `.app-shell` uses one column (`minmax(0, 1fr)`) with the
  areas header, sidebar, main under each other, so the page has the full width at 375 px and
  the menu is shown above the page. Build step 6 replaces this rule with the menu over the
  page (§15).
- **Wrapping on a phone (from build step 2)**: `.page-header`, `.header-actions`,
  `.form-actions` and `.search-box` wrap (the Opportunity's page has up to four buttons from
  build step 3), and `.app-main` uses a smaller side padding. Because these are shared rules,
  they also apply to the 001 and 002 pages from step 2; step 7 checks those pages.
- **The page column can shrink**: `grid-template-columns: var(--sidebar-width) minmax(0, 1fr)`
  (and `minmax(0, 1fr)` alone when the menu is hidden or on a phone), so a wide board scrolls
  **inside itself** (`overflow-x: auto` on the board) and never widens the page (US9-6).
- **Tables on a tablet and PC** (spec FR-038):
  - **long names and emails wrap**: `overflow-wrap: anywhere` applies only to the cells of
    **`.table-box .data-table`**, not to every `.data-table`, so the 001 and 002 tables do not
    change before build step 7 *(corrected 2026-12-23, phase 2 review)*;
  - **normal words do not break in the middle at 768 px**: cells with names, emails or other
    longer text get the class `cell-text` (`min-width: 8rem`); if the table is then too wide,
    it scrolls inside its own box (below) *(added 2026-12-23, phase 2 review)*;
  - **amounts and dates never break in the middle**: their cells get the class `cell-nowrap`
    (`white-space: nowrap`) in 003's tables (the list and the Account's Opportunities
    section). The **stage** cells get it too, so "Negotiation" never breaks in the middle. No
    001 / 002 table shows an amount or a date (their record pages use the label /
    value grid, not a table);
  - **a table that is still too wide scrolls inside its own box**: every `data-table` sits in a
    `<div className="table-box">` with `overflow-x: auto`, so only that box scrolls, never the
    page. On a phone the box has nothing to scroll, because rows are cards.
- **Text sizes** (spec FR-038): **all text at least 14 px** at every width (the base text is
  15 px); **form fields at least 16 px on a phone**, because iPhones zoom in on smaller fields.
  The existing rules `.form-field input / select / textarea` and `.search-box input` set
  `font: inherit` and are stronger than a plain `input` selector, so the phone rule uses the
  same selectors (`.form-field input`, `.form-field select`, `.form-field textarea`,
  `.search-box input`; the Lost and Reopen dialogs put their fields inside `.form-field`) and
  comes **after** the existing rules in `styles.css`. Today 001 / 002 have four smaller texts: `.field-hint`,
  `.form-hint` and `.field-error` (0.875rem = about 13 px) and `.badge` (0.8rem = 12 px). They
  are raised to 14 px in **build step 7** (§17; written as `14px`, see the phase 7 additions
  below). New 003 text ("Overdue", "Closed in the last 30
  days", "Moving…", card details) is 14 px or more from the start.
  *Added 2026-12-23, before phase 4:* the root font is 15 px, so `0.875rem` is only about
  13 px. New board text is therefore written **in px (at least 14px) or as at least
  `0.95rem`**, never as a smaller rem value. The board's "Move to…" list sits inside the card
  in the normal page flow (not a floating box), so the board's `overflow-x: auto` never cuts
  it off (§13 (e)).
- **Forms on a phone**: one column. Record pages: the label / value grid becomes one column.
- **The header at 375 px**: nothing in it is hidden or cut: the app name, the user's full name
  (001 FR-017), the menu button and Log out are always shown. It may wrap onto **two rows**, so
  its height must grow: today the header row is a fixed 56 px (`--header-height`,
  `grid-template-rows: var(--header-height) 1fr`); it becomes
  `minmax(var(--header-height), auto)`, and the header uses `flex-wrap: wrap` with a long full
  name allowed to wrap (`overflow-wrap: anywhere`). Done in **build step 6**, together with the
  menu button, so the header fits at 375 px from the moment the button is added.
  *Note (2026-12-23, 001 T063, 001 research.md §17): replaced. On a phone the header is now one
  row (menu icon, app name, Log out icon); the full name is at the top of the opened phone menu
  instead of in the header. The header row still grows (`minmax(var(--header-height), auto)`)
  for larger text, but its items no longer wrap onto two rows.*
  *Note (2026-12-28, 001 T074, 001 research.md §19): the app's logo (28 px) now stands directly before the
  app name. The header on a phone is still one row.*
- **Fits 375 px**: dialogs (`max-width: calc(100vw - 2rem)`), the header (above), and the menu
  overlay.
- **(e) Where the phone menu opens** *(added 2026-12-23, before phase 6)*: directly below the
  header, also when the header has two rows. It is placed **with the page grid** (in the page
  area, the row below the header), not with a fixed 56 px offset, so it follows the header's
  real height. It lies above the board's sticky message area (`z-index: 2`), so that message
  never covers the open menu.
  *Note (2026-12-23, 001 T063): unchanged, except that the header on a phone is now one row; it
  can still grow taller with larger text, and the menu still follows its real height.*
- *Added 2026-12-23, before phase 7 (approved by the developer):*
  - **(a) Long text without spaces never widens the page**, up to the longest allowed name
    (Account name 255 characters, user full name 100, Contact first and last name 100 each,
    email 254). Page headings (`h1`, `h2`) and messages (`.alert`) get
    `overflow-wrap: anywhere`. **`.page-header` wraps at every width** (`flex-wrap: wrap` with a
    gap, no longer only on a phone), so a long heading takes its own row and is not squeezed next
    to the buttons. `.page-header` is shared with the 003 pages (board, list, Opportunity's page,
    the Account's sections), which are checked again in phase 7.
  - **(b) An empty value on a phone card shows "—"** after its label, like the record pages. CSS
    only (`td:empty::after`), only inside `.table-box` and only on a phone; the tables on a
    tablet and PC do not change. Because the rule is shared, it also applies to the empty cells
    of the 003 tables on a phone (for example an Opportunity without an amount).
  - **(c) The Home page text** becomes "This is Tecnos CRM Cloud. Use the menu to get started."
    (was "…the menu on the left…"), because the menu can be hidden (US8) and is not on the left
    on a phone. 001 FR-019 (a welcome that greets the user by name) is unchanged.
    *Note (2027-01-01, 009, phase 4): Home is now My Day and this sentence is gone, also from `ja.json`. The welcome by
    name stays.*
  - **(d) The 001 and 002 table cells**: the `data-label` of each cell is the same as its column
    heading. Users table: **Type, Status and the Edit cell get `cell-nowrap`**, so
    "Administrator" never breaks in the middle; the Edit cell's label is **"Actions"** (the
    heading's hidden text). In all 001 and 002 tables **every other cell gets `cell-text`**,
    also phone numbers, because a long one must wrap on a phone card.
  - **(e) `.table-box` gets `position: relative`**. The hidden "Actions" heading of the Users
    table (`.visually-hidden`) and the hidden header row of a phone card table are
    `position: absolute`; without a positioned table box they can sit outside the scrolling box
    and make the whole page scroll sideways at 768 px.
    *Note (2026-12-28, developer, 001 T076): `.board-box` gets `position: relative` too, for the
    same reason: the cards' hidden text for screen readers ("Account: ", "Amount: ", ...) then stays
    inside the box that scrolls.*
  - **Text sizes (T082)**: `.field-hint`, `.form-hint`, `.field-error` and `.badge` are written
    as `14px` (not `0.875rem`, which is about 13 px with the 15 px root font).
  - **Found in T083 (phase 7)**: like `.page-header`, the button rows `.header-actions`,
    `.form-actions` and `.search-box` now wrap at every width (before: only on a phone). Today
    they fit at 768 px with the menu shown (the Opportunity's four buttons need about 390 of
    about 480 px), so nothing changes on screen; with larger browser text they wrap instead of
    widening the page.
- **Order of work**: the new 003 screens are built this way from the start (build steps 2, 4,
  6); the shared phone rules (cards inside a table box, the temporary one-column layout,
  wrapping, smaller page padding, 16 px fields) in step 2; the header in step 6 (with the menu
  button, replacing the temporary layout); the 001 and 002 screens (login, Home, Users
  and the user form, My Password, Accounts and Contacts lists, pages and forms: `data-label`,
  table box, text sizes) are adjusted in **one separate step** (step 7).
- **Alternatives**: a CSS framework or a separate phone version of each page (new library or
  duplicate screens; constitution IV).

## 17. Tests

- **Every acceptance scenario** is mapped in [quickstart.md](./quickstart.md) to a pytest test
  or a numbered manual browser check, including the 375 / 768 / 1280 px checks.
- **Every new endpoint (23–34) is added to `PROTECTED_ENDPOINTS`** in
  `backend/tests/test_access_rules.py`, in the same phase as the endpoint itself (002 rule: a
  path that does not exist yet answers 404, not 401). `test_every_api_route_is_listed` catches a
  missing one.
- **The permission spy test** in `backend/tests/test_record_permissions.py` keeps **one case per
  endpoint**, each making its own records and request, so each passes when run alone. Its
  request builders get a third argument (`make_opportunity`), and the list check becomes
  `test_endpoint_list_covers_10_to_34`. Endpoints 33 and 34 (choices) join 22 as "login only".
- **Rows are read again through the API or after `db.rollback()`** (§9).
- **Tests never depend on the PC's real date**: every test that checks `is_overdue`,
  `closed_date` or the 30-day window uses the `clock` fixture, or dates counted from
  `clock.today_jst()`. `make_opportunity`'s default expected close date (2027-01-20) becomes
  overdue after that day, so a test that relied on it being in the future would start failing
  then.
- **New fixture** `make_opportunity(owner=None, account=None, **fields)` in `conftest.py`, saving
  values exactly as given (so tests can set `closed_date` and stages directly), like 002's
  fixtures. Tests of the edit rules for closed Opportunities (build step 2) create Won and Lost
  ones with it, before the Won / Lost endpoints exist (step 3).
- **Shared permission test helpers move to `conftest.py`**: the fixtures `spy`, `refuse` and
  `hide`, the `ID_COLUMNS` list and the `REAL_CAN` / `REAL_REQUIRE` / `REAL_VISIBLE_RECORDS`
  references they use are today only in `test_record_permissions.py`. They move unchanged to
  `conftest.py`, and `ID_COLUMNS` gets `"opportunity": Opportunity.id`, so
  `test_opportunity_permissions.py` and `test_accounts.py` (the hidden-Opportunity delete test)
  can use them. The 002 tests keep exactly the same behaviour; they only stop defining the
  helpers themselves. (`test_login.py` has a local function called `spy` inside one test; it
  does not clash with the fixture. `test_owners.py` keeps its own `REAL_CAN`.) The small `me`
  and `headers` fixtures stay in each test file.
- **001 and 002 tests, documents and shared styles that change**:

  | File | Change | Why |
  |---|---|---|
  | `frontend/src/styles.css` (001 / 002 rules) | build step 2: `.app-shell` page column `minmax(0, 1fr)`; on a phone the temporary one-column layout, wrapping `.page-header`, `.header-actions`, `.form-actions`, `.search-box`, a smaller `.app-main` padding and 16 px fields (§16); build step 6: the temporary phone layout replaced by the menu over the page, header row `minmax(var(--header-height), auto)` and wrapping header (no longer a fixed 56 px); build step 7: `.field-hint`, `.form-hint`, `.field-error` (about 13 px) and `.badge` (12 px) raised to at least 14 px | header at 375 px; text at least 14 px (spec FR-038) |
  | `backend/tests/test_access_rules.py` | endpoints 23–34 added to `PROTECTED_ENDPOINTS`; docstring mentions 003 | new endpoints |
  | `backend/tests/test_record_permissions.py` | `ENDPOINT_REQUESTS` gets 23–34 and a `make_opportunity` argument; `test_endpoint_list_covers_10_to_22` → `test_endpoint_list_covers_10_to_34`; `LOGIN_ONLY_ENDPOINTS` = {22, 33, 34}; `spy`, `refuse`, `hide`, `ID_COLUMNS` and the `REAL_*` references moved out to `conftest.py` (same behaviour) | new endpoints; shared helpers |
  | `backend/tests/test_accounts.py` | new tests for the Account delete rule (FR-015): refused with Contacts and Opportunities unchanged, hidden Opportunities, only our foreign key gives 409; the existing delete tests stay (their Accounts have no Opportunities) | new Account delete rule |
  | `backend/tests/test_choices.py` | tests for endpoints 33 and 34 | new endpoints |
  | `backend/tests/conftest.py` | `make_opportunity` fixture; `spy`, `refuse`, `hide`, `ID_COLUMNS` (with `"opportunity"`) and `REAL_*` moved in from `test_record_permissions.py` | new table; shared helpers |
  | `specs/001-foundation/quickstart.md` | M4: one line pointing to 003's sidebar and phone checks | sidebar entry, menu button, phone layout |
  | `specs/002-accounts-contacts/quickstart.md` | M1: replaced by 003's sidebar check; M5: one line about the Account delete rule | sidebar, Account delete rule |
  | `specs/002-accounts-contacts/contracts/api.md` | endpoint 14: dated note "409 `account_has_opportunities` (from 003)" | Account delete rule |
  | `specs/001-foundation/contracts/api.md` | Errors: dated note that 003 adds 409 codes | new error codes |

  001 has no automated frontend tests; its sidebar and layout checks are manual (001 quickstart
  M4), so the sidebar, menu button and phone layout are checked by hand in 003's quickstart.

## 18. Later features: does anything here block them?

- **004 Leads (converting creates an Opportunity)**: not blocked. Conversion needs one
  transaction for the new Account, Contact and Opportunity. The Opportunity checks (fields in
  `schemas/fields.py`, Account visibility, owner) are small helpers that 004 can call; the
  service's `create_opportunity` commits by itself, so 004 may need to split "build and add"
  from "commit". That is a small change in 004, not a table change.
- **009 Activities (linked to an Opportunity; quiet deals use `updated_at`)**: not blocked.
  `updated_at` changes on every save, move, Won, Lost and reopen (TimestampMixin); a move to the
  same stage saves nothing, so it does not wake a quiet deal. 009 decides what happens to an
  Opportunity's Activities when it is deleted (its own foreign key); nothing here assumes it.
- **005 Roles and access (`visible_records` filters by owner; Sales Reps may not delete)**: not
  blocked. Every list and record goes through `visible_records(user, "opportunity", …)`, so an
  owner filter there applies everywhere, including the board, its counts and totals. A refused
  `delete` gives 403 from `require`. The CEO (changes nothing) is refused `edit`, which also
  refuses move, Won, Lost and reopen. The locked read uses `of=Opportunity`, so joins added by
  005 are not locked. The Account delete rule (§10) is enforced by the foreign key, so it stays
  correct when Opportunities are hidden. 004 and 009 links to Accounts get their own foreign
  keys and rules: an `IntegrityError` from them is not mistaken for this one (§10).
- **Demo data script (sets older dates directly)**: not blocked. `closed_date`,
  `expected_close_date`, `created_at` and `updated_at` are plain columns; the timestamps'
  defaults are set in Python only when no value is given, so the script can insert older
  values directly. "Today", overdue and the 30-day window all come from `clock.today_jst()`, so
  dates counted back from the day the script runs are always right.

## 19. Libraries

No new libraries. `datetime`, `decimal`, `re` and `unicodedata` are in the Python standard
library; the native `<dialog>` element, drag and drop, `matchMedia`, `Intl.NumberFormat` and
`Intl.DateTimeFormat` are built into the browser (constitution IV).
