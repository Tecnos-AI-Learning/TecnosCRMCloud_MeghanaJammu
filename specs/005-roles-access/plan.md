# Implementation Plan: Roles and Access

**Branch**: `005-roles-access` | **Date**: 2026-12-28 | **Spec**: [spec.md](./spec.md)

## Summary

Four fixed roles replace the user type. The role and the owner of a record decide what a user sees and may do.
Each Sales Rep has a manager. The screens show only what is allowed, and the server always checks again.

The rules stay in `permissions.py`, as planned since 001. New pieces:

- **One table of rights** in `permissions.py`, used by `can`, `visible_records`, the answers to the screens and the
  page "Who can do what" (research §2).
- **The fresh owner after every lock**, because the right now depends on the owner's role and manager (§3).
- **One lock for user changes**, a single row in a small table (§4).
- **One helper** that finds, checks, locks and checks again, so nobody waits for a hidden record (§5).
- **`allowed`** in the answers: yes / no for each button (§6).

Details and rejected choices: [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.13 (uv); JavaScript (ES2022) with Vite, as in 001–004 and 009

**Primary Dependencies**: unchanged; **no new libraries**

**Storage**: MySQL 8.0; migration `0007`: `users.role` and `users.manager_id` replace `user_type`; one technical table
`app_locks`

**Testing**: pytest + TestClient on `tecnos_crm_test`; manual checks in [quickstart.md](./quickstart.md) at 375, 768
and 1280 px, as each role

**Target Platform**: as 009 (localhost, Chrome / Edge, device mode for phone and tablet)

**Project Type**: web application (backend API + single-page frontend)

**Performance Goals**: SC-009: a request about a hidden record that is being saved is answered in less than 1 second;
the timing limits of 002 to 004 and 009 stay

**Constraints**: rules only in `permissions.py`; no role rules in the screens; no extra query for each row; slow
password hashing outside the user lock; no new `.env` settings; PowerShell 5.1 commands

**Scale/Scope**: 3 new endpoints (54–56), about 40 changed endpoints; 1 new page, nearly all pages changed;
24 of 44 old test files changed

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How this plan complies | Result |
|---|---|---|
| I. Always working, in slices | Eight build phases, each with a safe stop on the branch. User Stories 2 to 5 (phases 2 to 4) are merged only together. 005 is planned as one merge; licenses can be cut before it. Old tests keep passing (research §9). | Pass |
| II. Spec first | Spec written, clarified and approved (Dec 28). No code before tasks.md is reviewed. | Pass |
| III. Security by default | All rules in one table in `permissions.py`; every read through `visible_records`; the right is checked before and after each lock. The backup of the database is made outside the repository. SQLAlchemy only. | Pass |
| IV. Keep it simple | No library, no roles table, no rule engine. The table `app_locks` is explained below. | Pass, one exception explained |
| V. Tested against the spec | Every scenario has a test or a written check (quickstart, Coverage). The update of old data is a written check with numbers, because the tests build tables without Alembic. | Pass |
| VI. Original product | Own role texts and look. No Salesforce name or design. | Pass |
| Technical Constraints | The one error format, unchanged; two new 409 codes without `fields`. | Pass |
| Workflow | `/speckit-clarify` done. *(2026-12-28, developer:)* **005 is a large feature: `/speckit-checklist` is run once, short, only on access rights and saving at the same moment.** Run on 2026-12-28: `checklists/access.md`, **25 items**: 23 ticked (9 at once, 14 after a correction of the documents), 2 open (Q2 and Q3 below). Then `/speckit-tasks` and `/speckit-analyze`. | Pass; 2 items wait for the developer |

**Post-design re-check**: still Pass. The design added `app_locks`, a fifth action `change_owner`, and `409 try_again`
for all saves.

## Project Structure

### Documentation (this feature)

```text
specs/005-roles-access/
├── plan.md              # This file
├── research.md          # Decisions §1–§13; §14 = what does not fit
├── data-model.md        # users, app_locks, migration, rules and messages
├── quickstart.md        # Backup, update, try-out users, coverage, checks M1–M9
├── contracts/api.md     # Changed objects, endpoints 54–56, order of checks
├── checklists/          # requirements.md; access.md (2026-12-28, 25 items)
└── tasks.md             # /speckit-tasks (not written yet)
```

### Source Code (repository root)

New files are marked **new**. (n) = build phase.

```text
backend/
├── alembic/versions/0007_roles.py            # new (1)
├── app/
│   ├── permissions.py                        # can_manage_users (1); table, can, visible_records, allowed (2);
│   │                                         #   owner choice (3); rights_overview (6)
│   ├── errors.py                             # manager_has_team (1), no_free_license (8)
│   ├── security.py                           # password text (7)
│   ├── seed.py                               # Administrator (1)
│   ├── models/user.py, models/app_lock.py    # role, manager (1); new (1)
│   ├── schemas/user.py, auth.py              # role, manager, allowed of the user (1)
│   ├── schemas/account.py, contact.py, lead.py, opportunity.py, activity.py, choices.py
│   │                                         # allowed (2), owner.is_active (3), account_hidden (4)
│   ├── services/user_lock.py                 # new: the one lock (1)
│   ├── services/user_service.py              # rules under the lock (1)
│   ├── services/record_access.py             # new: find and get_locked (2), id size (7)
│   ├── services/account_service.py, contact_service.py, lead_service.py, lead_stages.py,
│   │   opportunity_service.py, opportunity_stages.py, activity_service.py, lead_convert.py
│   │                                         # the helper, answer before the commit, try_again (2)
│   ├── services/owners.py                    # one owner change for all kinds (3)
│   ├── services/licenses.py                  # new (8)
│   └── routers/users.py                      # 54 (1), 55 (6), 56 (8)
└── tests/                                    # research §9: conftest, 24 old files, 9 new files

frontend/src/
├── nav.js, components/Sidebar.jsx, RequireAdmin.jsx   # allowed.manage_users (1)
├── userLabels.js                             # user types removed (1)
├── pages/UsersPage.jsx, UserFormPage.jsx     # role, manager (1); links (6); seats (8)
├── components/OwnerSelect.jsx                # text or choice, "(inactive)" from the server (3)
├── pages/AccountFormPage.jsx, ContactFormPage.jsx     # use OwnerSelect (3)
├── components/NoPermission.jsx               # new (4)
├── components/ActionDialog.jsx               # stays open after try_again (4)
├── pages: lists, board, record pages, forms, Convert  # buttons by allowed (4)
├── components/ActivitiesSection.jsx, MoveToMenu.jsx   # the same (4)
├── pages/AccessOverviewPage.jsx, App.jsx     # new page and route (6)
├── all forms, components/DuplicateWarning.jsx         # locked while saving, focus after the render (7)
└── styles.css                                # (1, 6)

specs/001 to 004, 009                         # dated notes, in the phase that makes them true (research §11)
REVIEW.md                                     # (polish)
```

**Structure Decision**: the layout of 002–009. The helper and the user lock have their own small files because
several services use them.

### Build order

In the order of the user stories. Each phase ends with the full test suite and the checks named, and can be
committed by itself.

| # | Phase | Contains | Tests and my checks | Safe stop | For January 5 |
|---|---|---|---|---|---|
| 1 | **Roles and managers** (US1) | backup, migration, user rules, the user lock, 54, Users page and form, menu, setup command, old tests to the new rule | `test_user_roles`, `test_user_concurrency`; M1 | yes: every active user still has all rights on records | needed |
| 2 | **Who sees and does what** (US2, US3), backend. (a) the table, `can`, `visible_records`, `allowed`; (b) the helper with the fresh owner, 404 and 403 before waiting, `409 try_again` for all saves of records. **Not yet the new owner**: the choice of owners (21) and the check in `owners.py` keep the old rule (every active user) | research §2, §3 (without the new owner), §4 (pairs), §5 | `test_role_matrix`, first part of `test_hidden_no_wait` with 14 against 18 and 27; M2 | after (b): safe and correct, but screens still show buttons that are refused | needed |
| 3 | **The new owner** (US4), backend and `OwnerSelect`. Only here `visible_records(user, "user", ...)` changes | §3 (the new owner), §7 | `test_new_owner`; M3 | as phase 2 | needed |
| 4 | **Screens** (US5) | §8: buttons, no-permission page, "Account not available", the questions stay open after `try_again` | `test_allowed`; M4 | **yes, first point at which 005 may be merged** *(after the final phase)* | needed |
| 5 | **Convert and duplicates** (US6) | CEO as owner; the rest is mostly tests | `test_role_convert`; M5 | yes | needed: small, and a mistake here would show hidden records |
| 6 | **"Who can do what"** (US7) | 55 and the page | `test_who_can_do_what`; M6 | yes | useful for the demo; could be cut **second** |
| 7 | **Safe answers** (US8), the rest | too large ids, locked forms, password text, waiting tests for all endpoints | `test_hidden_no_wait`, `test_unsaveable_text`; M7 | yes | tests needed; the locked forms could be cut **third** |
| 8 | **Licenses** (US9) | §12 | `test_licenses`; M8 | yes | cut **first**, without changing anything else |
| – | **Final phase** (not a story) | `REVIEW.md`, both report-only reviews, fixes, full suite, M9, `/speckit-converge` | all | done, then merge | needed, never skipped |

- **Phases 2, 3 and 4 are never merged without each other.** They stay on the branch until phase 4 and the final
  phase are done.
- *(2026-12-28, developer:)* **Between phase 2 and phase 3 the owner rule is still the old one**: 21 offers every
  active user, and `owners.py` accepts every active user, also from a Sales Rep who may edit the record. `visible_records(user,
  "user", ...)` changes only in phase 3, together with 21, `owners.py` and `OwnerSelect`, so the choice and the check
  never differ. This is one more reason why phases 2 to 4 are merged only together.
- Cutting a phase needs the developer's decision and a dated note in the spec.
- The helper is built in phase 2, although it belongs to User Story 8 (research §10).

## Largest risks

1. **A hidden record is visible somewhere.** Against it: one table; the comparison of `can` and `visible_records`; the
   full matrix with direct requests for each role; the security review.
2. **Many old tests change at once** (phase 1), and a real mistake could hide among them. Against it: one rule for all;
   the new default first, with the full suite, before any right changes; no changed expectation without a reason.
3. **Locks**: a wrong snapshot only shows with two users at once. Against it: the tests of research §3 and §4 with
   older snapshots, and `409 try_again`. Some pairs of saves lock in opposite directions (research §4, "What can still
   happen"); this is accepted and tested.
4. **The migration** changes the login table. Against it: the backup, and nothing lost before the last step.
5. **A forgotten button.** Against it: the table in research §8 and M4 as each role.

## Open questions

- **Q1, SC-012**: closed *(2026-12-28, developer: approved)*. Old tests may also change for the new text of a refused
  owner (FR-023) and the new fields in the answers (FR-017, FR-024, FR-027). No expected result may become less strict.

Two from the checklist (2026-12-28), each with my recommendation:

- **Q2, the chosen Account of a Contact or Opportunity** (16, 18, 24, 27; checklist CHK017). The server checks that the
  user may see it, but with a normal read. If the Account gets another owner in the same moment, the save can still link
  to it, although it has just become hidden. Recommendation: **accept it**. The result is the same as when the save comes
  one moment earlier, which the spec already allows ("Account not available"), and the user learns nothing new. The other
  way, to lock the Account, adds one more lock to each of these saves.
- **Q3, waiting for hidden records** (FR-036; checklist CHK005). FR-036 accepts that deleting an Account or Opportunity can
  wait for a hidden linked **Contact or Lead**. Two cases are missing: deleting a **Contact** (19) can wait for a hidden
  converted Lead that links to it, and deleting an **Account** (14) can wait for a hidden Opportunity that is just being
  moved to or from it. Recommendation: **accept both** and add them to FR-036. The reason is the same: the database
  clears or checks the links itself, and the wait shows only that something is linked.

## Complexity Tracking

| Exception | Why needed | Simpler choice rejected because |
|---|---|---|
| A table `app_locks` that only holds a lock (principle IV) | FR-012 and FR-044 compare several users, so one lock for all user changes is needed | a named MySQL lock must be freed by hand on every way out; locking all users makes every new record wait (research §4) |
