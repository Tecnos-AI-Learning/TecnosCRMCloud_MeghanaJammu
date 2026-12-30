# Implementation Plan: Opportunity Filters and Sorting

**Branch**: `011-opportunity-filters` | **Date**: 2026-12-30 | **Spec**: [spec.md](./spec.md)

## Summary

Filters and "Sort by" on the Opportunities list and on the board, completely in the browser.

- **One file with pure functions**, tested with Node's own test runner ([contracts/filters.md](./contracts/filters.md); research §1).
- **One shared component** for the controls of both pages (§0, §9).
- **The board keeps the full answer** of the server and shows a filtered one (§6).
- **Back, Forward and refresh**: the values are in the browser's history entry, never in the address (§3).
- **An amount applies only when the press is finished**, so the pressed card reacts and never another one (§4).

Reasons and rejected choices: [research.md](./research.md).

## Technical Context

**Language/Version**: JavaScript with Vite 8, React 19, React Router 7.18.8; Node 26 for the tests

**Primary Dependencies**: unchanged; **no new package**

**Storage**: no change, **no migration**; the values are only in the browser ([data-model.md](./data-model.md))

**Testing**: `npm test` (new: `node --test`), one new pytest file, `texts:check`, `texts:prove`, browser checks in
[quickstart.md](./quickstart.md)

**Target Platform**: as 015 (localhost, Chrome and Edge, 375 / 768 / 1280 px)

**Project Type**: web application; this feature changes only the frontend

**Performance Goals**: with 1,000 Opportunities a new filter or order is shown in under 1 second (SC-005)

**Constraints**: no change in `backend/app`; the rules of 003 for moves, focus and messages stay; no old test changes

**Scale/Scope**: 2 pages, 1 file with functions, the component of the controls and a small one for the number, 20 new texts

## Constitution Check

*GATE: checked before the research and again after the design.*

| Principle | How this plan complies | Result |
|---|---|---|
| I. Always working, in slices | Each phase ends with a working app. Merged once, after Converged. | Pass |
| II. Spec first | Spec clarified (D1 to D20). No code before tasks.md is reviewed. | Pass |
| III. Security by default | No new read: only records that `visible_records` already gave to the page. The screen has no rule for a role. The kept values have no name and count only for their user. | Pass |
| IV. Keep it simple | No package, no state library, no endpoint. One file with functions and two components. | Pass |
| V. Tested against the spec | The constitution names pytest or a written manual browser check. So **every** scenario has a written step that the developer does by hand (quickstart, section 7, column [Developer]). The [VS Code] checks in headless Edge and the Node tests are extra and do not count for this, as in 013 *(2026-12-30, developer)*. One part of US2-13 cannot be done by hand; the reason is in that table. | Pass |
| VI. Original product | Our own words (D16) and look. | Pass |
| Technical constraints | One command per line; no new setting. | Pass |
| Workflow | `/speckit-clarify` done. **`/speckit-checklist` is left out**: small feature, optional by the constitution *(2026-12-30, developer)*. `/speckit-analyze` is run. | Pass |

**After the design**: still Pass.

## Project Structure

### Documentation (this feature)

```text
specs/011-opportunity-filters/
├── plan.md, research.md, data-model.md, quickstart.md
├── contracts/filters.md     # the rules of the pure functions
├── checklists/requirements.md
└── tasks.md                 # /speckit-tasks
```

### Source Code (repository root)

All files that change. (n) = phase.

```text
frontend/
├── package.json                                 # script "test" (1)
├── tests/opportunityFilters.test.js             # new (1); board, notice (2); kept values (3)
├── tests/amount-cases.json                      # new: read by both sides (1)
├── src/opportunityFilters.js                    # new (1); board, notice (2); kept values (3)
├── src/components/OpportunityFilters.jsx        # new: controls and hook (1); drag (2); history entry (3)
├── src/components/OpportunityCount.jsx          # new: the number, list (1), board (2)
├── src/components/FieldError.jsx                # optional id, for aria-describedby (1)
├── src/pages/OpportunitiesPage.jsx              # (1), kept values (3)
├── src/pages/OpportunityBoardPage.jsx           # (2), kept values (3)
├── src/styles.css                               # controls (1); notice, scroll-margin (2)
├── src/i18n/ja.json                             # 17 texts (1), 1 text (2), 2 messages "from above to" (1)
└── scripts/texts.mjs                            # only new exceptions with reasons (1, 2, 3)

backend/tests/test_amount_cases.py               # new (1)

specs/003-opportunities/spec.md                  # the dated note (4)
specs/015-japanese/word-list.md                  # written by texts:list (1, 2, 4)
PROJECT_CONTEXT.md, PROJECT_HISTORY.md, README.md  # status (4)
```

**Not changed**: `backend/app`, `RequireLogin.jsx`, `Layout.jsx`, `auth.jsx`, `SearchBox.jsx`, `MoveToMenu.jsx`, `opportunityChoices.js`,
`AccountDetailPage.jsx`, `ActivitiesPage.jsx`.

**Structure Decision**: the layout of 001 to 015, plus `frontend/tests/`.

## Phases

| # | Phase | Contains | Ends with |
|---|---|---|---|
| 1 | **Functions, controls and the list** (US1 without 13 to 15 and 17; US3 on the list) | functions with tests first; the controls with amounts, dates, messages and the finished press; the list | `npm test`, `test_amount_cases.py`, `texts:check`, build; checks A1 to A12 |
| 2 | **The board** (US2 without 10) | full and shown board, numbers, disabled controls, drag, notice | `npm test`, `texts:check`, build; checks B1 to B9 |
| 3 | **Back, Forward and refresh** (US1-13 to 15, 1-17, US2-10) | the history entry on both pages | `npm test`, `texts:check`, build; checks C1 to C8 |
| 4 | **Final phase** | speed, two report-only reviews, one fix step, full test run once, documents, `/speckit-converge` | full suite; checks D1 to D4 |

This is the proposed order. It stays, because the functions and controls are needed by both pages, the list alone already gives the
must-have stage filter, and phase 3 can be left out without breaking phases 1 and 2.

## Tests

**`opportunityFilters.test.js`** (new, Node), by function (contracts/filters.md):

- amounts from the shared cases; dates: empty, incomplete, 0002, 1999, 2000, 2100, 2101, 52026, Feb 30, Feb 29 in a leap year and in another;
- limits: one side, equal, "from" above "to" (neither applies, message at "to"), one wrong and one right;
- each filter alone, several together, none; a limit itself; no amount; ¥0; `account: null`; two owners with the same name;
- all four orders on open and closed records with equal and empty amounts, compared with an order written by hand; the input list is not changed;
- the board: numbers and totals written by hand, all six columns stay, without a filter equal to those of the server;
- `countActive` from 0 to 5; the stage alone;
- choices: sorted, each once, the chosen one that is not loaded, no "Account not available";
- the notice: card hidden, card shown, card not in the answer;
- kept values: there and back; another user; another page; each value broken; `null`, a text, a number; an owner, Account or stage that is gone;
- 1,000 records in under 100 ms.

**`test_amount_cases.py`** (new, pytest): the same cases against `fields.amount`. It tests code that exists, so it is green from the start; one wrong
case, put in for a moment, proves that it can fail.

**No old test is changed, deleted or made less strict.** If one must change, the work stops and the developer is asked. The backend does not
change, so the full suite runs once, in phase 4.

## What each change also affects

| Change | Also touches |
|---|---|
| **The board shows a filtered copy** | 003: `requestMove`, "Move to…", drop and reload read the full board (research §6). The focus rules do not change. |
| **The notice in the message area** | 003 research §13 (a): the height of the area is already measured; `scroll-margin-top` also for `input` and `select`. |
| **Listeners on the document** (finished press, drag) | every click while one of the two pages is open, also the menu and the header. Without a typed amount or date to apply they do nothing. |
| **`data-card-id` on the rows of the list** | nothing else reads it on the list. The board looks only inside its own page. |
| **Controls disabled during a move** | the same time as "All" / "My Opportunities" (003). |
| **Values in the history entry** | React Router's own values are kept. `RequireLogin` and `Layout` do not react. 003 FR-025 changes: after Back, Forward or a refresh the board opens with the view it was left with. |
| **`FieldError` with an optional `id`** | all forms use it; without the `id` its HTML is the same. |
| **New texts** | 015: `ja.json`, the exceptions, the word list. "1 Opportunity" / "{count} Opportunities" get a second place. |
| **013** | nothing: the Activities page starts with its defaults after Back (013 D12). Its styles and texts are not shared. |
| **007** (Forecast) | filter, order and totals use the full amount. If 007 changes the cards or totals of the board, `filterBoard` is the one place. Its chart cannot link to a filtered list. |
| **010** (demo data) | needs the records named in the spec ("Connected effects"). |
| **012, 014** | nothing. |

**The dated note in the 003 spec** (phase 4), one line at each: US1-12, US1-13, US2-3, US2-4, US2-15, US9-4, US9-5, FR-005, FR-006, FR-020, FR-021, FR-024,
FR-025, FR-038.

## Largest risks

1. **The press on a card while an amount is typed**: the order of the events of the browser, and a press without a normal end → measured
   (research §4), checks A8 and B7 with mouse and touch. The drag was measured only with a simulated mouse, so B4 does it with a real one.
2. **A rule of the board breaks by accident** → the full board stays in the state; B1 to B8 and D4 repeat the moves of 003.
3. **A name of a hidden record after Back** → names are never kept; the controls appear only with the fresh answer; C4, C7.

## Where the plan makes the spec more exact

Nothing in the spec is impossible. The four open points Q1 to Q4 are decided *(2026-12-30, developer)* and are in the spec: Q1 the controls appear with
the first answer (D17), Q2 the same address opened again (D18), Q3 the number after a search (D19), Q4 the stages cannot be loaded (D20).

## Complexity Tracking

No exceptions.
