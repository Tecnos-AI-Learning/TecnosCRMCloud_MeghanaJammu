# Rules for texts, for every later feature (FR-021)

For 013, 011, 007, 008 and all others: a feature brings English and Japanese together, and both checks pass before it is
finished. The reasons are in [research.md](../research.md) §1 to §3 and §7.

## Adding a text

| What | In the code | In `frontend/src/i18n/ja.json` |
|---|---|---|
| A text on a page, also `aria-label`, `title`, `placeholder` and `window.confirm` | `t("New Lead")` | `texts` |
| A text with a number or a name | `t("Delete {name}?", { name })` | `texts`, with the same `{name}` |
| A text in a constant outside a component | `mark("Leads")`, and `t(...)` where it is shown | `texts` |
| A message kept in the state of a page, or `err.message` | the state keeps English; `tm(message)` where it is shown | `texts` or `server` |
| A new message of the server | English, as today | `server` |
| A new field with a maximum length | its label, as today | `labels` |
| A new word in a fixed list | `tw("lead_stage", lead.stage)` | `lists`, in the group of that list |
| A new fixed list | as above | `lists`, a new group; also add it to `test_texts.py` |
| The same English word with another meaning | `tw("<context>", "Email")` | `contexts` |

## Rules

1. Write whole sentences. Never join pieces: Japanese has another word order.
2. Never give something a user typed to `t`, `tm` or `tw`. A name is only a value.
3. Never put a translated text in the state, in the browser storage or in a request. Stored values stay English.
4. No `useEffect` depends on the language. An exception needs a reason in the plan of the feature.
5. Names of a Contact or Lead: `personName(...)`. Dates: `formatDate`, `formatDateTime`. All three come from
   `useLanguage()`, so they follow the language. The full name of a user is shown as typed.
6. Words: the word table in [spec.md](../spec.md). Sentences in です・ます, buttons as short nouns. Never 取引先, 取引先責任者,
   リード or 取引開始.
7. A message may stay English only in `technical`, with the reason why **no screen** can cause it. Not sure → translate it.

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
- **008** (AI assistant): it answers in the chosen language, so the page must send the language with the request. What the AI
  wrote is shown as it is and never goes through `t` or `tm`. After a switch an answer that is already there stays in its
  language. How this is shown is decided in its spec.
