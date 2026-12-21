# Implementation Plan: Accounts and Contacts

**Branch**: `002-accounts-contacts` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add Accounts (companies) and Contacts (people) to the 001 app shell: create, view, edit, delete
and list both, search by name, an Account page with its Contacts and a "New Contact" button, and
an owner on every record (the creator, changeable to any active user by anyone who may edit the
record). Two new tables (`accounts`, `contacts`) come from Alembic migration 0002. Both use 001's
`OwnedMixin` and `TimestampMixin`. Deleting an Account keeps its Contacts: the foreign key is
`ON DELETE SET NULL`.

Everything reuses 001: the error format and `AppError`, `get_current_user`, the central
`permissions.py` (every action on an Account or Contact calls `permissions.require`, every list and every chosen value
goes through `permissions.visible_records`, and a record the user may not see answers 404),
`api.js`, `RequireLogin`, `Layout`, `Sidebar` / `nav.js` and the pytest fixtures. New pieces:
- **Shared field rules**: lengths, full-width → half-width with NFKC, email, website
  (http/https only), phone, postal code and the fixed industry list.
- **Search helper**: case-insensitive "contains" with escaped wildcards.
- **`/api/choices/...` endpoints**: small lists for the owner, Account and industry drop-downs,
  open to every logged-in user.
- **JST time formatter**: one helper for the screen.

Details and alternatives: [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.13 (uv) backend; JavaScript (ES2022) frontend with Vite, as in 001

**Primary Dependencies**: unchanged from 001 (FastAPI, SQLAlchemy 2.0, Pydantic v2,
email-validator, Alembic, PyMySQL; React, React Router). **No new libraries**: `unicodedata`,
`urllib.parse` and `re` are in the Python standard library, and `Intl.DateTimeFormat` is built
into the browser.

**Storage**: MySQL 8, `tecnos_crm` / `tecnos_crm_test`. New tables `accounts`, `contacts`
(migration `0002`).

**Testing**: pytest + TestClient against `tecnos_crm_test` (001 fixtures `client`, `db`,
`make_user`, `auth_header`); manual browser checks M1–M8 in [quickstart.md](./quickstart.md).

**Target Platform**: developer PC (Windows 11), backend `localhost:8000`, Vite `localhost:5173`,
desktop Chrome / Edge.

**Project Type**: web application (backend API + single-page frontend), as in 001

**Performance Goals**: search and lists answer in under 2 seconds with 500 Accounts and 1,000
Contacts (SC-002); create an Account or a Contact in under 1 minute (SC-001).

**Constraints**: every Account/Contact action and list goes through `app/permissions.py`; no SQL
from strings (search wildcards escaped); times stored in UTC and shown in JST; PowerShell 5.1
commands; `backend/.env` needs no new settings.

**Scale/Scope**: up to a few thousand records, no paging; 6 new screens (Accounts list, Account
page, Account form, Contacts list, Contact page, Contact form); 13 new API endpoints (10–22).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How this plan complies | Result |
|---|---|---|
| I. Always working, in slices | Own folder `specs/002-accounts-contacts`. Migration 0002 only adds tables. 001's code changes only by small additions: routers registered in `main.py`, models in `models/__init__.py`, two entries in `nav.js`, routes in `App.jsx`, `api.del` in `api.js`, endpoints in `PROTECTED_ENDPOINTS`. All 001 tests must still pass (SC-007). | Pass |
| II. Spec first | spec.md specified and clarified (4 questions, 0 markers left); this plan, then tasks.md and `/speckit-analyze`, before any code. | Pass |
| III. Security by default | Every new endpoint depends on `get_current_user`. Owner on both tables (`OwnedMixin`), set to the creator. Every action on an Account or Contact calls `permissions.require`, every list and chosen value goes through `permissions.visible_records`, and there are no permission rules elsewhere (research §1). Hidden records answer 404. SQLAlchemy only; search uses bound parameters with `autoescape` (research §6). Website limited to http/https, so no `javascript:` links (research §8). The owner list shows names only, no emails (research §2). No new secrets. | Pass |
| IV. Keep it simple | Same stack, no new libraries (research §14). Same layering as 001 (model, schema, service, router per object). Delete confirmation with `window.confirm`; no paging; drop-downs instead of pickers. | Pass |
| V. Tested against the spec | Every acceptance scenario maps to a pytest test or a manual check ([quickstart.md](./quickstart.md) coverage table). | Pass |
| VI. Original product | Our own wording ("Accounts", "Contacts", "New Contact", "Choose an active user as owner."), 001's own look; no Salesforce names or design. | Pass |
| Technical Constraints | One error format, no new codes (contracts/api.md); PowerShell commands one per line; no new `.env` settings. | Pass |
| Workflow | `/speckit-clarify` done (2026-12-21). **`/speckit-checklist` is skipped**: the developer rates 002 as a small feature, which the constitution allows (Development Workflow). `/speckit-analyze` will run after `/speckit-tasks`. | Pass |

**Post-design re-check (after Phase 1)**: still Pass. The design added:
- **New endpoints**: `/api/choices/*`, three read-only lists. They are open to every logged-in
  user, return only ids and names, and go through `visible_records`.
- **A database rule**: `ON DELETE SET NULL`, a foreign-key setting (research §5).

Neither adds a library or a permission rule outside `permissions.py`.

## Project Structure

### Documentation (this feature)

```text
specs/002-accounts-contacts/
├── plan.md              # This file
├── research.md          # Phase 0: decisions and alternatives
├── data-model.md        # Phase 1: tables, field rules, messages, lifecycle
├── quickstart.md        # Phase 1: migrate, test, manual browser checks, coverage table
├── contracts/
│   └── api.md           # Phase 1: endpoints 10–22, objects, errors
├── checklists/
│   └── requirements.md  # Spec quality checklist (from /speckit-specify)
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

New files are marked **new**; everything else exists from 001 and gets only the change noted.

```text
backend/
├── alembic/versions/
│   └── 0002_accounts_and_contacts.py   # new: accounts, contacts, indexes, FK ON DELETE SET NULL
├── app/
│   ├── main.py                # + include accounts, contacts, choices routers
│   ├── permissions.py         # unchanged (object types "account", "contact", "user" already work)
│   ├── models/
│   │   ├── __init__.py        # + Account, Contact, INDUSTRIES
│   │   ├── account.py         # new: Account(OwnedMixin, TimestampMixin), INDUSTRIES, owner relationship
│   │   └── contact.py         # new: Contact(OwnedMixin, TimestampMixin), account_id FK ondelete="SET NULL", account, owner
│   ├── schemas/
│   │   ├── fields.py          # new: shared field rules (NFKC, trim, lengths, email, website, phone, postal code, industry)
│   │   ├── account.py         # new: AccountCreate, AccountUpdate, AccountOut, AccountChoice
│   │   ├── contact.py         # new: ContactCreate, ContactUpdate, ContactOut
│   │   └── choices.py         # new: OwnerChoice {id, full_name}
│   ├── services/
│   │   ├── search.py          # new: name_contains() with icontains(autoescape=True)
│   │   ├── owners.py          # new: check_new_owner() (active, visible user), shared by Accounts, Contacts and later 003 / 004
│   │   ├── account_service.py # new: list/search, get (visible or 404), create, update, change owner (via owners.py), delete
│   │   └── contact_service.py # new: list/search/by account, get, create, update, account check, owner check (via owners.py), delete
│   └── routers/
│       ├── accounts.py        # new: endpoints 10–14
│       ├── contacts.py        # new: endpoints 15–19
│       └── choices.py         # new: endpoints 20–22 (owners, accounts, industries)
└── tests/
    ├── conftest.py            # + make_account, make_contact fixtures
    ├── test_access_rules.py   # + endpoints 10–22 in PROTECTED_ENDPOINTS (added phase by phase), route check against app.routes
    ├── test_accounts.py       # new: US1, US5-3..5 (Accounts)
    ├── test_contacts.py       # new: US2, US3 (account_id filter), US5-1, US5-5 (Contacts)
    ├── test_search.py         # new: US4, wildcards, SC-002 timing with 500 / 1,000 rows (bulk insert)
    ├── test_field_rules.py    # new: FR-022 (lengths, NFKC, dashes, email, website, phone, postal code, industry)
    ├── test_owners.py         # new: US6-1, 2, 7, 8, 9 (owner on create and edit)
    ├── test_record_permissions.py  # new: US6-3..5, SC-004 (monkeypatched permissions.can, require and visible_records)
    └── test_choices.py        # new: owners, accounts and industries choices

frontend/src/
├── api.js                     # + api.del (DELETE)
├── nav.js                     # + Accounts, Contacts after Home
├── App.jsx                    # + routes below
├── dates.js                   # new: formatDateTime() in Asia/Tokyo with "JST"
├── styles.css                 # + detail-page and search-box styles
├── components/
│   └── SearchBox.jsx          # new: shared search input with "clear"
└── pages/
    ├── AccountsPage.jsx       # new: /accounts (list + search + New Account)
    ├── AccountDetailPage.jsx  # new: /accounts/:id (fields, owner, JST times, Contacts section, Edit, Delete)
    ├── AccountFormPage.jsx    # new: /accounts/new, /accounts/:id/edit (incl. owner on edit)
    ├── ContactsPage.jsx       # new: /contacts (list + search + New Contact)
    ├── ContactDetailPage.jsx  # new: /contacts/:id
    └── ContactFormPage.jsx    # new: /contacts/new[?accountId=], /contacts/:id/edit

specs/001-foundation/quickstart.md   # + one line in M4: sidebar check now in 002 quickstart M1 (SC-007)
```

**Structure Decision**: the same web application layout as 001. Each new object adds one file
per backend layer (model, schema, service, router) and three pages in the frontend. Shared rules
get one file each: `schemas/fields.py`, `services/search.py`, `dates.js`.

## Complexity Tracking

No constitution violations; nothing to justify.
