# Research: Accounts and Contacts (002)

Each decision lists what was chosen, why, and what else was considered. Everything not listed
here is reused from 001 unchanged ([001 research.md](../001-foundation/research.md)): the error
format (§6), `get_current_user` and token checks (§2), the central permission module (§7), UTC
storage, Alembic, the test-database guard (§11) and `api.js` 401 handling (§15).

## 1. Permissions: every action and every list through `app/permissions.py`

- **Decision**: routers and services never decide permissions themselves. They call the 001
  functions with the object types `"account"` and `"contact"`:
  - **Open one record** (view, edit, delete): the service loads it with
    `permissions.visible_records(user, type, select(Model).where(Model.id == id))`. No row →
    `404 not_found` (a record the user may not see looks the same as one that does not exist,
    spec FR-016). Then `permissions.require(user, action, type, record)` with `read`, `edit` or
    `delete` → `403 forbidden` if refused.
  - **Create**: `permissions.require(user, "create", type)` before anything is saved.
  - **Every list**: the Accounts list and its search, the Contacts list and its search, an
    Account's Contacts section (`GET /api/contacts?account_id=`), and the Account choice
    (`GET /api/choices/accounts`) call `permissions.require(user, "read", type)` and then pass
    their `select` through `permissions.visible_records(user, type, query)` **before** search,
    sort or the account filter is added. `GET /api/contacts?account_id=` of an Account that
    `visible_records(user, "account", ...)` does not return answers `[]`, exactly like an
    unknown Account (FR-016); that check also gives the Account's name for the answers, so
    the list still makes one `visible_records(..., "account", ...)` call.
  - **Checks on chosen values**: the Account chosen on a Contact must be found by
    `visible_records(user, "account", ...)`. The owner chosen on a record must be found by
    `visible_records(user, "user", ...)` and be active. If not, the request fails with a
    field error (`422`), not a permission error, because the screen only offers valid values.
    *(2026-12-28, 005 build phase 3)* `visible_records(user, "user", ...)` now contains the whole rule for a new
    owner, also "active" and "not a CEO". A user who may not change owners at all (a Sales Rep) gets
    `403` for another owner (005 research §3).
- **Rule for code**: modules use `from app import permissions` and call
  `permissions.can/require/visible_records` through the module, never
  `from app.permissions import ...`. Tests can then replace those functions (monkeypatch) to
  prove that every endpoint asks them (SC-004), and 005 / 006 change only `permissions.py`.
- **No `Account.contacts` collection** on the model: a relationship list would let code read an
  Account's Contacts without going through `visible_records`. Contacts of an Account are always
  read with a query.
- **A Contact's Account when the user may not see it (for 006)**: the Contact response shows
  `account: null` if `visible_records(user, "account", …)` does not return that Account. This
  applies to every Contact answer: the list (one query for the whole list, not one per Contact)
  and the single-Contact answers of create, read and edit (16, 17, 18). In 002 this never
  happens (everything is visible). An edit that does not send `account_id` leaves the
  hidden link unchanged (PATCH changes only the fields sent).
  *(2026-12-28, 005 stop 4b)* This happens since 005, and `account: null` alone does not say it any more: the
  Contact also has `account_hidden`, true when it is linked to an Account the user may not see. The screens then
  show "Account not available" (005 FR-017, FR-018; 005 research §6).
- **Rationale**: spec FR-015 to FR-017, constitution III, 001 FR-022 and SC-007.
- **Alternatives**: a per-router dependency such as `require_record_access` (it would hide the
  rule in a second place); filtering in Python after loading (slow, and easy to forget on one
  list).

## 2. Owner choice: `GET /api/choices/owners`

- **Decision**: a new router `app/routers/choices.py` (prefix `/choices`, every route depends on
  `get_current_user`), with `GET /api/choices/owners`. It returns `[{"id", "full_name"}]` for
  **active** users only, sorted by full name, through
  `permissions.visible_records(user, "user", query)`. No email, user type or other data. It is
  added to `PROTECTED_ENDPOINTS` in `backend/tests/test_access_rules.py`.
- **Why not `/api/users`**: that router is protected for administrators at router level
  (`require_user_admin`), and its User object includes the email. Standard users need the names
  to hand a record over.
- **No `require(...)` call** on this list: choosing an owner is part of editing a record, and
  the save itself calls `require(user, "edit", type, record)`. Profiles (005) may later decide
  that not everyone may read user names; that change goes into `visible_records(…, "user", …)`.
- **Alternatives**: `GET /api/users?active=true` with a lighter shape for non-admins (one
  endpoint with two behaviours, harder to test); sending owner names inside every record only
  (not enough to fill a drop-down).
- *(2026-12-28, 005 build phase 3)* The list has only the users whom the asking user may choose, by the same rule
  that checks the save (005 research §7).

## 3. Account choice on a Contact: `GET /api/choices/accounts`

- **Decision**: `GET /api/choices/accounts` in the same `choices.py` returns `[{"id", "name"}]`
  of the Accounts the user may see (`require(user, "read", "account")` + `visible_records`),
  sorted by name. The Contact form uses it for its Account drop-down. On save, the service
  checks the chosen `account_id` again through `visible_records`; an unknown or hidden Account
  gives `422` with field `account_id`: "Choose an Account from the list." (spec US2-6).
- **Size**: a few thousand Accounts at most (spec Assumptions), so a plain drop-down with all of
  them is fine. A type-to-search picker is future work.
- **Alternatives**: reusing `GET /api/accounts` (sends every field of every Account just to
  fill a drop-down).

## 4. Industry list: `GET /api/choices/industries`

- **Decision**: the fixed list (spec FR-022) lives once, in the backend (`app/models/account.py`,
  `INDUSTRIES`), and is served by `GET /api/choices/industries` as a list of strings, in the
  spec's order. The Account form fills its drop-down from it. The backend refuses any other
  value: "Choose an industry from the list."
- **Rationale**: one source of truth; the frontend cannot drift from the backend.
- **Alternatives**: a copy of the list in the frontend (two lists to keep the same); a database
  table (needs an editor, which is out of scope).

## 5. Deleting an Account: Contacts keep living, with `account_id = NULL`

- **Decision**: the foreign key `contacts.account_id → accounts.id` is declared
  **`ON DELETE SET NULL`** in migration 0002 and in the model
  (`ForeignKey("accounts.id", ondelete="SET NULL")`; the model must say it too, because the
  tests build their tables with `Base.metadata.create_all`). The service deletes the Account
  with one `DELETE`, and MySQL clears `account_id` on its Contacts **in the same statement and
  transaction**. There is no `Account.contacts` collection (§1), so SQLAlchemy has nothing to
  load or update itself, and the many-to-one `Contact.account` relationship needs no
  `passive_deletes` setting (that setting belongs on the one-to-many side, which does not
  exist here).
- **Stale objects in tests**: Contacts already loaded in a test's session still hold the old
  `account_id` after the delete, because the database changed them, not the ORM. Tests that
  check Contacts after an Account is deleted read them through the API, or call
  `db.rollback()` first. `db.expire_all()` alone is not enough: under MySQL's REPEATABLE READ
  the test session keeps reading the snapshot taken when its transaction started, so changes
  saved by the API's own session stay invisible until that transaction ends.
- **Why in the database, not in the service**:
  - it is atomic with the delete: a Contact linked to the Account by another user at the same
    moment is still cleared, and the delete can never fail with a foreign-key error;
  - it also clears Contacts the deleting user may not see (spec Edge Cases, for 006), without
    the service having to look past `visible_records`;
  - it is one rule, in one place, and needs no extra code.
- **Trade-off accepted**: the Contacts' `updated_at` does not change when they lose their
  Account (the database changes them, not the ORM). Audit history is out of scope.
- **The count in the confirmation**: the Account page already loads its Contacts section
  through `GET /api/contacts?account_id={id}`, which is limited by `visible_records`. The
  confirmation uses the length of that list, so it counts **only Contacts the user may see**
  (spec FR-004). No separate count endpoint.
- **Alternatives**: an `UPDATE contacts SET account_id = NULL` in the service before the delete
  (also works and would update `updated_at`, but a Contact linked at the same moment could make
  the delete fail with a foreign-key error, and the service would have to bypass
  `visible_records` to reach hidden Contacts); deleting the Contacts too (rejected in clarify).

## 6. Search: "contains", any case, with escaped wildcards

- **Decision**: one helper, `app/services/search.py` → `name_contains(columns, text)`. The text
  is trimmed; empty means no filter. Otherwise it uses SQLAlchemy's
  `column.icontains(text, autoescape=True)` (SQL `lower(col) LIKE lower(:param) ESCAPE '/'`).
  `autoescape=True` escapes `%`, `_` and the escape character `/` in the user's text, so
  "100%" finds names containing "100%" and "a_b" does not match "axb". The value is always a
  bound parameter; no SQL is built from strings.
  - Accounts: `name`.
  - Contacts: `first_name`, `last_name`, or the full name
    `concat(coalesce(first_name, ''), ' ', last_name)` (built with `func.concat` /
    `func.coalesce`), joined with `or_`.
- **Sort**: Accounts `ORDER BY name, id`; Contacts `ORDER BY last_name, first_name, id`. The
  database collation (`utf8mb4_0900_ai_ci`) already ignores case; `id` keeps equal names in
  creation order (spec Edge Cases). MySQL sorts a missing first name first among equal last
  names, which matches "sorted by its last name only".
- **Rationale**: spec FR-013; at a few thousand rows a full scan with `lower()` answers well
  under SC-002's 2 seconds.
- **Alternatives**: MySQL full-text search (word-based, does not do "contains"); searching in the
  browser (would need every row sent first).

## 7. Field rules (spec FR-022)

- **Decision**: one module, `app/schemas/fields.py`, holds the shared checks used by the Account
  and Contact request models (Pydantic `field_validator`s, as in 001's `schemas/user.py`). Each
  raises `ValueError` with the message from the spec, which 001's handler shows next to the field.
  Order for every text field: (1) for email, website, phone and postal code only,
  `unicodedata.normalize("NFKC", value)`, so full-width letters, digits, symbols and the
  full-width space become half-width; (2) trim; (3) empty → `None` (stored as NULL; refused for
  the required `name` / `last_name`); (4) format check; (5) length check on the final value.
- **NFKC only on those four fields**: names, address and description are kept exactly as typed
  (NFKC would, for example, turn half-width katakana into full-width, changing what the user
  typed).
- **Email**: `email_validator.validate_email(value, check_deliverability=False)` (already used in
  001). Stored as typed (after NFKC and trim); not lower-cased, because Contact emails do not
  need to be unique. Max 254. For email only, the length is checked before the format,
  because `email_validator` refuses addresses over 254 characters with its own message, which
  would hide "Email must be at most 254 characters."
- **Phone**: only `0-9`, space and `+ - ( )` (`^[0-9 +\-()]+$`). Max 40.
- **Postal code**: only ASCII letters, digits, space and hyphen (`^[A-Za-z0-9 \-]+$`). Max 20.
  "〒" is refused, so users type only the number.
- **Dashes in phone and postal code**: NFKC turns the full-width hyphen "－" (U+FF0D) into "-",
  but leaves other dash characters that Japanese input often produces. So, for phone and postal
  code only, right after NFKC (step 1), these are also replaced with "-": the katakana long-vowel
  mark "ー" (U+30FC), the minus sign "−" (U+2212), and U+2010 to U+2015 (hyphen, non-breaking
  hyphen, figure dash, en dash, em dash, horizontal bar). The converted value is what is checked,
  saved and shown. Email and website are not changed this way (a dash there is part of the text).
- **Industry**: one of `INDUSTRIES` (§4) or empty.
- **Lengths**: name, street, website 255; first name, last name, job title, city,
  prefecture/state, country 100; email 254; phone 40; postal code 20; description 4,000.
  Counted with Python `len()` (Unicode characters, so a Japanese character counts as 1), which
  matches MySQL `VARCHAR(n)` in utf8mb4.
- **Alternatives**: checks in the services (would spread the rules over two files); a
  conversion library such as `jaconv` (NFKC from the standard library is enough; constitution
  IV).

## 8. Website

- **Decision** (after NFKC and trim, in `fields.py`):
  A scheme is looked for **only at the very start** of the value.
  1. If the value starts with a scheme followed by `://` (`^[A-Za-z][A-Za-z0-9+.\-]*://`):
     that scheme, in any case, must be `http` or `https`; otherwise refused.
  2. Otherwise, if it starts with a scheme followed by `:` and not a digit
     (`^[A-Za-z][A-Za-z0-9+.\-]*:(?!\d)`), it is refused. This catches `javascript:`, `data:`,
     `mailto:` and `vbscript:`, while `example.com:8080/page` is still accepted as an address
     with a port.
  3. Otherwise `https://` is added in front. A `://` later in the value does not count as the
     scheme: `example.com/go?to=http://x` becomes `https://example.com/go?to=http://x`.
  4. The result must have a host (`urllib.parse.urlsplit(value).netloc` not empty) and no
     spaces; otherwise refused.
  5. The length (max 255) is checked on the final value, with `https://` added.
  Message for every refusal: "Enter a web address starting with http:// or https://."
- **On screen**: the website is shown as a link (`target="_blank" rel="noopener noreferrer"`).
  Because only `http`/`https` values can be stored, the link can never run script.
- **Rationale**: spec FR-022 and Edge Cases; a stored `javascript:` link would be a script
  injection risk (XSS).

## 9. Owner on create and on change

- **Decision**: the create request models have **no** `owner_id` field. Pydantic ignores
  unknown fields, so an owner sent with a create request is ignored and the service sets
  `owner_id = current user` (spec FR-014, US6-1). The update models accept `owner_id`; when it
  is sent, the service checks it as in §1 (active, found through `visible_records(…, "user",
  …)`) or answers `422` with field `owner_id`: "Choose an active user as owner." When it is not
  sent, the owner is not touched, so a record whose owner was later deactivated can still be
  saved (spec Edge Cases). Changing an Account's owner does not change its Contacts' owners.
- **What the edit forms send for owner and Account**: the Account and Contact edit forms send
  `owner_id` only when the user picked a different owner, so saving other fields never
  re-checks, and never changes, the owner (spec US6-2, US6-7). The Contact edit form sends
  `account_id`:
  - when the user picked a different Account (its id) or removed it (`null` for "No Account");
  - also when the user left it unchanged and it is not empty (the Contact's current, visible
    Account). So if that Account was deleted in the meantime, the save is refused with
    "Choose an Account from the list." next to the Account field (spec Edge Cases, US2-6)
    instead of quietly saving the Contact without an Account;
  - **nothing** only when the Contact had no visible Account and the user left "No Account".
    A link to an Account the user may not see (shown as `account: null`, §1) is then kept.
  Other fields are sent as usual.
  *(2026-12-28, 005 stop 4b)* **The last point is changed**: a hidden Account is now its own entry, "Account not
  available", chosen when the form opens. While it is chosen, `account_id` is not sent and the link stays.
  "No Account" chosen instead sends `null` and removes the link. Nothing is also sent when the Contact had no
  Account and "No Account" was left. The first two points stay; an Account that became hidden while the form was
  open is refused like a deleted one.
- **Account deleted between the check and the save**: the service checks a sent `account_id`
  through `visible_records` and then commits. If the Account is deleted in between, the
  foreign key makes the commit fail with `IntegrityError`; when an `account_id` was set in that
  request, the service rolls back and answers the same `422` field `account_id` "Choose an
  Account from the list." Any other `IntegrityError` is raised unchanged (`500`).
- **Current owner not in the list**: the owner choice (`GET /api/choices/owners`) lists active
  users only. If the record's current owner is not in it (deactivated), the edit form still
  shows the current owner as the selected option, labelled "<full name> (inactive)", taken from
  the record's `owner` object. The drop-down therefore never falls back to its first entry, and
  saving other fields never changes the owner silently (spec US6-7, Edge Cases). Choosing that
  entry again counts as "not changed", so nothing is sent.
- **Rationale**: spec clarification Q2. Who may change the owner is just "who may edit", decided
  by `permissions.require(user, "edit", …)`, so 005 / 006 can make it stricter in one place.
- *(2026-12-28, 005 build phase 3)* **What changed**: (1) changing the owner needs its own right, `change_owner`,
  else `403`; (2) the new owner must be in the choice of the user, and every refused one gets "Choose an
  owner from the list."; (3) the present owner sent again counts as "not changed" and is not checked, also
  when inactive; (4) both forms use `OwnerSelect.jsx`: the owner is text for a user who may not change it,
  and "(inactive)" comes from `owner.is_active`, no longer from "not in the list" (005 research §7).

## 10. Times in Japan time

- **Decision**: the API keeps sending UTC with a `Z`, using 001's `ApiDateTime` serializer
  (imported from `app/schemas/user.py`). The frontend gets one helper, `src/dates.js`, with
  `formatDateTime(iso)` built on
  `new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Tokyo', dateStyle: 'medium', timeStyle: 'short' })`
  plus the suffix " JST" (for example "21 Dec 2026, 18:00 JST"). Every created / last-changed
  time is shown through it, whatever the computer's own time zone.
- **Rationale**: PROJECT_CONTEXT §5 (Times) and the spec's Assumptions. `Intl` is built into the
  browser, so no date library is needed.

## 11. API shape

- **Decision**: same style as 001's users: `GET` list, `POST` (201), `GET /{id}`, `PATCH /{id}`
  (only the fields sent change; optional fields can be cleared with `null` or `""`; required
  fields and `owner_id` cannot be `null`), and `DELETE /{id}` (204), which is new in this
  feature. Records carry `owner: {id, full_name}` and Contacts carry `account: {id, name} | null`,
  so the screens need no extra calls. Full list in [contracts/api.md](./contracts/api.md).
- **No new error codes**: everything maps onto 001's codes (`validation_error`, `not_found`,
  `forbidden`, `not_authenticated`, `session_*`, `internal_error`).
- **Paging**: none (spec Assumptions).

## 12. Migration 0002

- **Decision**: `backend/alembic/versions/0002_accounts_and_contacts.py`, `down_revision =
  "0001"`, creating `accounts` and then `contacts`, with the indexes in
  [data-model.md](./data-model.md) and the same `UTC_DATETIME` type as 0001. The downgrade drops
  `contacts` and then `accounts`. The tests keep building tables from the models
  (`Base.metadata.create_all`), so the developer checks the migration by running
  `uv run alembic upgrade head` on the real database (quickstart).

## 13. Frontend

- **Decision**: reuse 001's `api.js` (adding an `api.del` helper for `DELETE`), `RequireLogin`,
  `Layout`, `Sidebar`, `FieldError` and the CSS classes (`page-header`, `data-table`, `alert`,
  `btn`). Add "Accounts" and "Contacts" to `nav.js` after "Home"; `NavLink` already marks
  `/accounts/...` pages as the current section (spec US7-3). Delete confirmation uses the
  browser's `window.confirm` with our own text. One `SearchBox` component is shared by both
  lists. No new npm packages.
- **Owner and Account on the edit forms**: as in §9, the edit forms send `owner_id` only when
  the user changed it, and the owner drop-down keeps showing a deactivated current owner as
  "<full name> (inactive)". The Contact edit form sends `account_id` when the user changed it
  (`null` for "No Account") and also when it is unchanged and not empty, so a save with an
  Account deleted in the meantime is refused (spec Edge Cases, US2-6). It sends nothing only
  when the Contact had no visible Account and "No Account" was left, so a link to an Account
  the user may not see (shown as `account: null`, §1, from 006) is kept when other fields are
  saved. *(2026-12-28, 005 stop 4b)* Such a link is now kept by the entry "Account not available"; "No
  Account" removes it (§9).
- **Back to the Account page after deleting a Contact** (spec US5-1): the Account's Contacts
  section opens a Contact with router state `{ fromAccountId }`, and the Contact page's delete
  uses it. Accepted rare path: after Account → Contact → Edit → Save → Delete, the user lands on
  the Contacts list, because the router state is not carried through the edit form.
- **001 sidebar checks**: 001 has no automated frontend tests; its sidebar check is manual check
  M4 in `specs/001-foundation/quickstart.md`. This feature's tasks add one line to that M4,
  pointing to 002's quickstart check, which replaces the sidebar part of M4 (Home, Accounts,
  Contacts, [Users], My Password) (spec SC-007). All 001 pytest tests must still pass.

## 14. Libraries

No new libraries. `unicodedata`, `urllib.parse` and `re` are in the Python standard library;
`Intl.DateTimeFormat` is built into the browser (constitution IV).
