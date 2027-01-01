# Data Model: Expected Revenue (007)

## Opportunity (003): one new column

| Column | Type | Rule |
|---|---|---|
| `forecast` | `String(20)`, not null, default and server default "By stage" | one of `FORECASTS` |

**Migration `0008`** (after `0007`): adds this one column. Existing rows get "By stage"; `updated_at` does not change. No index. The way back
removes the column, and the chosen values are lost.

## Fixed list `FORECASTS`, in this order

| Stored value | An open deal counts | Part of the bar |
|---|---|---|
| By stage (default) | amount x probability of its stage, rounded to whole yen, half a yen up | `by_stage` |
| Commit | 100% of the amount | `commit` |
| Not counted | nothing | - |

A Won deal counts 100% of its amount in the part `won`, whatever its Forecast is. A Lost deal counts nothing.

## When the value changes

| Action | Forecast |
|---|---|
| Create, Convert | the value sent, else "By stage" |
| Edit, open | the value sent, else unchanged |
| Edit, closed | unchanged, also when a valid one is sent |
| Move, Won, Lost | unchanged |
| Reopen | "By stage" |

**Message**: a value that is not in the list, also empty or `null` → field `forecast`: "Choose a Forecast from the list."

## Expected revenue (never stored)

Made from the visible Opportunities of the user. "Today" is the date in Japan.

| Opportunity | Where its money is | Also counted in |
|---|---|---|
| Open, "Not counted"; Lost | nowhere | - |
| Won, closed in this month | the bar of this month | - |
| Won, closed earlier | nowhere | - |
| Open, expected before today | Overdue | - |
| Open, expected from today to the end of the sixth month | the bar of that month | - |
| Open, expected later | nowhere | `after_last_month` |
| Open, without an amount, any date | nowhere | `without_amount`, and `after_last_month` when it is expected later |

¥0 is an amount.
