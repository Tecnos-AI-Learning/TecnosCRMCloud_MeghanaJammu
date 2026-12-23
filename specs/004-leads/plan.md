# Implementation Plan: Leads and Lead Conversion

**Branch**: `004-leads` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

## Summary

Add Leads (one person and their company before they are a customer): create, view, edit, list
in groups, search, mark as Not a fit, reopen, delete, and **convert** into an Account (new or
existing), a Contact (new or existing) and optionally an Opportunity, all in one transaction. Add
a **duplicate warning** with "Save anyway" on the Account, Contact and Lead create forms, decided
by the server. Fix the failed-delete behaviour on all four record pages (FR-025). Last and
cut-first: a **5-second undo** on delete, frontend only.

One new table `leads` (migration 0005) with three ON DELETE SET NULL links, so a Lead never
blocks a delete. Everything else reuses 001–003: the error format, `get_current_user`, the
central `permissions.py` (object type `"lead"`; Not a fit, Reopen and Convert are `edit`), owner
rules, search helper, field rules, the **locked, fresh read** of 003 for every change, and the
frontend's `ActionDialog`, `OwnerSelect`, phone card CSS and focus rules. New pieces:
- **Convert** as one transaction with one commit, a fixed lock order, and small `add_…`
  functions split out of the 002 / 003 creates, which keep exactly their answers today
  (research §4, §5). A deadlock or lock wait timeout during Convert gives `409
  convert_try_again` (spec FR-018, decided 2026-12-23).
- **One comparison helper** (`app/matching.py`: NFKC, casefold, spaces) for the duplicate warning
  and the Convert page (research §7).
- **One new function in `permissions.py`**, `hidden_account_named`, the only code that looks at
  Accounts the user may not see; it answers only yes / no (research §9).
- **One optional part `matches`** in the error object, only for `409 possible_duplicate`
  (research §8).

Details and alternatives: [research.md](./research.md). Patterns that are the same as 003 are
not explained again here.

## Technical Context

**Language/Version**: Python 3.13 (uv); JavaScript (ES2022) with Vite, as in 001–003

**Primary Dependencies**: unchanged; **no new libraries** (`unicodedata` is standard library)

**Storage**: MySQL 8; new table `leads` (migration `0005`); no change to existing tables

**Testing**: pytest + TestClient on `tecnos_crm_test` (existing fixtures plus `make_lead`);
manual checks in [quickstart.md](./quickstart.md) at 375, 768 and 1280 px

**Target Platform**: as 003 (localhost, Chrome / Edge, device mode for phone and tablet)

**Project Type**: web application (backend API + single-page frontend)

**Performance Goals**: SC-003: each list group, a search, and the Convert page's matches under 2
seconds with 1,000 Leads, 500 Accounts and 1,000 Contacts; SC-001 and SC-002 by hand

**Constraints**: every Lead action, list, Convert part and duplicate check through
`permissions.py`; no SQL from strings; times UTC shown in JST; the 003 breakpoints and text
sizes; PowerShell 5.1 commands; no new `.env` settings

**Scale/Scope**: 11 new endpoints (35–45), 2 changed (11, 16); 4 new pages (list, page, form,
Convert page), 3 new components (two Lead dialogs, duplicate warning) plus the undo hook / bar

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How this plan complies | Result |
|---|---|---|
| I. Always working, in slices | Own folder `specs/004-leads`. Migration 0005 only adds a table. Seven build phases, each leaving the app working; phases 1–5 and 7 are complete without phase 6 (undo). 001–003 tests that change are only endpoint lists and new duplicate / delete tests (research §14); all others must still pass (SC-009). | Pass |
| II. Spec first | spec.md specified and clarified (developer corrections and decisions, 2026-12-23); this plan, then tasks.md and `/speckit-analyze`, before any code. | Pass |
| III. Security by default | Every new endpoint needs a login and is in `PROTECTED_ENDPOINTS`. Lead owner via `OwnedMixin`. Every action calls `permissions.require`, every list, match list and link goes through `visible_records`. **One new function in `permissions.py`** (`hidden_account_named`), which is the single written exception of the spec (FR-028): it reads Account names that the user may not see and answers only yes / no, and it uses `visible_records` itself, so 005 needs no change. ON DELETE SET NULL on the Lead links reaches Leads the user may not see, as 002's Contacts. SQLAlchemy only. | Pass |
| IV. Keep it simple | No new library. Comparison in Python over a few thousand rows instead of a new column. Convert splits only the "build and add" part of three existing creates. Lead dialogs are two small files on the existing `ActionDialog`. | Pass |
| V. Tested against the spec | Coverage table in [quickstart.md](./quickstart.md): every scenario, requirement and success criterion has a test or a manual check; hidden records are tested only by pytest before 005. | Pass |
| VI. Original product | Our own wording from the spec ("Not a fit", "Save anyway", "Convert", "Deleting <name>… Undo"); company style; no Salesforce names or design. | Pass |
| Technical Constraints (one error format) | **One small extension**: only `409 possible_duplicate` carries an optional `matches` part next to `code` and `message`; `fields` stays only for `validation_error`, and every other error is exactly as in 001. A dated note is written in [001 contracts/api.md](../001-foundation/contracts/api.md#errors). The shape stays one format, read by the one `api.js`. | Pass |
| Workflow | `/speckit-clarify` done (2026-12-23). **`/speckit-checklist` is skipped for 004** (developer's decision: most of 004 repeats the patterns of 003, and the new parts were reviewed by the developer before the plan). `/speckit-tasks` and `/speckit-analyze` follow. Independent review (`/code-review high` + `/security-review`) before `/speckit-converge`, as in 002 and 003. | Pass |

**Post-design re-check (after Phase 1)**: still Pass. The design added locks on existing rows
during Convert (shared locks on the chosen Account, Contact and the Lead's owner, each locking
only its own table; research §5), three ON DELETE SET NULL foreign keys, and one choices
endpoint (45). None adds a library or a permission rule outside `permissions.py`. *(2026-12-23,
plan review:)* re-checked after the developer's corrections A–K: still Pass; Q1 is decided
(`409 convert_try_again`, spec FR-018).

## Project Structure

### Documentation (this feature)

```text
specs/004-leads/
├── plan.md              # This file
├── research.md          # Decisions and alternatives (§1–§16)
├── data-model.md        # leads table, fixed lists, state rules, messages
├── quickstart.md        # Coverage table, manual checks M1–M13 (M12 = undo phase)
├── contracts/api.md     # Endpoints 35–45, changed 11 and 16, errors, order of checks
├── checklists/requirements.md   # Spec quality checklist (from /speckit-specify)
└── tasks.md             # /speckit-tasks (not created here)
```

### Source Code (repository root)

New files are marked **new**; the others get only the change noted.

```text
backend/
├── alembic/versions/0005_leads.py         # new: leads, indexes, three named SET NULL foreign keys
├── app/
│   ├── matching.py                        # new: match_key() (NFKC, casefold, spaces)
│   ├── permissions.py                     # + hidden_account_named(db, user, name) -> bool (the only addition)
│   ├── errors.py                          # + the nine 004 codes (seven Lead states, convert_try_again, possible_duplicate); AppError / error_body: optional `matches`
│   ├── main.py                            # + include leads router
│   ├── models/lead.py, models/__init__.py # new: Lead, STAGES, OPEN_STAGES, SOURCES, NOT_A_FIT_REASONS, FK names
│   ├── schemas/fields.py                  # + company, lead source, lead stage checks
│   ├── schemas/lead.py                    # new: Create, Update, NotAFit, Reopen, Convert (+ nested opportunity), Out, Summary, Convert data
│   ├── schemas/account.py, contact.py     # + save_anyway on the create bodies (phase 5; never stored, never passed to the model)
│   ├── schemas/choices.py                 # + LeadLists
│   ├── services/lead_service.py           # new: list / groups / search, get, get_locked, create, update, delete
│   ├── services/lead_stages.py            # new: Not a fit, Reopen
│   ├── services/lead_convert.py           # new: Convert page data (42, 43), convert (44), 1213 / 1205 → convert_try_again
│   ├── services/duplicates.py             # new: Account and Contact comparison (phase 4, used by 42 / 43); Lead comparison (phase 5)
│   ├── services/account_service.py        # + add_account (create_account calls it); phase 5: save_anyway excluded from Account(...), duplicate check
│   ├── services/contact_service.py        # + add_contact (create_contact calls it, inside the same IntegrityError handling as the commit); phase 5: save_anyway excluded, duplicate check
│   ├── services/opportunity_service.py    # + add_opportunity(…, stage, …) (create_opportunity calls it with the sent stage, inside the same IntegrityError handling as the commit)
│   └── routers/leads.py, routers/choices.py  # new: 35–44; + 45
└── tests/
    ├── conftest.py                        # + make_lead; ID_COLUMNS["lead"]
    ├── test_access_rules.py               # + 35–45
    ├── test_record_permissions.py         # + 35–45 in ENDPOINT_REQUESTS; covers_10_to_45
    ├── test_matching.py                   # new: match_key, NFKC cases
    ├── test_leads.py, test_lead_fields.py # new: US1, US4, US6-1, US6-2, field rules
    ├── test_lead_stages.py                # new: US3, FR-019 edit rules
    ├── test_lead_convert.py               # new: US2, failure in each part, owner, links, deletes
    ├── test_lead_concurrency.py           # new: older-snapshot tests, two Converts, Convert vs deletes
    ├── test_lead_permissions.py           # new: spy / refuse / hide for 35–45 and each Convert part
    ├── test_duplicates.py                 # new: US5 on 11, 16, 36; hidden cases; refused create
    └── test_lead_timing.py                # new: SC-003

frontend/src/
├── App.jsx, nav.js                        # + /leads routes; "Leads" between Home and Accounts
├── api.js                                 # + ApiError.matches
├── leadChoices.js                         # new: loads endpoint 45 (a failed load is not remembered)
├── components/NotAFitDialog.jsx, LeadReopenDialog.jsx   # new: on the unchanged ActionDialog
├── components/DuplicateWarning.jsx        # new: shared warning (phase 5)
├── components/UndoBar.jsx, useDelayedDelete.js          # new: phase 6 only
├── pages/LeadsPage.jsx, LeadDetailPage.jsx, LeadFormPage.jsx, LeadConvertPage.jsx  # new
├── pages/AccountDetailPage.jsx, ContactDetailPage.jsx   # phase 2: FR-025 delete failure; phase 6: undo
├── pages/OpportunityDetailPage.jsx        # phase 6: undo
├── pages/AccountFormPage.jsx, ContactFormPage.jsx       # phase 5: duplicate warning
└── styles.css                             # + Convert page, match lists, warning, undo bar

specs/001-foundation/contracts/api.md      # Errors: dated note on `matches` (written now)
specs/002-accounts-contacts/contracts/api.md  # endpoints 11, 16: dated notes (written now)
specs/002-…/spec.md, specs/003-…/spec.md   # undo notes only in phase 6 (FR-041)
REVIEW.md                                  # phase 7: Lead locked read; the one written exception
```

**Structure Decision**: the 002 / 003 layout; Lead stage actions and Convert in their own small
services because each has its own rules; the comparison in `app/matching.py` because both
`permissions.py` and the services use it.

### Build order (each phase leaves the app working and can be committed by itself)

1. **Table and shared rules**: model, migration 0005, fixed lists and endpoint 45, field rules,
   the nine error codes (with the `matches` part of the error object), `app/matching.py` with
   its tests, `make_lead`.
2. **Leads list, page, form, edit, delete, sidebar entry** (35–39, locked read, all FR-019 edit
   rules; tests create Not a fit and Converted Leads with `make_lead`), and **the failed-delete
   rule on all four record pages** (FR-025). Create has no duplicate check yet.
3. **Not a fit and Reopen** (40, 41), the two Lead dialogs, the Not a fit edit form.
4. **Convert** (42–44), in this order: (a) the split of `add_account` / `add_contact` /
   `add_opportunity` out of the three creates, with every 001–003 test passing; (b) the backend
   of Convert: the lock order, `permissions.hidden_account_named`, the Account and Contact
   comparison of `duplicates.py`, endpoints 42–44, `convert_try_again`, the converted Lead's
   links (a safe stopping point: the app works, Convert is only reachable through the API);
   (c) the Convert page.
5. **Duplicate warning** on the three create forms (11, 16, 36; `save_anyway`, excluded from
   the models; the Lead comparison of `duplicates.py`; `DuplicateWarning`); dated notes in 001 /
   002 contracts already written.
6. **Undo** (US8): first the dated notes of FR-041 in the 002 and 003 specs, then the hook
   (timer cleared on unmount and on the browser's `pagehide`), the bar and the four pages. Can be
   cut without touching the other phases.
7. **Polish, `REVIEW.md` lines (research §15), independent review** (`/code-review high` +
   `/security-review`), final checks; then `/speckit-converge`.

004 is merged into `main` only after phase 7 and a Converged result (phase 6 included or cut).

## Open questions

None. *(2026-12-23, plan review.)* Q1 (the deadlock message) is decided and moved to
"Decisions" below.

## Decisions (developer's plan review, 2026-12-23)

- **Q1, deadlock or lock wait timeout during Convert**: MySQL 1213 or 1205 at any statement of
  Convert, also in the commit → rollback and `409 convert_try_again` "Someone else changed
  these records at the same moment. Please try again." The Convert page shows it at the top and
  keeps everything. Only these two error numbers; other errors stay `500`. No automatic retry.
  Other actions keep today's behaviour. Dated note in the spec (Clarifications, FR-018, Edge
  Cases); research §5.
- **Corrections A–I** are written into research (§3–§6, §8, §13), data-model, contracts and
  quickstart: `add_opportunity` takes the stage (A); the create endpoints keep exactly today's
  `422 account_id` after the split (B); `save_anyway` never reaches the model (C); 42 and 43
  need `edit` on the Lead (D); 43 with an unknown or hidden `account_id` answers as without it
  (E); each shared lock locks only its own table (F); no second check of the Lead's fields
  during Convert (G); the Account and Contact comparison in phase 4 (H); the undo timer is also
  cleared on `pagehide` (I).
- **The form's own Cancel is the Cancel of FR-027** (research §11).
- **`REVIEW.md` names "Not available" on a converted Lead as allowed by FR-022** (research §15).
- **"Choose a group from the list."** (API only, endpoint 35) is accepted (research §2).
- **The added entries in the endpoint lists of the tests** (research §14) are accepted.

## Complexity Tracking

No constitution violations; nothing to justify.
