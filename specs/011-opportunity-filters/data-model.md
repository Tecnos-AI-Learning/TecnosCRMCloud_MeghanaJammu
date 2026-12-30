# Data Model: Opportunity Filters and Sorting (011)

No table, no column, no migration. All values are only in the browser. The rules are in [contracts/filters.md](./contracts/filters.md).

## 1. The filters that apply (state of the page)

| Value | Kind | Default | Note |
|---|---|---|---|
| `stage` | English stage or `''` | `''` | only the list |
| `owner` | `{ id, name }` or `null` | `null` | the name only in the memory of the page (D11) |
| `account` | `{ id, name }` or `null` | `null` | as `owner` |
| `amountFrom`, `amountTo` | whole number or `null` | `null` | 0 is a limit |
| `dateFrom`, `dateTo` | `YYYY-MM-DD` or `null` | `null` | compared as text, never as a date of the device |
| `overdue` | true / false | false | uses `is_overdue` of the server |

Only limits that are right are here. With "from" above "to" both are `null`.

## 2. Next to the filters

| Value | Kind | Default |
|---|---|---|
| `sort` | `date_first`, `date_last`, `amount_high`, `amount_low` | `date_first` |
| `open` | is "Filters" open? | false |
| `query` (list) / `view` (board) | the search / `all` or `mine`; exist today | `''` / `all` |

## 3. Only in the controls

The typed texts of the four limits, and which messages are shown. Never kept, never given to the page.

## 4. What the history entry keeps (D10)

`window.history.state.opportunityFilters`, next to the values of React Router:

```text
{ user, page, sort, open, stage, owner, account,
  amountFrom, amountTo, dateFrom, dateTo, overdue, query or view }
```

- `user`: the id of the user who opened the page. `page`: `list` or `board`.
- `owner` and `account` are only **ids**. The search is the only typed text.
- Written after every change of these values and after every change of `location.key`; read when the page opens, without a side effect.
- Read also when `location.key` changes while the page is open: an entry with values of this page and this user starts the page again
  (research §3).
- Removed once, when the browser loads the document for a typed address, and only from the entry shown at that moment (research §3).
- Not kept: names, wrong limits, the shown stage on a phone, messages, the notice, records.

## 5. The notice of the board (D12)

`{ stage, filters }` or `null`: the English stage of the saved answer, and the `filters` object that hid the card *(2026-12-30)*: the notice is shown only
while this is still the object of the page, so a changed or cleared filter removes it in the same step. In the state of the page, never kept.

## 6. Steps of a kept choice (D11)

| Moment | Chosen owner or Account |
|---|---|
| chosen by the user | id and name in the state |
| not in the loaded Opportunities after a search, reload or change of the view | stays, with its name |
| another choice is made | no longer in the choices |
| after Back, Forward or a refresh, before the first answer | only the id; the controls are not there yet |
| the first answer has it | chosen, with the name of this answer |
| the first answer does not have it | "All owners" / "All Accounts" |
