# Rules for texts, for every later feature (FR-021)

For 013, 011, 007, 008 and all others: a feature brings English and Japanese together, and both checks pass before it is
finished. The reasons are in [research.md](../research.md) §1 to §3 and §7.

## Adding a text

| What | In the code | In `frontend/src/i18n/ja.json` |
|---|---|---|
| A text on a page, also `aria-label`, `title`, `placeholder` and `window.confirm` | `t("New Lead")` | `texts` |
| A text with a number or a name | `t("Delete {name}?", { name })` | `texts`, with the same `{name}` |
| A text that goes into a constant, into the state of a page or into the login storage | `mark("Leads")`, `setNotice(mark("Changes saved."))`; `t(...)` or `tm(...)` where it is shown | `texts`, or `server` when it is also a message of the server |
| A message that came from the server (`err.message`) | the state keeps it in English, as it came; `tm(message)` where it is shown | `server` |
| A new message of the server | English, as today | `server` |
| A new field with a maximum length | its label, as today | `labels` |
| A new word in a fixed list | `tw("lead_stages", lead.stage)` | `lists`, in the group of that list (table below) |
| A new fixed list | as above | `lists`, a new group; also add it to the table below and to `test_texts.py` |
| The same English word with another meaning, outside a fixed list | `tw("<context>", "Converted")` | `contexts`, in the group of that context |

## The groups of `lists`

The only names; `tw`, `ja.json`, `test_texts.py`, tasks.md and research.md use exactly these.

| Group | Words | From |
|---|---|---|
| `roles` | Sales Rep, Sales Manager, ... | `ROLES`, models/user.py |
| `industries` | Manufacturing, ... | `INDUSTRIES`, models/account.py |
| `lead_stages` | New, Contacted, Qualified, Converted, Not a fit | `STAGES`, models/lead.py |
| `lead_sources` | Website, Referral, ..., Email, ... | `SOURCES`, models/lead.py |
| `not_a_fit_reasons` | No need, No budget, ... | `NOT_A_FIT_REASONS`, models/lead.py |
| `opportunity_stages` | New, Discovery, ..., Won, Lost | `STAGES`, models/opportunity.py |
| `lost_reasons` | Price, Competitor, ... | `LOST_REASONS`, models/opportunity.py |
| `forecasts` | By stage, Commit, Not counted | `FORECASTS`, models/opportunity.py (007) |
| `activity_types` | Call, Visit, Email, Note | `ACTIVITY_TYPES`, models/activity.py |
| `rights_records` | Lead, Account, ..., Activity | `rights_overview()`, permissions.py: `record` |
| `rights_actions` | See, Create, "Edit, Move, Won, Lost and Reopen", ... | the same: `action` |
| `rights_values` | No, Own, Own and team, All, Yes, ... | the same: `values` |

- "Email" and "Note" as Activity types, and "Email" as a Lead source, are words of a list, so they need no context. The field
  "Email" is in `texts`.
- An example for `contexts`: "Converted" is a stage (in `lead_stages`), a group of the Leads list (in `texts`) and the head of a
  column with a date. Where one Japanese word does not fit, that place gets a context.
- "Active" and "Inactive" (the status of a user) are not sent by the server as words, so they are in `texts`.

## Rules

1. Write whole sentences. Never join pieces: Japanese has another word order.
2. Never give something a user typed to `t`, `tm` or `tw`. A name is only a value.
3. Never put a translated text in the state, in the browser storage or in a request. Stored values stay English.
4. No `useEffect` depends on the language. An exception needs a reason in the plan of the feature.
5. Names of a Contact or Lead: `personName(...)`. Dates: `formatDate`, `formatDateTime`, a month: `formatMonth` (007). All of them
   come from `useLanguage()`, so they follow the language. The full name of a user is shown as typed.
6. Words: the word table in [spec.md](../spec.md). Sentences in です・ます, buttons as short nouns. Never 取引先, 取引先責任者,
   リード or 取引開始.
7. A message may stay English only in `technical`, with the reason why **no screen** can cause it. Not sure → translate it.
8. Every English text that goes into a constant, into the state or into the login storage gets `mark(...)`, also a text that is
   also a message of the server. The check accepts an entry in `texts` or in `server` for it, and it fails when a marked constant
   is shown without `t` or `tm`. The only exception is `api.js:13`: 015 does not change `api.js`, and its text reaches the
   pages only as `err.message`, which `tm` translates.
9. A page takes `formatDate`, `formatDateTime`, `formatMonth` and the name of a person only from `useLanguage()`. The check fails
   when a file imports `formatDate`, `formatDateTime`, `formatMonth` or `contactFullName` directly; only `i18n/language.jsx` may.
10. A message of the server has only `{label}` and numbers as places. A name in a message needs a change of `tm` first. A new place
    for a number is added to `NUMBER_PLACES` in `test_texts.py`.
11. A new `backLabel` needs its sentence in `BACK_SENTENCES` (`components/NoPermission.jsx`), otherwise the page would crash.

## Before a feature is finished

```powershell
cd frontend
npm run texts:check
npm run texts:list
cd ..\backend
uv run pytest tests/test_texts.py
```

`npm run build` runs the first check by itself. The developer reads the new Japanese texts in the changed lines of
`specs/015-japanese/word-list.md`, and the new pages are checked in Japanese at 375, 768 and 1280 px.

## Notes for the next features

- **013** (Activities page): the activity types are in `lists`; its menu entry needs `mark`.
- **011** (filter and sort): the names of the filters and of the sort choices are new `texts`; the stages are in `lists`.
- **007** (Expected revenue): "By stage" and "Commit" are a new fixed list. The names of the months follow the language, and
  the texts inside the chart go through `t` too.
- **010** (demo data): it writes data as a user would, so the stored values stay English and the invented names are never
  translated. It adds no text to a screen. The output of its setup command stays English, like that of 001; it gets its own
  line with a reason in the list of `test_texts.py`.
- **008** (AI assistant): it answers in the chosen language, so the page must send the language with the request. What the AI
  wrote is shown as it is and never goes through `t` or `tm`. After a switch an answer that is already there stays in its
  language. How this is shown is decided in its spec.
