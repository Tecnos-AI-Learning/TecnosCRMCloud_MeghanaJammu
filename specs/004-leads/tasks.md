---

description: "Task list for 004 Leads and Lead Conversion"
---

# Tasks: Leads and Lead Conversion

**Input**: `specs/004-leads/` — [spec.md](./spec.md), [plan.md](./plan.md),
[research.md](./research.md), [data-model.md](./data-model.md),
[contracts/api.md](./contracts/api.md), [quickstart.md](./quickstart.md) (plan reviewed and
corrected by the developer, 2026-12-23: corrections A–K)

**Tests**: required (constitution V). Tests are written **in the same phase** as the code they
test. The coverage table at the end maps every scenario, edge case, requirement and success
criterion to a task and a test or manual check (M numbers from quickstart.md).

**Organization**: seven phases, **one per build step of plan.md**, in that order (this project
organises phases by build step, not by user story). Every task still has its story label, except
the cross-cutting tasks of phase 7.

## Format: `[ID] [P?] [U?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency on an unfinished task)
- **[U]**: undo phase (phase 6) only; can be cut (see phase 6). *(2026-12-24, developer: phase 6
  is built, so it can no longer be cut.)*
- **[Story]**: US1–US8 of spec.md
- Paths from the repository root: `backend/app/`, `backend/tests/`, `frontend/src/`, `specs/`

## How every phase runs

1. **Start each phase in a new VS Code chat.** Read `PROJECT_CONTEXT.md`, `CLAUDE.md`,
   `.specify/memory/constitution.md`, `REVIEW.md`, the 004 documents and this file; check
   `git branch --show-current` = `004-leads`. Never read `backend/.env`.
2. Do the phase's tasks in order (tests in the same phase).
3. **End of every phase** (PowerShell 5.1, one command per line):

   ```powershell
   cd backend
   uv run alembic current
   uv run pytest
   cd ..\frontend
   npm run build
   ```

   All backend tests pass (001–003 included, SC-009), the frontend builds; then the developer does
   the phase's **numbered browser check list**; then update the **004 row in `PROJECT_CONTEXT.md`
   section 6** (phase done, test count, browser checks done or open) and **stop**. Commit only
   after the developer's review and browser checks, and only when the developer says so.
4. The app works after every phase (constitution I). **No task outside phase 6 depends on
   phase 6.**

## Rules for every task

These are written once here; the tasks refer to the plan documents instead of repeating them.

- **Permissions**: through the module (`permissions.require / can / visible_records`). Object type
  `"lead"`; Not a fit, Reopen and Convert (also 42, 43) use `"edit"` (FR-010, FR-023). The only
  change to `backend/app/permissions.py` is `hidden_account_named` (phase 4, research §9).
- **Order of checks**: contracts/api.md "Order of checks". Every list through `visible_records`
  **before** group, search and sorting.
- **Every change of a Lead** (38–41, 44) uses `lead_service.get_locked` (research §3).
- **Every new endpoint** goes into `PROTECTED_ENDPOINTS` (`backend/tests/test_access_rules.py`)
  and `ENDPOINT_REQUESTS` (`backend/tests/test_record_permissions.py`) **in the phase that adds
  it**; the route check fails otherwise.
- **Field rules and messages**: data-model.md columns and "Messages", contracts/api.md "Errors";
  each constrained column is cited as data-model.md `leads.<column>` in the task that builds it.
  Wrong value types never give a 500 (as 003).
- **Dates**: `converted_at` from `clock.utcnow()`; tests use the `clock` fixture, never the PC's
  real date. Times shown in JST (`dates.js`).
- **Tests** read data through the API or after `db.rollback()`; concurrency tests clean up as 003
  research §9 (research §3).
- SQLAlchemy only; no SQL from strings; **no new library**; no new `.env` setting.
- **Frontend**: the 003 FR-038 rules (breakpoints in `styles.css` / `screen.js`; tables in
  `table-box` with `data-label`, `cell-text` / `cell-nowrap`; text ≥ 14 px; phone fields 16 px;
  one column on a phone), company style, focus and message rules of `OpportunityDetailPage.jsx`
  (spec FR-035). Every page is built for **phone, tablet and PC from the start**.
- Our own wording only (FR-036, constitution VI).

---

## Phase 1: Table and shared rules (build step 1)

**Purpose**: `leads` table, fixed lists and endpoint 45, field rules, the nine error codes and the
`matches` part, `app/matching.py`, `make_lead`. Afterwards the app works exactly as before, plus
endpoint 45.

- [X] T001 [P] [US1] Create `backend/app/models/lead.py`: `STAGES`, `OPEN_STAGES`, `SOURCES`, `NOT_A_FIT_REASONS`, `GROUPS` (data-model.md "Fixed lists"), the three FK names as constants, and `Lead(OwnedMixin, TimestampMixin, Base)` with data-model.md `leads.first_name`, `leads.last_name`, `leads.company`, `leads.job_title`, `leads.email`, `leads.phone`, `leads.source`, `leads.description`, `leads.stage`, `leads.not_a_fit_reason`, `leads.not_a_fit_note`, `leads.converted_at`, `leads.converted_by_id`, `leads.converted_account_id`, `leads.converted_contact_id`, `leads.converted_opportunity_id` (each `ondelete="SET NULL"`, named) and the indexes of data-model.md "Indexes"; relationship `owner` only (research §1). *(2026-12-24, developer:)* `leads` has two foreign keys to `users` (`owner_id`, `converted_by_id`), so the `owner` relationship names its column (`foreign_keys=owner_id`)
- [X] T002 [US1] Export `Lead` from `backend/app/models/__init__.py` (depends on T001). *(2026-12-24, developer:)* only `Lead`, not the lists: that file already exports the Opportunities' `STAGES`, which the Lead's `STAGES` would replace. The Lead lists are imported from `app.models.lead`, as `routers/choices.py` does for the Opportunity lists
- [X] T003 [US1] Create `backend/alembic/versions/0005_leads.py` (`revision="0005"`, `down_revision="0004"`): the same table, names and indexes; downgrade drops it; no other table changes (depends on T001)
- [X] T004 [P] [US1] Extend `backend/app/schemas/fields.py`: `company` (data-model.md `leads.company`), `lead_source` (data-model.md `leads.source`), `lead_open_stage` / `lead_any_stage` (data-model.md `leads.stage`; "Choose an open stage." / "Choose a stage from the list."), `is_not_a_fit_reason` (data-model.md `leads.not_a_fit_reason`, returns `False` for any other value); the note reuses `lost_note` for data-model.md `leads.not_a_fit_note`; every `Any` check handles a number, `true`, a list and an object (research §2)
- [X] T005 [P] [US2] In `backend/app/errors.py`: the nine codes of contracts/api.md "Errors" (seven Lead states, `convert_try_again`, `possible_duplicate`; for `possible_duplicate` the three messages); `AppError(..., matches=None)` and `error_body` add `matches` only when given (research §8)
- [X] T006 [P] [US5] Create `backend/app/matching.py`: `match_key(text)` (NFKC, `casefold`, white space runs → one space, trimmed; empty → no match) (research §7)
- [X] T007 [US1] `LeadLists` in `backend/app/schemas/choices.py` and endpoint 45 `GET /api/choices/lead-lists` in `backend/app/routers/choices.py` (logged in only, no permission function, like 33) (depends on T002)
- [X] T008 [US1] `backend/tests/conftest.py`: fixture `make_lead(owner=None, **fields)` (research §14; values saved as given, so Not a fit and converted Leads with links can be made directly) and `ID_COLUMNS["lead"] = Lead.id` (depends on T002)
- [X] T009 [US6] Endpoint 45 in `PROTECTED_ENDPOINTS` (`backend/tests/test_access_rules.py`) and `ENDPOINT_REQUESTS` (`backend/tests/test_record_permissions.py`: every builder gets an argument for `make_lead`; `LOGIN_ONLY_ENDPOINTS` + 45; `BUILT_ENDPOINTS` = 10–34 and 45, with a comment that phases 2–4 add 35–44) (research §14)
- [X] T010 [P] [US5] Write `backend/tests/test_matching.py`: the cases of spec Edge Cases and research §7 ("Kobe Steel Works" = "ｋｏｂｅ steel  WORKS"; "Kobe Steel" ≠ "Kobe Steel Works"; ハ / バ / パ and é / e stay different; the accepted NFKC cases; empty never matches)
- [X] T011 [P] [US1] Write the unit part of `backend/tests/test_lead_fields.py`: `company` (required, 255 / 256), `lead_source`, both stage checks, `is_not_a_fit_reason`, note 1,000 / 1,001; wrong value types raise `ValueError` with the field's message
- [X] T012 [P] [US1] Extend `backend/tests/test_choices.py`: endpoint 45 gives stages (with `is_open`), sources and reasons in the spec's order
- [X] T013 [P] [US2] Extend `backend/tests/test_errors.py`: `matches` appears only when given; every other error body is unchanged
- [X] T014 [P] [US2] Start `backend/tests/test_leads.py` with a model check: the three FKs in `Base.metadata` have the data-model.md names and `ondelete="SET NULL"`

**End of phase 1**: `uv run alembic upgrade head` first; `alembic current` = `0005 (head)`,
`uv run alembic check` no differences; then the closing steps above.
**Browser checks (developer)**: 1. log in; 2. Accounts, Contacts, Opportunities board open and
work as before; 3. no "Leads" entry yet.

---

## Phase 2: Leads list, page, form, edit, delete, sidebar; FR-025 (build step 2) 🎯 MVP

**Goal**: record, view, edit (all FR-019 edit rules), list, search and delete Leads on phone,
tablet and PC; "Leads" in the sidebar; a converted Lead's page with its three links (data from
`make_lead` in tests); the failed-delete rule on all four record pages. No duplicate check yet.

### Backend

- [X] T015 [US1] Create `backend/app/schemas/lead.py`: `LeadCreate` (contracts "36 create" without `save_anyway`; `stage`, `owner_id`, `converted_*` not fields), `LeadUpdate` (`opened_stage` required, contracts "38 edit"), `LeadSummary`, `LeadOut` with the three link objects (contracts "Objects"); field rules from T004 and 002 (data-model.md `leads.*`)
- [X] T016 [US1] Create `backend/app/services/lead_service.py`: `list_leads(group, q)` (data-model.md "GROUPS", unknown group → 422 `group`, search with `search.name_contains` on first, last, "First Last", company), `get_lead`, `get_locked` (research §3), `to_out` with the three links (research §10, one `visible_records` query per kind), `create_lead` (owner = caller, stage New, "Enter an email or a phone number." on both fields), `update_lead` (state table of research §3, then the 422 rules on the values after the edit: email or phone, reason / note of a Not a fit Lead, `owner_id` via `owners.check_new_owner`), `delete_lead` (converted → `lead_converted`) (depends on T015)
- [X] T017 [US1] Create `backend/app/routers/leads.py` with 35–39 and include it in `backend/app/main.py` (depends on T016)
- [X] T018 [US6] Add 35–39 to `PROTECTED_ENDPOINTS` and `ENDPOINT_REQUESTS`, and to `BUILT_ENDPOINTS` (`test_record_permissions.py`; else `test_endpoint_list_covers_10_to_34` fails, because it compares the two lists; *corrected 2026-12-23, analyze*) (depends on T017)

### Tests

- [X] T019 [P] [US1] `backend/tests/test_leads.py`: US1-1, 1-2, 1-6, 1-9, 1-10 (groups and order with `clock`, ties), 1-11 (search inside the group, no matches), US4-1, US4-4, US6-1 (owner sent is ignored), US2-13 / 2-14 with `make_lead` (links, "—", `{"available": false}` with `hide`), US2-15 and research §1 (Account, Contact, Opportunity linked from a converted Lead are deleted, also with `hide("lead")`; the Lead shows `null`; an Account with an Opportunity still gives `account_has_opportunities`; a Contact moved to another Account still shows as a link; an unknown Lead id → 404)
- [X] T020 [P] [US1] API part of `backend/tests/test_lead_fields.py`: US1-3, 1-4 (create and edit, values after the edit), 1-5 (002 rules, full-width, dashes), 1-6 source refused, Edge Cases trimming and lengths (every field at its maximum saved), wrong value types → 422 never 500, unknown `group` → 422
- [X] T021 [P] [US3] Edit part of `backend/tests/test_lead_stages.py`: US1-7, 1-8, US3-4 (reason / note rules on a Not a fit Lead), US3-5, every edit row of the research §3 table, US4-2 (delete of a converted Lead), delete checks only "converted or not" (a Lead made Not a fit or reopened meanwhile is still deleted; spec Edge Cases), `opened_stage` unknown → 422
- [X] T022 [P] [US3] `backend/tests/test_lead_concurrency.py`: older-snapshot tests for edit and delete (research §3; they fail without `FOR UPDATE` or `populate_existing`)
- [X] T023 [P] [US6] `backend/tests/test_lead_permissions.py`: `spy`, `refuse`, `hide` for 35–39 (US6-3, 6-4, 6-6), US6-2 (owner change, inactive / unknown owner)

### Frontend

- [X] T024 [P] [US1] Create `frontend/src/leadChoices.js` (endpoint 45; a failed load is not remembered, as `opportunityChoices.js`)
- [X] T025 [US1] Create `frontend/src/pages/LeadsPage.jsx`: groups Open / Not a fit / Converted / All, search (`SearchBox`), columns of spec Assumptions (reason for Not a fit, converted date for Converted), `table-box` cards on a phone (US1-10, 1-11, US7-3; research §11)
- [X] T026 [US1] Create `frontend/src/pages/LeadDetailPage.jsx`: every field, owner, times in JST, the three links ("—", "Not available", name link), actions Edit and Delete for open and Not a fit Leads, none for converted; "Delete <name>?"; refusals and FR-025 as `OpportunityDetailPage.jsx` (message at the top, reload, not-found page with a link to the Leads list) (US1-9, US2-13, 2-14, US3-7, US4-1, 4-3, 4-4)
- [X] T027 [US1] Create `frontend/src/pages/LeadFormPage.jsx`: create (no stage) and edit of an open Lead (open stages only, `opened_stage`, `stage` and `owner_id` sent only when changed, `OwnerSelect` with "(inactive)"); "Enter an email or a phone number." checked before sending; FR-019 refusals keep the typing and give a link; a converted Lead's edit address shows the message and a link, no form; Cancel changes nothing (US1-1..1-8, 1-12, US3-8, US6-2). *(2026-12-24, developer, research §11:)* until phase 3 the edit form of a Not a fit Lead shows the stage as text and has no reason or note fields
- [X] T028 [US7] `frontend/src/App.jsx` routes `/leads`, `/leads/new`, `/leads/:id`, `/leads/:id/edit`; `frontend/src/nav.js` "Leads" between Home and Accounts, marked on every `/leads` page (US7-1, 7-2, FR-034). *(Added 2026-12-23, analyze:)* with it, dated notes "(2026-12-23, 004): 'Leads' now comes between 'Home' and 'Accounts' (`specs/004-leads/spec.md` FR-034); the sidebar check is now 004 quickstart M1" in `specs/003-opportunities/spec.md` User Story 8 scenarios 1 and 2 and in `specs/003-opportunities/quickstart.md` M1 (spec Assumptions). *(2026-12-24, developer:)* the 003 sidebar list is in User Story **7** scenarios 1 and 2 (User Story 8 is "Hide and show the sidebar"), so the notes go there
- [X] T029 [P] [US4] FR-025 in `frontend/src/pages/AccountDetailPage.jsx` and `frontend/src/pages/ContactDetailPage.jsx`: a failed delete with 404 → the not-found page with the link to the list; any other failure → message at the top and focus on the heading (`tabIndex={-1}` ref) (US4-3, research §11)
- [X] T030 [US7] `frontend/src/styles.css`: only what the Lead pages need beyond the shared rules, at 375 / 768 / 1280 px

**End of phase 2**: closing steps. **Browser checks (developer)**: 1. M1 without the rows of the
"Not a fit" and "Converted" groups and without the Convert page (in the browser there are no Not
a fit or converted Leads before phases 3 and 4; the groups open and show their empty message);
2. M2 (with SC-001 on a phone); 3. M3; 4. M8 for an open Lead only (Lead delete; on all four
record pages a delete of an already deleted record and with the server stopped); 5. M10 and M11
for the list, page and form. *(Corrected 2026-12-23, analyze: Not a fit and converted Leads can
be made only from phases 3 and 4; their parts of M1 and M8 are checked there.)*

---

## Phase 3: Not a fit and Reopen (build step 3)

**Goal**: mark a Lead as Not a fit and reopen it; the Not a fit edit form.

- [X] T031 [US3] `LeadNotAFit` and `LeadReopen` in `backend/app/schemas/lead.py` (contracts "40", "41"; the reason checked in the service after the state rules)
- [X] T032 [US3] Create `backend/app/services/lead_stages.py`: `mark_not_a_fit`, `reopen` through `get_locked(..., "edit")`, the state rows of research §3, reason / note rules (FR-008), reopen clears both (FR-009)
- [X] T033 [US3] Endpoints 40, 41 in `backend/app/routers/leads.py`; add them to `PROTECTED_ENDPOINTS`, `ENDPOINT_REQUESTS` and `BUILT_ENDPOINTS` (*corrected 2026-12-23, analyze*, as T018)
- [X] T034 [P] [US3] `backend/tests/test_lead_stages.py`: US3-1, 3-2, 3-3, Not a fit of a Not a fit Lead, Reopen of an open Lead, both on a converted Lead, a deleted Lead (US4-4)
- [X] T035 [P] [US3] `backend/tests/test_lead_concurrency.py`: older-snapshot tests for Not a fit and Reopen
- [X] T036 [P] [US6] `backend/tests/test_lead_permissions.py`: 40, 41 with `spy`, `refuse("lead", "edit")`, `hide`
- [X] T037 [P] [US3] Create `frontend/src/components/NotAFitDialog.jsx` and `frontend/src/components/LeadReopenDialog.jsx` on the unchanged `ActionDialog` (research §11; FR-020 stay open / close rules)
- [X] T038 [US3] `frontend/src/pages/LeadDetailPage.jsx`: "Mark as Not a fit" (open), "Reopen" (Not a fit), the reason and note shown, buttons disabled while an action runs, refusals reload the page (US3-1..3-3, 3-6, 3-7, FR-020)
- [X] T039 [US3] `frontend/src/pages/LeadFormPage.jsx`: Not a fit variant (stage as text, reason and note), `lead_not_a_fit` / `lead_reopened_by_someone_else` keep the typing (US3-4, 3-6, 3-8)

**End of phase 3**: closing steps. **Browser checks (developer)**: 1. M4; 2. M7 without the
Convert parts; 3. M10 and M11 for both dialogs and the Not a fit edit form; 4. *(added 2026-12-23,
analyze)* the Not a fit parts of M1 (the group with its reason) and M8 (delete a Not a fit Lead).

---

## Phase 4: Convert (build step 4) — largest

**Goal**: convert a Lead into a new or existing Account, a new or existing Contact and an optional
Opportunity, all or nothing. Order: **4a** the split (001–003 unchanged), **4b** the backend,
safe stop, **4c** the page.

### 4a. Split of the three creates (no behaviour change)

- [X] T040 [US2] `backend/app/services/account_service.py`: `add_account(db, values, owner_id)` (build, `db.add`, `flush`, no commit); `create_account` calls it and keeps its `require`, commit and answer (research §4)
- [X] T041 [US2] `backend/app/services/contact_service.py`: `add_contact(db, values, owner_id)`; helper `_account_gone_or_raise(db, exc, account_id_sent)` with today's mapping; `_commit` keeps its signature and uses it; `create_contact` runs `add_contact` and `db.commit()` in **one** `try … except IntegrityError` with that helper (research §4, correction B)
- [X] T042 [US2] `backend/app/services/opportunity_service.py`: `add_opportunity(db, *, name, account_id, stage, amount, expected_close_date, description, owner_id)`; `create_opportunity` passes `data.stage` (correction A); the same one-`try` handling with a `_account_gone_or_raise` helper (1452 naming `ACCOUNT_FK_NAME`, as today) (research §4)
- [X] T043 [P] [US2] One new unit test each in `backend/tests/test_contacts.py` and `backend/tests/test_opportunities.py`: an `IntegrityError` from the flush step gives the same answer as one from the commit (422 when ours, re-raised otherwise). The existing `test_account_deleted_between_check_and_save_is_refused[POST]` (both files; the Account really deleted in another session between the check and the insert) and the `_commit` unit tests pass **unchanged**
- [X] T044 [US2] Run `uv run pytest tests/test_accounts.py tests/test_contacts.py tests/test_opportunities.py`, then the full suite: every 001–003 test passes. **Stop point 4a**: the app works as before

### 4b. Backend of Convert

- [X] T045 [US5] Create `backend/app/services/duplicates.py` with the **Account and Contact comparison** (correction H): `account_matches(db, user, name)` and the Contact comparison (same email; same full name in the same Account; email only without an Account), reading only the needed columns through `visible_records`, then details for the matches in one query each (research §7)
- [X] T046 [US2] `hidden_account_named(db, user, name) -> bool` in `backend/app/permissions.py`, the only addition there (research §9; FR-028)
- [X] T047 [US2] In `backend/app/schemas/lead.py`: `LeadConvert` with the nested Opportunity part (same validators as `OpportunityCreate`; `null` = not ticked), `ConvertData`, `ContactPart` (contracts "44 convert", "Convert data", "Contact part"). *(2026-12-24, developer, analyze A10:)* `account_choice` `existing` without `account_id` → 422 `account_id` "Choose an Account from the list."; `contact_choice` `existing` without `contact_id`, or with a new Account → 422 `contact_id` "Choose a Contact from the list."; an id sent with `new` is ignored (contracts "44 convert")
- [X] T048 [US2] Create `backend/app/services/lead_convert.py`: `convert_data` (42) and `contact_part` (43) — Lead via `visible_records` (404), `require(edit)` (403, correction D), state 409, then the lists; 43 with an unknown or hidden `account_id` = without it (correction E); `convert` (44) — contracts "Order of checks", lock order of research §5 with `with_for_update(read=True, of=Account / Contact / User)` (correction F), owner rule (FR-017), `add_*` with the Lead's values as they are (no second field check, correction G), Opportunity with stage `"New"`, Lead update with `converted_at` from `clock.utcnow()`, one commit; any exception → rollback; MySQL 1213 / 1205 at any statement, also the commit → `409 convert_try_again` (research §5)
- [X] T049 [US2] Endpoints 42, 43, 44 in `backend/app/routers/leads.py`; add them to `PROTECTED_ENDPOINTS` and `ENDPOINT_REQUESTS`; `BUILT_ENDPOINTS = range(10, 46)` and rename the check to `test_endpoint_list_covers_10_to_45`

#### Tests

- [X] T050 [P] [US2] `backend/tests/test_lead_convert.py`: US2-1..2-11, 2-17; the Edge Cases of Convert (Lead values at the save, description copied and source not, existing + existing + no Opportunity, chosen Account / Contact deleted or moved → 422); existing records unchanged (US2-9); owner active / inactive (US2-10); a failure in each part and a failing commit save nothing (SC-004); a Lead with every field at its maximum length converts (correction G); 42 / 43 / 44 on Not a fit and converted Leads → 409. *(Added 2026-12-23, analyze review, US2-19:)* 42 and 43 each made to fail (monkeypatch `convert_data` / `contact_part` to raise) answer `500 internal_error` in the standard format and change nothing; 43 asked twice for the same Account gives the same answer (so "Try again" is safe). *(2026-12-24, developer, analyze A10:)* `existing` without `account_id` → 422 `account_id`; `contact_choice` `existing` without `contact_id`, and with `account_choice` `new` → 422 `contact_id`; an `account_id` / `contact_id` sent with `new` is ignored; nothing saved in the refused cases
- [X] T051 [P] [US2] `backend/tests/test_lead_concurrency.py`: older-snapshot test for Convert; two Converts `at_once` (US2-12); Convert with an Account delete and with a Contact delete at once (research §5); 1213 and 1205 each raised once from a statement and once from the commit → 409 `convert_try_again`, nothing saved; another error number → 500, nothing saved (correction J)
- [X] T052 [P] [US6] `backend/tests/test_lead_permissions.py`: 42 and 43 with `refuse("lead", "edit")` → 403 `forbidden` with "You do not have permission to do this." (the text the Convert page shows, US2-18, *added 2026-12-23*) and `spy` shows no Account / Contact read and no `hidden_account_named` call (correction D); 44 refused for the Lead and for each new kind (US6-5); hidden Account / Contact → 422 (US6-7); `hidden_account` yes / no with `hide` (US2-16); 43 with a hidden and an unknown `account_id` equals the answer without it (correction E); a visible Contact match whose Account is hidden has `account: null`
- [X] T053 [P] [US5] Start `backend/tests/test_duplicates.py` with the Account and Contact comparison of `duplicates.py` (rules of research §7, hidden records left out)

**Stop point 4b (safe)**: closing steps; the app works, Convert is reachable only through the
API. If the day ends here, commit after the developer's review (browser checks: 1. M1–M4 short
pass, nothing changed on the screens).

### 4c. The Convert page

- [X] T054 [US2] Create `frontend/src/pages/LeadConvertPage.jsx`: Account, Contact and Opportunity parts by FR-012–FR-014 (advance choices, no "Use existing" when nothing to choose, matches with name, city, owner, hidden-Account sentence, information line); the Contact part reloaded on every Account change with request numbers, "Loading Contacts…" in `aria-live`, Convert disabled while it loads (research §12); field errors mapped to `opportunity.*`, `account_*`, `contact_*`; FR-019 refusals and `convert_try_again` at the top with everything kept; a converted or Not a fit Lead by address → message and link, no form (US2-1..2-8, 2-11, 2-12, 2-16, US3-8). *(Added 2026-12-23, analyze review, research §12:)* opening: 42 → 403: "You do not have permission to do this." with a link to the Lead's page, no form (US2-18); 42 → lost connection or 500+: the message with a link to the Lead's page, no form (US2-19); 42 → 404: the not-found page with a link to the Leads list (spec Edge Cases). Contact part: 43 → lost connection or 500+: the message and "Try again" inside the Contact part only; "Convert" disabled until the part has loaded; Account choice and Opportunity fields kept; before "Try again" is removed the focus moves to the Contact part's heading (`tabIndex={-1}`) (US2-19). Saving: 403, 404, lost connection and 500+ on 44 also show their message at the top with everything kept (FR-018). *(2026-12-24, developer, research §12:)* after a message at the top (403, 404, 409, lost connection, 500+) the focus goes to the page heading; field errors put it on the first field with an error. While no Account is chosen (a match and nothing chosen, or "Use existing" without an Account from the list) the Contact part shows "Choose an Account first.", 43 is not called, and "Convert" can be used: it sends nothing and shows "Choose an Account." / "Choose an Account from the list." next to the Account choice, focus there. "Convert" is disabled only while the Contact part loads, after its load failed, or while the conversion runs
- [X] T055 [US2] `frontend/src/pages/LeadDetailPage.jsx`: "Convert" for open Leads; route `/leads/:id/convert` in `frontend/src/App.jsx` ("Leads" marked) (US2-1, 2-17)
- [X] T056 [US7] `frontend/src/styles.css`: the Convert page in one column on a phone, match lists as cards, radio choices usable with the keyboard (US7-3, 7-4)

**End of phase 4**: closing steps. **Browser checks (developer)**: 1. M5 (with SC-002);
2. M6; 3. M7 (two browsers: Convert parts); 4. M10 and M11 for the Convert page; 5. *(added
2026-12-23, analyze)* the Converted parts of M1 (the group with its converted date; "Leads"
marked on the Convert page) and M8 (a converted Lead offers no Delete).

---

## Phase 5: Duplicate warning (build step 5)

**Goal**: the warning with "Save anyway" on the Account, Contact and Lead create forms.

- [X] T057 [US5] `save_anyway` (boolean, default false; wrong types → 422) on `AccountCreate` (`backend/app/schemas/account.py`), `ContactCreate` (`backend/app/schemas/contact.py`) and `LeadCreate` (`backend/app/schemas/lead.py`); `create_account` and `create_contact` pass `data.model_dump(exclude={"save_anyway"})` to `add_account` / `add_contact` (correction C)
- [X] T058 [US5] `backend/app/services/duplicates.py`: the **Lead comparison** (open Leads only) and one function that builds `409 possible_duplicate` with `matches` (research §8)
- [X] T059 [US5] The duplicate check after `require(create)` and the 422 rules, skipped with `save_anyway: true`, in `backend/app/services/account_service.py` (with `permissions.hidden_account_named`), `backend/app/services/contact_service.py` and `backend/app/services/lead_service.py` (contracts "Order of checks" step 7)
- [X] T060 [P] [US5] `backend/tests/test_duplicates.py`: US5-1..5-9 on 11, 16, 36; Edge Cases (case, spaces, full-width, empty first name, no email); creates with `save_anyway` true and false (correction C); every hidden case of FR-033; a refused create reveals nothing (`spy`: no duplicate function called); edits never warn
- [X] T061 [US5] Run `tests/test_accounts.py` and `tests/test_contacts.py` unchanged; if one fails because of a match, add `save_anyway: true` and write the reason in research §14
- [X] T062 [P] [US5] Create `backend/tests/test_lead_timing.py` (SC-003): `bulk_insert` of 500 Accounts, 1,000 Contacts, 1,000 Leads; each group, a search, 42, 43 and a create with the duplicate check under 2 seconds
- [X] T063 [P] [US5] `frontend/src/api.js`: `ApiError` keeps `matches`
- [X] T064 [P] [US5] Create `frontend/src/components/DuplicateWarning.jsx`: heading, match links (Account: name, city, owner; Contact: name, email, visible Account only; Lead: name, company, email), the fixed hidden-Account sentence, "Save anyway"; `role="alert"`, focus on the box (research §12)
- [X] T065 [US5] `frontend/src/pages/AccountFormPage.jsx`, `ContactFormPage.jsx`, `LeadFormPage.jsx`: the warning on create only; "Save anyway" resends with `save_anyway: true`; changing a compared field removes it; field errors first; the form's own Cancel is the Cancel of FR-027 (US5-1..5-8)
- [X] T066 [US7] `frontend/src/styles.css`: the warning at 375 / 768 / 1280 px

**End of phase 5**: closing steps. **Browser checks (developer)**: 1. M9; 2. M10 and M11 for the
warning on the three forms; 3. a short M2 (Lead create without a match still saves at once).

---

## Phase 6: Undo (build step 6) [U] — built *(2026-12-24, developer)*

**Goal**: five seconds to undo a delete on the four record pages. Frontend only.

*(2026-12-24, developer:)* the developer decided on 2026-12-24 that phase 6 is built, not cut.
The cut rule that stood here ("To cut this phase": a dated note "Phase 6 (undo) cut", leaving
out T067–T071, M12 and the **U** rows) no longer applies.

- [X] T067 [U] [US8] **First**: the dated notes of FR-041 in `specs/002-accounts-contacts/spec.md` (US5, FR-004, FR-009, the "no recycle bin or undo" assumption) and `specs/003-opportunities/spec.md` (US4, US4-3, FR-004, FR-015)
- [X] T068 [U] [US8] Create `frontend/src/useDelayedDelete.js` and `frontend/src/components/UndoBar.jsx` (research §13): 5-second timer, exactly one delete, focus on Undo then back on Delete; the timer is cleared on unmount **and on `pagehide`** (correction I)
- [X] T069 [U] [US8] Use them in `frontend/src/pages/LeadDetailPage.jsx`, `ContactDetailPage.jsx` (question "Delete <name>?", FR-040) and `OpportunityDetailPage.jsx`; failures after the wait follow FR-025 (US8-1..8-3, 8-5, 8-6)
- [X] T070 [U] [US8] `frontend/src/pages/AccountDetailPage.jsx`: FR-039 (Delete only after both sections loaded or failed; refusal at once with a shown Opportunity) (US8-4)
- [X] T071 [U] [US8] `frontend/src/styles.css`: the undo bar at 375 / 768 / 1280 px

**End of phase 6**: closing steps. **Browser checks (developer)**: 1. M12 in full, including the
address bar and Back check; 2. M8 again on the four record pages.

---

## Phase 7: Polish, independent review, final checks (build step 7)

- [X] T072 Add to `REVIEW.md` "Always check" the lines of research §15 (Lead locked read; the hidden-Account sentence as the one written exception; "Not available" on a converted Lead allowed by FR-022)
- [X] T073 Own check of the 004 backend files: `git diff main -- backend/app/permissions.py` shows only `hidden_account_named`; no permission rule elsewhere; no SQL from strings; every list through `visible_records`; every Lead change through `get_locked`; our wording
- [X] T074 `/code-review high` on `004-leads` in a **new chat, report only** (no fixes). *(2026-12-24: no findings.)*
- [X] T075 `/security-review` on `004-leads` in **another new chat, report only**. *(2026-12-24: two low findings, S1 (Convert with a hidden Account showed which visible Contacts belong to it) and S2 (a delete sent after the wait used the login of whoever was logged in then); the developer chose to fix both.)*
- [X] T076 The developer sorts the findings (fix / accept); then **one** fix prompt: documents first (spec / research if a rule changes), then code and tests; full suite and build again. *(2026-12-24: documents first (spec FR-037, research §4 and §13 (e), contracts endpoint 44, quickstart M12); S1 fixed in `lead_convert.py` with a new test in `test_lead_permissions.py` (fails with the old code, passes with the fix); S2 fixed in `useDelayedDelete.js`; full suite **1987 passed**, `alembic current` = `0005 (head)`, frontend builds; no existing test changed.)*
- [X] T077 Developer: final pass of quickstart **M1–M11** (and **M12** if phase 6 was kept); **M13** (SC-011, first-time user) stays open for later, **before Jan 5**. *(2026-12-24, developer: phase 6 is built, so M12 is part of T077.)* *(2026-12-24: T076 reviewed by the guide; the developer's browser checks passed: the two second-tab checks of S2, delete and Undo on the four record pages, one Convert with an existing Account and Contact, and the final pass of M1–M12. M13 still open, before Jan 5.)*
- [X] T078 `PROJECT_CONTEXT.md` 004 row: tasks done, commits, test count, checks done / open (M13), next step `/speckit-converge`, then merge when the developer says so

**End of phase 7**: closing steps; then `/speckit-converge`. 004 is merged into `main` only after
a Converged result (phase 6 included or cut).

---

## Dependencies

- Phase 1 blocks everything. Phase 2 needs 1. Phase 3 needs 2. Phase 4 needs 2 (and 3 for the
  Not a fit refusals of 42–44). Phase 5 needs 4 (`duplicates.py`, `add_*`). Phase 6 needs only
  phase 2 (FR-025 on the pages) and may be cut. Phase 7 needs 1–5 (and 6 if kept).
  *(2026-12-24, developer: phase 6 is built and can no longer be cut, so phase 7 needs 1–6.)*
- Inside a phase: schemas → services → routers → endpoint lists → tests → frontend helpers →
  pages → routes → styles. 4a before 4b before 4c.
- **Parallel**: phase 1 T001, T004–T006, then T010–T014; phase 2 T019–T023, T024, T029; phase 3
  T034–T037; phase 4 T043, T050–T053; phase 5 T060, T062–T064.

## Coverage

T = task, M = quickstart manual check, **U** = phase 6 only.

| Spec item | Tasks | Test file / check |
|---|---|---|
| US1-1, 1-2, 1-6, 1-9 | T015–T017, T019, T025–T027 | leads; M2, M3 |
| US1-3..1-5, Edge Cases trimming, lengths | T004, T011, T020 | fields; M2 |
| US1-7, 1-8, 1-12 | T016, T021, T027 | stages; M2, M3 |
| US1-10, 1-11, FR-006, FR-007 | T016, T019, T025 | leads; M1 |
| US2-1..2-8, FR-011–FR-014 | T045–T050, T054, T055 | convert; M5, M6 |
| US2-9..2-11, FR-015–FR-018, SC-004 | T040–T044, T048, T050, T051 | convert, conc, contacts, opportunities; M6 |
| US2-12, deadlock (Q1) | T048, T051 | conc; M7 |
| US2-13..2-15, FR-021, FR-022 | T016, T019, T026 | leads, perm; M6 |
| US2-16, US2-17, FR-028 | T046, T048, T050, T052 | convert, perm; M4 |
| US2-18, US2-19 (Convert page refused or not loaded; "Try again") *(added 2026-12-23)* | T050, T052, T054 | convert, perm; M5, M6 (US2-18 only by pytest before 005) |
| US3-1..3-5, FR-008–FR-010 | T031–T034, T037–T039 | stages; M4 |
| US3-6..3-8, FR-019, FR-020, SC-005 | T016, T021, T022, T035, T038, T039, T051, T054 | stages, conc; M7 |
| US4-1, 4-2, FR-024 | T016, T019, T021, T026 | leads, stages; M8 |
| US4-3, FR-025 | T026, T029 | M8 |
| US4-4 | T019, T034, T050 | leads, stages, convert; M7 |
| US5-1..5-9, FR-026, FR-027, SC-008 | T045, T053, T057–T061, T063–T065 | dup, match; M9 |
| US6-1, 6-2, FR-029 | T016, T019, T023 | leads, perm; M3 |
| US6-3..6-7, FR-030, FR-031, FR-033, SC-007 | T018, T023, T036, T052, T060 | perm, dup |
| US6-8, FR-032, SC-006 | T009, T018, T033, T049 | access |
| US7-1, 7-2, FR-034 | T028, T055 | M1 |
| US7-3, 7-4, FR-035, SC-010 | T025–T030, T054, T056, T066 | M10, M11 |
| FR-001–FR-005 | T004, T015, T016, T027 | leads, fields; M2, M3 |
| FR-023 | T048, T052 | perm |
| FR-036 (errors, wording) | T005, T013, T073 | errors, every file |
| Edge Cases: comparison, empty first name, no email | T006, T010, T045, T058, T060 | match, dup |
| Edge Cases: Convert values at the save, copies, existing + existing | T048, T050 | convert |
| Edge Cases: converted / Not a fit forms by address | T027, T054 | stages, convert; M7 |
| Edge Cases: chosen Account / Contact gone, database down | T048, T050, T051 | convert, conc |
| Edge Cases: Contact moved after Convert, delete checks only "converted", unknown Lead | T019, T021 | leads, stages |
| Edge Cases: two creates at the same moment (accepted) | — | accepted, no test |
| SC-001, SC-002 | T027, T054 | M2, M5 |
| SC-003 | T062 | timing (by hand Dec 27 with demo data) |
| SC-009 | T044, T061, every phase end | full suite |
| SC-011 | T077 | M13 (open, before Jan 5) |
| US8-1..8-6, FR-037–FR-041, SC-012 **U** | T067–T071 | M12 **U** |
| Corrections A, B (creates unchanged) | T042, T043, T044 | contacts, opportunities |
| Corrections C–G, J | T057, T052, T048, T050, T051 | dup, perm, convert, conc |
