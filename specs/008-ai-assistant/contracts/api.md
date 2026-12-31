# API Contract: AI Assistant (008)

Base path `/api`, JSON, `Authorization: Bearer <token>`. Errors use the one format of [001](../../001-foundation/contracts/api.md#errors). Endpoint 47 (save an
Activity) does not change.

| # | Method and path | Permission check | Success | Spec |
|---|---|---|---|---|
| 58 | `POST /api/ai/visit-summary` | `find(…, "read")`; Activities, Contacts, Opportunities and the Account by their own rights | 200 | FR-001 to FR-014, FR-046 |
| 59 | `POST /api/ai/rough-note` | `find(…, "create", ask_as="activity")` | 200 | FR-015, FR-019 to FR-024 |

Both are `POST`, because they send something to the AI and count. Neither changes anything in the database.

## 58 Visit summary

```json
{ "opportunity_id": 12, "language": "en" }
```

Exactly one of `account_id` and `opportunity_id`. `language` is `en` or `ja`.

```json
{
  "language": "en",
  "situation": "…",
  "last_events": "…",
  "open_next_actions": [
    { "next_action": "Send the quote", "due_date": "2026-12-30", "late": true, "opportunity": null }
  ],
  "suggestions": "…",
  "left_out": false
}
```

- `last_events` is `null` when there is no visible Activity: the page writes "No Activities yet."
- `open_next_actions` is made by the server from the same list that was sent. Empty: the page writes "No open next actions."
- `opportunity` is the name of the Opportunity on an Account's summary, else `null`.
- `late`: the due date is before today in Japan, at the moment of the request.
- `left_out`: the page shows "This record has a lot of data. …"

## 59 Rough note

```json
{ "account_id": 3, "note": "visited tanaka yesterday, wants new quote, call him next friday" }
```

Exactly one of the two ids. `note`: [data-model.md](../data-model.md), section 5.

```json
{ "type": "Visit", "activity_date": "2026-12-30", "text": "…", "next_action": "Call Tanaka", "due_date": "2027-01-08" }
```

Each value is valid by itself or `null`. All five can be `null`; this is a success.

## Errors, in this order

The first one that applies is the answer. Only after the last line is something sent to the AI, and only then it counts.

| # | Status | Code | When | Message |
|---|---|---|---|---|
| 1 | 401 | as 001 | no login, ended login, inactive user | as 001 |
| 2 | 422 | `validation_error` | field `record`: both ids, none, or not a whole number | Choose one Account or one Opportunity. |
| | | | 58, field `language`: not `en` or `ja` | Choose English or Japanese. |
| | | | 59, field `note`: missing, not a text, empty, only spaces | Rough note is required. |
| | | | 59, field `note`: more than 2,000 characters | Rough note must be at most 2,000 characters. |
| | | | 59, field `note`: half of a character pair | This text contains a character that cannot be saved. |
| 3 | 404 | `not_found` | unknown or hidden record | The requested item was not found. |
| 4 | 403 | `forbidden` | no right | You do not have permission to do this. |
| 5 | 503 | `ai_failed` | no key | The AI could not answer. Please try again. |
| 6 | 429 | `ai_limit_reached` | 20 calls in the last 60 minutes | You can use the AI 20 times per hour. Please try again later. |
| – | | | **the call is counted and sent** | |
| 7 | 503 | `ai_failed` | every failure of the AI: wrong key, no network, more than 28 seconds, overloaded, refused, cut, or an answer that cannot be used | The AI could not answer. Please try again. |

- All wrong fields of line 2 are in one answer.
- The status of the AI is never passed on. An answer never has a technical detail.
- Also 503 `ai_failed`: an error of our own while the data for the AI is built (between lines 5 and 6, so nothing is counted and nothing is sent) or while our answer is built (as line 7).
  It never becomes a 500 with a text in the log (research §11).

## Changed: the logged-in user (2, 3)

`user` in the answer of the login and `GET /api/me` get `"ai": true` next to `allowed`, **only when the AI can be used**. Else `ai` is not there, and the screen reads this as "no". `"ai": false`
is never sent (D28, research §13).
