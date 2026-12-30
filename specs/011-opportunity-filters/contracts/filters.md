# Rules of the pure functions (011)

`frontend/src/opportunityFilters.js`. No React, no request, no `window`, no date of the device, so Node can test it. No function changes
what it gets. The defaults (`NO_FILTERS`) and the four orders with their texts (`SORTS`) stand only in this file *(2026-12-30)*. "Record" = one Opportunity as the server sends it (list row or card). The values are in [data-model.md](../data-model.md).

## `readAmount(text)` → `{ value, error }`

The steps of `amount()` in `backend/app/schemas/fields.py`: NFKC → trim → empty: `value: null` → only digits or correct groups of three →
without commas and leading zeros → more than 12 digits: "Amount must be at most 999,999,999,999 yen." → number. Everything else:
"Amount must be a whole number of yen, 0 or more."

The cases are in `frontend/tests/amount-cases.json`, read by both sides (research §2). At least: `1200000`, `１２０００００`, `1,200,000`, `１，２００，０００`, `007`,
` 500 `, `0`, `000`, empty, spaces, a full-width space, `999,999,999,999`, 13 digits with and without leading zeros, 5,000 digits, `-1`,
`1.5`, `1,5`, `12,00`, `1,,000`, `,100`, `100,`, `¥100`, `￥100`, `100円`, `1e6`, `12 000`, `abc`, `٣`.

## `readDate(text, incomplete = false)` → `{ value, error }`

- `incomplete` (from `validity.badInput`) → error.
- Empty → `value: null`, no error.
- `YYYY-MM-DD` with exactly four digits for the year, an existing day, year 2000 to 2100 → the text. Everything else → "Enter a valid date."

## `readLimits(typed)` → `{ limits, errors }`

- `typed`: the four texts `amountFrom`, `amountTo`, `dateFrom`, `dateTo`, and for the two dates `dateFromIncomplete` and `dateToIncomplete` (`incomplete` of
  `readDate`).
- `limits`: `amountFrom`, `amountTo`, `dateFrom`, `dateTo`; a wrong one is `null`.
- `errors`: the message for each of the four fields, or `null`.
- Both right, but "from" above "to": **both** `null`, and the message is at the "to" field. Equal limits are right.
- The controls decide **when** a message is shown (research §5).

## `keepMessages(shown, errors)` → messages *(2026-12-31)*

Which messages stay while the user types. `shown`: the messages at the four fields now; `errors`: those of `readLimits` for the newest texts. Each
field by itself: a shown message stays only when it is **still exactly** the error of this field; otherwise `null`. So an error that became another one
is not shown yet, and where no message is shown, none appears. A new message comes only when a field is left (D14).

## `matches(record, filters)` → true / false

All that are set must be true:

| Filter | True when |
|---|---|
| `stage` | `record.stage` is the same |
| `owner` | `record.owner.id` is the same id |
| `account` | `record.account` is there and has this id |
| `amountFrom` / `amountTo` | `record.amount` is not `null` and not below / not above |
| `dateFrom` / `dateTo` | `record.expected_close_date` is not before / not after (compared as text) |
| `overdue` | `record.is_overdue` |

## `filterAndSort(records, filters, sort)` → a new list

Records in the order of the server (003 FR-005, FR-021). Keeps those that match, then a **stable** sort:

1. open before closed (`is_closed`), in every order;
2. `date_first`: nothing more, the order of the server; `date_last`: later date first; `amount_high` / `amount_low`: higher / lower amount
   first, `null` last in both;
3. equal ones stay in the order of the server.

## `filterBoard(board, filters, sort)` → the shown board

Every column, in the same order, with `cards` from `filterAndSort`, `count` = number of cards, `total` = sum of the amounts, `null` as 0. All
other values stay. Without a filter, `count` and `total` are those of the server.

## Numbers

- `countActive(filters)`: owner, Account, amount (one or both limits), date (one or both), overdue: 1 each, 0 to 5. Never the stage.
- `isFiltered(filters)`: true when `countActive` is above 0 or a stage is chosen.

## `choicesOf(records, field, chosen)` → `[{ id, name }]`

`field`: `owner` or `account`. Each id once, sorted by name with `localeCompare(…, 'ja')`, then id. The language is fixed, so the order is the same
on every device and does not change with the language of the screen. `account: null` gives no choice. `chosen` is added when it is not in the
records. The filters play no part. "All owners" / "All Accounts" is not in the result.

## `dropUnknown(filters, records, stages)` → filters

Only for values that came back (D10), with the first answer: owner, Account → `null` when no record has this id, otherwise with the name of the
record; `stage` → `''` when it is not one of `stages`. `stages` is a list of stage **names** (`['New', …]`; `[]` when that request failed). The page
makes it once from `loadStages()`, as `ReopenDialog.jsx` does.

## `movedCardIsHidden(board, cardId, filters)` → true / false

True only when the card is on this (fresh, full) board and does not match (D13).

## `toSaved(values, userId, page)` and `readSaved(saved, userId, page)`

- `values`: `{ filters, sort, open, query }` for `list`, `{ filters, sort, open, view }` for `board`. `readSaved` gives the same shape.
- `isSavedFor(saved, userId, page)` → true / false *(2026-12-30)*: are these the values of this user and this page? The page asks it when
  `location.key` changes (research §3).
- `readSaved` gives the defaults when `saved` is no object, or has another user or another page.
- Otherwise each value by itself; a wrong one gives its default:
  - `sort`: one of the four; `open`, `overdue`: exactly `true`; `view`: `all` or `mine`; `query`: a text, trimmed, without a broken character
    (`isWellFormed`, *2026-12-30*: such a text cannot be sent to the server and would crash the page); `stage`: a text
    (`dropUnknown` checks it);
  - `owner`, `account`: a whole number from 1 up → `{ id, name: null }`;
  - amounts: a whole number from 0 to 999,999,999,999; dates: as `readDate`; "from" above "to": both `null`.
- It never throws.
