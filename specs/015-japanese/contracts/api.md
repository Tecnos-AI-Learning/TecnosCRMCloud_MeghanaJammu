# API contract: Japanese Switch (015)

Only the search of two endpoints changes. No new endpoint, field, status, code or message. The server answers in English.

| # | Endpoint | Change |
|---|---|---|
| 15 | `GET /api/contacts?q=&account_id=` | `q` also finds "Last First" |
| 35 | `GET /api/leads?group=&q=` | `q` also finds "Last First" |

## `q` for 15 and 35

Trimmed; empty or missing = no filter; any part of the text; upper and lower case are the same; `%`, `_` and `/` are normal
characters. All this is as in 002 and 004. A record is found when one of these contains the text:

| Compared with | 15 | 35 | |
|---|---|---|---|
| first name, last name | yes | yes | as today |
| "First Last" | yes | yes | as today; **new**: also with a full-width space typed in the text |
| "Last First" | yes | yes | **new**, with a normal or a full-width space |
| company | – | yes | as today, the text exactly as typed |

- For the first name 健 and the last name 佐藤, these four find the record: `健 佐藤`, `健　佐藤`, `佐藤 健`, `佐藤　健`.
- Without a first name only the last name counts, as today.
- `account_id` and `group` work as today. `visible_records` still comes first, so a hidden record is never found.
- The order of the list and the form of the answer do not change.
- The language of the screen is not sent and has no effect.

**Not changed**: 10 (Accounts) and the search of the Opportunities (list and board).
