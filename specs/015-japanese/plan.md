# Implementation Plan: Japanese Switch

**Branch**: `015-japanese` | **Date**: 2026-12-29 | **Spec**: [spec.md](./spec.md)

## Summary

A switch "EN / 日本語" shows every text of the app in the chosen language, at once and without losing anything. The server
still answers in English; the frontend translates.

- **One file with all Japanese texts**, `ja.json`. The English text in the code is the key (research §1).
- **Texts are translated when they are shown**, also messages that are already on the screen (§2, §3).
- **A switch only renders again**: no page is mounted again and no request starts again, except for the Contact of a converted
  Lead (§4, §9).
- **An automatic check in two parts**, frontend and backend, finds every text without Japanese (§7).
- **The search** of Contacts and Leads also finds "Last First" (§8).

Details and rejected choices: [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.13 (uv); JavaScript (ES2022) with Vite 8, as in 001–005 and 009

**Primary Dependencies**: unchanged; **no new packages**. The check uses the parser that comes with Vite

**Storage**: no change, no migration. The choice of the language is in the browser (`tecnos_crm_language`)

**Testing**: pytest (two new files); `npm run texts:check` and `texts:prove`; manual checks B1–B9 in
[quickstart.md](./quickstart.md)

**Target Platform**: as 005 (localhost, Chrome / Edge, device mode for phone and tablet)

**Project Type**: web application (backend API + single-page frontend)

**Performance Goals**: a switch in less than 1 second (SC-003); the time limits of the searches in 002 and 004 stay

**Constraints**: English texts, stored values, answers of the server and old tests do not change; no `useEffect` of today
gets the language; no new `.env` setting; PowerShell 5.1 commands

**Scale/Scope**: about 440 texts (275 of the screens, about 80 messages, 86 list words and labels); 21 pages, nearly all
components; 3 backend files

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How this plan complies | Result |
|---|---|---|
| I. Always working, in slices | Every phase ends with a working app: a text without Japanese shows its English text. Merged once, after `/speckit-converge`. No old test changes. | Pass |
| II. Spec first | Spec written and clarified (Dec 29). No code before tasks.md is reviewed. | Pass |
| III. Security by default | No new endpoint. The search still starts from `visible_records` and is built with SQLAlchemy; a new test shows that a hidden record is not found. Japanese texts are shown as text, never as HTML. | Pass |
| IV. Keep it simple | No new package. One file with texts, four small functions, one provider with React's own means. | Pass |
| V. Tested against the spec | Every scenario has a test, an automatic check or a written browser check (quickstart, Coverage). | Pass |
| VI. Original product | Our own words from the word table. The check fails for the four words of FR-017. | Pass |
| Technical Constraints | Error format unchanged; commands one per line; no new setting. | Pass |
| Workflow | `/speckit-clarify` done. **`/speckit-checklist` is skipped** *(2026-12-29, developer)*: 015 is a small feature. It has no new data, no new rights and no new endpoint, and the checks for completeness are part of the feature. `/speckit-analyze` is run. | Pass |

**Post-design re-check**: still Pass. The design added no package, no endpoint and no setting.

## Project Structure

### Documentation (this feature)

```text
specs/015-japanese/
├── plan.md                  # This file
├── research.md              # Decisions §1–§11; §12 = what does not fit
├── contracts/api.md         # The search of endpoints 15 and 35
├── contracts/texts.md       # How later features add their texts
├── quickstart.md            # Tests, word list, browser checks B1–B9, coverage
├── checklists/              # requirements.md
├── word-list.md             # Generated in phase 7, for the developer's review; committed
└── tasks.md                 # /speckit-tasks
```

**No data-model.md**: no table, field, stored value or answer of the server changes. The form of `ja.json` is in
contracts/texts.md and research §1.

### Source Code (repository root)

New files are marked **new**. (n) = build phase.

```text
frontend/
├── package.json                              # four scripts, no package (1)
├── scripts/texts.mjs                         # new: check, proof, list (1)
└── src/
    ├── i18n/ja.json                          # new: all Japanese texts (1–5)
    ├── i18n/translate.js                     # new: the rules, without React, so Node can test them (1)
    ├── i18n/language.jsx                     # new: provider, useLanguage() (1)
    ├── components/LanguageSwitch.jsx         # new (1)
    ├── components/ContactLink.jsx            # new: Contact of a converted Lead (6)
    ├── main.jsx                              # the provider around the app (1)
    ├── components/Header, Layout, Sidebar, nav.js, pages/LoginPage            # (1)
    ├── pages/HomePage, UsersPage, UserFormPage, MyPasswordPage, AccessOverviewPage, NotFoundPage   # (2)
    ├── components/NoPermission, RecordNotFound, RequireAdmin, RequireLogin, OwnerSelect, FormFields, SearchBox,
    │   NewTabLink, userLabels.js             # (2)
    ├── pages: Accounts, Contacts, Leads (lists, record pages, forms), LeadConvertPage      # (3)
    ├── components/DuplicateWarning, UndoBar, NotAFitDialog, LeadReopenDialog, ActionDialog, leadChoices.js   # (3)
    ├── pages: Opportunities, board, record page, form                                      # (4)
    ├── components/ActivitiesSection, ActivityForm, LostDialog, ReopenDialog, MoveToMenu, activityTypes.js,
    │   opportunityChoices.js                 # (4)
    ├── components/FieldError.jsx, and every place that shows a message                     # (5)
    └── styles.css                            # the switch (1), rules for Japanese (1–4)

backend/
├── app/services/search.py, contact_service.py, lead_service.py     # the search (6)
└── tests/test_texts.py                       # new (1, 5)
    tests/test_name_order_search.py           # new (6)

specs/001 to 005, 009                         # dated notes, in the phase that makes them true (5, 6)
```

**Structure Decision**: the layout of 001–009. The new folder `i18n` holds everything about the language; the pages only call
its functions.

### Build order

The checks exist from phase 1. Texts that are not translated yet are in an open list, "not yet", in each check. The list may
only get shorter: a text that is in it **and** has Japanese is an error. At the end of phase 5 both lists are deleted.

| # | Phase | Contains | Tests and checks at the stop | Full suite |
|---|---|---|---|---|
| 1 | **Base** (US1, start of US5) | `ja.json`, the functions, provider, switch, `lang`, other tabs, frame and login page; both checks and the proof | `test_texts.py`; `texts:check`, `texts:prove`, build | yes (new test file) |
| 2 | **Pages A** (US2): Home, Users, My Password, "Who can do what", shared components, dates | roles, user statuses, rights words | `texts:check`, build | no |
| 3 | **Pages B** (US2): Accounts, Contacts, Leads, Convert | order of the names, Lead stages, sources, industries, Not a fit | `texts:check`, build | no |
| 4 | **Pages C** (US2): Opportunities, board, Activities | stages, reasons, activity types, dates on cards | `texts:check`, build | no |
| 5 | **Messages** (US3, US4) | `tm` everywhere, all messages of the server, technical list; both "not yet" lists deleted. Notes in 001–005 and 009: "Only English wording" and the names of the roles | `test_texts.py`; `texts:check`, `texts:prove`, build | yes (`test_texts.py` changed) |
| 6 | **Names: search and converted Lead** (FR-014a, FR-014b) | `search.py`, two services, `ContactLink.jsx`. Notes in 002 (FR-013, contract 15) and 004 (FR-007, contract 35) | `test_name_order_search.py`, old `test_search.py`, `test_contacts.py`, `test_leads.py`; build | yes |
| 7 | **The developer reads the word list** (FR-020) | `word-list.md`, corrections | `texts:check`, `test_texts.py` | no |
| 8 | **Browser checks of the developer** | B1–B9, fixes | the check of what was fixed | only if the backend changed |
| – | **Final phase** | both report-only reviews, fixes, comparison of research §11, `/speckit-converge` | everything | yes |

- After phases 1 to 4 a page can be partly English. This is allowed on the branch, not in `main`.
- **Test files**: only the two new ones are written. **No old test changes.** If one must change, the work stops and the
  developer is told the reason.
- Phase 7 must be finished before phase 8 starts.

## Largest risks

1. **A forgotten text.** Against it: the check treats every text as an error until it is translated or explained. The few
   places it cannot see (research §7, Limits) are in the tasks and in B4.
2. **A typed name is translated.** Against it: names are only values, words are looked up only in their own list, and the
   check refuses typed fields in the functions (§3).
3. **A switch loses input or sends something twice.** Against it: no page is mounted again, no effect of today gets the
   language (§4); B7.
4. **An English text changes by accident** while sentences are put together. Against it: the comparison of §11.
5. **Wrong or unnatural Japanese.** No check can find this, only the developer in phase 7. About 440 texts need time for this;
   it must be planned.

## Open questions

- **Q1, blocked storage** (research §12): the spec says the app works when the browser cannot remember. Today the login code of
  001 already fails when the browser blocks storage completely. **Proposal**: do not touch the login code in 015, and
  write in the edge case that it is only about the language. The other way: a small `try / catch` in `api.js`; the app would
  then open, but every new load of the page needs a new login. It does not block `/speckit-tasks`; phases 1 to 8 are
  the same in both cases.

## Complexity Tracking

No exceptions.
