# Data Model: Activities Page (013)

**No change**: no new table, field, index or migration. The database stays at `0007`. The Activity is described in
[009 data-model.md](../009-activities/data-model.md).

## Order of the list (FR-002)

1. `activity_date`, newest first
2. `created_at`, newest first, with microseconds as saved
3. `id`, highest first

The id is unique, so every entry has exactly one place. It is the same order as in endpoint 46.

## The place in the list

Not saved anywhere. The server makes it from the last entry it sends, and reads it again in the next request.

| Part | From | Rule when it is read |
|---|---|---|
| date | `activity_date` | a real date |
| time | `created_at`, UTC, with 6 digits for the microseconds | a real time |
| id | `id` | `is_id`: 1 to 2,147,483,647 |

First the exact form is checked: only ASCII digits, fixed lengths, the id 1 to 10 digits. A wrong form or an impossible value is
refused with 422 at `after`. A changed place in the correct form is accepted (D15, research §2). The next entries are
those that come after this place in the order above. The entry of the place does not need to exist any more.

## The total number *(2026-12-30, D17, D18)*

Not saved anywhere. It is counted in the first request of a choice: all rows that `visible_records` and the filters below leave,
without the place, the order and the limit. A request with a place does not count (research §3).

## Filters

| Parameter | Values | Condition, always after `visible_records` |
|---|---|---|
| `view` | `all` (default), `mine` | `mine`: `owner_id` of the Activity is the user |
| `type` | one of `ACTIVITY_TYPES`; not sent = all types | `type` is this value |
