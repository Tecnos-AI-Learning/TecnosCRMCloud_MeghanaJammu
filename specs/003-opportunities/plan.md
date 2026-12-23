# Implementation Plan: Opportunities and Pipeline Board

**Branch**: `003-opportunities` | **Date**: 2026-12-22 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add Opportunities (possible sales to an Account) to the 002 app: create, view, edit, delete,
list and search them; follow them on a board with one column per stage, moved by "Move to" or
drag and drop; mark them as Won or Lost and reopen them; see them in an Opportunities section
on the Account's page. An Account that has Opportunities cannot be deleted. The header gets a
button that hides and shows the menu, and every page (001, 002 and 003) works on a phone, a
tablet and a PC.

One new table, `opportunities` (migration 0003), with 001's `OwnedMixin` and `TimestampMixin`,
`account_id` NOT NULL with `ON DELETE RESTRICT`, the amount as `DECIMAL(18,2)` with a
`currency_code` (always JPY), and date-only `expected_close_date` / `closed_date`. Stages (with
probability) and lost reasons live once in the backend. "Today", overdue and the 30-day board
window are decided by the backend in Japan time (`clock.today_jst()`).

Everything reuses 001 and 002: the error format, `get_current_user`, the central
`permissions.py` (unchanged; object type `"opportunity"`; move, Won, Lost and reopen use
`"edit"`), the owner rules (`services/owners.py`), the search helper, the field rules module
(extended with amount, date and stage rules), the choices router, `api.js`, `SearchBox`,
`FieldError`, `RecordNotFound` and `dates.js`. New pieces:
- **State actions** as their own endpoints (move, Won, Lost, reopen), each refusal a `409` with
  its own error code; the edit form sends the stage it was opened with (FR-019).
- **Locked, fresh reads** (`SELECT … FOR UPDATE` with `populate_existing`) for every change, so
  two users at the same time never reopen or re-close an Opportunity by accident.
- **Board endpoint** that returns the six columns with counts and totals calculated from
  exactly the cards it returns.
- **Shared dialogs** for Lost and Reopen (native `<dialog>`), a shared owner drop-down, a yen
  formatter, and **one shared CSS solution** that turns every table into labelled cards on a
  phone.

Details and alternatives: [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.13 (uv) backend; JavaScript (ES2022) frontend with Vite, as in
001 and 002

**Primary Dependencies**: unchanged (FastAPI, SQLAlchemy 2.0, Pydantic v2, email-validator,
Alembic, PyMySQL; React, React Router). **No new libraries**: `datetime`, `decimal`, `re` and
`unicodedata` are in the Python standard library; `<dialog>`, drag and drop, `matchMedia` and
`Intl` are built into the browser. No `tzdata` package: Japan time is a fixed UTC+9 offset
(research §6).

**Storage**: MySQL 8, `tecnos_crm` / `tecnos_crm_test`. New table `opportunities` (migration
`0003`). No change to existing tables.

**Testing**: pytest + TestClient against `tecnos_crm_test` (fixtures `client`, `db`,
`make_user`, `make_account`, `auth_header`, `clock`, `bulk_insert`, plus a new
`make_opportunity`); manual browser checks M1–M17 in [quickstart.md](./quickstart.md), at 375,
768 and 1280 px.

**Target Platform**: developer PC (Windows 11), backend `localhost:8000`, Vite `localhost:5173`;
Chrome / Edge on PC, plus the browser's device mode (and a real phone or tablet if available) for
phone and tablet widths.

**Project Type**: web application (backend API + single-page frontend), as in 001 and 002

**Performance Goals**: board with correct counts and totals, and list search, under 2 seconds
with 500 Accounts and 1,000 Opportunities (SC-003); a move under 5 seconds by mouse and 10 by
keyboard (SC-002); create from the Account page under 1 minute (SC-001).

**Constraints**: every Opportunity action, list, board column, count and total goes through
`app/permissions.py`; no SQL from strings; times in UTC shown in JST, dates without time zone,
"today" in JST decided by the server; amounts whole yen; PowerShell 5.1 commands; no new
`.env` settings; plain CSS with fixed breakpoints (phone ≤ 767 px, tablet 768–1023 px, PC ≥
1024 px; the same phone limit in `screen.js`); at 1280 px with the menu shown, all six board
columns fit without scrolling (a narrower PC window may scroll inside the board); text at
least 14 px at every width and form fields at least 16 px on a phone; the header shows
everything at 375 px and may grow to two rows (research §16).
*Note (2026-12-23, 001 T063, 001 research.md §17): from now on the phone header is one row
(menu icon, app name, Log out icon), the full name is at the top of the opened phone menu, and
the menu button's label is its accessible name and tooltip. This also applies to the
`styles.css` and `Header.jsx` lines in the source tree below and to build step 6.*

**Scale/Scope**: up to a few thousand records, no paging; 5 new screens (board, list, page,
form, plus the Account page section), 2 shared dialogs; 12 new API endpoints (23–34) and one
changed (14); layout changes (menu button, phone menu, phone lists) for every 001 and 002
screen.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How this plan complies | Result |
|---|---|---|
| I. Always working, in slices | Own folder `specs/003-opportunities`. Migration 0003 only adds a table. Built in 8 steps, each leaving the app working (build order below). 001 / 002 code changes are small additions plus the Account delete rule and the layout; the 001 / 002 tests that change are listed in research §17; all others must still pass (SC-009). | Pass |
| II. Spec first | spec.md specified and clarified (5 questions + developer corrections and decisions); this plan, then the checklist, tasks.md and `/speckit-analyze`, before any code. | Pass |
| III. Security by default | Every new endpoint depends on `get_current_user` and is added to `PROTECTED_ENDPOINTS`. Owner on the new table (`OwnedMixin`), set to the creator. Every action calls `permissions.require` (move, Won, Lost, reopen as `edit`); every list, the board and every shown Account go through `permissions.visible_records`; hidden records answer 404; `permissions.py` unchanged. SQLAlchemy only, bound parameters. No new secrets. The Account delete rule reads no Opportunities at all: the database's foreign key (`ON DELETE RESTRICT`) refuses the delete, and only that foreign key's error becomes the 409 (research §10). | Pass |
| IV. Keep it simple | Same stack, no new libraries. Same layering as 002 (model, schema, service, router). `window.confirm` for Won and Delete, native `<dialog>`, browser drag and drop, plain CSS. No version counter, no optimistic board updates, no paging. | Pass |
| V. Tested against the spec | Every acceptance scenario, edge case and success criterion maps to a pytest test or a numbered manual check ([quickstart.md](./quickstart.md) coverage table), including the three screen widths. | Pass |
| VI. Original product | Our own wording ("Move to…", "Mark as Won", "Closed in the last 30 days", "Hide menu"), stage and reason names from the spec, 001's own look; no Salesforce names or design. | Pass |
| Technical Constraints | One error format; new `409` codes listed in contracts/api.md; PowerShell commands one per line; no new `.env` settings. | Pass |
| Workflow | `/speckit-clarify` done (2026-12-22). **`/speckit-checklist` was run**: 003 is a large feature (the constitution names opportunities as an example); `checklists/pipeline.md` (40 items) was reviewed by the developer on 2026-12-23, and its 19 gaps were fixed in the spec and plan documents. `/speckit-tasks` and `/speckit-analyze` follow. Independent review (`/code-review high` + `/security-review`) before `/speckit-converge`, as in 002. | Pass |

**Post-design re-check (after Phase 1)**: still Pass. The design added:
- **Locked reads** (`FOR UPDATE`, `populate_existing`) on the `opportunities` row only
  (research §9): a database feature, no new library or permission rule.
- **A database rule**: `ON DELETE RESTRICT` on `opportunities.account_id`, with the fixed
  constraint name `fk_opportunities_account_id_accounts`; the Account delete answers 409 only
  for that constraint's error (research §10).
- **New choices endpoints** 33 and 34: fixed lists, login only, like 002's industries.

None adds a library or a permission rule outside `permissions.py`.

## Project Structure

### Documentation (this feature)

```text
specs/003-opportunities/
├── plan.md              # This file
├── research.md          # Phase 0: decisions and alternatives
├── data-model.md        # Phase 1: table, fixed lists, messages, state rules
├── quickstart.md        # Phase 1: migrate, test, coverage table, manual checks M1–M17
├── contracts/
│   └── api.md           # Phase 1: endpoints 23–34 (+ changed 14), objects, errors, order of checks
├── checklists/
│   ├── requirements.md  # Spec quality checklist (from /speckit-specify)
│   └── pipeline.md      # Requirements checklist (from /speckit-checklist), reviewed 2026-12-23
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

New files are marked **new**; everything else exists and gets only the change noted.

```text
backend/
├── alembic/versions/
│   └── 0003_opportunities.py           # new: opportunities, indexes, FK fk_opportunities_account_id_accounts ON DELETE RESTRICT
├── app/
│   ├── clock.py                 # + today_jst() (fixed UTC+9, from utcnow())
│   ├── errors.py                # + the nine 409 codes and messages
│   ├── main.py                  # + include opportunities router
│   ├── permissions.py           # unchanged ("opportunity" works like "account")
│   ├── models/
│   │   ├── __init__.py          # + Opportunity, STAGES, LOST_REASONS
│   │   └── opportunity.py       # new: Opportunity(OwnedMixin, TimestampMixin), STAGES, OPEN/CLOSED, PROBABILITY, LOST_REASONS, ACCOUNT_FK_NAME
│   ├── schemas/
│   │   ├── fields.py            # + opportunity name, amount, expected close date, open stage, any stage, lost note
│   │   ├── opportunity.py       # new: Create, Update (opened_stage), Move, Lost, Reopen, Out, Summary, Board
│   │   └── choices.py           # + StageChoice
│   ├── services/
│   │   ├── account_service.py   # + Account delete rule (IntegrityError 1451 on ACCOUNT_FK_NAME → 409; others unchanged)
│   │   ├── opportunity_service.py   # new: list/search/by account, get, locked get, create, update (FR-019), delete, Account names
│   │   ├── opportunity_stages.py    # new: move, won, lost, reopen
│   │   └── board_service.py         # new: board columns, counts, totals, 30-day window, views
│   └── routers/
│       ├── opportunities.py     # new: endpoints 23–32 (board declared before /{id})
│       └── choices.py           # + endpoints 33, 34
└── tests/
    ├── conftest.py              # + make_opportunity; spy / refuse / hide / ID_COLUMNS (+ "opportunity") moved in
    ├── test_access_rules.py     # + endpoints 23–34 in PROTECTED_ENDPOINTS (phase by phase)
    ├── test_record_permissions.py  # + 23–34 in ENDPOINT_REQUESTS; test_endpoint_list_covers_10_to_34; helpers moved to conftest
    ├── test_accounts.py         # + Account delete rule (FR-015, US4-3..8, SC-007)
    ├── test_choices.py          # + stages, lost reasons
    ├── test_clock.py            # new: today_jst
    ├── test_opportunities.py    # new: US1, US4-1, US4-7, US5-1 (API), US6-1..3, US6-8
    ├── test_opportunity_fields.py   # new: field rules and messages
    ├── test_opportunity_stages.py   # new: move, Won, Lost, reopen, edit state rules (US3, FR-019)
    ├── test_opportunity_concurrency.py  # new: locked fresh reads, older-snapshot test
    ├── test_board.py            # new: US2-1..5, US2-15, SC-003 timing, SC-004
    └── test_opportunity_permissions.py  # new: spy / refuse / hide for 23–34, hidden Account

frontend/src/
├── App.jsx                      # + /opportunities routes (redirect to the list until the board exists)
├── nav.js                       # + Opportunities after Contacts
├── dates.js                     # + formatDate("YYYY-MM-DD") without day shift
├── money.js                     # new: formatYen()
├── screen.js                    # new: phone width query (matchMedia) as a small hook
├── opportunityChoices.js        # new: loads stages and lost reasons from /api/choices
├── styles.css                   # + board, cards, dialogs, menu states, breakpoints, phone lists (.table-box .data-table), table box, 16 px fields;
│                                #   step 2: temporary one-column phone layout, wrapping page header / buttons / search box;
│                                #   step 6: phone menu over the page, header row can grow (two rows at 375 px); step 7: 001 / 002 hint, field error, badge text to 14 px
├── components/
│   ├── Layout.jsx               # + menu states (remembered hide/show; phone open), minmax(0, 1fr); focus rules of the phone menu
│   ├── Header.jsx               # + "Hide menu" / "Show menu" button; nothing hidden at 375 px
│   ├── Sidebar.jsx              # + hidden / phone overlay; closes on page change
│   ├── OwnerSelect.jsx          # new: owner drop-down with "(inactive)"
│   ├── LostDialog.jsx           # new: shared lost reason question
│   ├── ReopenDialog.jsx         # new: shared reopen question with warning
│   └── MoveToMenu.jsx           # new: "Move to…" button with a list of stage buttons
└── pages/
    ├── OpportunityBoardPage.jsx # new: /opportunities (board, views, moves, phone stage chooser)
    ├── OpportunitiesPage.jsx    # new: /opportunities/list (list + search)
    ├── OpportunityDetailPage.jsx  # new: /opportunities/:id (Won, Lost, Reopen, Delete)
    ├── OpportunityFormPage.jsx  # new: /opportunities/new[?accountId=], /opportunities/:id/edit
    ├── AccountDetailPage.jsx    # + Opportunities section; delete shows the 409 message
    ├── AccountsPage.jsx, ContactsPage.jsx, UsersPage.jsx  # step 7: data-label on table cells, table box, no-break date cells
    └── (other 001 / 002 pages)  # step 7: checked at three widths; CSS only where possible

specs/001-foundation/quickstart.md        # M4: pointer to 003 M1, M12–M14
specs/001-foundation/contracts/api.md     # Errors: dated note on 003's 409 codes
specs/002-accounts-contacts/quickstart.md # M1 replaced by 003 M1; M5 note on the Account delete rule
specs/002-accounts-contacts/contracts/api.md  # endpoint 14: dated note, 409 account_has_opportunities
```

**Structure Decision**: the same web application layout as 001 and 002: one file per backend
layer for the new object, with the stage actions and the board in their own small services
because each has its own rules. Shared frontend pieces get one file each (`money.js`,
`screen.js`, the dialogs, `OwnerSelect`, `MoveToMenu`).

### Build order (each step leaves the app working)

1. **Table and shared rules**: model, migration 0003, `today_jst()`, field rules, error codes,
   choices 33 / 34, `make_opportunity`.
2. **List, page, form, edit, delete** (endpoints 23, 24, 26, 27, 28), with the **locked fresh
   read**, `opened_stage` and **all FR-019 rules for editing** (open and closed Opportunities;
   tests create Won and Lost ones directly with `make_opportunity`), the Account delete rule,
   the sidebar entry, and the shared phone solution for lists (used by the new list from the
   start; only tables inside a table box become cards). On a phone a **temporary one-column
   layout** shows the menu above the page until step 6; page headers, button rows and the
   search box wrap, and fields are 16 px (research §16). Until the board exists,
   `/opportunities` redirects to `/opportunities/list`.
3. **Won, Lost, reopen** (endpoints 30–32), the shared Lost and Reopen dialogs, the page's
   buttons, and the edit form of a closed Opportunity (stage as text; reason and note for a Lost
   one).
4. **Board with "Move to"** (endpoints 25, 29), including the one-stage phone view;
   `/opportunities` now opens the board.
5. **Drag and drop** on the board (same function as "Move to").
6. **Account page section**, and the **header menu button** with its tablet / PC and phone
   behaviour (the phone menu over the page replaces step 2's temporary layout; focus rules of
   the phone menu; the header can grow to two rows at 375 px, so nothing in it is hidden).
   *Note (2026-12-23, 001 T063): the phone header is now one row; the full name moved to the
   phone menu (001 research.md §17).*
7. **Phone and tablet layout for the 001 and 002 screens** (one separate step), including the
   001 / 002 hint, field error and badge texts raised from 12–13 px to at least 14 px (research
   §16, §17).
8. **Polish, independent review** (`/code-review high` + `/security-review`), then
   `/speckit-converge`.

Each step may be committed when it is done (with the developer's approval), but 003 is merged
into `main` only after steps 7 and 8 and a Converged result (constitution I: no half-merged
feature). If Dec 23 is not enough, step 7 (then step 8) moves to the morning of Dec 24, before
the 001 review fixes (PROJECT_CONTEXT.md section 4).

## Complexity Tracking

No constitution violations; nothing to justify. (An earlier version of this plan read the
Opportunities without `visible_records` for the Account delete rule; it was replaced by the
foreign key alone, research §10.)
