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
├── word-list.md             # Generated at the end of phase 5, again in phase 7; committed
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
└── src/                                      # helper files such as nav.js and dates.js are directly here
    ├── i18n/ja.json                          # new: all Japanese texts (1–5), corrections (7)
    ├── i18n/translate.js                     # new: the rules, without React, so Node can test them (1)
    ├── i18n/language.jsx                     # new: provider, useLanguage() (1); dates (2), personName (3)
    ├── components/LanguageSwitch.jsx         # new (1)
    ├── components/ContactLink.jsx            # new: Contact of a converted Lead (6)
    ├── main.jsx                              # the provider around the app (1)
    ├── components/Header, Layout, Sidebar, FieldError, nav.js, pages/LoginPage                # (1)
    ├── pages/HomePage, UsersPage, UserFormPage, MyPasswordPage, AccessOverviewPage, NotFoundPage   # (2)
    ├── components/NoPermission, RecordNotFound, RequireLogin, OwnerSelect, SearchBox, NewTabLink,
    │   userLabels.js, dates.js               # (2)
    ├── pages: Accounts, Contacts, Leads (lists, record pages, forms), LeadConvertPage      # (3)
    ├── components/DuplicateWarning, UndoBar, NotAFitDialog, LeadReopenDialog, ActionDialog, contactName.js   # (3)
    ├── pages: Opportunities, board, record page, form                                      # (4)
    ├── components/ActivitiesSection, ActivityForm, LostDialog, ReopenDialog, MoveToMenu    # (4)
    └── styles.css                            # the switch (1), rules for Japanese (1–4)

No change, and why:
- api.js: it HAS one English text (line 13) and passes on the messages of the server. Both stay English on purpose, because
  they go into the state and into the login storage; tm translates them where they are shown
- auth.jsx: only an error for programmers; its "storage" listener reacts only to the login token
- components/RequireAdmin: gives "Home" to NoPermission, which has the whole translated sentences
- activityTypes.js, leadChoices.js, opportunityChoices.js: only stored values, translated where they are shown
- useDelayedDelete.js, components/FormFields, App.jsx, screen.js: no text on the screen
- money.js: ¥1,200,000 is the same in both languages
- components/Icons, components/Logo: only decoration, without a text
- index.html: only the app name; the provider sets lang before the first text

backend/
├── app/services/search.py, contact_service.py, lead_service.py     # the search (6)
└── tests/test_texts.py                       # new (1, 5); its list "not yet" (2–4)
    tests/test_name_order_search.py           # new (6)

specs/001 to 005, 009                         # dated notes, in the phase that makes them true (5, 6)
```

**Structure Decision**: the layout of 001–009. The new folder `i18n` holds everything about the language; the pages only call
its functions.

### Build order

The checks exist from phase 1. What is not translated yet is in an open list, "not yet", in each check:

- **Frontend**: a list of **files**, because 94 texts stand in more than one file. A file leaves the list in the task that opens
  it; a file in the list without any open text is an error. Next to it, the few texts that are also messages of the server.
- **Backend**: four parts: the messages, the fixed lists, the field labels, and the words of "Who can do what". One that is in the
  list **and** has Japanese is an error. Which part may still be open at which stop: research §7.

Both may only get shorter. At the end of phase 5 they are deleted.

**Each page is opened only once** *(2026-12-29, developer)*: in phases 1 to 4 it gets its texts, its fixed lists (`tw`) and the
places that show messages (`tm`) together. Until phase 5 a message of the server may be English on the branch. One exception:
phase 6 opens `LeadDetailPage.jsx` again, only for the link to the Contact.

| # | Phase | Contains | Tests and checks at the stop | Full suite |
|---|---|---|---|---|
| 1 | **Base** (US1, start of US4 and US5) | `ja.json`, the functions, provider, switch, `lang`, other tabs, `FieldError.jsx`, frame and login page; both checks and the proof | `test_texts.py`; `texts:check`, `texts:prove`, build | no |
| 2 | **Pages A** (US2): Home, Users, My Password, "Who can do what", shared components, dates | roles, user statuses, rights words | `test_texts.py`; `texts:check`, `texts:prove`, build | no |
| 3 | **Pages B** (US2): Accounts, Contacts, Leads, Convert | order of the names, Lead stages, sources, industries, Not a fit | `test_texts.py`; `texts:check`, `texts:prove`, build | no |
| 4 | **Pages C** (US2): Opportunities, board, Activities | stages, reasons, activity types, dates on cards, `formFailure` | `test_texts.py`; `texts:check`, `texts:prove`, build | no |
| 5 | **Messages** (US3, US5) | Japanese of the server messages, technical list and its part of `test_texts.py`; both "not yet" lists deleted; a search for places without `tm`. Notes in 001–005 and 009: "Only English wording" and the names of the roles. Last: `word-list.md` is written | `test_texts.py`; `texts:check`, `texts:prove`, build, `texts:list` | no |
| 6 | **Names: search and converted Lead** (FR-014a, FR-014b) | `search.py`, two services, `ContactLink.jsx`. Notes in 002 (FR-013, contract 15) and 004 (FR-007, contract 35). Meanwhile the developer reads the word list | `test_name_order_search.py`; `texts:check`, build | **yes** |
| 7 | **Corrections of the word list** (FR-020) | `ja.json`, `word-list.md` written again, approval of the developer | `texts:check`, `texts:prove`, `test_texts.py`, build | no |
| 8 | **Browser checks of the developer** | B1–B9, fixes | the check of what was fixed | no |
| – | **Final phase** | both report-only reviews, fixes, comparison of research §11, `/speckit-converge` | everything | **yes** |

- **The full suite** runs only at the end of phase 6 and in the final phase, because `backend/app` changes only in phase 6 and in
  fixes. If a fix changes `backend/app` at another time, the full suite runs at that stop *(2026-12-29, developer)*.
- **`test_texts.py`** also runs at the stops of phases 2, 3 and 4, because these phases change its "not yet" list
  *(2026-12-29, developer)*.
- **A short browser look** of the developer ends each of the phases 1 to 6, before the commit: at most 5 points, only what is
  new *(2026-12-29, developer)*. The points are in tasks.md. The complete checks B1 to B9 stay in phase 8.
- After phases 1 to 4 a page can be partly English. This is allowed on the branch, not in `main`.
- **Test files**: only the two new ones are written. **No old test changes.** If one must change, the work stops and the
  developer is told the reason.
- Phase 8 starts only after the developer has approved the word list.

## Largest risks

1. **A forgotten text.** Against it: the check treats every text as an error until it is translated or explained. The few
   places it cannot see (research §7, Limits) are in the tasks and in B4.
2. **A typed name is translated.** Against it: names are only values, words are looked up only in their own list, and the
   check refuses typed fields in the functions (§3).
3. **A switch loses input or sends something twice.** Against it: no page is mounted again, no effect of today gets the
   language (§4); B7.
4. **An English text changes by accident** while sentences are put together. Against it: the comparison of §11.
5. **Wrong or unnatural Japanese.** No check can find this, only the developer. About 440 texts need time, so the developer reads
   the list while phase 6 is built; phase 7 is only the corrections.
6. **A server error is found late**, because the full suite runs only from phase 6 on. Against it: `backend/app` does not change
   before phase 6, and every fix there runs the full suite.

## Open questions

None. **Q1, blocked storage** (research §12), answered *(2026-12-29, developer)*: 015 does not touch the login code. The edge case in
spec.md is only about the language. If the browser blocks storage completely, the login of 001 does not work, as today.

## Complexity Tracking

No exceptions.
