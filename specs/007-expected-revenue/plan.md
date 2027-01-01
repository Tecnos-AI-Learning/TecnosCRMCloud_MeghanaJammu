# Implementation Plan: Expected Revenue

**Branch**: `007-expected-revenue` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

## Summary

- **The field Forecast** on the Opportunity: one new column, checked like the other choices, on the form and the page (research §1 to §3).
- **One chart on Home**: one new read-only endpoint, 60 `GET /api/expected-revenue`. The server does the whole calculation (§4 to §6).
- **Rights** only from `permissions.py` (§4).
- **The screen** draws our own horizontal bars with HTML and CSS (§7), in both languages (§8).

Reasons and rejected choices: [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.13 (uv); JavaScript with Vite 8 and React 19

**Primary Dependencies**: unchanged; **no new package**

**Storage**: MySQL, one new column, migration `0008`

**Testing**: pytest (two new files), one small `npm test` file, `texts:check`, `texts:prove`; the 5 browser steps in
[quickstart.md](./quickstart.md)

**Target Platform**: as 015 (localhost, Chrome and Edge, 375 / 768 / 1280 px)

**Project Type**: web application (backend API + single-page frontend)

**Performance Goals**: the chart is there in under 2 seconds with the demo data (SC-005); one query, no measuring series

**Constraints**: old tests change only as listed in the spec, "Tests and checks"; no new setting

**Scale/Scope**: 1 column, 1 endpoint, 1 component, 7 new texts, 1 new fixed list (3 words), 1 new server message

## Constitution Check

*GATE: checked before the research and again after the design.*

| Principle | How this plan complies | Result |
|---|---|---|
| I. Always working, in slices | The app works after each phase. Merged once, after Converged. | Pass |
| II. Spec first | Spec clarified (D1 to D21). No code before tasks.md is reviewed. | Pass |
| III. Security by default | Login needed; `require` and `visible_records`; SQLAlchemy only. | Pass |
| IV. Keep it simple | No package, one column, one query. | Pass |
| V. Tested against the spec | Every scenario has a test or a check ("Tests", Coverage). | Pass |
| VI. Original product | Our own chart, colors and words. | Pass |
| Technical constraints | Standard error format; one command per line; no new setting. | Pass |
| Workflow | `/speckit-clarify` done. **`/speckit-checklist` is skipped**: small feature, optional by the constitution. `/speckit-analyze` is run. | Pass |

**After the design**: still Pass.

## Project Structure

### Documentation (this feature)

```text
specs/007-expected-revenue/
├── plan.md, research.md, data-model.md, quickstart.md
├── contracts/api.md         # endpoint 60; the field in 24, 26, 27, 29 to 32
├── checklists/requirements.md
└── tasks.md                 # /speckit-tasks
```

### Source Code (repository root)

(n) = phase.

```text
backend/
├── alembic/versions/0008_forecast.py            # new (1)
├── app/models/opportunity.py                    # the list FORECASTS, the default, the column (1)
├── app/schemas/fields.py, schemas/opportunity.py        # the check; create, edit, OpportunityOut (1)
├── app/services/opportunity_service.py          # create, edit, to_out (1)
├── app/services/opportunity_stages.py           # only reopen (1)
├── app/routers/expected_revenue.py              # new: 60 (2)
├── app/services/expected_revenue_service.py     # new: query and calculation (2)
├── app/schemas/expected_revenue.py              # new: the answer (2)
├── app/main.py                                  # the new router (2)
└── tests/test_forecast_field.py                 # new (1)
    tests/test_expected_revenue.py               # new (2)
    tests/test_opportunities.py, test_texts.py   # only the allowed changes (1)
    tests/test_access_rules.py                   # only the allowed line (2)

frontend/
├── src/forecasts.js                             # new: the three choices and the default (1)
├── src/pages/OpportunityFormPage.jsx, OpportunityDetailPage.jsx   # (1)
├── src/components/ExpectedRevenue.jsx           # new: the chart (2)
├── src/pages/HomePage.jsx                       # the chart under the welcome (2)
├── src/dates.js, src/i18n/language.jsx          # formatMonth (2)
├── src/i18n/ja.json                             # (1) and (2)
├── src/styles.css                               # (2)
├── scripts/texts.mjs                            # (1) and (2), see research §8
└── tests/dates.test.js                          # new: formatMonth (2)

specs/015-japanese/contracts/texts.md            # the new group (1), formatMonth (2)
specs/015-japanese/word-list.md                  # written by npm run texts:list (1, 2)
```

**Structure Decision**: the layout of 001 to 015.

## Phases

| # | Phase | Contains | Ends with |
|---|---|---|---|
| 1 | **The field Forecast** (US1) | backup, migration, model, checks, create, edit, reopen, form, page, both languages | `test_forecast_field.py` and the touched old files pass; `texts:check`, `texts:prove`, build. Home is as before. |
| 2 | **The chart on Home** (US2, US3) | endpoint 60, calculation, component, month names, styles, both languages | `test_expected_revenue.py` and the touched old files pass; `npm test`, `texts:check`, `texts:prove`, build; the one Edge run; the developer's 5 browser steps |
| 3 | **Last phase** | reviews, fixes, the full suite once, documents, `/speckit-converge` | Converged, ready to merge |

Documents of the last phase: the dated notes in 003 (out of scope, FR-001, FR-003, FR-018; the field in its `contracts/api.md` and
`data-model.md`) and in 001 (FR-019), `PROJECT_CONTEXT.md` and `PROJECT_HISTORY.md`.

## Tests

**`test_forecast_field.py`** (new, phase 1):

- create: each choice, and without one; edit: only the Forecast, without one, with an unknown, empty or `null` value (422, nothing
  changes), also for a closed deal;
- closed deal: a valid Forecast and a new name: the name is saved, the Forecast stays;
- a form opened as open, closed at the save, with only the Forecast changed: 409, nothing saved;
- Won, Lost and Move keep the value; reopen sets "By stage"; Convert gives "By stage";
- a CEO reads it and may not change it (403); the list and the board do not have the field.

**`test_expected_revenue.py`** (new, phase 2), with the `clock` fixture:

- the example of the spec, with each person: every bar, part and both lines (SC-001, SC-002, US3-1, US3-2); a new owner (US3-3);
- rounding for each deal: ¥5 at 50% = ¥3, and two such deals = ¥6; an amount of 12 digits stays exact;
- the borders: yesterday, today, first and last day of the months, the day after the sixth month, the change of the year, midnight in Japan;
- Won last month, Lost, "Not counted"; no amount, ¥0, overdue without an amount, after the last month without an amount;
- no deals: six months of 0; 403 with `refuse`; the calls with `spy`.

**`tests/dates.test.js`** (new, `npm test`): `formatMonth` in both languages, over the change of the year, and empty for a missing value.

**Old tests**: only the changes in the spec, "Tests and checks". Any other one: stop and ask.

**How they are run**: during the build only the new files and the old files that are touched ([quickstart.md](./quickstart.md)). The full suite
runs once, before the merge. Every long run has a time limit. Never two pytest runs at the same time.

**One headless Edge run** at the end of phase 2, at most 10 minutes: 375, 768 and 1280 px with long amounts; no expected revenue; a failed
load, then "Try again"; a language switch without a new request.

### Coverage

F = `test_forecast_field.py`, R = `test_expected_revenue.py`, E = the Edge run, B = browser step in quickstart.

| Spec item | Automatic | Manual |
|---|---|---|
| US1-1, 1-2 | F | B1, B2 |
| US1-3, 1-4, 1-6, 1-7, 1-9, 1-10 | F | - |
| US1-5 | F | B3 |
| US1-8 | - | quickstart §1 (numbers after the migration) |
| US2-1 to 2-5 | R | B1, B2 |
| US2-6 | R (numbers), E (text) | - |
| US2-7 | E | B5 |
| US2-8, 2-9 | `dates.test.js`, `texts:check`, E | B5 |
| US3-1 to 3-3 | R | B4 |
| SC-003 to SC-005 | - | B1, B2 |
| SC-006 | full suite | - |

## What each change also affects

| Change | Also touches |
|---|---|
| **New column** | `make_opportunity`, the bulk inserts of the timing tests and every other `Opportunity(...)` work unchanged, because of the default in the model. The code of `main` still works with the migrated database, because of the server default (research §1). |
| **Field in `OpportunityOut`** | the answers of 24, 26, 27 and 29 to 32. Not the list (23), the board (25) and the Account's page: they use `OpportunitySummary`. |
| **Reopen sets "By stage"** | 003 FR-018, also from the board. |
| **004 Convert** | uses `add_opportunity` without a Forecast and gets the default. `lead_convert.py` does not change. |
| **Edit of a closed deal** | 003 FR-019: the state rules do not change. An old form gets 409 as today. |
| **Endpoint 60** | takes no id, so `test_hidden_no_wait.py` and `test_record_permissions.py` need nothing. A new rule in `permissions.py` applies here by itself. |
| **Home** | 001 FR-019. 009 part 2 puts My Day above the chart; `MY_DAY_EXISTS` stays `false`. |
| **`formatMonth`** | 015: pages take it only from `useLanguage()`, like `formatDate`. |
| **New fixed list** | 015: `ja.json`, `test_texts.py`, the table in `contracts/texts.md`. |
| **008 AI assistant** | nothing: `ai_data.py` names its fields one by one, so the Forecast is not sent (D15). |
| **011 filters, sorting, totals** | nothing: they keep the full amount (D16). |
| **010, 014** | 010 needs the deals named in the spec; 014 decides if a change of the Forecast is logged. |

**This is right, not a fault**: the part "Won" can only be in the bar of this month. A Won deal counts in the month of its closed date, and the
closed date is never in the future.

## Largest risks

1. **A sum shows hidden money** → `visible_records` comes first; the example is tested with every role.
2. **Numbers differ by one yen** → whole numbers only, rounded for each deal (research §5); parts and total come from the same numbers.
3. **The migration stops in the middle** → one single step, and a backup before it.

## Complexity Tracking

No exceptions.
