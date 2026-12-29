# Data Model: Leads and Lead Conversion (004)

One new table, `leads` (migration `0005_leads.py`). No existing table changes. Mixins, times
and naming as in 002 / 003 ([003 data-model.md](../003-opportunities/data-model.md)).

## leads

`Lead(OwnedMixin, TimestampMixin, Base)` in `backend/app/models/lead.py`.

| Column | Type | Null | Rule |
|---|---|---|---|
| `id` | INT, PK, auto | no | |
| `first_name` | VARCHAR(100) | yes | trimmed; empty → null |
| `last_name` | VARCHAR(100) | no | required: "Last name is required." |
| `company` | VARCHAR(255) | no | required: "Company is required." (255 = an Account name) |
| `job_title` | VARCHAR(100) | yes | |
| `email` | VARCHAR(254) | yes | 002 email rule (NFKC, format) |
| `phone` | VARCHAR(40) | yes | 002 phone rule (NFKC, dashes, characters) |
| `source` | VARCHAR(20) | yes | one of SOURCES, or null |
| `description` | TEXT | yes | at most 4,000 |
| `stage` | VARCHAR(20) | no | one of STAGES; new Leads: New |
| `not_a_fit_reason` | VARCHAR(30) | yes | set only while Not a fit |
| `not_a_fit_note` | VARCHAR(1000) | yes | set only while Not a fit; required for "Other" |
| `converted_at` | DATETIME(6), UTC | yes | set by Convert |
| `converted_by_id` | INT → users.id | yes | set by Convert |
| `converted_account_id` | INT → accounts.id, **ON DELETE SET NULL** | yes | `fk_leads_converted_account_id_accounts` |
| `converted_contact_id` | INT → contacts.id, **ON DELETE SET NULL** | yes | `fk_leads_converted_contact_id_contacts` |
| `converted_opportunity_id` | INT → opportunities.id, **ON DELETE SET NULL** | yes | `fk_leads_converted_opportunity_id_opportunities` |
| `owner_id` | INT → users.id | no | `OwnedMixin` |
| `created_at`, `updated_at` | DATETIME(6), UTC | no | `TimestampMixin` |

At least one of `email` and `phone` is not null (checked in the service, not by the database).

**Indexes**: `ix_leads_stage_created_at` (`stage`, `created_at`) for the groups;
`converted_at`; `last_name, first_name`; plus the foreign key indexes. The three SET NULL
constraint names are written out in the model and in the migration (as 003's
`ACCOUNT_FK_NAME`).

## Fixed lists (`models/lead.py`, served by endpoint 45)

- **STAGES** (in order): New, Contacted, Qualified (open); Converted, Not a fit (closed).
  `OPEN_STAGES = ("New", "Contacted", "Qualified")`.
- **SOURCES**: Website, Referral, Exhibition, Phone call, Email, Other.
- **NOT_A_FIT_REASONS**: No need, No budget, No reply, Wrong contact, Duplicate, Other.
- **GROUPS** of the list: `open` (OPEN_STAGES; oldest first by `created_at`), `not_a_fit`
  (newest first by `created_at`), `converted` (newest first by `converted_at`), `all` (newest
  first by `created_at`). Ties: last name, first name, then `id`.

## State rules

```text
          create
            │
            ▼
   ┌── New ⇄ Contacted ⇄ Qualified ──┐   (edit form; also backwards)
   │        (open stages)            │
   │ Mark as Not a fit (40)          │ Convert (44)
   ▼                                 ▼
 Not a fit ── Reopen (41) ──▶ open   Converted (final, read-only)
```

| Action | Allowed from | Changes |
|---|---|---|
| Edit (38) | open, Not a fit | sent fields; `stage` only between open stages; Not a fit: reason / note (values after the edit must pass FR-008) |
| Mark as Not a fit (40) | open | stage, reason, note |
| Reopen (41) | Not a fit | stage = chosen open stage; reason and note cleared |
| Convert (44) | open | stage Converted, `converted_at` (clock), `converted_by_id`, the three links |
| Delete (39) | open, Not a fit | row removed |

Refusals and their codes: [research.md §3](./research.md#3-every-change-of-a-lead-locked-fresh-read).

## Records created by Convert

| Record | Values | Owner |
|---|---|---|
| Account (if "Create new") | `name` = the Lead's company (at the save); all other fields empty | Lead's owner if active, else the converting user |
| Contact (if "Create new") | first name, last name, job title, email, phone of the Lead (at the save); `account_id` = the conversion's Account | same |
| Opportunity (if `opportunity` sent) | name, expected close date, amount from the page; stage New (passed to `add_opportunity`, which takes the stage as an argument); JPY; description = the Lead's | same |

*(2026-12-28, 005 build phase 5)* **Owner**: a Lead's owner who is a CEO now counts like an inactive one, so the new
records belong to the converting user (005 FR-032).

Existing Accounts and Contacts used by Convert are never changed (FR-016). The Lead's values are
copied as they are, without a second check by the field rules: they passed the same rules when
the Lead was saved (`leads.company` 255 = an Account name; the person fields as a Contact's).
*(2026-12-23, plan review G.)*

`save_anyway` (create bodies 11, 16, 36) is not a column and is never passed to `Account(...)`,
`Contact(...)` or `Lead(...)`. *(2026-12-23, plan review C.)*

## Messages (new; all others as in 002 / 003)

| Field | Message |
|---|---|
| `company` | Company is required. / Company must be at most 255 characters. |
| `email` and `phone` | Enter an email or a phone number. |
| `source` | Choose a source from the list. |
| `stage` (edit, reopen) | Choose an open stage. |
| `opened_stage` | Choose a stage from the list. (API only) |
| `not_a_fit_reason` | Choose a reason. |
| `not_a_fit_note` | Write a note to explain the reason. / Note must be at most 1,000 characters. |
| `group` (35) | Choose a group from the list. (API only) |
| `account_choice` (44) | Choose an Account. |
| `account_id` (44) | Choose an Account from the list. |
| `contact_choice` (44) | Choose a Contact. |
| `contact_id` (44) | Choose a Contact from the list. |
| *(2026-12-24, developer, analyze A10)* `account_id` (44, `existing` without `account_id`) / `contact_id` (44, `existing` without `contact_id`, or with a new Account) | Choose an Account from the list. / Choose a Contact from the list. (an id sent with `new` is ignored) |
| `opportunity.name`, `opportunity.expected_close_date`, `opportunity.amount` (44) | 003's Opportunity messages |
| `owner_id` | Choose an active user as owner. *(2026-12-28, 005 build phase 3)* Now: Choose an owner from the list. |
| — (44, `409 convert_try_again`, no `fields`) | Someone else changed these records at the same moment. Please try again. *(decided 2026-12-23)* |

The fixed hidden-Account sentence (shown by the screen when `hidden_account` is true): "An
Account with this name already exists, but you do not have access to it. Ask your manager."
