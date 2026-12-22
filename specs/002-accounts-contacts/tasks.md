---

description: "Task list for 002 Accounts and Contacts"
---

# Tasks: Accounts and Contacts

**Input**: Design documents from `specs/002-accounts-contacts/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md, quickstart.md

**Tests**: required. The constitution (principle V) says every acceptance scenario needs a pytest
test or a manual browser check. The coverage table at the end maps every scenario and every
FR-022 rule to a task.

**Organization**: five phases, each a chunk of work (about 4 hours 15 minutes, Dec 22; if phase 4
or 5 is not finished, it is done first on Dec 23, before 003 starts). Every
phase ends with a working app: run the listed pytest files and manual checks, then commit (only
when the developer says so). Phases 2 to 4 combine user stories that belong together.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: the user story from spec.md (US1 to US7)
- Paths are from the repository root: `backend/app/`, `backend/tests/`, `frontend/src/`

## Rules for every task

- Permissions: import with `from app import permissions` and call `permissions.can`,
  `permissions.require` and `permissions.visible_records` through the module, never
  `from app.permissions import ...` (research.md §1). No permission rule outside
  `backend/app/permissions.py`, which does not change in this feature.
- Every list query goes through `permissions.visible_records` **before** search, sort or the
  `account_id` filter is added. Opening one record: `visible_records` → no row = 404 `not_found`,
  then `require(...)` → 403 `forbidden`. Order of checks: contracts/api.md "Order of checks".
- Every new endpoint is added to `PROTECTED_ENDPOINTS` in `backend/tests/test_access_rules.py`
  in the same phase; the route check from T011 fails otherwise.
- SQLAlchemy only; no SQL built from strings.
- Tests that check data after an API call (for example Contacts after an Account is deleted)
  read it **through the API**, or call `db.rollback()` first. MySQL REPEATABLE READ: the test
  session keeps its old snapshot until its transaction ends, so `db.expire_all()` alone is not
  enough (and the database clears `account_id`, not the ORM; research.md §5).
- PowerShell 5.1: one command per line, no `&&`.

---

## Phase 1: Setup and Foundational (about 50 min)

**Purpose**: tables, shared field rules, search helper, choice lists, test fixtures and the
route check. After this phase the app still works exactly as in 001, plus three
`/api/choices/...` endpoints.

### Models and migration

- [X] T001 [P] Create `backend/app/models/account.py`: `INDUSTRIES` (tuple, in the spec's order, data-model.md "INDUSTRIES") and `Account(OwnedMixin, TimestampMixin, Base)`, table `accounts`, with the columns of data-model.md `accounts.id`, `accounts.name` (indexed), `accounts.industry`, `accounts.phone`, `accounts.website`, `accounts.street`, `accounts.city`, `accounts.prefecture_state`, `accounts.postal_code`, `accounts.country`, `accounts.description` (Text), and `accounts.created_at` / `accounts.updated_at` (from `TimestampMixin`); relationship `owner` (many-to-one to `User`). **No** `contacts` collection (research.md §1)
- [X] T002 [P] Create `backend/app/models/contact.py`: `Contact(OwnedMixin, TimestampMixin, Base)`, table `contacts`, with data-model.md `contacts.id`, `contacts.created_at` / `contacts.updated_at` (from `TimestampMixin`), `contacts.first_name`, `contacts.last_name`, `contacts.email`, `contacts.phone`, `contacts.job_title`, `contacts.account_id` declared as `ForeignKey("accounts.id", ondelete="SET NULL")`, nullable, indexed (the model must say `ondelete` because the tests use `create_all`); composite index `ix_contacts_last_name_first_name` on (`last_name`, `first_name`); relationships `account` (many-to-one, **no** `passive_deletes`) and `owner` (many-to-one to `User`) (data-model.md "Model relationships", research.md §5)
- [X] T003 Export `Account`, `Contact` and `INDUSTRIES` from `backend/app/models/__init__.py` so `Base.metadata` and Alembic see the new tables (depends on T001, T002)
- [X] T004 Create `backend/alembic/versions/0002_accounts_and_contacts.py` (`revision = "0002"`, `down_revision = "0001"`): create `accounts` then `contacts` with the same columns, types (`UTC_DATETIME` as in 0001), indexes and constraint names as the models (naming convention in `backend/app/models/base.py`), and the FK `contacts.account_id → accounts.id ON DELETE SET NULL`; downgrade drops `contacts` then `accounts` (research.md §12)

### Shared rules and helpers

- [X] T005 [P] Create `backend/app/schemas/fields.py`: shared field checks used by Pydantic `field_validator`s, each raising `ValueError` with the spec message (data-model.md "Messages"). Order per field (research.md §7): (1) NFKC only for `accounts.website`, `contacts.email`, `accounts.phone` / `contacts.phone`, `accounts.postal_code`; (1b) for phone and postal code only, replace U+30FC, U+2212 and U+2010–U+2015 with "-"; (2) trim; (3) empty → `None` (required `accounts.name` / `contacts.last_name` → "Account name is required." / "Last name is required."); (4) format check; (5) length check on the final value with the field label ("<Label> must be at most N characters.", labels in data-model.md). Format rules: `accounts.industry` in `INDUSTRIES` (research.md §4); `contacts.email` with `email_validator.validate_email(..., check_deliverability=False)`, stored as typed; `accounts.website` exactly as research.md §8 (scheme looked for only at the very start; `^[A-Za-z][A-Za-z0-9+.\-]*://` scheme must be http/https in any case; `^[A-Za-z][A-Za-z0-9+.\-]*:(?!\d)` refused; else `https://` added; host required, no spaces; length 255 after adding); phone `^[0-9 +\-()]+$`; postal code `^[A-Za-z0-9 \-]+$`. Lengths for every field from data-model.md `accounts.*` and `contacts.*`
- [X] T006 [P] Create `backend/app/schemas/choices.py`: `OwnerChoice {id, full_name}` (also used as the `owner` object inside Account and Contact responses) and `AccountChoice {id, name}` (also used as a Contact's `account` object) (contracts/api.md "Objects")
- [X] T007 [P] Create `backend/app/services/search.py`: `name_contains(columns_or_expressions, text)` → `None` when the trimmed text is empty, otherwise `or_(*(c.icontains(text, autoescape=True) ...))` (research.md §6)
- [X] T008 Create `backend/app/routers/choices.py` (prefix `/choices`, every route depends on `get_current_user`) with endpoint 20 `GET /api/choices/accounts` (`require(user, "read", "account")` + `visible_records`, `[{id, name}]` sorted by `name, id`), 21 `GET /api/choices/owners` (`visible_records(user, "user", ...)`, active users only, `[{id, full_name}]` sorted by full name, no email; no `require` call, research.md §2) and 22 `GET /api/choices/industries` (`list(INDUSTRIES)`; logged in only, no permission function, as contracts/api.md says); register it in `backend/app/main.py` (depends on T003, T006)

### Test setup

- [X] T009 Add fixtures `make_account(owner=None, **fields)` and `make_contact(owner=None, account=None, **fields)` to `backend/tests/conftest.py` (owner defaults to a new `make_user()`; values saved as given, without the field rules), and a `bulk_insert(model, rows)` helper fixture that inserts many rows in **one** `db.execute(insert(Model), rows)` + commit (used by the SC-002 timing test)
- [X] T010 Add endpoints 20, 21, 22 (`GET /api/choices/accounts`, `/owners`, `/industries`) to `PROTECTED_ENDPOINTS` in `backend/tests/test_access_rules.py`, and update its docstring: 002 adds its endpoints phase by phase (a path that does not exist yet answers 404, not 401)
- [X] T011 Add a route check to `backend/tests/test_access_rules.py`: walk `app.routes` and, for every `/api/...` route and method other than `POST /api/auth/login` and `GET /api/health`, require at least one `PROTECTED_ENDPOINTS` entry with the same method whose path matches the route's `path_regex` (entries use real ids such as `/api/users/1`, routes use templates such as `/api/users/{user_id}`). The test fails as soon as a later phase adds an endpoint without listing it (SC-003 "checked against the full list") (same file as T010: run after it)

### Tests for this phase

- [X] T012 [P] Write `backend/tests/test_field_rules.py` (unit tests on `app/schemas/fields.py`, no HTTP): one test per FR-022 rule: every maximum length with its label message (at the limit accepted, one over refused, a Japanese character counts as 1); trim and empty → `None`; required name / last name (empty and only spaces); industry in the list accepted, "Other" accepted, an unknown value refused with "Choose an industry from the list."; full-width email / website / phone / postal code converted (`０３－１２３４－５６７８` → `03-1234-5678`, `ｉｎｆｏ＠ｅｘａｍｐｌｅ．ｃｏｍ` → `info@example.com`); dashes `ー`, `−`, `‐`, `–`, `—`, `―` in phone and postal code → "-"; names and description **not** NFKC-converted (half-width katakana kept); email valid / invalid; website: `example.com` → `https://example.com`, `HTTP://Example.com` accepted, `ftp://x`, `javascript:alert(1)`, `mailto:a@b.c`, `data:text/html,x` refused, `example.com:8080/page` accepted with `https://` added, `example.com/go?to=http://x` → `https://example.com/go?to=http://x`, value with a space refused, `https://` with no host refused, length checked after adding `https://` (252 characters without a scheme → refused); phone with letters (`ext. 12`) refused; postal code with `〒` refused (FR-022, spec Edge Cases)
- [X] T013 [P] Write the helper part of `backend/tests/test_search.py`: `name_contains` with an empty or spaces-only text returns `None`; with `make_account`, "100%" matches only names containing "100%", "a_b" does not match "axb", "/" matched literally; case is ignored (research.md §6)
- [X] T014 [P] Write `backend/tests/test_choices.py`: owners lists only active users, sorted by full name, each item exactly `{id, full_name}` (no email), also for a standard user; accounts returns `{id, name}` sorted by name (case ignored, equal names by id); industries returns the 10 values in the spec's order (FR-012, US6-8 list part, FR-022 industry list)

**End of phase 1: run and check**

```powershell
cd backend
uv run alembic upgrade head
uv run alembic current
uv run pytest tests/test_field_rules.py tests/test_search.py tests/test_choices.py tests/test_access_rules.py
uv run pytest
```

Expected: `alembic current` shows `0002 (head)`; all 001 tests and the new tests pass, including
the route check. Manual: no new screens yet; log in and check the 001 app still works (001
quickstart M1). Commit point.

---

## Phase 2: User Story 1 + User Story 6 — Accounts with owners, and the "Accounts" sidebar entry (Priority: P1) 🎯 MVP (about 75 min)

**Goal**: create, view, edit and list Accounts; owner = creator, changeable to an active user;
every action and list goes through the central permission check; "Accounts" in the sidebar.

**Independent Test**: click "Accounts" in the sidebar, create an Account with a name only and one
with every field, edit one, change its owner; "Accounts" stays marked on every `/accounts/...`
page.

### Tests for this phase

- [X] T015 [P] [US1] Write `backend/tests/test_accounts.py` (create, read, edit, list): name only → 201, `owner` = caller (US1-1); every field saved and returned (US1-2); empty, spaces-only and `null` name → 422 `validation_error`, field `name` "Account name is required.", nothing saved, on create and on PATCH; name missing on create → "This field is required." (US1-3, data-model.md "Messages"); list sorted by name ignoring case, equal names in creation order, each item has name, industry, phone, city and owner (US1-4); PATCH changes only the fields sent, optional fields cleared with `null` or `""`, owner unchanged (US1-5); GET returns every field, `owner.full_name`, `created_at` / `updated_at` in UTC with `Z` (US1-6); API field errors use the field key (`website`, `phone`, `postal_code`, `industry`, `street` length "Street must be at most 255 characters."); full-width phone returned converted; unknown id → 404 `not_found` for GET and PATCH
- [X] T016 [P] [US6] Write `backend/tests/test_owners.py` (Accounts part): `owner_id` in a create body is ignored, owner = caller (US6-1, SC-005); PATCH `owner_id` of another active user → saved and returned (US6-2); PATCH without `owner_id` keeps the owner (US6-2); owner deactivated after creation → GET still shows the full name, PATCH of `phone` succeeds and the owner stays the same (US6-7, spec Edge Cases); `owner_id` of an inactive or unknown user → 422 field `owner_id` "Choose an active user as owner.", nothing changed (US6-8); `owner_id: null` → 422 field `owner_id` "This field cannot be empty." (contracts/api.md, data-model.md "Messages"); with `permissions.can` monkeypatched to refuse `edit` on `"account"`, PATCH with `owner_id` → 403 "You do not have permission to do this." and the owner is unchanged (US6-9)
- [X] T017 [P] [US6] Write `backend/tests/test_record_permissions.py` (Accounts and choices part). A `spy` fixture monkeypatches the **module functions** `permissions.can`, `permissions.require` and `permissions.visible_records` with wrappers that call the real function and record `(function, action, object_type)`; a `refuse(object_type, action=None)` helper patches `permissions.can` to return False (so `require` refuses too); a `hide(object_type, ids=None)` helper patches `visible_records` to add `where(false())` (or exclude the given ids) for that type. Tests: (a) unpatched, an active user may do everything and sees all records (US6-3, FR-017); (b) per endpoint 10, 11, 12, 13, 20, 21, 22 the calls listed in contracts/api.md "Permission check" are all present among the recorded calls (extra `visible_records` calls are allowed, see the note under the contract's endpoints table) (10: `require(read, account)` + `visible_records(account)`; 11: `require(create, account)`; 12/13: `visible_records(account)` then `require(read/edit, account, record)`; 20: `require(read, account)` + `visible_records(account)`; 21: `visible_records(user)`; 22: login only, no permission function, as the contract says) (SC-004); (c) refusing `"account"` → 10, 11, 12, 13, 20 answer 403 `forbidden` with the standard body and the database is unchanged (US6-4); (d) hiding Accounts → list and choices/accounts leave them out, GET / PATCH of a hidden id → 404 `not_found` (US6-5, FR-016); (e) hiding a user → not in choices/owners, and PATCH `owner_id` to that user → 422 `owner_id`

### Implementation for this phase

- [X] T018 [US1] Create `backend/app/schemas/account.py`: `AccountCreate` (fields of data-model.md `accounts.*` except `owner_id`; unknown fields such as `owner_id` ignored), `AccountUpdate` (same fields all optional, plus `owner_id`; `owner_id: null` → "This field cannot be empty." as in 001's `schemas/user.py`; `name: null` → "Account name is required.", on create and edit, data-model.md "Messages"), validators from `schemas/fields.py`; `AccountOut` with `owner: OwnerChoice` and 001's API time format for `created_at` / `updated_at` (research.md §10) (depends on T005, T006)
- [X] T019 [P] [US6] Create `backend/app/services/owners.py`: `check_new_owner(db, user, owner_id)` finds the chosen user through `permissions.visible_records(user, "user", select(User).where(User.id == owner_id))` and requires `is_active`; otherwise raises 422 `validation_error` with field `owner_id` "Choose an active user as owner." Shared by Accounts and Contacts now and by 003 / 004 later (research.md §1, §9; data-model.md `accounts.owner_id`, `contacts.owner_id`)
- [X] T020 [US1] Create `backend/app/services/account_service.py`: `list_accounts(db, user)` (`require(read)`, `visible_records(user, "account", select(Account))`, then `ORDER BY name, id`); `get_account(db, user, id, action)` (visible or 404, then `require(action, "account", record)`); `create_account(db, user, data)` (`require(create)`, `owner_id = user.id`); `update_account(db, user, id, data)` (get with `edit`, apply only the fields sent; when `owner_id` is sent, `owners.check_new_owner`). Load `owner` with the record (no extra query per row in the list) (depends on T018, T019)
- [X] T021 [US1] Create `backend/app/routers/accounts.py` with endpoints 10 `GET /api/accounts`, 11 `POST` (201), 12 `GET /{id}`, 13 `PATCH /{id}`, all depending on `get_current_user`; register in `backend/app/main.py` (depends on T020)
- [X] T022 [US6] Add endpoints 10–13 to `PROTECTED_ENDPOINTS` in `backend/tests/test_access_rules.py`, plus one test: a deactivated user's token on `GET /api/accounts` is refused exactly as in 001 (US6-6, SC-003)
- [X] T023 [P] [US1] Create `frontend/src/dates.js`: `formatDateTime(iso)` with `Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Tokyo', dateStyle: 'medium', timeStyle: 'short' })` + " JST" (research.md §10)
- [X] T024 [P] [US1] Create `frontend/src/pages/AccountsPage.jsx` (`/accounts`): page header with "New Account", `data-table` with name (link to the Account page), industry, phone, city, owner; empty-list message (US1-4, FR-005)
- [X] T025 [P] [US1] Create `frontend/src/pages/AccountDetailPage.jsx` (`/accounts/:id`): every field (website as a link with `target="_blank" rel="noopener noreferrer"`), owner's full name, created / last changed via `formatDateTime`, "Edit" button; on 404 show "The requested item was not found." inside the layout with a link back to the list (US1-6, FR-002, spec Edge Cases). Contacts section and Delete come in later phases
- [X] T026 [US1] [US6] Create `frontend/src/pages/AccountFormPage.jsx` (`/accounts/new`, `/accounts/:id/edit`): all fields of FR-001, industry drop-down filled from `GET /api/choices/industries` (plus empty), field errors with `FieldError` next to each field, "Cancel" returns without saving (US1-7), after save go to the Account page. On edit only: owner drop-down from `GET /api/choices/owners`; send `owner_id` **only when the user picked a different owner**; if the current owner is not in the list, show the current owner (from the record's `owner`) as the selected option labelled "<full name> (inactive)" (research.md §9, §13; US6-2, US6-7, US6-8)
- [X] T027 [US1] Add the four Account routes to `frontend/src/App.jsx` (inside `RequireLogin` and `Layout`, as 001's pages) and detail-page styles (label / value grid) to `frontend/src/styles.css`
- [X] T028 [US7] Add `{ label: 'Accounts', path: '/accounts', adminOnly: false }` right after "Home" in `frontend/src/nav.js`, and check `frontend/src/components/Sidebar.jsx`: its `NavLink` must mark "Accounts" as current on every `/accounts/...` page (only "Home" uses `end`); change it only if it does not (US7-1, US7-2, US7-3 for Accounts; FR-020)

**End of phase 2: run and check**

```powershell
cd backend
uv run pytest tests/test_accounts.py tests/test_owners.py tests/test_record_permissions.py tests/test_access_rules.py
uv run pytest
cd ..\frontend
npm run build
```

Manual: **M2** without the search, **M6** (including the deactivated-owner step), **M7**, and the
Accounts part of **M1** (the sidebar shows Home, Accounts, [Users], My Password; "Accounts" is
marked on `/accounts`, `/accounts/new`, `/accounts/:id` and its edit page). Commit point.

---

## Phase 3: User Story 2 + User Story 3 — Contacts, the Account's Contacts section, and the "Contacts" sidebar entry (Priority: P1 / P2) (about 65 min)

**Goal**: create, view, edit and list Contacts, linked to at most one Account; an Account's page
lists its Contacts and offers "New Contact" with the Account already chosen; "Contacts" in the
sidebar.

**Independent Test**: click "Contacts" in the sidebar, create a Contact with a last name only and
one linked to an Account; open an Account and add a Contact from its page; "Contacts" stays marked
on every `/contacts/...` page.

### Tests for this phase

- [X] T029 [P] [US2] Write `backend/tests/test_contacts.py` (create, read, edit, list, Account link): last name only → 201, `account: null`, owner = caller (US2-1); every field with an `account_id` → `account: {id, name}` (US2-2); empty, spaces-only and `null` last name → 422 field `last_name` "Last name is required." on create and PATCH; last name missing on create → "This field is required." (US2-3, data-model.md "Messages"); list sorted by last name then first name ignoring case, a Contact without a first name sorted by last name only, equal names in creation order, items have full name parts, account, job title, email, phone, owner (US2-4); PATCH `account_id` to another Account and to `null` → the Contact appears only in the new Account's `?account_id=` list, or in none; PATCH without `account_id` keeps the Account (US2-5); `account_id` of an unknown or deleted Account → 422 field `account_id` "Choose an Account from the list.", nothing saved, on create and PATCH (US2-6, spec Edge Cases); GET shows every field, account, owner and times (FR-007); unknown id → 404; API field errors for `email` and `phone`
- [X] T030 [US3] Extend `backend/tests/test_contacts.py` with the `account_id` filter: `GET /api/contacts?account_id=X` returns only that Account's Contacts, sorted (US3-1); an Account with no Contacts → `[]` (US3-2); unknown `account_id` → `[]`; creating with `account_id` (as the "New Contact" button does) links the Contact and it is then in the filter result (US3-3 API part) (same file as T029: run after it)
- [X] T031 [P] [US6] Extend `backend/tests/test_owners.py` (Contacts part): `owner_id` in a Contact create body ignored (US6-1, SC-005); change a Contact's owner; inactive owner → 422; deactivated owner still shown and Contact still editable (US6-7); changing an Account's owner does not change its Contacts' owners (FR-014)
- [X] T032 [P] [US6] Extend `backend/tests/test_record_permissions.py` for endpoints 15–18: the calls listed in contracts/api.md are all present among the recorded calls (extra `visible_records` calls allowed) (15: `require(read, contact)` + `visible_records(contact)`; 16: `require(create, contact)` and `visible_records(account)` for a sent `account_id`; 17/18: `visible_records(contact)` then `require(read/edit, contact, record)`) (SC-004); refusing `"contact"` → 403, nothing changed (US6-4); hiding Contacts → not in the list or the `?account_id=` list, GET / PATCH → 404 (US6-5); hiding an Account → Contacts linked to it show `account: null` in the list and on GET, choosing it as `account_id` → 422, PATCH of other fields keeps the hidden link (research.md §1); **one query**: for a list of 5 Contacts linked to 3 different Accounts, `visible_records(..., "account", ...)` is called exactly once

### Implementation for this phase

- [X] T033 [US2] Create `backend/app/schemas/contact.py`: `ContactCreate` (data-model.md `contacts.first_name`, `contacts.last_name`, `contacts.email`, `contacts.phone`, `contacts.job_title`, `contacts.account_id`; no `owner_id`), `ContactUpdate` (all optional plus `owner_id`; `owner_id: null` → "This field cannot be empty."; `last_name: null` → "Last name is required.", on create and edit, data-model.md "Messages"; `account_id: null` allowed), validators from `schemas/fields.py`; `ContactOut` with `account: AccountChoice | None` and `owner: OwnerChoice`, times as in `AccountOut` (depends on T005, T006)
- [X] T034 [US2] Create `backend/app/services/contact_service.py`: `list_contacts(db, user, account_id=None)` (`require(read)`, `visible_records(user, "contact", select(Contact))` first, then the `account_id` filter, `ORDER BY last_name, first_name, id`); the visible Accounts for the whole result worked out with **one** query (`visible_records(user, "account", select(Account.id, Account.name).where(Account.id.in_(ids)))`), and `account` set to `null` for any Account not in that result; single-Contact answers (16 POST, 17 GET, 18 PATCH) use the same check: `account` is `null` when `visible_records(user, "account", ...)` does not return that Account; `get_contact` (visible or 404, then `require`), `create_contact` (`require(create)`, `owner_id = user.id`, chosen `account_id` checked through `visible_records(user, "account", ...)` else 422 `account_id`), `update_contact` (only the fields sent; `account_id` checked only when sent; owner via `owners.check_new_owner`). Load `owner` with the records (no query per row) (depends on T033, T019)
- [X] T035 [US2] Create `backend/app/routers/contacts.py` with endpoints 15 `GET /api/contacts?account_id=`, 16 `POST` (201), 17 `GET /{id}`, 18 `PATCH /{id}`; register in `backend/app/main.py`; add endpoints 15–18 to `PROTECTED_ENDPOINTS` in `backend/tests/test_access_rules.py` (depends on T034)
- [X] T036 [P] [US2] Create `frontend/src/pages/ContactsPage.jsx` (`/contacts`): "New Contact", table with full name (link), Account (link, or empty), job title, email, phone, owner; empty-list message (US2-4, FR-010)
- [X] T037 [P] [US2] Create `frontend/src/pages/ContactDetailPage.jsx` (`/contacts/:id`): every field, Account as a link to its page, owner, times via `formatDateTime`, "Edit"; not-found message with a link back (FR-007)
- [X] T038 [US2] [US3] Create `frontend/src/pages/ContactFormPage.jsx` (`/contacts/new[?accountId=]`, `/contacts/:id/edit`): fields of FR-006; Account drop-down from `GET /api/choices/accounts` with a "No Account" option, pre-selected from `?accountId=`; field errors next to their fields (including `account_id`); on edit: owner drop-down as in `AccountFormPage.jsx` (current inactive owner shown as "(inactive)"); send `owner_id` **only when changed**; send `account_id` when changed (`null` for "No Account") **and also when unchanged and not empty** (the current, visible Account, so a save with an Account deleted in the meantime is refused, spec Edge Cases, US2-6); send nothing only when the Contact had no visible Account and "No Account" was left, so a hidden link is kept (research.md §9, §13); after save go back to the Account page when opened with `?accountId=` (US3-3), otherwise to the Contact page; Cancel returns without saving
- [X] T039 [US3] Add the Contacts section to `frontend/src/pages/AccountDetailPage.jsx`: loads `GET /api/contacts?account_id={id}`, lists the Contacts (full name linked to the Contact page, passing router state `{ fromAccountId: id }`, job title, email, phone), "No Contacts yet." when empty, and "New Contact" → `/contacts/new?accountId={id}` (US3-1, US3-2, FR-011)
- [X] T040 [US2] Add the three Contact routes to `frontend/src/App.jsx`
- [X] T041 [US7] Add `{ label: 'Contacts', path: '/contacts', adminOnly: false }` right after "Accounts" in `frontend/src/nav.js`, and check that `frontend/src/components/Sidebar.jsx` marks "Contacts" as current on every `/contacts/...` page (US7-1, US7-2, US7-3 for Contacts; FR-020)
- [X] T042 [P] [US7] Add one line to M4 in `specs/001-foundation/quickstart.md`: the sidebar part of this check is now 002 quickstart M1 (Home, Accounts, Contacts, [Users], My Password) (SC-007, research.md §13)

**End of phase 3: run and check**

```powershell
cd backend
uv run pytest tests/test_contacts.py tests/test_owners.py tests/test_record_permissions.py tests/test_access_rules.py
uv run pytest
cd ..\frontend
npm run build
```

Manual: **M3** (including the SC-001 timing), create / edit a Contact from `/contacts`, and **M1**
(sidebar now complete: Home, Accounts, Contacts, [Users], My Password; current section on Accounts
and Contacts pages; logged out, `/accounts` goes to Login). Commit point.

---

## Phase 4: User Story 4 + User Story 5 — Search and delete (Priority: P2) (about 50 min)

**Goal**: search both lists by part of a name; delete Accounts (Contacts kept, without an
Account) and Contacts.

**Independent Test**: search for "kobe" and "tana"; delete a Contact, and an Account with two
Contacts.

### Tests for this phase

- [X] T043 [P] [US4] Extend `backend/tests/test_search.py` (API part): Accounts "Kobe Steel Works", "Osaka Foods", "kobe bakery" with `q=kobe` → "kobe bakery", "Kobe Steel Works" in that order (US4-1); Contacts "Aiko Tanaka", "Ken Tanabe": `q=tana` → both, `q=aiko` → only Aiko, `q=Aiko Tan` matches the full name (US4-2); no match → `[]` (US4-3, the message is checked in M4); `q=  kobe  ` same as `kobe`, `q=` and `q=   ` → full list (US4-4); `%` and `_` in `q` matched literally through the API; with `hide("account")` a search returns nothing (US6-5, search part). **SC-002 timing**: insert 500 Accounts and 1,000 Contacts with the `bulk_insert` fixture (one insert per table), then time `GET /api/accounts?q=...`, `GET /api/contacts?q=...` and both lists without `q` with `time.perf_counter()`; each request must take under **2 seconds**
- [X] T044 [P] [US5] Extend `backend/tests/test_accounts.py` (delete): an Account with no Contacts → 204, no longer in the list or in `GET /api/choices/accounts` (US5-3); an Account with 2 Contacts (one owned by another user) → 204, both Contacts still exist with `account: null`, checked **through the API** (`GET /api/contacts/{id}`) (US5-4, FR-004); a deleted Account → GET, PATCH and DELETE give 404 "The requested item was not found." and nothing is created (US5-5)
- [X] T045 [P] [US5] Extend `backend/tests/test_contacts.py` (delete): → 204, gone from the list and from its Account's `?account_id=` list, the Account itself unchanged (US5-1, FR-009); a deleted Contact → GET, PATCH, DELETE give 404 (US5-5)
- [X] T046 [P] [US5] Extend `backend/tests/test_record_permissions.py` for endpoints 14 and 19: the recorded calls include `visible_records` then `require(delete, type, record)` (extra `visible_records` calls allowed) (SC-004); refused → 403 and the record still exists (US6-4); hidden → 404 (US6-5); a test that the spy saw every endpoint 10–22 at least once across the file (a module-level set checked by a final test, or one parametrized test over all 13 endpoints) (SC-004)

### Implementation for this phase

- [X] T047 [US4] Add the `q` search to `backend/app/services/account_service.py` (`name_contains([Account.name], q)`) and `backend/app/services/contact_service.py` (`name_contains([Contact.first_name, Contact.last_name, func.concat(func.coalesce(Contact.first_name, ""), " ", Contact.last_name)], q)`), applied after `visible_records`; accept `q` on endpoints 10 and 15 in `backend/app/routers/accounts.py` and `backend/app/routers/contacts.py` (research.md §6, contracts/api.md "Query parameters")
- [X] T048 [US5] Add `delete_account` (get with `delete`, one `db.delete` + commit; the database clears its Contacts' `account_id`, research.md §5) to `backend/app/services/account_service.py` and `delete_contact` to `backend/app/services/contact_service.py`; endpoints 14 `DELETE /api/accounts/{id}` and 19 `DELETE /api/contacts/{id}` (204) in the two routers; add 14 and 19 to `PROTECTED_ENDPOINTS` in `backend/tests/test_access_rules.py`
- [X] T049 [P] [US4] Create `frontend/src/components/SearchBox.jsx`: a search input with a "Clear" button, calling `onSearch(text)` on submit; plus search-box styles in `frontend/src/styles.css`
- [X] T050 [US4] Use `SearchBox` in `frontend/src/pages/AccountsPage.jsx` and `frontend/src/pages/ContactsPage.jsx`: send the trimmed text as `?q=` (encoded); when a search returns nothing show "No records match your search." with a "Clear search" link (US4-3)
- [X] T051 [P] [US5] Add `api.del(path)` (method `DELETE`) to `frontend/src/api.js`
- [X] T052 [US5] Add "Delete" to `frontend/src/pages/AccountDetailPage.jsx`: `window.confirm` with our own text, including how many Contacts will lose their Account (the length of the Contacts section list, which only counts Contacts the user may see) — for example "Delete Kobe Steel Works? 2 Contacts will be kept without an Account."; on cancel nothing happens (US5-2); on confirm call `api.del`, then go to `/accounts` (US5-3, US5-4, FR-004)
- [X] T053 [US5] Add "Delete" to `frontend/src/pages/ContactDetailPage.jsx`: `window.confirm`; on confirm go back to `/accounts/{fromAccountId}` when the page was opened from an Account's Contacts section (router state from T039), otherwise to `/contacts` (US5-1, US5-2); a 404 on delete shows "The requested item was not found." (US5-5)

**End of phase 4: run and check**

```powershell
cd backend
uv run pytest tests/test_search.py tests/test_accounts.py tests/test_contacts.py tests/test_record_permissions.py tests/test_access_rules.py
uv run pytest
cd ..\frontend
npm run build
```

Manual: **M4**, **M5** (including deleting a Contact opened from an Account's page). Commit point.

---

## Phase 5: Polish and final checks (about 15 min)

**Goal**: final checks over the whole feature.

**Independent Test**: full pytest run, frontend build, and the final M1 check.

- [X] T054 Review the new backend files (`backend/app/models/`, `schemas/`, `services/`, `routers/` from this feature): no `from app.permissions import`, no permission rule outside `permissions.py`, no SQL built from strings, every list goes through `visible_records` before search / sort / filter, no per-row queries in the two lists; and check that all new screen text and file names use our own wording, with no Salesforce names (spec FR-021, constitution VI); fix anything found (constitution III, research.md §1)
- [X] T055 Full run: `uv run pytest` (all 001 and 002 tests, including the route check from T011 with all 13 endpoints 10–22 listed; SC-003, SC-007), `npm run build`, `uv run alembic current` = `0002 (head)`; fix any failure
- [X] T056 Developer runs the final manual checks in `specs/002-accounts-contacts/quickstart.md`: **M1** (sidebar as a standard user and as an administrator, current section, logged-out redirect; US6-6, US7) and a final pass of M2–M7; **M8** (SC-006, first-time user) may be done later but before the presentation. *Done Dec 22: M1, M2–M7 and the "Account deleted while the Contact edit form is open" check all passed. **M8 still open**: to be done before the presentation.*
- [X] T057 Update section 6 "Status" of `PROJECT_CONTEXT.md`: 002 row with tasks done, commits per phase, test count, manual checks done / still open (M8), and the next step (`/speckit-converge`, then merge when the developer says so)

**End of phase 5: run and check**

```powershell
cd backend
uv run pytest
cd ..\frontend
npm run build
```

Manual: final **M1**, then M2–M7 once more; M8 when a first-time user is available. Commit point.

---

## Dependencies & Execution Order

### Phase dependencies

- **Phase 1** blocks everything: models, fields, search helper, choices, fixtures and the route
  check.
- **Phase 2** (US1 + US6 + the Accounts sidebar entry) needs phase 1.
- **Phase 3** (US2 + US3 + the Contacts sidebar entry) needs phase 2: it reuses
  `services/owners.py`, the owner drop-down pattern and `AccountDetailPage.jsx`.
- **Phase 4** (US4 + US5) needs phases 2 and 3 (search and delete on both lists; the delete count
  uses the Contacts section).
- **Phase 5** needs phases 2–4.

### If time runs out

- Stop after any phase; the app works and can be committed. After phase 2 the app has Accounts;
  after phase 3 a basic customer list with both sidebar entries.
- If phase 4 or 5 is not finished on Dec 22, it is done first on Dec 23, before 003 starts.

### Within each phase

- Tests and implementation are written in the same chunk; tests are run at the end of the phase.
- Schemas → services → routers → `PROTECTED_ENDPOINTS` → frontend pages → routes → sidebar.

### Parallel opportunities

- Phase 1: T001 / T002, then T005, T006, T007 together; tests T012, T013, T014 together.
- Phase 2: tests T015, T016, T017 together; T018 / T019 together; frontend T023, T024, T025
  together.
- Phase 3: tests T029, T031, T032 together; frontend T036, T037 together; T042 any time.
- Phase 4: tests T043–T046 together; T049 and T051 together.

---

## Parallel Example: Phase 2

```text
Task: "Write backend/tests/test_accounts.py (T015)"
Task: "Write backend/tests/test_owners.py, Accounts part (T016)"
Task: "Write backend/tests/test_record_permissions.py, Accounts and choices part (T017)"

Task: "Create frontend/src/dates.js (T023)"
Task: "Create frontend/src/pages/AccountsPage.jsx (T024)"
Task: "Create frontend/src/pages/AccountDetailPage.jsx (T025)"
```

---

## Implementation Strategy

1. Phase 1 → run tests → commit. The app works as in 001.
2. Phase 2 → test, M2 / M6 / M7 / M1 (Accounts) → commit. **MVP**: Accounts with owners.
3. Phase 3 → test, M3 / M1 → commit.
4. Phase 4 → test, M4 / M5 → commit.
5. Phase 5 → full run, final M1 → commit; update PROJECT_CONTEXT.md; then `/speckit-converge`.

---

## Coverage: every acceptance scenario and FR-022 rule

Matches the coverage table in [quickstart.md](./quickstart.md).

| Scenario / rule | Test task | Manual |
|---|---|---|
| US1-1, US1-2, US1-3 | T015 | M2 |
| US1-4 list sorted | T015 | M2 |
| US1-5 edit | T015 | — |
| US1-6 page, owner, times (JST) | T015 | M2, M7 |
| US1-7 cancel | — | M2 (T026) |
| US2-1, US2-2, US2-3 | T029 | M3 |
| US2-4 list sorted | T029 | — |
| US2-5 change / remove Account | T029 | — |
| US2-6 chosen Account gone | T029 | — |
| US3-1, US3-2 Contacts section, empty state | T030 | M3 |
| US3-3 New Contact from the Account page | T030 (API part) | M3 |
| US4-1 … US4-4 search | T013, T043 | M4 |
| US5-1 delete Contact (back to the Account page) | T045 | M5 |
| US5-2 cancel | — | M5 |
| US5-3, US5-4 delete Account, Contacts kept, count | T044 | M5 |
| US5-5 deleted by someone else | T044, T045 | — |
| US6-1 owner = creator | T016, T031 | — |
| US6-2, US6-8, US6-9 change owner | T016, T017, T031 | M6 |
| US6-3, US6-4, US6-5 central check, refuse, hide | T017, T032, T043, T046 | — |
| US6-6 not logged in / deactivated | T010, T011, T022, T035, T048 (+ 001 test_sessions.py) | M1 |
| US6-7 inactive owner | T016, T031 | M6 |
| US7-1 … US7-3 sidebar | — | M1 (T028, T041, T056) |
| FR-012, choices | T014, T017, T029 | — |
| FR-022 lengths, trim, required | T012, T015 | M2 |
| FR-022 industry list | T012, T014, T015 | M2 |
| FR-022 full-width → half-width, dashes | T012, T015 | M2 |
| FR-022 email | T012, T029 | — |
| FR-022 website | T012, T015 | M2 |
| FR-022 phone | T012, T015 | M2 |
| FR-022 postal code | T012, T015 | — |
| FR-021 own wording, no Salesforce names | — | review in T054 |
| SC-001 | — | M3 |
| SC-002 | T043 | M4 |
| SC-003 | T010, T011, T022, T035, T048, T055 | — |
| SC-004 | T017, T032, T046 | — |
| SC-005 | T016, T031 | — |
| SC-006 | — | M8 (T056) |
| SC-007 | T055 | M1 |

---

## Notes

- [P] = different files, no dependency on an unfinished task.
- Commit only when the developer says so, at the end of a phase.
- Do not change `backend/app/permissions.py` in this feature (FR-017).
