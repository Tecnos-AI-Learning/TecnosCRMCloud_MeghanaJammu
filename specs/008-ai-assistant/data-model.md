# Data Model: AI Assistant (008)

**No new table, no new column, no migration.** Nothing of this feature is saved. An Activity made from a rough note is saved by endpoint 47 as any other.

## 1. What is sent for a summary

One JSON text, built by `ai_data.py` from plain values. **A value that is empty and a list that is empty are left out**, always. Dates are `YYYY-MM-DD`.

| Key | Contains | Opportunity | Account |
|---|---|---|---|
| `today` | today in Japan | yes | yes |
| `language` | `English` or `Japanese`, from the click | yes | yes |
| `opportunity` | `name`, `stage`, `probability` (percent), `amount`, `currency`, `expected_close_date`, `overdue`, `closed_date`, `lost_reason`, `lost_note`, `description` | yes | no |
| `account` | `name`, `industry`, `description` | only if visible | yes |
| `contacts` | each: `first_name`, `last_name`, `job_title` | only if the Account is visible | yes |
| `opportunities` | each: `name`, `stage`, `amount`, `currency`, `expected_close_date`, `overdue`, `closed_date`, `lost_reason` | no | yes |
| `activities` | each: `type`, `date`, `text`, `next_action`, `due_date`, `done`, `opportunity` (its name, only on an Account and only for an Activity of an Opportunity) | yes | yes |
| `open_next_actions` | each: `next_action`, `due_date`, `opportunity` (as above) | yes | yes |

- `overdue` is given only for an open Opportunity (true or false), `done` only for an Activity with a next action.
- `amount` is a **whole number** (a JSON number, for example `1500000`), the form that `schemas/opportunity.py` gives to the screen (`int | None`). In the database it is a `Decimal`; it is
  changed without losing digits, never through a `float`, and is never sent as a `Decimal`.
- `currency` is given only with an amount. An amount of 0 is a value and is sent.
- Stage, type and lost reason are the stored English words. Texts are sent as typed.

**Never sent**: ids, owners, "Logged by", the user who asks, email, phone, street, postal code, city, prefecture or state, country, website, times of creation or change.

## 2. Limits and order

| Data | Limit | Order | Counts as "left out" |
|---|---|---|---|
| Text of an Activity, every description, lost note | first 1,000 characters | | when longer; exactly 1,000 is complete |
| Activities | newest 30 | as the section: date, created, id, each from new to old | when there are more |
| Open next actions | 20, from **all** visible Activities, not only the 30 | due date from early to late, then the order of the section | when there are more |
| Contacts | 20 | as the Account page: last name, first name, id | when there are more |
| Opportunities of an Account | 20 | first the open ones: expected close date, name, id. Then the closed ones: closed date from new to old, id from high to low | when there are more |

A character is a Unicode character, as in 009. All limits are used on lists that already have only what the user may see. So hidden data never changes the result.

## 3. What the AI answers for a summary

`situation`, `last_events`, `suggestions`: three texts, each 1 to 4,000 characters and without half of a character pair. Else the whole answer is a failure (research §3). The server adds the rest of the answer: [contracts/api.md](./contracts/api.md), endpoint 58.

## 4. What is sent for a rough note

| Key | Contains |
|---|---|
| `today`, `weekday` | today in Japan, for example `2026-12-31`, `Thursday` |
| `types` | `Call`, `Visit`, `Email`, `Note` |
| `note` | the note, without spaces at both ends |

Nothing else. The record is used only for the check of the right.

**The AI answers** `type`, `activity_date`, `text`, `next_action`, `due_date`, each a text or `null`. Each value alone is checked on the server:

| Value | Valid when | Else |
|---|---|---|
| `type` | exactly one of the four words | `null` |
| `activity_date` | a real date from the year 2000 to today in Japan | `null` |
| `text` | 1 to 4,000 characters, can be saved | `null` |
| `next_action` | 1 to 255 characters, can be saved | `null` |
| `due_date` | a real date up to the year 2100 | `null` |

These are the functions of `schemas/fields.py`. The rules about two values are in the browser: [contracts/functions.md](./contracts/functions.md).

## 5. The rough note as input

Text, spaces at both ends removed, 1 to 2,000 characters, line breaks and emojis allowed, half of a character pair refused.

## 6. The count (memory of the server)

| | |
|---|---|
| Form | user id → the times of the calls of the last 60 minutes, at most 20 |
| Added | directly before sending, under one lock |
| Removed | at 60 minutes old or older, when the same user asks again |
| Lost | at a restart of the server (D13) |

## 7. Settings (`backend/.env.example`, added in phase 1)

```text
# AI assistant (008). Without a key the app works as before, and the AI buttons are not shown.
# Use a key that belongs to one workspace. Never commit a real key.
AI_API_KEY=put-your-own-key-here
# The model and how much it thinks: low, medium, high, xhigh or max.
AI_MODEL=claude-sonnet-5-6
AI_EFFORT=medium
```

`put-your-own-key-here` is a constant in `config.py` and counts as "no key". A test compares both files.

| Setting | Line is missing | Empty or only spaces | Wrong value |
|---|---|---|---|
| `AI_API_KEY` | no key | no key | the AI gives an error: the one message (FR-028) |
| `AI_MODEL` | `claude-sonnet-5-6` | **the app does not start**, clear message (D31) | the AI gives an error: the one message (FR-028) |
| `AI_EFFORT` | `medium` | the app does not start, clear message | the app does not start, clear message |

## 8. In the browser (gone when the page or form is left)

| Where | Values |
|---|---|
| `VisitSummary.jsx` | the last summary (the whole answer of 58), or none |
| `useAiRequest.js` | working or not, the number of the request, the message. Called by `VisitSummary.jsx` for the summary and by `ActivitiesSection.jsx` for the note |
| `ActivitiesSection.jsx` | `note`, `noteResult` (what the last answer did: filled in, or not changed), `lastPut` (five values) and `aiChanged` (an answer has changed this form, D30), next to `form`. All start new when the form opens. The error of the note is `failure.note` of the hook |
| `ActivityForm.jsx`, `RoughNote.jsx` | nothing of their own for the AI: working, message, hint and start are props from `ActivitiesSection.jsx`, so its `save()` and `cancelForm()` can call `drop()` |
