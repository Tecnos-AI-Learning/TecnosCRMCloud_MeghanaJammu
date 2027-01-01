# Implementation Plan: Activities and My Day

**Branch**: `009-activities` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

## Summary

Log a call, visit, email or note on an Account or Opportunity, with an optional next action and due
date. Home becomes My Day: follow-ups due, overdue deals, quiet deals. Every other page shows a panel
with the user's top 3 quiet deals.

*(2027-01-01, developer)* **Valid now for part 2** (spec E1 to E8). Older sentences below stay as history.

- **Built**: phases 4, 5, 7 and 8, on the branch `009-my-day`. Phase 7 is the move button **and dragging** (T045, T053), then one
  short Edge run (T054), which is extra.
- **Not built**: phase 6, editing an Activity. So there is no endpoint 53, no `ActivityUpdate`, no
  `test_activity_edit.py` and no edit form. 009 has 7 new endpoints (46 to 52). The number 53 stays unused.
- **No migration and no new package.** The alembic head is 0008 (007).
- **Every text in English and Japanese together** (spec, word table; 015 `contracts/texts.md`).
- **New small file** `frontend/src/panelPlace.js` with the calculation of the place (limits, left or right half, reading
  the saved value), and its tests in `frontend/tests/panelPlace.test.js` (7). `npm test` exists since 011.
- **Home** keeps the chart of 007, below My Day. Both load by themselves.
- **Tests and checks in a short way**: tasks.md, "Part 2, valid now"; quickstart.md, "The five checks of part 2".

One new table `activities` (migration 0006). Everything else reuses 001–004: error format, central
`permissions.py`, field rules, locked fresh read, 5-second undo, phone and focus rules. New pieces:
- **Rights follow the record**: object type `"activity"` in `permissions.py`, built only from the rules
  of Account and Opportunity (research §2).
- **One lock order**, the record first, then the Activity, and a clear answer for a deadlock (§3).
- **One quiet rule** in `services/deals.py`, used by My Day and the panel (§6).
- **One Activities section** for both pages that keeps an open form (§8).
- **The panel in the Layout**, tied to the login token (§10).

Details and alternatives: [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.13 (uv); JavaScript (ES2022) with Vite, as in 001–004

**Primary Dependencies**: unchanged; **no new libraries**

**Storage**: MySQL 8.0.46; new table `activities` (migration `0006`); no change to existing tables

**Testing**: pytest + TestClient on `tecnos_crm_test` (existing fixtures plus `make_activity`); manual
checks in [quickstart.md](./quickstart.md) at 375, 768 and 1280 px

**Target Platform**: as 004 (localhost, Chrome / Edge, device mode for phone and tablet)

**Project Type**: web application (backend API + single-page frontend)

**Performance Goals**: SC-002 (My Day and panel) and SC-003 (section with 200 Activities) under 2
seconds; SC-001 by hand

**Constraints**: every read and change through `permissions.py`; "today" from `clock.today_jst()`; a
fixed number of queries for My Day, the panel and the Activities of a record (46, *2026-12-24, plan
review*); no new `.env` settings; PowerShell 5.1 commands

**Scale/Scope**: 8 new endpoints (46–53), 2 changed (14, 28); 1 page replaced (Home), 2 pages changed, 3
new components

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How this plan complies | Result |
|---|---|---|
| I. Always working, in slices | Migration 0006 only adds a table. Eight build phases with a safe stop after each. Phases 6 and 7 can be cut alone. *(2026-12-28, developer:)* 009 is merged in two parts, as constitution 1.1.0, principle I, allows; the app works without part 2. The open point about the form that already names My Day is decided *(2026-12-28, developer)*: the sentence is switched off until My Day exists (fix A, research §8 (n), T035). *(2027-01-01, developer:)* phase 6 is cut, phase 7 is built (E1, E2). | Pass |
| II. Spec first | Spec written, clarified and reviewed (Dec 24); this plan, tasks.md and `/speckit-analyze` before any code. | Pass |
| III. Security by default | Every endpoint needs a login. The rules for Activities are only in `permissions.py`. ON DELETE CASCADE also reaches Activities the user may not see, as the spec says (FR-012). The panel's content is tied to the login token. SQLAlchemy only. | Pass |
| IV. Keep it simple | No new library; one table; the quiet rule is a small Python function; "Show all" needs no paging. | Pass |
| V. Tested against the spec | Coverage table in [quickstart.md](./quickstart.md): every scenario, requirement and success criterion has a test or a manual check. | Pass |
| VI. Original product | Our own wording from the spec; company style. | Pass |
| Technical Constraints | The one error format, unchanged. Two new 409 codes without `fields`. | Pass |
| Workflow | `/speckit-clarify` done. **`/speckit-checklist` is skipped for 009** (developer's decision: most of 009 repeats the patterns of 003 and 004). `/speckit-tasks` and `/speckit-analyze` follow. Independent review before `/speckit-converge`, as in 004. *(2026-12-28, developer:)* other features are built between part 1 and part 2 (constitution 1.1.0, principle I); each part has its own reviews and tests, and `/speckit-converge` runs after part 2. | Pass |

**Post-design re-check (after Phase 1)**: still Pass. The design added a shared lock on the record, a
`try_again` answer also for the deletes 14 and 28, and a small list of the four types in the frontend. It
adds no library and no rule outside `permissions.py`.

## Project Structure

### Documentation (this feature)

```text
specs/009-activities/
├── plan.md              # This file
├── research.md          # Decisions and alternatives (§1–§14); §12 = spec and code do not fit
├── data-model.md        # activities table, states, orders, messages
├── quickstart.md        # Coverage table, test data for quiet deals, manual checks M1–M13
├── contracts/api.md     # Endpoints 46–53, changed 14 and 28, errors, order of checks
├── checklists/requirements.md   # Spec quality checklist (from /speckit-specify)
└── tasks.md             # /speckit-tasks (2026-12-24)
```

### Source Code (repository root)

New files are marked **new**; the others get only the change noted. (n) = build phase.

```text
backend/
├── alembic/versions/0006_activities.py       # new (1)
├── app/
│   ├── permissions.py                        # + "activity" in can and visible_records (1)
│   ├── clock.py                              # + jst_date() (4)
│   ├── db_errors.py                          # new: 1213 / 1205 check, moved from lead_convert.py (2)
│   ├── errors.py                             # + try_again (2), activity_no_next_action (3)
│   ├── main.py                               # + the two routers (2, 4)
│   ├── models/activity.py, models/__init__.py   # new (1)
│   ├── schemas/fields.py                     # + type, text, next action, two dates (1)
│   ├── schemas/activity.py                   # new: Create, Out, record with owner, list (2); Update (6)
│   ├── schemas/my_day.py                     # new (4, 5)
│   ├── services/activity_service.py          # new: list_for_record, add_activity, get_locked, delete (2), done (3), edit (6)
│   ├── services/deals.py                     # new: last_contact, quiet_deals (4)
│   ├── services/my_day.py                    # new (4)
│   ├── services/account_service.py, opportunity_service.py   # deletes: try_again (2)
│   ├── services/lead_convert.py              # imports the moved check, same behaviour (2)
│   └── routers/activities.py, my_day.py      # new (2, 4)
└── tests/
    ├── conftest.py                           # + make_activity, ID_COLUMNS["activity"] (1)
    ├── test_access_rules.py, test_record_permissions.py      # + 46–53, with each endpoint
    ├── test_activity_fields.py (1), test_activity_permissions.py (1, then with each endpoint)   # new
    ├── test_activities.py, test_activity_cascade.py, test_activity_concurrency.py, test_activity_timing.py   # new (2)
    ├── test_activity_done.py                 # new (3)
    ├── test_quiet_deals.py, test_my_day.py   # new (4)
    └── test_activity_edit.py                 # new (6)

frontend/src/
├── activityTypes.js                          # new: the four types (2)
├── dates.js                                  # + todayInJapan() (2)
├── components/ActivitiesSection.jsx, ActivityForm.jsx       # new (2)
├── components/QuietPanel.jsx                 # new (5)
├── components/Layout.jsx                     # + the panel (5)
├── pages/AccountDetailPage.jsx, OpportunityDetailPage.jsx   # + the section, delete questions (2)
├── pages/HomePage.jsx                        # My Day (4)
└── styles.css                                # section (2), My Day (4), panel (5)

specs/001 to 004                              # dated notes in quickstarts and contracts (2, 3, 4; research §11)
REVIEW.md                                     # (8)
```

**Structure Decision**: the 002–004 layout. The quiet rule has its own file because My Day and the panel
use it.

### Build order (each phase leaves the app working and can be committed by itself)

| # | Phase | Size | Safe stop |
|---|---|---|---|
| 1 | **Table, rules, permissions**: model, migration, field rules, `"activity"` in `permissions.py`, fixtures, tests | small | nothing visible yet |
| 2 | **Activities section**: (a) backend 46–48, locks, `try_again`, cascade tests, timing SC-003; (b) the section on both pages: list, "Show all", log, delete, delete questions, notes in 002–004 | **largest** | after (a) and after (b) |
| 3 | **Done and Not done** (49, 50) in the section, and the My Day sentence in the form | small | yes |
| 4 | **My Day** (51), the quiet rule, Home, notes in 001 and 003 | medium | yes |
| 5 | **Quiet panel** (52), fixed at the right | **second largest**: little code, but it touches every page and has the most browser checks | yes |
| 6 | **Edit an Activity** (53) | medium | **cut, 2027-01-01** (E1) |
| 7 | **Move the panel** (frontend only), *(2027-01-01:)* with dragging | small, *(2027-01-01:)* medium | yes; **built, not cut** (E2) |
| 8 | **Polish**, `REVIEW.md`, independent review, final checks, `/speckit-converge` | medium | done |

- **6 before 7**, because 7 is cut first. Neither needs the other.
  *(2027-01-01, developer: no longer valid. 6 is cut, 7 follows 5.)*
- Phase 3 already shows the My Day sentence, one phase before My Day exists. This matters only if work
  stops between the two. *(2026-12-28, developer: decided. The sentence is switched off in part 1; T035 switches
  it on.)*
- 009 is merged into `main` only after phase 8 and a Converged result.
- *(2026-12-28, developer.)* **009 is merged in two parts** (new build order: PROJECT_CONTEXT.md section 4).
  Nothing is cut.
  - **Part 1 = phases 1 to 3.** Before its merge: T046 and T047 for what exists, both report-only reviews
    (areas 1, 2 and 4 of T048), the fixes, the full suite, and the browser checks M1 to M5, M9 and M10 for
    what exists.
  - **Part 2 = phases 4 to 8**, later, on a new branch from `main` that the developer creates. T046 to T052
    are then done for the whole feature.
  - `/speckit-converge` runs only at the end of part 2, because it would report phases 4 to 7 as missing.
    This is an exception, for 009 only, to the line above. The times for Dec 25 below are no longer valid.
  - *(2026-12-28, developer.)* The merge in two parts now follows constitution 1.1.0, principle I. After
    part 1, 009 is **not done**: it is done only after part 2 is Converged.

### The time on Fri Dec 25

*(2027-01-01, developer: this section is no longer valid. Phase 6 is cut and phase 7 is built.)*

About 6 hours for all of 009 and the start of 008 is **tight**. The coding is not the slow part; reading
each phase and the browser checks at three widths are. Phases 1 to 5 and 8 must be done. Recommendation:

1. Decide about 6 and 7 **when phase 5 is finished**. If less than about 2 hours are left, cut both and
   go to phase 8: the reviews and final checks are never skipped (PROJECT_CONTEXT.md §4).
2. In phases 2 to 7, check in the browser only what the phase changed. Do the full round over all pages
   (M8, M9, M10) once, in phase 8.

Already simplified in this plan: all Activities are sent at once (no paging), no live updates, no
endpoint for the types, plain lists instead of tables on My Day, and one `focusin` rule instead of
special code for each page.

## Open questions

None.

## Decided in the plan review (developer, 2026-12-24)

The plan is reviewed and approved. The three questions are answered with yes:

- **Q1, no database CHECK** (research §1): MySQL 8.0.46 enforces CHECKs, but its manual does not allow
  them on columns with a foreign key action. Only the service makes sure that exactly one record is
  set. The demo data of 010 must also set exactly one (PROJECT_CONTEXT.md section 4, "Demo data").
- **Q2, `409 try_again` also for the deletes of Accounts (14) and Opportunities (28)** (research §3;
  note at spec FR-040), because their delete now also deletes Activities.
- **Q3, the text** "The Activity was saved, but the list could not be loaded. Please open this page
  again." (research §8; note at spec FR-008).

Four additions:

1. An older load never overwrites a newer Done, Not done, Delete or save (research §8, §9;
   quickstart M5, M6).
2. The floating panel has a maximum height and scrolls inside (research §10; quickstart M8).
3. Endpoint 46 also needs a fixed number of queries (research §7; quickstart coverage).
4. The "Quiet test" deals are made once, in phase 4, and used again later (quickstart "Test data").

## Largest risks

1. **The panel covers something on one of many pages** (phase 5). Against it: the measured height, the
   maximum height, one focus rule, and the full page list in M8.
   *(2027-01-01, developer:)* the round M8 over all pages is not made. The layers (research §10) are now more
   important, because a dragged panel can be anywhere.
2. **An open form is lost or the focus jumps** when the section loads or during the 5-second wait
   (phase 2). Against it: the typed values are kept outside the list; no focus change while disabled; M3,
   M4.
3. **Time** (above).
4. **Locks**: a wrong order would only show with two users at once. Against it: one `get_locked`, tests
   with two sessions, and `409 try_again`.

## Complexity Tracking

No constitution violations; nothing to justify.
