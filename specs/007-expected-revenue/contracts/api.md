# API Contract: Expected Revenue (007)

Base path, login and the error format as in [003](../../003-opportunities/contracts/api.md).

## Changed endpoints of 003: the field `forecast`

| # | Change |
|---|---|
| 24 create | `forecast` may be sent; missing → "By stage" |
| 27 edit | `forecast` may be sent; missing → unchanged. For a closed Opportunity a valid value is ignored and the rest is saved |
| 32 reopen | sets "By stage"; it is not sent |
| 24, 26, 27, 29 to 32 | the Opportunity in the answer has `"forecast": "By stage"` |

- Values: `By stage`, `Commit`, `Not counted`. Any other value, also `""` and `null` → 422 `validation_error`, field `forecast`: "Choose a Forecast from
  the list." It is a simple field rule, so it comes before 404, 403 and 409, for an open and a closed Opportunity.
- The summary (list 23, board 25) does **not** have the field. There is no endpoint for the choices.

## New endpoint

| # | Method and path | Permission check | Success | Spec |
|---|---|---|---|---|
| 60 | `GET /api/expected-revenue` | `require(read, "opportunity")`, rows through `visible_records("opportunity")` | 200 Expected revenue | FR-006 to FR-013, FR-019 |

No id and no parameter. Errors: 401 as in 001; 403 `forbidden` when the central check refused.

The answer for Ken in the example of the spec (today is January 15, 2027):

```json
{ "overdue": { "won": 0, "commit": 0, "by_stage": 150000, "total": 150000 },
  "months": [
    { "month": "2027-01", "won": 800000, "commit": 2000000, "by_stage": 500000, "total": 3300000 },
    { "month": "2027-02", "won": 0, "commit": 0, "by_stage": 0, "total": 0 },
    …
    { "month": "2027-06", "won": 0, "commit": 0, "by_stage": 0, "total": 0 } ],
  "after_last_month": 1,
  "without_amount": 1 }
```

- `months`: always six, this month first, in Japan time.
- All amounts are whole yen. `total` is always the sum of its three parts.
- `overdue` and both numbers are always there, also when they are 0. The screen hides them then.
- `overdue.won` is always 0. `won` is above 0 only in the first month, because a closed date is never in the future.
- `after_last_month`, `without_amount`: how many open Opportunities, without "Not counted". One deal can be in both.
- Nothing in the answer says that there are Opportunities the user may not see.
