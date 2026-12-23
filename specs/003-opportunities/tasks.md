---

description: "Task list for 003 Opportunities and Pipeline Board"
---

# Tasks: Opportunities and Pipeline Board

**Input**: Design documents from `specs/003-opportunities/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md, quickstart.md,
checklists/pipeline.md (reviewed 2026-12-23)

**Tests**: required. The constitution (principle V) says every acceptance scenario needs a pytest
test or a manual browser check. Tests are written in the **same phase** as the code they test.
The coverage table at the end maps every scenario, edge case and success criterion to a task and
a manual check (M numbers from [quickstart.md](./quickstart.md)).

**Organization**: eight phases, **one per build step in plan.md**. Every phase ends with a working
app and the same closing steps: run all tests, build the frontend, the developer does the listed
browser checks, **update the 003 row in `PROJECT_CONTEXT.md` section 6** (phase done, test count,
browser checks done or still open; CLAUDE.md), then **stop**: commit only after the developer
approves.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: the user story from spec.md (US1 to US9); phase 1 and phase 8 have no story label
- Paths are from the repository root: `backend/app/`, `backend/tests/`, `frontend/src/`, `specs/`

## Rules for every task

- Permissions: `from app import permissions`, then `permissions.can / require / visible_records`
  through the module. `backend/app/permissions.py` does **not** change (FR-031). Object type
  `"opportunity"`; **move, Won, Lost and reopen use the action `"edit"`** (FR-029, research §1).
- Every list (the list, search, `?account_id=`, the board in both views) goes through
  `permissions.visible_records(user, "opportunity", …)` **before** the Account filter, "mine",
  search, the 30-day window and sorting. One record: `visible_records` → no row = 404
  `not_found`, then `require(...)` → 403 `forbidden`. Order of checks: contracts/api.md
  "Order of checks".
- The Account shown on an Opportunity always comes from
  `visible_records(user, "account", select(Account.id, Account.name).where(Account.id.in_(ids)))`,
  **one query per list or board**; `null` → "Account not available", no link (research §1).
- Every change (edit, move, Won, Lost, reopen, delete) reads the row with the **locked, fresh
  read**: `.with_for_update(of=Opportunity)` and `.execution_options(populate_existing=True)`,
  checks the state and saves in the same transaction (research §9).
- **Every new endpoint goes into `PROTECTED_ENDPOINTS`** (`backend/tests/test_access_rules.py`)
  **and into `ENDPOINT_REQUESTS`** (`backend/tests/test_record_permissions.py`) **in the same
  phase** as the endpoint. The route check `test_every_api_route_is_listed` fails otherwise.
- Messages: exactly the text of data-model.md "Messages" and contracts/api.md "Errors". All 409s
  have no `fields`.
- "Today", overdue, the closed date and the 30-day window come only from `clock.today_jst()`; the
  browser never uses its own date for them (research §6).
- Tests that check data after an API call read it **through the API**, or after `db.rollback()`
  (research §9, 002 research §5).
- SQLAlchemy only; no SQL built from strings. No new libraries (research §19).
- Frontend: plain CSS; breakpoints phone `max-width: 767.98px`, tablet `max-width: 1023.98px`,
  written once in `frontend/src/styles.css` and the phone limit once in `frontend/src/screen.js`,
  each with a comment pointing to the other (research §16). Every new table sits in a
  `<div className="table-box">`, every cell has `data-label`, amount, date and stage cells have
  `cell-nowrap`. All new text is at least 14 px (FR-038).
- **Tests and dates**: every test that checks `is_overdue`, `closed_date` or the 30-day window uses
  the `clock` fixture, or dates counted from `clock.today_jst()` (for example
  `today_jst() - timedelta(days=1)`), **never the PC's real date**; a fixed calendar date such as
  2026-12-21 is used as "past" or "future" only while the `clock` fixture fixes "today". Reason: `make_opportunity`'s default expected close date 2027-01-20
  becomes overdue after that day, and the tests must still pass then (research §17).
- Our own wording only; no Salesforce names or design (FR-037).
- PowerShell 5.1: one command per line, no `&&`.

---

## Phase 1: Table and shared rules (build step 1)

**Purpose**: the `opportunities` table, "today in Japan", field rules, error codes, the stage and
lost reason lists (endpoints 33, 34), the `make_opportunity` fixture, and the shared permission
test helpers moved to `conftest.py`. After this phase the app works exactly as in 002, plus two
`/api/choices/...` endpoints.

### Model, migration and shared backend rules

- [X] T001 [P] Create `backend/app/models/opportunity.py`: `STAGES` (name, probability, open / closed, in the order of data-model.md "Fixed lists"), `OPEN_STAGES`, `CLOSED_STAGES`, `PROBABILITY`, `LOST_REASONS` (data-model.md "LOST_REASONS"), `ACCOUNT_FK_NAME = "fk_opportunities_account_id_accounts"`, and `Opportunity(OwnedMixin, TimestampMixin, Base)`, table `opportunities`, with data-model.md `opportunities.id`, `opportunities.name`, `opportunities.account_id` (`ForeignKey("accounts.id", ondelete="RESTRICT", name=ACCOUNT_FK_NAME)`, not null, indexed), `opportunities.stage`, `opportunities.amount` (`Numeric(18, 2)`, nullable), `opportunities.currency_code` (`CHAR(3)`, not null, `"JPY"`), `opportunities.expected_close_date` (`Date`), `opportunities.closed_date` (`Date`, nullable), `opportunities.lost_reason`, `opportunities.lost_note`, `opportunities.description` (`Text`), and `opportunities.owner_id` / `opportunities.created_at` / `opportunities.updated_at` from the mixins; the four indexes of data-model.md "Indexes"; relationship `owner` only; **no** Account relationship used for answers and **no** `Account.opportunities` (data-model.md "Model", research §3, §10; spec Key Entities)
- [X] T002 Export `Opportunity`, `STAGES`, `LOST_REASONS` from `backend/app/models/__init__.py` so `Base.metadata` and Alembic see the table (depends on T001)
- [X] T003 Create `backend/alembic/versions/0003_opportunities.py` (`revision = "0003"`, `down_revision = "0002"`): table `opportunities` with the same columns, types (`UTC_DATETIME` as in 0002), index names and the foreign key **named `fk_opportunities_account_id_accounts`** `ON DELETE RESTRICT` as the model; downgrade drops the table; no change to other tables (data-model.md, research §10, plan Storage)
- [X] T004 [P] Add `today_jst()` to `backend/app/clock.py`: `(utcnow() + timedelta(hours=9)).date()`, calling `utcnow()` of the same module so the `clock` test fixture moves it too; no `zoneinfo` / `tzdata` (research §6; FR-012, FR-013, FR-022)
- [X] T005 [P] Add the nine 409 errors to `backend/app/errors.py` as `(code, message)` tuples like the 001 ones: `already_closed`, `reopened_by_someone_else`, `already_won`, `already_lost`, `already_open`, `reopen_before_won`, `reopen_before_lost`, `amount_required_for_won`, `account_has_opportunities`, with the exact messages of contracts/api.md "Errors" (FR-015 to FR-019)
- [X] T006 [P] Extend `backend/app/schemas/fields.py` with `mode="before"` checks that raise `ValueError` with the spec message (research §2 table, data-model.md "Messages"): `opportunity_name` (data-model.md `opportunities.name`); `amount` exactly as research §4 steps 1–5 (data-model.md `opportunities.amount`; the text is checked for more than 12 digits **before** `int()`; spec Edge Cases "Amount input in detail"); `expected_close_date` as research §6 (`^\d{4}-\d{2}-\d{2}$`, `date.fromisoformat`, years 2000–2100; data-model.md `opportunities.expected_close_date`); `open_stage` and `any_stage` (data-model.md `opportunities.stage`; "Choose an open stage." / "Choose a stage from the list."); `account_id` as a JSON whole number only, `true` and `"5"` refused (data-model.md `opportunities.account_id`); `lost_note` (trim, empty → `None`; data-model.md `opportunities.lost_note`); the description check reused for data-model.md `opportunities.description`; plus two helpers used later by the services: `is_lost_reason(value)` (data-model.md `opportunities.lost_reason`) and `check_currency(value)` (missing or `"JPY"` only; data-model.md `opportunities.currency_code`). **Wrong value types never give a 500**: `opportunity_name`, `amount`, `expected_close_date`, `open_stage`, `any_stage`, `account_id`, `is_lost_reason` and `check_currency` handle any JSON value (a number, `true` / `false`, a list, an object) without crashing: they raise `ValueError` with the message of the research §2 table and data-model.md "Messages", or return `False` for the two helpers (for example a name sent as `5` or `[]` gives "Opportunity name is required."). `lost_note` and `description` are **not** of type `Any`: in the request models (T026, T047) they stay declared as `str | None` with a normal validator, as in 002's `schemas/account.py`, so Pydantic checks the type first (FR-008, FR-009, FR-010, FR-011, FR-017)
- [X] T007 [P] Add `StageChoice {name, probability, is_closed}` to `backend/app/schemas/choices.py` (contracts/api.md endpoint 33)
- [X] T008 Add endpoints 33 `GET /api/choices/stages` (`[{name, probability, is_closed}]` in stage order) and 34 `GET /api/choices/lost-reasons` (`list(LOST_REASONS)`) to `backend/app/routers/choices.py`; logged in only, **no permission function**, like endpoint 22 (FR-007, FR-017, research §3) (depends on T002, T007)
- [X] T009 [P] Add a dated note to "Errors" in `specs/001-foundation/contracts/api.md`: 003 adds nine `409` codes, listed in `specs/003-opportunities/contracts/api.md` (research §17)

### Test setup

- [X] T010 Add the fixture `make_opportunity(owner=None, account=None, **fields)` to `backend/tests/conftest.py`: owner defaults to a new `make_user()`, Account to a new `make_account()`; defaults `name="Test Opportunity <n>"`, `stage="New"`, `expected_close_date=date(2027, 1, 20)`, `currency_code="JPY"`; every value saved **exactly as given** (so tests can create Won and Lost ones with `closed_date`, `lost_reason`, `lost_note` directly) (research §17) (depends on T002)
- [X] T011 Move the shared permission helpers from `backend/tests/test_record_permissions.py` to `backend/tests/conftest.py` **unchanged**: the fixtures `spy`, `refuse`, `hide`, the `ID_COLUMNS` dict (now with `"opportunity": Opportunity.id`) and `REAL_CAN` / `REAL_REQUIRE` / `REAL_VISIBLE_RECORDS`; delete them from `test_record_permissions.py` (which keeps `FORBIDDEN`, `NOT_FOUND`, `me`, `headers`); `backend/tests/test_owners.py` keeps its own `REAL_CAN`; the local `spy` function inside a test in `backend/tests/test_login.py` is not touched. Every 002 test keeps exactly the same behaviour (research §17) (depends on T010)
- [X] T012 Add endpoints 33 and 34 to `PROTECTED_ENDPOINTS` in `backend/tests/test_access_rules.py`, and update its docstring: 003 adds its endpoints phase by phase (a path that does not exist yet answers 404, not 401) (research §17; SC-005)
- [X] T013 In `backend/tests/test_record_permissions.py`: every `ENDPOINT_REQUESTS` builder gets a third argument `o` (`make_opportunity`) and the parametrized test passes it; add 33 and 34; `LOGIN_ONLY_ENDPOINTS = {22, 33, 34}`; rename `test_endpoint_list_covers_10_to_22` to `test_endpoint_list_covers_10_to_34` and compare with a module constant `BUILT_ENDPOINTS` (now 10–22, 33, 34), with a comment: phases 2–4 add 23–32, and phase 4 replaces it with `range(10, 35)` (research §17; SC-006) (depends on T010, T011; same file as T011, run after it)

### Tests for this phase

- [X] T014 [P] Write `backend/tests/test_clock.py`: with the `clock` fixture at 15:30 UTC on Dec 22, `today_jst()` is Dec 23 (00:30 JST); at 14:59 UTC it is still Dec 22; moving the fixture moves "today" (FR-013, spec Edge Cases closed date at 00:30 JST)
- [X] T015 [P] Write the unit part of `backend/tests/test_opportunity_fields.py` (no HTTP, calls on `app/schemas/fields.py`): amount: JSON `1200000` kept; `true` / `false`, `5.5`, `5.0`, a list refused; "１２０００００", "1,200,000", "１，２００，０００" → 1200000; "007" → 7; " 500 " → 500; "1,5", "12,00", "1,,000", "-5", "1.5", "¥100", "￥100", "1e6" refused with "Amount must be a whole number of yen, 0 or more."; `""` and `null` → empty; 999999999999 accepted; "1000000000000" and a 5,000-digit text → "Amount must be at most 999,999,999,999 yen." with no crash; date: "2026-12-25" accepted, "2000-01-01" and "2100-12-31" accepted, "2026-02-30", "0026-12-25", "1999-12-31", "2101-01-01", "25/12/2026", `20261225` → "Enter a valid date.", `""` / `null` → "Expected close date is required."; stages: New to Negotiation accepted, Won, Lost, unknown, `null`, `5` → "Choose an open stage."; `any_stage` refuses unknown with "Choose a stage from the list."; name trimmed, empty / spaces → "Opportunity name is required.", 255 accepted, 256 → "Opportunity name must be at most 255 characters."; note 1,000 accepted, 1,001 → "Note must be at most 1,000 characters."; description 4,000 / 4,001; `account_id` `true` and `"5"` refused; **wrong value types**: a number, `true`, a list and an object, each sent to `opportunity_name`, `amount`, `expected_close_date`, `open_stage`, `any_stage` and `account_id`, raise `ValueError` with the field's message (never another exception), and each sent to `is_lost_reason` and `check_currency` gives `False` (US1-3..US1-7, FR-008, FR-009, FR-011, spec Edge Cases amount input and lengths)
- [X] T016 [P] Extend `backend/tests/test_choices.py`: endpoint 33 returns the six stages in order with probabilities 10, 25, 50, 75, 100, 0 and `is_closed`; endpoint 34 returns the six lost reasons in the spec's order (FR-007, FR-017)
- [X] T017 [P] Start `backend/tests/test_opportunities.py` with a model check: the foreign key on `opportunities.account_id` in `Base.metadata` is named `ACCOUNT_FK_NAME` and has `ondelete="RESTRICT"` (research §10, FR-015)

**End of phase 1: run, build, check, stop**

```powershell
cd backend
uv run alembic upgrade head
uv run alembic current
uv run pytest tests/test_clock.py tests/test_opportunity_fields.py tests/test_choices.py tests/test_opportunities.py tests/test_record_permissions.py tests/test_access_rules.py
uv run pytest
cd ..\frontend
npm run build
```

Expected: `alembic current` shows `0003 (head)`; all 001 and 002 tests and the new tests pass,
including the route check; the build finishes. **Browser checks (developer)**: no new screens yet;
log in and run **002 quickstart M1** (sidebar) and a short **002 quickstart M2** (open and edit an
Account): the app works as in 002.

Update the 003 row in `PROJECT_CONTEXT.md` section 6 (this phase done, test count, browser
checks done or still open). **Stop for the developer's approval to commit.**

---

## Phase 2: List, page, form, edit, delete; Account delete rule; sidebar entry (build step 2) 🎯 MVP

**Goal**: create, view, edit, list, search and delete Opportunities, with every FR-019 rule for
editing (open and closed Opportunities); an Account with Opportunities cannot be deleted;
"Opportunities" in the sidebar; the shared phone solution for lists. Until the board exists,
`/opportunities` redirects to `/opportunities/list`.

**Independent Test**: choose "Opportunities" in the sidebar, create one with the required fields
and one with every field, open, edit, search and delete; try to delete an Account that has an
Opportunity.

### Tests for this phase

- [X] T018 [P] [US1] Extend `backend/tests/test_opportunities.py` (started in T017) with create, read, edit, list, search, delete, owner: name + Account + date only → 201, stage New, probability 10, `amount: null`, `closed_date: null`, owner = caller, `currency_code` "JPY" (US1-1); every field with stage Proposal and amount 1200000 → probability 50, amount the JSON number `1200000` (US1-2); `owner_id` and `closed_date` in the body ignored (US6-1, US3-8 create part); past date saved and `is_overdue` true; with the `clock` fixture an expected close date of yesterday is overdue and of today is not (US1-8, FR-012, spec Edge Cases); GET shows every field, `owner.full_name`, `account {id, name}`, times in UTC with `Z` (US1-11, FR-002); list: open first, then closed (made with `make_opportunity`), each by expected close date, equal dates by name ignoring case, then id (US1-12, FR-005, spec Edge Cases sorting); `?q=kobe` gives the two Kobe ones in list order, `q=  kobe  ` the same, `q=` the full list, `%` and `_` literal (US1-13, FR-006); `?account_id=` only that Account's Opportunities, open first, with `is_overdue`, unknown Account → `[]` (US5-1 API part, FR-027, FR-012); PATCH of name, Account, open stage, amount, date, description → saved, owner unchanged (US1-9); amount emptied on an open one → stored `null`, not 0 (US1-15); owner change to an active user saved; inactive or unknown → 422 `owner_id` "Choose an active user as owner."; `owner_id: null` → "This field cannot be empty." (US6-2, US6-3, FR-028); deactivated owner still shown and the Opportunity still editable (US6-8); DELETE → 204, gone from the list and from `?account_id=`, the Account unchanged (US4-1, FR-004); a deleted one → GET, PATCH, DELETE give 404 "The requested item was not found." (US4-7 part, US3-21 API); an Account deleted between the check and the save → 422 `account_id` "Choose an Account from the list.", nothing saved, **for POST and for PATCH with `account_id`**: written in `test_opportunities.py` in the same way as 002's parametrized `test_account_deleted_between_check_and_save_is_refused` in `backend/tests/test_contacts.py` (spec Edge Cases "Account deleted while creating / editing", research §11); **unit tests of the 1452 check** (research §11): `IntegrityError` 1452 with `fk_opportunities_account_id_accounts` → ours; 1452 with another constraint name → not ours; 1451 with our name → not ours; and an `IntegrityError` that is not ours, or one while `account_id` was not sent, is raised unchanged
- [X] T019 [P] [US1] Write the API part of `backend/tests/test_opportunity_fields.py`: on POST and PATCH every field error comes back as 422 `validation_error` with the field key and the exact message of data-model.md "Messages", and nothing is saved: `name` (missing, empty, spaces, `null`, 256 characters), `account_id` (missing, `null`, `"5"`, `true`, unknown), `stage` (Won, Lost, unknown, `null`), `expected_close_date` (missing, `""`, Feb 30, 0026-12-25, 2101-01-01), `amount` ("1,5", "¥100", -5, 1.5, "1000000000000"), `currency_code` "USD" or `null` → field `amount` "JPY is the only currency available.", `description` 4,001 characters; PATCH without `opened_stage` → "This field is required."; `opened_stage: "Closed"` → "Choose a stage from the list." (US1-3..US1-7, FR-008..FR-011, FR-036, spec Edge Cases currency and lengths)
- [X] T020 [P] [US3] Write the edit-rules part of `backend/tests/test_opportunity_stages.py` (Won and Lost ones made with `make_opportunity`): PATCH `stage: "Won"` on an open one → 422 `stage` "Choose an open stage." (US1-10); a closed one: name, Account, amount, date, description and owner saved, stage and `closed_date` unchanged, a `closed_date` in the body ignored (US3-9, US3-8); a Lost one: reason and note edited with the FR-017 rules **on the values after the edit**: only `lost_reason: "Other"` sent while the saved note is empty → 422 `lost_note` "Write a note to explain the reason.", only `lost_note: ""` sent while the saved reason is "Other" → refused, unknown reason → 422 `lost_reason` (US3-10, FR-017); `lost_reason` / `lost_note` sent for an open or Won one are ignored; a Won one: `amount: null` → 422 `amount` "A Won Opportunity must have an amount.", `amount: 0` saved (US3-11, FR-003); a Lost one: `amount: null` → saved, stored `null` (US1-15); `stage` sent for a closed one → 409 `already_closed` (US3-12); `opened_stage` open while it is now Won or Lost → 409 `already_closed`, also without `stage`, nothing saved (US3-13, FR-019); `opened_stage` Won while it is now open or Lost (and Lost → Won) → 409 `reopened_by_someone_else`, nothing saved (US3-17); `opened_stage` Won and still Won → 200, last save wins (US3-18); **field by field**: after a colleague changed stage, Account and owner (set directly), a PATCH with `opened_stage` open and only name, amount, date and description keeps the colleague's stage, Account and owner and saves the four fields as sent (spec Edge Cases "Last save wins … field by field"); every 409 body has no `fields`; `updated_at` changes on a save
- [X] T021 [P] [US3] Write the edit part of `backend/tests/test_opportunity_concurrency.py`: the older-snapshot test of research §9: open a session and read the Opportunity in it (snapshot and identity map hold "open"); a second session sets it to Won and commits; override `get_db` for this test so the API request uses the **first** session; PATCH with `opened_stage` open → 409 `already_closed`, and the row (read after `db.rollback()`) is still Won. **Cleanup**: after the request the first session still holds the row lock, so the test rolls it back and closes it, and **puts back the `get_db` override that was there before** (the `client` fixture's, kept in a variable before the test replaces it), in a `try/finally` (or a fixture's teardown) that also runs when the test fails; otherwise the next test waits for the lock. The override is put back, **not just removed**: without an override, a later request in the same test would use the real database from `DATABASE_URL` (US3-13, SC-010, research §9)
- [X] T022 [P] [US4] Extend `backend/tests/test_accounts.py` with the Account delete rule (FR-015): an Account with a Contact and an open Opportunity → 409 `account_has_opportunities` "This Account has Opportunities. Delete them or move them to another Account first.", no `fields`; the same with only a closed one; after `db.rollback()` the Account exists, the Contact's `account_id` is still the Account, both Opportunities unchanged (US4-3, SC-007); with `hide("opportunity")` → the same 409 and message, which contains no number (US4-4); with `hide("account")` → 404 and with `refuse("account", "delete")` → 403, the Opportunities rule not reached (US4-5); an Account without Opportunities → 204, Contacts kept with no Account (US4-6); after its Opportunities are deleted, or moved to another Account by PATCH `account_id`, → 204 (US4-8); a unit test of the recognising function: `IntegrityError` 1451 with another constraint name → not ours, another error number with `fk_opportunities_account_id_accounts` → not ours, 1451 with that name → ours (research §10); create and Account delete at the same time: an Opportunity saved first makes the delete 409, an Account deleted first makes the create 422 `account_id`, never both (spec Edge Cases). The existing 002 delete tests stay (their Accounts have no Opportunities)
- [X] T023 [P] [US6] Write `backend/tests/test_opportunity_permissions.py` (endpoints 23, 24, 26, 27, 28), using `spy`, `refuse`, `hide` from `conftest.py`: the calls of contracts/api.md "Permission check" are all present (23: `require(read, opportunity)` + `visible_records(opportunity)`; 24: `require(create, opportunity)` + `visible_records(account)`; 26 / 27 / 28: `visible_records(opportunity)` then `require(read / edit / delete, opportunity, record)`; 27 with `owner_id`: `visible_records(user)`) (US6-4, FR-029, SC-006); `refuse("opportunity")` → 403 `forbidden` for 23, 24, 26, 27, 28 and nothing created, changed or deleted (US6-5); refusing only `edit` still allows reading; `hide("opportunity")` → not in the list, a search or `?account_id=`, and GET / PATCH / DELETE → 404 (US6-6, FR-030); `hide("account")` → `"account": null` in the list and on GET; PATCH of other fields **without `account_id`** keeps the hidden Account (US6-7, FR-014); `hide("account")` → `GET /api/opportunities?account_id=` of that Account answers `[]`, like an unknown one (research §1, contracts/api.md "Query parameters"); choosing a hidden Account → 422 `account_id` (US1-5); **one query**: a list of 5 Opportunities on 3 Accounts calls `visible_records(..., "account", ...)` exactly once (research §1)
- [X] T024 [US6] Add endpoints 23 (`GET /api/opportunities`), 24 (`POST`, with an Account from `a()`), 26 (`GET /{id}`), 27 (`PATCH /{id}` with `opened_stage`), 28 (`DELETE /{id}`) to `ENDPOINT_REQUESTS` and `BUILT_ENDPOINTS` in `backend/tests/test_record_permissions.py` (SC-006, research §17)
- [X] T025 [US6] Add to `PROTECTED_ENDPOINTS` in `backend/tests/test_access_rules.py`: `GET /api/opportunities`, `GET /api/opportunities?q=kobe`, `GET /api/opportunities?account_id=1`, `POST /api/opportunities`, `GET /api/opportunities/1`, `PATCH /api/opportunities/1`, `DELETE /api/opportunities/1` (US6-9, FR-032, SC-005)

### Implementation for this phase

- [X] T026 [US1] Create `backend/app/schemas/opportunity.py`: `OpportunityCreate` (`name`, `account_id`, `stage` (missing → New), `amount`, `currency_code`, `expected_close_date`, `description`; fields of type `Any` with the `before` checks of T006, **except `description` and `lost_note`, which stay `str | None` with a normal validator** as in 002's `schemas/account.py`; required ones with `validate_default=True`; `owner_id` and `closed_date` ignored), `OpportunityUpdate` (`opened_stage` required through `any_stage`; optional `name`, `account_id`, `stage`, `amount`, `currency_code`, `expected_close_date`, `description`, `owner_id`, `lost_reason`, `lost_note`; "not sent" told apart from `null` with `model_fields_set`; `null` rules of contracts/api.md "27 edit"), `OpportunityOut` and `OpportunitySummary` (contracts/api.md "Objects": `probability`, `is_closed`, `is_overdue` derived, `amount` as a whole JSON number or `null`, `account: AccountChoice | None`, `owner: OwnerChoice`, times as in `AccountOut`) (data-model.md "Derived values"; research §2, §4) (depends on T006)
- [X] T027 [US1] Create `backend/app/services/opportunity_service.py`: `list_opportunities(db, user, q=None, account_id=None)` (`require(read)`, `visible_records` first; when `account_id` is given, the Account is first looked up through `visible_records(user, "account", …)` and an unknown or hidden one answers `[]`, as 002's `list_contacts`; then `account_id`, `name_contains([Opportunity.name], q)`, order open first (`CASE WHEN stage IN CLOSED_STAGES`), `expected_close_date`, `name`, `id`; owner with `joinedload`); `visible_account_names(db, user, ids)` (one query, shared later by the board); answer builders that work out `probability`, `is_closed`, `is_overdue` with `clock.today_jst()`; `get_opportunity(db, user, id, action)`; `get_locked(db, user, id, action)` (research §9); `create_opportunity` (`require(create)`, `account_id` through `visible_records(user, "account", …)` else 422, `check_currency`, owner = caller (data-model.md `opportunities.owner_id`), an `IntegrityError` that is MySQL error **1452** ("cannot add or update a child row") **naming `ACCOUNT_FK_NAME`**, while `account_id` was sent → rollback and 422 `account_id`, any other re-raised; research §11); `update_opportunity` (locked read with `edit`; the FR-019 table of research §8 → `already_closed` / `reopened_by_someone_else`; a `stage` for a closed one → `already_closed`; then currency, a Won one's emptied amount, a Lost one's reason and note on the values after the edit, `account_id` when sent, `owner_id` through `owners.check_new_owner`; only the fields sent change; an `IntegrityError` at the commit that is MySQL error **1452 naming `ACCOUNT_FK_NAME`**, while `account_id` was sent → rollback and 422 `account_id` (the new Account was deleted in between), any other re-raised (research §11); `lost_*` ignored unless Lost; never touches data-model.md `opportunities.closed_date`); `delete_opportunity` (locked read with `delete`) (FR-001..FR-006, FR-014, FR-019, FR-028; data-model.md "State rules per request") (depends on T026)
- [X] T028 [US4] Add the Account delete rule to `backend/app/services/account_service.py`: a small function `is_opportunity_account_fk_error(exc)` (MySQL error 1451 **and** `ACCOUNT_FK_NAME` in the message; **1451 only**: the 1452 of a create or edit is checked separately in T027); in `delete_account`, after 002's 404 and 403 checks, delete and commit as before; on an `IntegrityError` that this function recognises → rollback and 409 `account_has_opportunities`; any other `IntegrityError` re-raised (500). The service reads no Opportunity (FR-015, research §10, contracts/api.md "Changed 002 endpoint")
- [X] T029 [US1] Create `backend/app/routers/opportunities.py` with endpoints 23 `GET /api/opportunities?q=&account_id=`, 24 `POST` (201), 26 `GET /{opportunity_id}`, 27 `PATCH /{opportunity_id}`, 28 `DELETE /{opportunity_id}` (204), all depending on `get_current_user`; register it in `backend/app/main.py`; a comment that the board route (25, phase 4) must be declared before `/{opportunity_id}` (contracts/api.md, research §12) (depends on T027)
- [X] T030 [P] [US1] Create `frontend/src/money.js`: `formatYen(amount)` → "¥1,200,000" with `Intl.NumberFormat('en-US')`, "¥0" for 0, "—" for `null` (research §4, FR-010, spec Edge Cases amounts)
- [X] T031 [P] [US1] Add `formatDate("YYYY-MM-DD")` to `frontend/src/dates.js` → "25 Dec 2026", built with `Date.UTC(y, m - 1, d)` and formatted with `timeZone: 'UTC'`, so it never moves by a day (research §6, FR-011)
- [X] T032 [P] [US1] Create `frontend/src/opportunityChoices.js`: loads `GET /api/choices/stages` and `GET /api/choices/lost-reasons` once (a cached promise each) and gives the open stages, the probability of a stage and the lost reasons; **a failed load is not remembered**: when the request fails, the cached promise is cleared, so the next use asks again; no copy of the lists in the frontend (research §3)
- [X] T033 [P] [US6] Create `frontend/src/components/OwnerSelect.jsx`: owner drop-down from `GET /api/choices/owners`; the current owner, when not in the list, shown as "<full name> (inactive)"; tells the form whether the user picked a different owner. The 002 forms keep their own copy (research §14; US6-3, FR-028)
- [X] T034 [US9] Add to `frontend/src/styles.css` the shared list and page rules for phone, tablet and PC (research §16, FR-038):
  - at every width: `.app-shell` columns `var(--sidebar-width) minmax(0, 1fr)`; `.table-box { overflow-x: auto }`; `.cell-nowrap { white-space: nowrap }`; `overflow-wrap: anywhere` **only on the cells of `.table-box .data-table`**, not on every `.data-table`, so the 001 and 002 tables do not change before phase 7; `.cell-text { min-width: 8rem }` for cells with names, emails or other longer text, so normal words do not break in the middle at 768 px (a table that is then too wide scrolls inside its box) *(corrected 2026-12-23, phase 2 review)*; a top message area style; an "Overdue" mark at 14 px or more; a comment next to the phone limit saying that `frontend/src/screen.js` (created in phase 4, T065) uses the same limit;
  - at `max-width: 767.98px`, **cards only inside a table box**: every row of a `.table-box .data-table` becomes a card (header row hidden for the eye but kept for screen readers, `.table-box .data-table td::before { content: attr(data-label) }`). **Each cell is a flex row**: the label (`td::before`) is a normal flex item with a fixed width (`flex: 0 0 7rem`) that may wrap onto two lines, the value is next to it, and the cell grows with the taller of the two; the label is **never positioned absolutely**, because a long label such as "Expected close date" would then cover the label of the next cell *(corrected 2026-12-23, phase 2 review)*. The selector is `.table-box .data-table`, **not** every `.data-table`: the 001 and 002 tables get `data-label` and a `table-box` only in phase 7 (T078–T081), and until then they keep their normal table look on a phone instead of becoming cards without labels;
  - at `max-width: 767.98px`, **temporary phone layout**: `.app-shell` uses one column (`grid-template-columns: minmax(0, 1fr)`) with the areas header, sidebar, main under each other (`grid-template-areas: "header" "sidebar" "main"`, rows `var(--header-height) auto 1fr`), so the page has the full width at 375 px in phases 2 to 5; the menu is shown above the page until phase 6, where T077 replaces this with the menu over the page;
  - at `max-width: 767.98px`, **wrapping and room**: `.page-header`, `.header-actions`, `.form-actions` and `.search-box` get `flex-wrap: wrap` (the Opportunity's page has up to four buttons from phase 3: Edit, Mark as Won, Mark as Lost, Delete); `.app-main` gets a smaller side padding (for example `1rem 0.75rem` instead of `1.5rem 2rem`); `.detail-grid` becomes one column;
  - at `max-width: 767.98px`, **16 px fields**: `font-size: 16px` on `.form-field input`, `.form-field select`, `.form-field textarea` and `.search-box input`, written **after** the existing rules of the same selectors (which use `font: inherit` and are stronger than a plain `input` selector, so a plain `input` / `select` / `textarea` rule would lose). The dialog fields sit inside `.form-field` (T050, T051), so the same rule reaches them
- [X] T035 [US1] Create `frontend/src/pages/OpportunitiesPage.jsx` (`/opportunities/list`): page header with "New Opportunity"; `SearchBox` (trimmed text as `?q=`); a `data-table` in a `table-box`, `data-label` on every cell: name (link to the page, `cell-text`), Account (link, or "Account not available" without a link, `cell-text`), stage (`cell-nowrap`, so "Negotiation" never breaks), amount (`formatYen`, `cell-nowrap`), expected close date (`formatDate`, `cell-nowrap`) with "Overdue" when `is_overdue`, owner (`cell-text`) *(`cell-text` added 2026-12-23, phase 2 review)*; empty-list message; no-match message with "Clear search" (US1-12, US1-13, FR-005, FR-006, FR-012, FR-014, FR-038). The link to the board comes in T068
- [X] T036 [US1] Create `frontend/src/pages/OpportunityDetailPage.jsx` (`/opportunities/:id`): every field of FR-002 in the `detail-grid` (Account link or "Account not available", stage, probability "N%", amount, expected close date with "Overdue", closed date, description, lost reason and note when Lost, owner's full name, created / last changed with `formatDateTime`); "Edit"; "Delete" with `window.confirm(\`Delete ${name}?\`)` → `api.del` → go to `/opportunities`, or to `/accounts/{fromAccountId}` when the router state has it (set by the Account section in T072); a message area at the top (`role="alert"`) for a refused delete (403), cleared at the next action; a delete answered 404 shows only `RecordNotFound` with a link to the board; unknown id → `RecordNotFound` with a link to the board; an id that is not a whole number (`/opportunities/abc`) → `RecordNotFound` at once without a request, with the same `ID_PATTERN` check as 002's pages (research §14) (US1-11, US4-1, US4-2, FR-002, FR-004, FR-024, spec Edge Cases unknown address)
- [X] T037 [US1] Create `frontend/src/pages/OpportunityFormPage.jsx` (`/opportunities/new`, `/opportunities/:id/edit`) for open Opportunities: name; Account drop-down from `GET /api/choices/accounts`; **on create, when that list is empty, "You need an Account first." next to the Account field, with a link "New Account" to `/accounts/new`** (spec Edge Cases "No Accounts yet"; the server rules do not change); and on edit, when `account` is `null`, an extra first entry "Account not available", **chosen**, which counts as unchanged (research §14, US6-7); stage drop-down with the open stages only, New chosen on create (US1-3, US1-10); amount as a text field sent as typed; `<input type="date">` with the `validity.badInput` check ("Enter a valid date." without sending, research §6); description; on edit `OwnerSelect`; the edit request sends `opened_stage` always, `name`, `amount`, `expected_close_date`, `description` always, and `stage`, `account_id`, `owner_id` **only when changed** (research §8; spec Edge Cases field by field); field errors with `FieldError` next to their fields; after a 409 `already_closed` / `reopened_by_someone_else`: the message at the top, everything typed kept, a link to the Opportunity's page; after a 404: the message, everything typed kept, a link to the board; the form never reloads by itself (US3-20, US3-21, FR-019); after a save go to the page; Cancel goes back without saving (US1-14); on `/opportunities/:id/edit`, an id that is not a whole number or not found → `RecordNotFound` with a link to the board, as T036. The closed form comes in T054
- [X] T038 [US1] Add the routes to `frontend/src/App.jsx` inside `RequireLogin` + `Layout`: `/opportunities` → `<Navigate to="/opportunities/list" replace />` (until phase 4), `/opportunities/list`, `/opportunities/new`, `/opportunities/:id`, `/opportunities/:id/edit` (research §14)
- [X] T039 [US7] Add `{ label: 'Opportunities', path: '/opportunities', adminOnly: false }` right after "Contacts" in `frontend/src/nav.js`, and check that `frontend/src/components/Sidebar.jsx` marks it as current on every `/opportunities/...` page (only "Home" uses `end`); change it only if it does not (US7-1..US7-4, FR-033)
- [X] T040 [US4] In `frontend/src/pages/AccountDetailPage.jsx`: when Delete is refused with 409 `account_has_opportunities`, show the message at the top of the page and keep the page as it is (check the existing error handling; change only what is needed) (US4-3, FR-015)
- [X] T041 [P] [US4] Update the 002 documents (research §17): in `specs/002-accounts-contacts/contracts/api.md` endpoint 14, a dated note "409 `account_has_opportunities` (from 003)"; in `specs/002-accounts-contacts/quickstart.md` M5, one line: an Account with Opportunities cannot be deleted (003 quickstart M10)
- [X] T042 [P] [US7] Update the sidebar checks (research §17): in `specs/001-foundation/quickstart.md` M4, one line pointing to 003 quickstart M1 (sidebar) and M12–M14 (menu button, phone and tablet); in `specs/002-accounts-contacts/quickstart.md`, M1 replaced by a pointer to 003 quickstart M1

**End of phase 2: run, build, check, stop**

```powershell
cd backend
uv run pytest tests/test_opportunities.py tests/test_opportunity_fields.py tests/test_opportunity_stages.py tests/test_opportunity_concurrency.py tests/test_accounts.py tests/test_opportunity_permissions.py tests/test_record_permissions.py tests/test_access_rules.py
uv run pytest
cd ..\frontend
npm run build
```

**Browser checks (developer)**, from [quickstart.md](./quickstart.md):
- **M1**, except that "Opportunities" opens the list until phase 4;
- **M2**, without "changes shown on the board" (phase 4) and without "open first, then closed"
  (phase 3);
- **M3**;
- **M9**, without "open one from an Account's section" (phase 6);
- **M10**, only: delete an Account that has an open Opportunity (refused, Account, Contacts and
  Opportunity unchanged), then move the Opportunity to another Account and delete the first
  Account (deleted as in 002);
- **M11**;
- **M8 step 6** (edit form, B deletes it);
- **M17** for the list, the page and the form;
- the Opportunities list, page and form at 375, 768 and 1280 px (the list as cards at 375 px;
  on a phone the menu is shown above the page until phase 6, and the page uses the full width
  below it; the 001 and 002 lists still look like normal tables on a phone until phase 7; the
  header itself is still the fixed 001 header until phase 6 and is checked at 375 px there).

Closed Opportunities cannot be made on screen before phase 3, so the "open first, then closed"
order of the list (M2) is checked by hand in phase 3.

Update the 003 row in `PROJECT_CONTEXT.md` section 6 (this phase done, test count, browser
checks done or still open). **Stop for the developer's approval to commit.**

---

## Phase 3: Won, Lost, reopen (build step 3)

**Goal**: mark an open Opportunity as Won or Lost and reopen a closed one from its page, with the
shared Lost and Reopen dialogs; edit a closed Opportunity (stage as text; reason and note for a
Lost one).

**Independent Test**: on an Opportunity's page mark one as Won (with and without an amount),
one as Lost (with "Other" and no note), reopen each; edit a Won and a Lost one.

### Tests for this phase

- [X] T043 [P] [US3] Extend `backend/tests/test_opportunity_stages.py` with Won, Lost and reopen: Won with an amount → stage Won, probability 100, `closed_date` = `today_jst()`, expected close date unchanged, `updated_at` changed (US3-1, FR-016); no amount → 409 `amount_required_for_won`, no `fields`, nothing changed; amount 0 → Won (US3-2); Lost with a reason and note → stage Lost, probability 0, closed date today, reason and note saved (US3-3, FR-017); no reason, `null`, unknown → 422 `lost_reason` "Choose a lost reason."; "Other" with an empty or spaces-only note → 422 `lost_note`; note 1,001 characters → 422 (US3-4); Won on a Lost one → 409 `reopen_before_won`, Lost on a Won one → 409 `reopen_before_lost`, nothing changed (US3-5, FR-019); reopen in Proposal → stage Proposal, probability 50, closed date, reason and note cleared, amount and expected close date unchanged, `is_overdue` true when the date is past (US3-6, FR-018); reopen without a stage, with Won, Lost or an unknown stage → 422 `stage` "Choose an open stage." (US3-7); a `closed_date` in a Won, Lost or reopen body ignored (US3-8); Won on a Won one → 409 `already_won`, closed date unchanged; Lost on a Lost one → 409 `already_lost`, reason and note unchanged; Lost on a closed one gives the state message even without a reason (US3-14, research §2); reopen on an open one → 409 `already_open` (US3-15); a closed one is never overdue (US3-16); Won, Lost and reopen of a deleted one → 404 (US4-7); with the `clock` fixture at 15:30 UTC on Dec 22 the closed date is Dec 23 (spec Edge Cases); an amount emptied by PATCH, then Won → 409 `amount_required_for_won` (spec Edge Cases "Won checks the amount at the save"); reopening a Lost one (a screen that showed Won) clears its reason and note too (spec Edge Cases, accepted). **Also** *(added 2026-12-23, before phase 3)*: extend `backend/tests/test_opportunity_concurrency.py` with the Won, Lost and reopen parts of the older-snapshot test (research §9), each with the same setup and cleanup as T021 (the first session rolled back and closed, and the `client` fixture's `get_db` override put back, in a `try/finally` that also runs when the test fails): **Won**: the first session holds it open, another user marks it Won → Mark as Won answers 409 `already_won`, closed date unchanged; **Lost**: the first session holds it open, another user marks it Lost → Mark as Lost answers 409 `already_lost`, reason and note unchanged; **Reopen**: the first session holds it Won, another user reopens it → Reopen answers 409 `already_open`, stage unchanged (US3-14, US3-15, SC-010)
- [X] T044 [P] [US6] Extend `backend/tests/test_opportunity_permissions.py` for endpoints 30, 31, 32: the calls include `visible_records(opportunity)` then `require(edit, opportunity, record)` (FR-029, SC-006); `refuse("opportunity", "edit")` → 403, nothing changed (US6-5); `hide("opportunity")` → 404 (US6-6)
- [X] T045 [US6] Add endpoints 30 (`POST /{id}/won` on `o(amount=1000)`), 31 (`POST /{id}/lost` with `{"lost_reason": "Price"}`), 32 (`POST /{id}/reopen` with `{"stage": "New"}` on a Won one made with `o(...)`) to `ENDPOINT_REQUESTS` and `BUILT_ENDPOINTS` in `backend/tests/test_record_permissions.py` (SC-006)
- [X] T046 [US6] Add `POST /api/opportunities/1/won`, `/lost` (`{"lost_reason": "Price"}`) and `/reopen` (`{"stage": "New"}`) to `PROTECTED_ENDPOINTS` in `backend/tests/test_access_rules.py` (US6-9, SC-005)

### Implementation for this phase

- [X] T047 [US3] Add `OpportunityLost` (`lost_reason` of type `Any`, checked in the service; `lost_note` declared `str | None` with the T006 check as a normal validator, not `Any`) and `OpportunityReopen` (`stage` through `open_stage`; missing → "Choose an open stage.") to `backend/app/schemas/opportunity.py` (contracts/api.md request bodies 31, 32; research §2)
- [X] T048 [US3] Create `backend/app/services/opportunity_stages.py` with `mark_won`, `mark_lost`, `reopen`: each uses `opportunity_service.get_locked(..., "edit")`, then the state rules of research §7 / data-model.md "State rules per request" (409 codes), then the service rules (Won: an amount, 0 allowed → else `amount_required_for_won`; Lost: `is_lost_reason`, "Other" needs a note); set data-model.md `opportunities.closed_date` = `clock.today_jst()` on Won / Lost and clear it, `opportunities.lost_reason` and `opportunities.lost_note` on reopen; commit; return the Opportunity answer (FR-016..FR-019)
- [X] T049 [US3] Add endpoints 30 `POST /api/opportunities/{id}/won` (no body or `{}`), 31 `POST /{id}/lost`, 32 `POST /{id}/reopen` to `backend/app/routers/opportunities.py` (contracts/api.md) (depends on T047, T048)
- [X] T050 [P] [US3] Create `frontend/src/components/LostDialog.jsx`: native `<dialog>` with `showModal()`; reason drop-down (none chosen, reasons from `opportunityChoices.js`) and a note, each inside a `.form-field` (so the 16 px phone rule of T034 reaches them); Confirm and Cancel; Escape (`cancel` event) = Cancel; the caller's `onConfirm` returns a promise: a 422 shows field errors next to their fields, a lost connection (`network_error`) or **any status of 500 or above** shows the message at the top of the dialog, and the dialog **stays open with everything typed**; a 403, 404 or 409 **closes** it and hands the error to the caller; focus on the reason when it opens, and back on the element given by the caller when it closes without a page change; `max-width: calc(100vw - 2rem)`. *(Added 2026-12-23, before phase 3:)* while the request runs, Confirm and Cancel are disabled and Escape does not close the dialog; if the lost reasons cannot be loaded, the message is shown inside the dialog, and opening the dialog again asks again (FR-017, FR-024, research §14)
- [X] T051 [P] [US3] Create `frontend/src/components/ReopenDialog.jsx`: the same frame and answer handling as LostDialog (stays open for a 422, a lost connection and every status of 500 or above; closes for 403, 404 and 409); an open-stage choice inside a `.form-field` (optionally already chosen, as on the board); once a stage is chosen, the warning "Reopen this Opportunity in <stage>? Its closed date will be cleared." (shown as Won) or "Reopen this Opportunity in <stage>? Its closed date, lost reason and note will be cleared." (shown as Lost); focus on the stage choice when it opens. *(Added 2026-12-23, before phase 3:)* while the request runs, Confirm and Cancel are disabled and Escape does not close the dialog; if the stages cannot be loaded, the message is shown inside the dialog, and opening the dialog again asks again (FR-018, FR-024, US3-6, research §14)
- [X] T052 [US3] Add the state actions to `frontend/src/pages/OpportunityDetailPage.jsx`: an open one shows "Mark as Won" (`window.confirm("Mark this Opportunity as Won?")`, then `POST …/won`) and "Mark as Lost" (LostDialog); a closed one shows "Reopen" (ReopenDialog) instead (US3-1, US3-3, US3-5, US3-6); after a refused action (403, 409 including `amount_required_for_won`) the message is shown in the top message area and the record is fetched again; the message stays through the reload and goes away at the next action on the page or a page change; a 404 shows only the not-found page with a link to the board (US3-19, FR-019, FR-024); focus: Cancel / Escape → back on the button that opened the dialog; after a success or a reload → the page heading. *(Added 2026-12-23, before phase 3:)* while a Won, Lost, Reopen or Delete request runs, the page's action buttons are disabled; while the record is fetched again after a refusal the old page stays visible; if that fetch fails with a lost connection or a server error, the old page and the refusal message stay and "Something went wrong, please try again." is added, while a 404 shows only the not-found page; if Mark as Won itself fails with a lost connection or a status of 500 or above, the message is shown at the top and the record is not fetched again (research §14)
- [X] T053 [US3] Add dialog styles to `frontend/src/styles.css`: `dialog` width and `max-width: calc(100vw - 2rem)`, `::backdrop`, the message area inside a dialog, button row that wraps at 375 px (FR-038, research §16)
- [X] T054 [US3] Add the closed form to `frontend/src/pages/OpportunityFormPage.jsx`: for a Won or Lost Opportunity the stage is shown as text (no stage field, no closed date field) and `opened_stage` is that closed stage; for a Lost one a reason drop-down and a note with `FieldError`, both always sent; for a Won one the amount field stays (an emptied amount is refused by the server next to the field) (US3-9, US3-10, US3-11, FR-003)

**End of phase 3: run, build, check, stop**

```powershell
cd backend
uv run pytest tests/test_opportunity_stages.py tests/test_opportunity_concurrency.py tests/test_opportunity_permissions.py tests/test_record_permissions.py tests/test_access_rules.py
uv run pytest
cd ..\frontend
npm run build
```

(`tests/test_opportunity_concurrency.py` added to this line 2026-12-23, with the T043 addition.)

**Browser checks (developer)**:
- **M2**, the part "the list shows open ones first, then closed, each by date" (mark one as Won
  and one as Lost first; moved here from phase 2);
- **M7** (including its focus and message-area parts);
- **M8 steps 2, 3, 4, 5, 7**;
- **M10**, the part "delete an Account with a Contact and only a closed Opportunity";
- the Lost and Reopen dialogs and the Won question at 375 px fit the screen (from **M13**);
- **M17**, the closed date part.

Update the 003 row in `PROJECT_CONTEXT.md` section 6 (this phase done, test count, browser
checks done or still open). **Stop for the developer's approval to commit.**

---

## Phase 4: Board with "Move to" (build step 4)

**Goal**: the board with six columns, counts, totals, the 30-day window, "All" / "My
Opportunities", cards moved with "Move to" (also Won, Lost, reopen), the one-stage phone view;
`/opportunities` now opens the board.

**Independent Test**: open the board, check columns, counts, totals and card order; move cards
with "Move to" using only the keyboard; switch views; with a second browser, change an
Opportunity and then move it.

### Tests for this phase

- [X] T055 [P] [US2] Write `backend/tests/test_board.py`: six columns in stage order with `probability` and `is_closed` (US2-1, FR-020); cards are Opportunity summaries with `is_overdue` (US2-2, FR-021); cards sorted by expected close date, then name ignoring case, then id (US2-3); ¥1,000,000 + ¥250,000 + empty → count 3, total 1250000; empty column 0 / 0 (US2-4); with the `clock` fixture, Won and Lost closed today and 30 days ago are shown, 31 days ago not, counts and totals only for the shown cards, the older ones still in `GET /api/opportunities` (US2-5, FR-022, spec Edge Cases 30 days inclusive); `view=mine` only the caller's, counts and totals too; no `view` → all; `view=other` → 422 field `view` "Choose All or My Opportunities." (US2-15, FR-025); `GET /api/opportunities/board` answers the board, not an id error (research §12); overdue yesterday / today on cards, closed never overdue (FR-012, US3-16); a column total above 999,999,999,999 comes back in full (spec Edge Cases); **SC-004**: in both views count and total equal the number and sum of the column's cards, with empty amounts, closed ones older than 30 days and others' Opportunities; **SC-003**: with `bulk_insert`, 500 Accounts and 1,000 Opportunities (all stages, 300 closed in the last 30 days), `GET /api/opportunities/board`, `?view=mine` and `GET /api/opportunities?q=...` each under 2 seconds (`time.perf_counter()`)
- [X] T056 [P] [US2] Extend `backend/tests/test_opportunity_stages.py` with move: open → another open stage → 200, only the stage (and so the probability) changes, not the date, amount or owner (US2-6 API, spec Edge Cases); the same stage → 200 and `updated_at` unchanged (US2-17 API, research §7); a Won or Lost one → 409 `already_closed`, nothing changed (US2-13 API, FR-019); `stage` Won, Lost, unknown or missing → 422 "Choose an open stage."; two moves of one open card to different open stages, the second from an older state → both 200, the later stage wins (spec Edge Cases "Between open stages"); a deleted one → 404 (US4-7)
- [X] T057 [P] [US2] Extend `backend/tests/test_opportunity_concurrency.py` with the move part of the older-snapshot test (research §9): the same setup, `POST …/move` → 409 `already_closed`, the row still Won; the same cleanup as T021 (roll back and close the first session and put back the `get_db` override that was there before, the `client` fixture's, not just remove it, in a `try/finally` or fixture teardown, also when the test fails) (US2-13, SC-010)
- [X] T058 [P] [US6] Extend `backend/tests/test_opportunity_permissions.py` for endpoints 25 and 29: 25 calls `require(read, opportunity)` + `visible_records(opportunity)` + **one** `visible_records(account)`; 29 calls `visible_records(opportunity)` then `require(edit, opportunity, record)` (FR-029, research §1); `refuse("opportunity")` → 25 answers 403, a refused move → 403 with nothing changed (US6-5); `hide("opportunity", ids)` → those cards are left out of every column, count and total, in both views (US6-6, FR-030, SC-006); `hide("account")` → card `"account": null` (US6-7)
- [X] T059 [US6] Add endpoints 25 (`GET /api/opportunities/board`) and 29 (`POST /{id}/move` with `{"stage": "Discovery"}`) to `ENDPOINT_REQUESTS` in `backend/tests/test_record_permissions.py`, and replace `BUILT_ENDPOINTS` with `range(10, 35)`: `test_endpoint_list_covers_10_to_34` now checks every endpoint 10–34 (research §17, SC-006)
- [X] T060 [US6] Add `GET /api/opportunities/board`, `GET /api/opportunities/board?view=mine` and `POST /api/opportunities/1/move` (`{"stage": "Discovery"}`) to `PROTECTED_ENDPOINTS` in `backend/tests/test_access_rules.py` (US6-9, SC-005)

### Implementation for this phase

- [X] T061 [US2] Add `OpportunityMove` (`stage` through `open_stage`) and `BoardColumn` / `Board` (contracts/api.md "Board") to `backend/app/schemas/opportunity.py`
- [X] T062 [US2] Create `backend/app/services/board_service.py`: `get_board(db, user, view)`: `require(read)`; **one** query for the cards: `visible_records(user, "opportunity", select(Opportunity))` first, then `stage IN OPEN_STAGES OR closed_date >= today_jst() - 30 days`, then `owner_id = user.id` for `mine`, owner with `joinedload`, order `expected_close_date, name, id`; **one** query for the Account names (`visible_account_names`); group into the six columns in stage order and add up count and total **from exactly those cards** (Python integers) (FR-020..FR-022, FR-025, FR-030, research §12)
- [X] T063 [US2] Add `move(db, user, id, stage)` to `backend/app/services/opportunity_stages.py`: locked read with `edit`; closed → 409 `already_closed`; the same stage → no save; otherwise set the stage and commit; the stage the board showed is not sent or compared (FR-019, FR-023, research §7)
- [X] T064 [US2] Add endpoints 25 `GET /api/opportunities/board?view=all|mine` (declared **before** `/{opportunity_id}`) and 29 `POST /{opportunity_id}/move` to `backend/app/routers/opportunities.py` (contracts/api.md, research §12) (depends on T061–T063)
- [X] T065 [P] [US9] Create `frontend/src/screen.js`: a small hook `useIsPhone()` with `window.matchMedia('(max-width: 767.98px)')` and its `change` event; comment pointing to the same limit in `frontend/src/styles.css` (research §15, §16)
- [X] T066 [P] [US2] Create `frontend/src/components/MoveToMenu.jsx`: a "Move to…" button that opens a small list of **stage buttons** (every other stage), not a `<select>`; Escape or a second press closes it and returns the focus to the button; disabled while the card is moving (FR-023, US2-7, US2-8, research §13). *(Added 2026-12-23, before phase 4, research §13 (b), (e):)* the list opens **inside the card, in the normal page flow**, not as a floating box (the board's `overflow-x: auto` would cut it off); the board keeps which list is open, so **only one list is open at a time**; the stages of the list come from the board answer, not from a list in the frontend; the button is disabled while **any** card is moving and while a view change loads
- [X] T067 [US2] Create `frontend/src/pages/OpportunityBoardPage.jsx` (`/opportunities`): loads `GET /api/opportunities/board?view=`; "All" / "My Opportunities" buttons (`aria-pressed`, "All" when the board opens) and a link to the list (US2-15, US2-16, FR-025, FR-026); each column: stage name, probability, "1 Opportunity" / "N Opportunities", total with `formatYen`, "Closed in the last 30 days" for Won and Lost (US2-1, US2-4, US2-5); cards: name (link), Account or "Account not available", amount or "—", expected close date, "Overdue", owner, `MoveToMenu` (US2-2, US2-3); one function `requestMove(card, targetStage)` as research §13 (open → open: move; → Won: `window.confirm` then won; → Lost: LostDialog; closed → open: ReopenDialog with that stage; Won ↔ Lost: the "Reopen this Opportunity before marking it as …" message at once, no request) (US2-7..US2-12, FR-023); no optimistic move: the card shows "Moving…" and is blocked until the answer; success → reload; reload after `404` and the state codes, and after `amount_required_for_won` **only when the card showed an amount**; no reload after 403, 422, a lost connection or a missing amount on a card that showed none (US2-13, US2-14, FR-024); every reload keeps the chosen view and, on a phone, the shown stage (FR-024, FR-025); **how a reload runs** (research §13): the old board **stays visible** while it runs (no "Loading…" in its place, so the scroll position and the focus are not lost); each load gets a number and an answer older than the newest request is **ignored** (for example after switching quickly between "All" and "My Opportunities"); if the reload itself fails, the old board stays and "Something went wrong, please try again." is shown in the message area at the top (after the refusal message, if there is one); only the first load of the page shows "Loading…" or, if it fails, the message without a board; one message area at the top (`role="alert"`), kept through the reload, cleared at the next move or view change or a page change, not by choosing another stage on a phone (FR-024, research §13); focus after a keyboard move as research §13; phone (`useIsPhone`): stage buttons with counts, one column, starting with New, staying on the shown stage after a move, focus on its heading (US9-4, US9-5, FR-038). *(Added 2026-12-23, before phase 4, research §13 (a)–(f):)* (a) a "New Opportunity" button that opens `/opportunities/new` (FR-026); (b) one move at a time: from the start of a request until its answer, and until the end of the reload if there is one, every card's "Move to…" and the "All" / "My Opportunities" buttons are disabled, and only the moving card shows "Moving…"; (c) while a view change loads, "Move to…" is disabled but the view buttons still work (quick switching; older answers ignored); (d) if loading another view fails, the old board stays, the message is shown and the pressed view button goes back to the view of the board shown (FR-025); (e) the stages of the "Move to…" list come from the board answer; (f) focus: the `returnFocus` of a dialog is the card's "Move to…" button; after any reload the card is found again by its id on the new board (its "Move to…" button, else the heading of the target column; after the Reopen dialog the target is the stage in the saved answer); the focus is set only after the buttons are enabled again; a move saved but whose reload failed → the card's button on the old board; on a phone after a reload → the heading of the shown stage; column headings have `tabIndex={-1}`; a reload always reads the view chosen at that moment; every move goes through `requestMove(card, targetStage)` (phase 5 calls it from a drop)
- [X] T068 [US2] In `frontend/src/App.jsx`, `/opportunities` now shows `OpportunityBoardPage` (the redirect goes); in `frontend/src/pages/OpportunitiesPage.jsx` add the link to the board (US2-16, FR-005, FR-026)
- [X] T069 [US2] Add board styles to `frontend/src/styles.css`: six columns with `minmax(140px, 1fr)` and 0.5 rem gaps inside a box with `overflow-x: auto` (all six fit at 1280 px with the menu shown; narrower windows scroll inside the box only), cards, the "Moving…" state, the phone stage buttons, the "Move to…" list; all text at least 14 px (FR-038, US9-6, research §16). *(Added 2026-12-23, before phase 4, research §16:)* the root font is 15 px, so `0.875rem` is only about 13 px: new board text is written in px (at least `14px`) or as at least `0.95rem`; the "Move to…" list is styled as part of the card (normal flow, no `position: absolute`)

**End of phase 4: run, build, check, stop**

```powershell
cd backend
uv run pytest tests/test_board.py tests/test_opportunity_stages.py tests/test_opportunity_concurrency.py tests/test_opportunity_permissions.py tests/test_record_permissions.py tests/test_access_rules.py
uv run pytest
cd ..\frontend
npm run build
```

**Browser checks (developer)**:
- **M1** ("Opportunities" now opens the board);
- **M2**, the "changes shown on the board" part;
- **M4**;
- **M6** (keyboard only, with the SC-002 keyboard timing);
- **M5** with "Move to" chosen with the mouse instead of dragging: Won question and Cancel, Won
  without an amount, Lost dialog (Escape, no reason, "Other", backend stopped), reopen warnings,
  Won → Lost at once, "Moving…", backend stopped, the message going away, "My Opportunities" kept
  (dragging itself: phase 5);
- **M8 steps 1, 8, 9** (with "Move to"), **10, 11, 12**;
- **M13**, the board part at 375 px;
- **M14**, the board part (six columns at 1280 px with the menu shown; scrolling inside the board
  at 768 px and at about 1100 px);
- **M15** (touch emulation);
- **M17**, the board part.

Update the 003 row in `PROJECT_CONTEXT.md` section 6 (this phase done, test count, browser
checks done or still open). **Stop for the developer's approval to commit.**

---

## Phase 5: Drag and drop (build step 5)

**Goal**: cards can also be moved by dragging them with a mouse; a drop calls the same
`requestMove` as "Move to".

**Independent Test**: drag cards to every kind of column, and onto their own column.

- [X] T070 [US2] Add drag and drop to `frontend/src/pages/OpportunityBoardPage.jsx` with the browser's built-in events: cards `draggable` (not while "Moving…"); the name link on a card gets `draggable={false}`, because browsers drag links by themselves; `dragstart` keeps the card's id and calls `event.dataTransfer.setData(...)` (some browsers start no drag without it); each column's `dragover` calls `event.preventDefault()`, otherwise `drop` never happens; `drop` calls `requestMove(card, columnStage)`; a drop on the card's own column does nothing; the focus rules after a dialog opened by a drag go to the card's "Move to…" button (US2-6, US2-9, US2-17, FR-023, research §13, §14). *(Added 2026-12-23, before phase 5, research §13 (a)–(f):)* (a) the board's message area stays visible while the page scrolls (sticky at the top), only on the board; the element that gets the focus keeps a top scroll margin of the message area's height, so the message never covers it; (c) a card is `draggable` only when no move runs, no view loads and the screen is not a phone; (d) `dragstart` keeps the dragged card's id in a ref; `dragover` calls `preventDefault()` only when that ref is set (files, text and links from elsewhere are ignored); (e) the column under the pointer is marked as the drop target, not the card's own column (a drop there is not accepted); the column is found from the element under the pointer on each `dragover`, so the mark does not flicker over the cards; `dragend` always clears the mark and the ref (also after Escape or a drop outside the board); (f) the drop finds the card by its id on the board now shown and calls `requestMove(card, columnStage)` just after the drop event has ended (`setTimeout(…, 0)`), and does nothing if the page was left meanwhile; no move rule is copied, and "Move to…" works as before
- [X] T071 [US2] Add drag styles to `frontend/src/styles.css`: a grab cursor on cards and a visible drop-target mark on the column under the pointer (US2-6). *(Added 2026-12-23, before phase 5, research §13 (a), (b):)* the sticky message area of the board (with a background, above the cards) and the top scroll margin of the board's focusable elements; (b) all columns shown next to each other are equally tall (`align-items: stretch`), so an empty or short column can be dropped on over its full height; any new text at least 14 px, written in px

No backend code changes in this phase (the move endpoints and their tests are from phase 4).

**End of phase 5: run, build, check, stop**

```powershell
cd backend
uv run pytest
cd ..\frontend
npm run build
```

**Browser checks (developer)**: **M5** in full, by dragging (with the SC-002 mouse timing);
**M8 step 9** by dragging; a short **M6** to check that the keyboard still works.

Update the 003 row in `PROJECT_CONTEXT.md` section 6 (this phase done, test count, browser
checks done or still open). **Stop for the developer's approval to commit.**

---

## Phase 6: Account page section and the header menu button (build step 6)

**Goal**: an Account's page lists its Opportunities and offers "New Opportunity"; a header button
hides and shows the menu (remembered on tablet and PC; over the page on a phone); the header shows
everything at 375 px.

**Independent Test**: open an Account with open, closed and overdue Opportunities; add one from
there; hide and show the menu at 1280, 768 and 375 px, with the mouse and the keyboard.

- [X] T072 [US5] Add the Opportunities section below the Contacts section in `frontend/src/pages/AccountDetailPage.jsx`: loads `GET /api/opportunities?account_id={id}` (server order: open first, each by date); a `data-table` in a `table-box`, `data-label` on every cell: name (link to the page, router state `{ fromAccountId: id }`, used by T036), stage (`cell-nowrap`), amount (`cell-nowrap`), expected close date (`cell-nowrap`) with "Overdue", owner; cells with names, emails or other longer text (name, owner) get `cell-text` *(added 2026-12-23, phase 2 review)*; "No Opportunities yet." when empty; "New Opportunity" → `/opportunities/new?accountId={id}` (US5-1, US5-2, FR-012, FR-027, FR-038). *(Added 2026-12-23, before phase 6, research §14 (a):)* the section loads by itself; if it fails, its message is shown inside the section, and the rest of the page, including the Contacts section and Delete, still works; the server's order is kept; the same table box, `data-label`, `cell-text`, `cell-nowrap`, `formatYen`, `formatDate` and "Overdue" mark as `OpportunitiesPage.jsx`; the Contacts section is not changed here (its phone layout is T081)
- [X] T073 [US5] In `frontend/src/pages/OpportunityFormPage.jsx`: `?accountId=` chooses that Account on create; after Save and on Cancel go back to `/accounts/{accountId}` (US5-3, FR-027). *(Added 2026-12-23, before phase 6, research §14 (b):)* as `returnAccountId` in `ContactFormPage.jsx`: `?accountId=` counts only when that Account is in the loaded Account list; then the Account is chosen, and Save, Cancel and the back link go to that Account's page; otherwise it is ignored and the form works as from the board; after Save the user returns to the Account they came from, even if they chose another Account in the form
- [X] T074 [US8] In `frontend/src/components/Layout.jsx`: two states (research §15): `menuHidden` (tablet and PC) read from and written to `localStorage` key `tecnos_crm_menu_hidden` inside `try/catch` (storage refused → the button still works for that visit), no value → shown; `phoneMenuOpen` (phone only, never saved), closed on every page change (`useLocation`) and with Escape; `useIsPhone()` decides which state applies; on a phone the remembered choice is neither used nor changed; focus: when the phone menu opens, its first entry; when it closes without a page change ("Hide menu", Escape, the entry of the page already open), the header's menu button (FR-034, FR-035, US8-2, US8-4, US8-5, US9-8..US9-10). *(Added 2026-12-23, before phase 6, research §15 (c), (d), (f), (g):)* (c) while the phone menu is open the main area is `inert` (cannot be used or reached with Tab; the header stays usable), and a tap outside the menu closes it with the focus back on the menu button; (d) when the window becomes wider than a phone while the phone menu is open, `phoneMenuOpen` is set to closed; (f) "the entry of the page already open" means the same pathname (on `/opportunities/5`, "Opportunities" opens the board: a page change); (g) `menuHidden` is read from storage in the state's first value, before the first display, so a hidden menu never flashes
- [X] T075 [US8] In `frontend/src/components/Header.jsx`: a real `<button>` with `aria-expanded` and `aria-controls="app-sidebar"`; label on a phone "Hide menu" while the menu is open, otherwise "Show menu"; on tablet / PC "Show menu" while hidden, otherwise "Hide menu"; Enter and Space work as a click (US8-1, US8-3, FR-034)
- [X] T076 [US8] In `frontend/src/components/Sidebar.jsx`: `id="app-sidebar"`; hidden → not displayed (`display: none`), so Tab cannot reach it; on a phone it opens over the page; **every entry's click closes the phone menu**, also the entry of the page already open (US9-9, research §15). *(Added 2026-12-23, before phase 6:)* a hidden menu stays in the page (only `display: none`), so `aria-controls="app-sidebar"` always points at an element
- [X] T077 [US9] Add to `frontend/src/styles.css` (research §16, §17 build step 6): the hidden-menu layout (page column `minmax(0, 1fr)` over the full width), the phone menu over the page (this **replaces** T034's temporary phone layout, where the menu was shown above the page: remove that rule), and the header that can grow: `grid-template-rows: minmax(var(--header-height), auto) 1fr` (no longer a fixed 56 px), `.app-header` with `flex-wrap: wrap`, the full name allowed to wrap (`overflow-wrap: anywhere`); at 375 px the app name, the full name, the menu button and Log out are all shown, none cut off (FR-038, 001 FR-017). *(Added 2026-12-23, before phase 6, research §16 (e):)* the phone menu starts directly below the header, also when the header has two rows: it is placed with the page grid (the page area below the header), not with a fixed 56 px; it lies above the board's sticky message area (`z-index: 2`); the dimmed page behind it closes the menu when tapped; new text at least 14 px, written in px; the board is checked with the menu hidden and shown (columns, dragging, the sticky message, the dialogs). *(Note 2026-12-23, 001 T063, 001 research.md §17:)* the header no longer wraps onto two rows; on a phone it is one row (menu icon, app name, Log out icon) and the full name is at the top of the opened phone menu

No backend code changes in this phase (`?account_id=` and `is_overdue` are tested in T018).

**End of phase 6: run, build, check, stop**

```powershell
cd backend
uv run pytest
cd ..\frontend
npm run build
```

**Browser checks (developer)**:
- **M10** in full (with "Overdue" in the section and the SC-001 timing);
- **M9**, the part "open one from an Account's section and delete it";
- **M12**;
- **M13**, the menu and header parts, on every 003 page at 375 px (header with a long full name,
  menu focus, the entry of the page already open); *(note 2026-12-23, 001 T063: the full name
  is now in the phone menu, not the header; 001 quickstart M9)*
- **M1** once more.

Update the 003 row in `PROJECT_CONTEXT.md` section 6 (this phase done, test count, browser
checks done or still open). **Stop for the developer's approval to commit.**

---

## Phase 7: Phone and tablet layout for the 001 and 002 screens (build step 7)

**Goal**: every 001 and 002 page works at 375, 768 and 1280 px; the 001 / 002 hint, field error
and badge texts are raised to 14 px.

**Independent Test**: open every 001 and 002 page at the three widths.

- [X] T078 [P] [US9] In `frontend/src/pages/UsersPage.jsx`: `data-label` on every table cell and the table inside a `table-box`; cells with names, emails or other longer text get `cell-text` *(added 2026-12-23, phase 2 review)* (US9-2, FR-038). *(Added 2026-12-23, before phase 7, research §16 (d):)* `data-label` = the column heading: "Full name", "Email", "Type", "Status", and **"Actions"** for the Edit cell; Type, Status and the Edit cell get `cell-nowrap` ("Administrator" never breaks in the middle); Full name and Email get `cell-text`; links, order and values unchanged
- [X] T079 [P] [US9] In `frontend/src/pages/AccountsPage.jsx`: `data-label` on every table cell and the table inside a `table-box`; cells with names, emails or other longer text get `cell-text` *(added 2026-12-23, phase 2 review)* (US9-2, FR-038). *(Added 2026-12-23, before phase 7, research §16 (d):)* `data-label` = the column heading: "Account name", "Industry", "Phone", "City", "Owner"; every cell gets `cell-text`, also Phone; links, order and values unchanged
- [X] T080 [P] [US9] In `frontend/src/pages/ContactsPage.jsx`: `data-label` on every table cell and the table inside a `table-box`; cells with names, emails or other longer text get `cell-text` *(added 2026-12-23, phase 2 review)* (US9-2, FR-038). *(Added 2026-12-23, before phase 7, research §16 (d):)* `data-label` = the column heading: "Name", "Account", "Job title", "Email", "Phone", "Owner"; every cell gets `cell-text`, also Phone; links, order and values unchanged
- [X] T081 [US9] In `frontend/src/pages/AccountDetailPage.jsx`, the Contacts section: `data-label` on every cell and the table inside a `table-box`; cells with names, emails or other longer text get `cell-text` *(added 2026-12-23, phase 2 review)* (US9-2, FR-038) (same file as T072: after it). *(Added 2026-12-23, before phase 7, research §16 (d):)* only the Contacts section's table changes (the Opportunities section of T072 stays as it is); `data-label` = the column heading: "Name", "Job title", "Email", "Phone"; every cell gets `cell-text`, also Phone; links (with `{ fromAccountId }`), order and values unchanged
- [X] T082 [US9] In `frontend/src/styles.css`: `.field-hint`, `.form-hint`, `.field-error` (now about 13 px) and `.badge` (now 12 px) raised to at least 14 px (research §16, §17 build step 7; FR-038); the login card fits at 375 px. (The wrapping of `.page-header`, `.header-actions`, `.form-actions` and `.search-box` and the smaller `.app-main` padding on a phone are already done in T034.) *(Added 2026-12-23, before phase 7, research §16 (a), (b), (e):)* the four sizes are written as `14px` (not `0.875rem`, about 13 px with the 15 px root font); (a) `h1`, `h2` and `.alert` get `overflow-wrap: anywhere`, and `.page-header` wraps at every width (with a gap), so a long heading takes its own row instead of being squeezed next to the buttons; (b) on a phone only, inside `.table-box` only: an empty cell shows "—" after its label (`td:empty::after`); the tables on tablet and PC do not change; (e) `.table-box` gets `position: relative`, so the hidden "Actions" heading (`position: absolute`) stays inside the scrolling box; `.page-header` is shared, so the 003 pages (board, list, Opportunity's page, Account sections) are checked too; the comments that say "build step 7" are updated
- [X] T083 [US9] Check each 001 and 002 page at 375, 768 and 1280 px and fix what is needed, with CSS in `frontend/src/styles.css` where possible and in the page file only where CSS alone cannot: `frontend/src/pages/LoginPage.jsx`, `HomePage.jsx`, `MyPasswordPage.jsx`, `UsersPage.jsx`, `UserFormPage.jsx`, `AccountsPage.jsx`, `AccountDetailPage.jsx`, `AccountFormPage.jsx`, `ContactsPage.jsx`, `ContactDetailPage.jsx`, `ContactFormPage.jsx`, `NotFoundPage.jsx`: no sideways page scroll, one column for forms and record pages on a phone, nothing cut off, every button, link and field usable (US9-1, US9-3, FR-038, SC-011). *(Added 2026-12-23, before phase 7, research §16 (c):)* `HomePage.jsx` text becomes "This is Tecnos CRM Cloud. Use the menu to get started." (the menu can be hidden); read every page file above and the CSS it uses, looking for fixed widths, rows that do not wrap and text under 14 px; layout and text size only, what the pages do is unchanged; list what the developer must look at in the browser

No backend code changes in this phase.

**End of phase 7: run, build, check, stop**

```powershell
cd backend
uv run pytest
cd ..\frontend
npm run build
```

**Browser checks (developer)**: **M13** and **M14** in full, on every page of the list (001, 002
and 003), including the text sizes (hints, field errors, the Active / Inactive badge) and the
tables at 768 px with the menu shown.

Update the 003 row in `PROJECT_CONTEXT.md` section 6 (this phase done, test count, browser
checks done or still open). **Stop for the developer's approval to commit.**

---

## Phase 8: Polish, independent review, final checks (build step 8)

**Purpose**: final review and checks over the whole feature, then `/speckit-converge`.

- [x] T084 Review the new and changed backend files (`backend/app/models/opportunity.py`, `schemas/opportunity.py`, `schemas/fields.py`, `services/opportunity_service.py`, `services/opportunity_stages.py`, `services/board_service.py`, `services/account_service.py`, `routers/opportunities.py`, `routers/choices.py`): no `from app.permissions import`, no permission rule outside `backend/app/permissions.py` (unchanged: check with `git diff main -- backend/app/permissions.py`), no SQL from strings, every list through `visible_records` first, every change through the locked read, no query per card or row; and all new screen text and file names in our own wording (FR-031, FR-037, constitution III and VI); fix anything found
- [x] T085 Independent review (PROJECT_CONTEXT.md §3): run `/code-review high` and `/security-review` on the branch `003-opportunities`; fix what they find (spec.md / research.md first if a rule changes), then re-run the tests
- [x] T086 Full run of `backend/tests/` and a build of `frontend/`: `uv run pytest` (all 001, 002 and 003 tests; the route check with endpoints 10–34; SC-005, SC-006, SC-009), `npm run build`, `uv run alembic current` = `0003 (head)`; fix any failure
- [x] T087 Developer runs the final manual checks of `specs/003-opportunities/quickstart.md`: a final pass of **M1–M15** and **M17**; **M16** (SC-008, first-time user) may be done later, before the presentation (together with 001 SC-006 and 002 M8, still open)
  *Done 2026-12-23 (developer):* M1–M15 and M17 passed, with the timings in M5, M6 and M10, and the focus check of the phase 8 review (M7) passed. **Still open**: M16 (SC-008, first-time user, before the presentation) and "No Accounts yet" (part of M2, Dec 27 with the empty demo database).
- [x] T088 Update section 6 "Status" of `PROJECT_CONTEXT.md`: the 003 row with tasks done, commits per phase, test count, manual checks done / still open (M16), and the next step (`/speckit-converge`, then merge when the developer says so)

**End of phase 8: run, build, check, stop**

```powershell
cd backend
uv run pytest
uv run alembic current
cd ..\frontend
npm run build
```

**Browser checks (developer)**: final pass of **M1–M15** and **M17**; **M16** when a first-time
user is available.

Update the 003 row in `PROJECT_CONTEXT.md` section 6 (T088). **Stop for the developer's approval
to commit.** Then `/speckit-converge`; 003 is merged into `main` only after a Converged result and
when the developer says so.

---

## Dependencies & Execution Order

### Phase dependencies

- **Phase 1** blocks everything: table, `today_jst()`, field rules, error codes, choices 33 / 34,
  `make_opportunity`, the shared test helpers in `conftest.py`.
- **Phase 2** needs phase 1 (model, field rules, fixtures, helpers).
- **Phase 3** needs phase 2 (`get_locked`, the answers, the page and the form).
- **Phase 4** needs phases 2 and 3 (the board's Won, Lost and reopen use the phase 3 endpoints
  and dialogs).
- **Phase 5** needs phase 4 (`requestMove`).
- **Phase 6** needs phase 2 (list endpoint with `?account_id=`, the form) and phase 4
  (`screen.js`).
- **Phase 7** needs phase 2 (the shared list CSS) and phase 6 (the phone menu, so the pages can
  be checked at 375 px).
- **Phase 8** needs phases 1–7.

### If time runs out

- Work may be **committed** after any phase (with the developer's approval); the app works after
  each one. After phase 2 there are Opportunities with a list; after phase 4 the board ("a real
  sales CRM"); phases 5–7 add drag and drop, the Account section and menu button, and the 001 /
  002 phone layout.
- 003 is **merged into `main` only after phases 7 and 8 and a Converged result** of
  `/speckit-converge` (constitution I and V: an unfinished feature is not half-merged).
- If Dec 23 is not enough, **phase 7 moves to the morning of Dec 24**, followed by phase 8 and
  `/speckit-converge`, **before the 001 review fixes** (PROJECT_CONTEXT.md section 4).

### Within each phase

- Tests and code in the same phase; run the phase's test files, then the full suite.
- Schemas → services → routers → `PROTECTED_ENDPOINTS` / `ENDPOINT_REQUESTS` → frontend helpers →
  pages → routes → styles.

### Parallel opportunities

- Phase 1: T001, T004, T005, T006, T007, T009 together; tests T014–T017 together.
- Phase 2: tests T018–T023 together; T030–T033 together; T041, T042 any time.
- Phase 3: tests T043, T044 together; T050, T051 together.
- Phase 4: tests T055–T058 together; T065, T066 together.
- Phase 7: T078, T079, T080 together.

---

## Parallel Example: Phase 2

```text
Task: "Write backend/tests/test_opportunities.py (T018)"
Task: "Write the API part of backend/tests/test_opportunity_fields.py (T019)"
Task: "Write the edit-rules part of backend/tests/test_opportunity_stages.py (T020)"
Task: "Write the edit part of backend/tests/test_opportunity_concurrency.py (T021)"
Task: "Extend backend/tests/test_accounts.py with the Account delete rule (T022)"
Task: "Write backend/tests/test_opportunity_permissions.py (T023)"

Task: "Create frontend/src/money.js (T030)"
Task: "Add formatDate to frontend/src/dates.js (T031)"
Task: "Create frontend/src/opportunityChoices.js (T032)"
Task: "Create frontend/src/components/OwnerSelect.jsx (T033)"
```

---

## Implementation Strategy

1. Phase 1 → tests, build → 002 M1 / M2 → approval → commit. The app works as in 002.
2. Phase 2 → tests, build → M1, M2, M3, M9, M10 (part), M11, M8-6, M17 (part) → approval →
   commit. **MVP**: Opportunities with list, page, form and the Account delete rule.
3. Phase 3 → M2 (open first, then closed), M7, M8 (2–5, 7), M10 (part) → approval → commit.
4. Phase 4 → M1, M4, M5 (with "Move to"), M6, M8 (1, 8–12), M13 / M14 (board), M15 → approval →
   commit. The board works.
5. Phase 5 → M5 (dragging) → approval → commit.
6. Phase 6 → M10, M9 (part), M12, M13 (menu, header), M1 → approval → commit.
7. Phase 7 → M13, M14 in full → approval → commit.
8. Phase 8 → review, full run, final pass → update PROJECT_CONTEXT.md → approval → commit; then
   `/speckit-converge`; merge into `main` only after Converged and when the developer says so.

Every phase ends by updating the 003 row in `PROJECT_CONTEXT.md` section 6 before its commit.

---

## Coverage: every acceptance scenario, edge case and success criterion

Matches the coverage table in [quickstart.md](./quickstart.md).

| Scenario / rule | Test task | Manual (phase) |
|---|---|---|
| US1-1, US1-2 create | T018 | M2 (2) |
| US1-3 open stages only | T015, T019 | M2 (2) |
| US1-4 … US1-7 field rules | T015, T019 | M3 (2) |
| US1-8 past date, overdue | T018 | M2 (2) |
| US1-9 edit, owner unchanged | T018 | M2 (2) |
| US1-10 edit stage choice | T020 | M2 (2) |
| US1-11 page | T018 | M2, M7, M17 |
| US1-12, US1-13 list, search | T018 | M2 (2; open first, then closed: 3) |
| US1-14 cancel | — | M2 (T037) |
| US1-15 empty amount (open, Lost) | T018, T020 | M2 (2) |
| US2-1 … US2-5 board columns, cards, counts, 30 days | T055 | M4 (4) |
| US2-6 move | T056 | M5 (4, 5) |
| US2-7, US2-8 "Move to", keyboard | — | M5, M6 (4) |
| US2-9 Won question / Lost dialog from the board | — | M5 (4, 5) |
| US2-10 Won without amount from the board | T043 | M5 (4) |
| US2-11 reopen warning from the board | T043 | M5 (4) |
| US2-12 Won ↔ Lost refused | T043 | M5 (4) |
| US2-13 refused because changed by someone else: reload (also emptied amount) | T056, T057 | M8 1, 8, 9, 10 (4) |
| US2-14 other refusal / failure: card returns | — | M5, M8 (4) |
| US2-15 All / My Opportunities, kept on reload | T055 | M4, M5, M8 12 (4) |
| US2-16 link to list and back | — | M4 (4) |
| US2-17 drop on own column | T056 | M5 (5) |
| US3-1 … US3-8 Won, Lost, reopen | T043 | M7 (3) |
| US3-9 … US3-12 edit a closed one | T020 | M7 (3) |
| US3-13, US3-17, US3-18 edit-form state rules | T020, T021 | M8 4, 5 (3) |
| US3-14, US3-15 already Won / Lost / open | T043 | M8 2, 3 (3) |
| US3-16 closed never overdue | T043, T055 | — |
| US3-19 page after a refusal | — | M7, M8 2, 3, 7 (3) |
| US3-20, US3-21 edit form after a refusal | T018, T020 (API) | M8 4, 6 (2, 3) |
| US4-1, US4-2 delete | T018 | M9 (2, 6) |
| US4-3 … US4-6, US4-8 Account delete rule | T022 | M10 (2, 3) |
| US4-7 deleted by someone else | T018, T043, T056 | M8 6, 7, 8 |
| US5-1 Account section (with "Overdue") | T018 (API) | M10 (6) |
| US5-2, US5-3 empty section, New Opportunity | — | M10 (6) |
| US6-1 … US6-3, US6-8 owner | T018 | M11 (2) |
| US6-4 … US6-6 central check: calls, refuse, hide | T023, T044, T058, T013/T024/T045/T059 | — |
| US6-7 hidden Account | T023, T058 | M11 note (2) |
| US6-9 not logged in | T012, T025, T046, T060 (+ 001 tests) | M1 |
| US7-1 … US7-4 sidebar | — | M1 (2, 4, 6) |
| US8-1 … US8-5 menu button | — | M12 (6) |
| US9-1, US9-3 every page at three widths | — | M13, M14 (2, 4, 6, 7) |
| US9-2 lists as cards | — | M13 (2, 6, 7) |
| US9-4, US9-5 phone board | — | M13 (4) |
| US9-6 board on a tablet, six columns at 1280 px | — | M14 (4) |
| US9-7 touch | — | M15 (4) |
| US9-8 … US9-10 phone menu | — | M13 (6) |
| Edge: amount input in detail | T015, T019 | M3 (2) |
| Edge: field-by-field last save wins | T020 | — |
| Edge: later move wins between open stages | T056 | M8 11 (4) |
| Edge: reopen from the other closed stage (accepted) | T043 | — |
| Edge: Won checks the amount at the save | T043 | M8 10 (4) |
| Edge: trim, same names, lengths, currency | T015, T019 | M3 (2) |
| Edge: overdue yesterday / today; closed date at 00:30 JST; 30 days inclusive | T014, T018, T043, T055 | M17 |
| Edge: move changes only the stage | T056 | — |
| Edge: Account deleted while creating / editing; create vs delete | T018, T022 | — |
| Edge: unknown address (also an id that is not a number) | — | M9 (2) |
| Edge: no Accounts yet: "You need an Account first." (T037) | — | M2 (2) |
| `?account_id=` of a hidden Account → `[]` | T023 | — |
| Edge: database down | 001 `test_errors.py` (unchanged) | — |
| FR-004 "Delete <name>?" | — | M9 (2) |
| FR-024 message area, dialogs stay open / close | — | M5, M7, M8 10 (3, 4) |
| FR-025 unknown view | T055 | — |
| FR-038 text sizes, header at 375 px, tables on a tablet | — | M13, M14 (6, 7) |
| Focus: dialogs and phone menu | — | M6, M7, M13 (3, 4, 6) |
| SC-001 under 1 minute | — | M10 (6) |
| SC-002 under 5 s mouse / 10 s keyboard | — | M5 (5), M6 (4) |
| SC-003 board and search under 2 s | T055 | — (by hand later with the 010 demo data) |
| SC-004 counts and totals | T055 | — |
| SC-005 refused without login | T012, T025, T046, T060, T086 | M1 |
| SC-006 central check | T013, T023, T024, T044, T045, T058, T059 | — |
| SC-007 Account delete refused 100% | T022 | M10 |
| SC-008 first-time user | — | M16 (8) |
| SC-009 001 and 002 still work | T086 (full run) | M1, M13, M14 |
| SC-010 two users | T020, T021, T043, T056, T057 | M8 |
| SC-011 three widths | — | M13, M14 (7) |

---

## Notes

- [P] = different files, no dependency on an unfinished task.
- Commit only when the developer approves, at the end of a phase. tasks.md itself is committed
  now, before phase 1, after the developer's review and `/speckit-analyze` (commit "tasks: 003
  tasks, reviewed and analyzed").
- Do not change `backend/app/permissions.py` in this feature (FR-031).
- `/speckit-analyze` was run on 2026-12-23, after the developer's review and corrections of this
  file: 12 findings fixed in the documents; a second run found no critical or high issues.
