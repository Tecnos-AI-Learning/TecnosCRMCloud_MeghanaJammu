# Implementation Plan: Activities Page

**Branch**: `013-activities-page` | **Date**: 2026-12-30 | **Spec**: [spec.md](./spec.md)

## Summary

One read-only page `/activities` with all Activities the user may see, newest first, two filters and "Show more".

- **One new endpoint**, 57 `GET /api/activities/recent`. Endpoint 46 stays as it is (research §1).
- **"Show more" continues after the exact place** of the last entry. The server makes this place (§2).
- **The total number** of the chosen filters comes with the first answer, not with "Show more" (D17, D18; §3).
- **Rights** only from `permissions.py` (§4).
- **One card** for the page and the section on a record's page (§8).

Reasons and rejected choices: [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.13 (uv); JavaScript with Vite 8 and React 19

**Primary Dependencies**: unchanged; **no new package**

**Storage**: MySQL, no change, **no migration** (§7)

**Testing**: pytest (two new files, new cases in two old ones); `texts:check`, `texts:prove`; browser checks in
[quickstart.md](./quickstart.md)

**Target Platform**: as 015 (localhost, Chrome and Edge, 375 / 768 / 1280 px)

**Project Type**: web application (backend API + single-page frontend)

**Performance Goals**: with 2,000 visible Activities each step in under 2 seconds (SC-005)

**Constraints**: the section of 009 and all old tests stay the same; no new setting

**Scale/Scope**: 1 endpoint, 1 page, 1 shared card, 7 new texts, 1 new server message

## Constitution Check

*GATE: checked before the research and again after the design.*

| Principle | How this plan complies | Result |
|---|---|---|
| I. Always working, in slices | Each phase ends with a working app. Merged once, after Converged. | Pass |
| II. Spec first | Spec clarified (D1 to D16); D17 and D18 were written here before their code. No code before tasks.md is reviewed. | Pass |
| III. Security by default | Login needed; `require` and `visible_records`; SQLAlchemy only. The place in the list gives no right. | Pass |
| IV. Keep it simple | No package, no migration, one new object in the answers. | Pass |
| V. Tested against the spec | Every scenario has a test or a browser check (quickstart, Coverage). | Pass |
| VI. Original product | Our own card, icon and words. | Pass |
| Technical constraints | Standard error format; one command per line; no new setting. | Pass |
| Workflow | `/speckit-clarify` done. **`/speckit-checklist` is left out**: small feature, optional by the constitution. `/speckit-analyze` is run. | Pass |

**After the design**: still Pass.

## Project Structure

### Documentation (this feature)

```text
specs/013-activities-page/
├── plan.md, research.md, data-model.md, quickstart.md
├── contracts/api.md         # endpoint 57
├── checklists/requirements.md
└── tasks.md                 # /speckit-tasks
```

### Source Code (repository root)

(n) = phase.

```text
backend/
├── app/routers/activities.py                    # 57 (1)
├── app/services/activity_service.py             # the list; shared order and loading with 46 (1); the number (2b)
├── app/services/activity_places.py              # new: make and read a place (1)
├── app/schemas/activity.py, schemas/fields.py   # the answer; the new message (1); total (2b)
└── tests/test_recent_activities.py              # new (1); the number (2b)
    tests/test_recent_activities_timing.py       # new (1); the number (2b)
    tests/test_access_rules.py, test_role_matrix.py      # only new cases (1); the number in the "recent" cases (2b)

frontend/
├── src/pages/ActivitiesPage.jsx                 # new (2); the number (2b)
├── src/components/ActivityCard.jsx              # new: the read-only part (2)
├── src/components/ActivitiesSection.jsx         # ActivityItem uses the card; nothing else (2)
├── src/nav.js, src/App.jsx, src/styles.css      # menu, address, 3 lines (2)
├── src/i18n/ja.json                             # server message (1), 6 texts (2), 1 text (2b)
└── scripts/texts.mjs                            # exceptions follow the moved code (2)
```

**Structure Decision**: the layout of 001 to 015.

## Phases

| # | Phase | Contains | Ends with |
|---|---|---|---|
| 1 | **Backend, tests first** | endpoint 57, all tests below, the server message in both languages | full suite; the developer looks at the answer (A1) |
| 2 | **The page** (US1, US2, US3) | card, page, menu, filters, "Show more", both languages, word list | `texts:check`, `texts:prove`, build; browser checks B1 to B7 |
| 2b | **The total number** (D17, D18) | `total` in endpoint 57, one line on the page, tests first | full suite; browser check B8 |
| 3 | **Final phase** | two report-only reviews, fixes, documents, `/speckit-converge` | full suite; browser checks C1 to C6 |

## Tests

**`test_recent_activities.py`** (new):

- order: date, time, id; the exact fields; no `allowed`; an inactive person who logged;
- an Opportunity whose Account is hidden: neither its name nor its id is in the answer;
- **the trap (§2)**: more than 50 Activities of the same date and the same second, some with different microseconds, some with exactly
  the same time, on both sides of the 50th entry: nothing twice, nothing missing;
- exactly 50, 51 and 120 entries, also with a filter;
- hidden ones before, between and after the visible ones: every answer, with `next`, is equal to the answer after the hidden ones
  are deleted (SC-002);
- between two steps: logged, deleted, hidden, the last entry deleted, the last entry hidden, all older ones gone;
- filters: each `view` with each `type`; "mine" after a change of the owner;
- 403 with `refuse` (Account, Opportunity); the calls with `spy`; an inactive user gets 401;
- a wrong value is refused before the right is checked: 422, not 403 (contracts/api.md);
- 422 for each wrong value: unknown and empty `view` and `type`; `after` empty, very long, not ASCII, each part (date, time, id)
  in a wrong form and with an impossible value; all wrong values together;
- one changed but correct place as a Sales Rep: 200, and only visible entries (D15);
- the same number of queries for 3 and 50 entries;
- **the total number** (D17, D18): 0, 1, 50, 51 and 120 entries; each `view` with each `type`; hidden ones on an Account and on an
  Opportunity, also when all are hidden; after a change of the owner; `null` with `after`, with one query less.

**`test_recent_activities_timing.py`** (new): SC-005, in the style of `test_activity_timing.py`, which does not change.
The first request and a new filter are timed with the total number.

**New cases in old files**: `test_access_rules.py` (401 for 57); `test_role_matrix.py` (every person of `SEES`, so all four roles, with
every `view` and `type`, also the total number; expected results by hand from the table). The data of `world` is not enough for this: there every Activity
is a Call, and nobody has logged one on a record they may see. So the new case logs its own Activities.

**No old test is changed, deleted or made less strict.** The three concurrency files stay unchanged. `test_record_permissions.py` lists
only 10 to 50, so it needs nothing. If an old test must change, the work stops and the developer is asked.

The rules of the page itself (§10) have no automatic test, because the project has no test tool for the frontend. They are in the
browser checks.

## Largest risks

1. **Entries of the same second are skipped or repeated** → the server makes the place; the trap test.
2. **The section of 009 changes by accident** → the card has the same HTML; B4.
3. **The build tool removes the rule for 3 lines** → C1.

## Decisions of the plan review

All three were decided on 2026-12-30.

- **Q1 Signature of the place**: no signature. The place has three parts: date, time with microseconds, id. A wrong form or an
  impossible value gives 422. A changed place in the correct form is accepted (D15; the reason is in research §2).
- **Q2 Japanese of the new message** "This place in the list is not valid. Please open this page again.": confirmed,
  「一覧の位置が正しくありません。このページを開き直してください。」
- **Q3 Focus**: yes. When the user has moved to another field while "Show more" was running, the focus stays there (D16, FR-017).

## Complexity Tracking

No exceptions.
