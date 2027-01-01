# Data Model: Activities and My Day (009)

One new table, `activities` (migration `0006_activities.py`). No existing table changes. Mixins,
times and naming as in 002–004.

## activities

`Activity(OwnedMixin, TimestampMixin, Base)` in `backend/app/models/activity.py`.

| Column | Type | Null | Rule |
|---|---|---|---|
| `id` | INT, PK, auto | no | |
| `type` | VARCHAR(20) | no | one of `ACTIVITY_TYPES` |
| `activity_date` | DATE | no | from 2000-01-01 to today in Japan |
| `text` | TEXT | no | trimmed, 1 to 4,000 characters |
| `next_action` | VARCHAR(255) | yes | only together with `due_date` |
| `due_date` | DATE | yes | from `activity_date` to 2100-12-31 |
| `is_done` | BOOL | no | false when logged; true only with a next action |
| `account_id` | INT → accounts.id, **ON DELETE CASCADE** | yes | `fk_activities_account_id_accounts` |
| `opportunity_id` | INT → opportunities.id, **ON DELETE CASCADE** | yes | `fk_activities_opportunity_id_opportunities` |
| `owner_id` | INT → users.id | no | `OwnedMixin`, `fk_activities_owner_id_users`; the user who logged it, never changed |
| `created_at`, `updated_at` | DATETIME(6), UTC | no | `TimestampMixin`; `created_at` = when it was logged |

**Exactly one of `account_id` and `opportunity_id` is set, and it never changes.** The service
guarantees this, not the database: MySQL does not allow a CHECK on columns with a foreign key action
([research.md §1](./research.md#1-the-table-two-nullable-links-no-check)).

**Indexes** (names written out in the model and the migration):

| Name | Columns | For |
|---|---|---|
| `ix_activities_account_id_activity_date` | `account_id`, `activity_date` | section of an Account; its foreign key |
| `ix_activities_opportunity_id_activity_date` | `opportunity_id`, `activity_date` | section and newest date of an Opportunity; its foreign key |
| `ix_activities_owner_id` | `owner_id` | its foreign key |
| `ix_activities_is_done_due_date` | `is_done`, `due_date` | follow-ups due |

**Relationships**: `Activity.owner`, `Activity.account`, `Activity.opportunity`. `Account` and
`Opportunity` get no `activities` collection.

## Fixed list

`ACTIVITY_TYPES = ("Call", "Visit", "Email", "Note")` in `models/activity.py`. The form has the same
four words in `frontend/src/activityTypes.js`; the server checks them.

## States of a next action

| State | `next_action`, `due_date` | `is_done` | Offers |
|---|---|---|---|
| no next action | both empty | false | nothing |
| follow-up | both set | false | "Done" |
| done | both set | true | "Not done" |

- Done (49) and Not done (50): the same state again saves nothing and gives no error.
- Edit (53): keeps `is_done`; emptying both fields sets it to false.
  *(2027-01-01, developer, E1:)* not built; endpoint 53 does not exist.
- "Late" = follow-up with `due_date` before today in Japan. Worked out, not stored.

## Worked out, never stored

| Value | Rule | Where |
|---|---|---|
| last contact | the later of the day in Japan of `opportunities.updated_at` and the newest `activity_date` on this Opportunity | `services/deals.py` |
| quiet days | today in Japan − last contact | `services/deals.py` |
| quiet | open and quiet days ≥ 14 | `services/deals.py` |
| overdue | 003 FR-012 | `opportunity_service.is_overdue` |

Logging, editing, marking or deleting an Activity never writes to `accounts` or `opportunities`.

## Orders

| List | Order |
|---|---|
| section | `activity_date` newest first, `created_at` newest first, `id` highest first |
| follow-ups due | `due_date` earliest first, record's name, Activity's `id` |
| overdue deals | expected close date earliest first, name, `id` |
| quiet deals, panel | quiet days most first, name, `id` |

## Messages

| Field | Message |
|---|---|
| `type` | Choose a type from the list. |
| `text` | Text is required. / Text must be at most 4,000 characters. |
| `activity_date` | Date is required. / Enter a valid date. / Date cannot be in the future. |
| `next_action` | Enter the next action. / Next action must be at most 255 characters. |
| `due_date` | Enter a due date for the next action. / Enter a valid date. / Due date cannot be before the date of the Activity. |
| `record` (API only) | Choose one Account or one Opportunity. |

Messages at the top or at an Activity: [contracts/api.md](./contracts/api.md#errors). Texts are
trimmed first; an empty text counts as not given.
