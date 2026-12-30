# API Contract: Activities Page (013)

Base path, login, times and the error format as in [009](../../009-activities/contracts/api.md). Endpoints 46 to 50 do not change.

| # | Method and path | Permission check | Success | Spec |
|---|---|---|---|---|
| 57 | `GET /api/activities/recent` | `require(read, "activity")`, rows through `visible_records("activity")` | 200 Recent Activities | FR-002 to FR-014, FR-021 |

## Request

| Parameter | Values | Not sent |
|---|---|---|
| `view` | `all`, `mine` (logged by the user) | `all` |
| `type` | `Call`, `Visit`, `Email`, `Note` | all types |
| `after` | the value of `next` from an earlier answer, unchanged | the newest entries |

An empty value (`type=`) is a wrong value. Unknown parameters are ignored. The number of entries, 50, cannot be changed.

## Answer

```json
{ "activities": [
    { "id": 51, "type": "Visit", "activity_date": "2026-12-24", "text": "Showed the new plan.",
      "next_action": "Send the offer", "due_date": "2026-12-28", "is_done": false,
      "logged_by": { "id": 2, "full_name": "Aiko Tanaka" },
      "record": { "type": "opportunity", "id": 31, "name": "Kobe Steel renewal",
                  "owner": { "id": 3, "full_name": "Ken Mori", "is_active": true } },
      "created_at": "2026-12-24T06:00:00Z", "updated_at": "2026-12-24T06:00:00Z" } ],
  "next": "2026-12-24.20261224060000123456.51",
  "total": 120 }
```

- `activities`: at most 50, in the order of [data-model.md](../data-model.md). The Activity object of 009 **without `allowed`**.
- `record` of an Opportunity has nothing about its Account (FR-004).
- `next`: a text when more visible entries follow, else `null`. A client sends it back as it is and never builds or reads it:
  `created_at` in the answer has only whole seconds.
- `next` is date, time (UTC, with microseconds) and id, joined by dots. A changed place in the correct form is accepted: it only starts
  somewhere else in the user's own visible list (D15).
- `total` *(2026-12-30, D17, D18)*: without `after` the number of **all** Activities that the user may see and that match `view` and
  `type`, 0 when there are none. Hidden ones are never counted. With `after` it is `null`: "Show more" does not count again.
- Nothing to show: `{ "activities": [], "next": null, "total": 0 }`; with `after`: `{ "activities": [], "next": null, "total": null }`.

## Errors, in this order

| HTTP | code | When | Field and message |
|---|---|---|---|
| 401 | as in 001 | not logged in, or an inactive user | |
| 422 | `validation_error` | unknown `view` | `view`: Choose a group from the list. |
| 422 | `validation_error` | unknown `type` | `type`: Choose a type from the list. |
| 422 | `validation_error` | `after` in a wrong form or with an impossible value | `after`: This place in the list is not valid. Please open this page again. |
| 403 | `forbidden` | the central check refused | |

Several wrong values are named together. A wrong value never gives a server error.
