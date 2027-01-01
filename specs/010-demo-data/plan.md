# Implementation Plan: Demo Data and a Full Check of the App

**Branch**: `010-demo-data` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

## Summary

- **Command 1**, `uv run python -m demo.fill`: checks that it works on `tecnos_crm_demo` on this PC, asks its questions, brings the tables up to
  date, and replaces all data in one transaction. With `--users-only` it makes only the eight users.
- **Command 2**, `uv run python -m demo.run`: starts the normal app with the demo database and its own signing key, at the normal address.
- **One shared module** holds the safety check and the choice of the database, so the rule exists once.
- **The data** is fixed in [data-model.md](./data-model.md): 20 Accounts, 30 Contacts, 40 Opportunities, 20 Leads, 118 Activities.
- **One option** in `frontend/src/api.js`: `cache: 'no-store'`.

Reasons and rejected choices: [research.md](./research.md). Calls and messages: [contracts/commands.md](./contracts/commands.md).

## Technical Context

**Language/Version**: Python 3.13 (uv); plain JavaScript

**Primary Dependencies**: unchanged (SQLAlchemy, Alembic, uvicorn); **no new package**

**Storage**: MySQL, the existing empty database `tecnos_crm_demo`; **no migration, no new setting**

**Testing**: pytest, two new files, on the test database; TC-01 to TC-08 by hand ([quickstart.md](./quickstart.md))

**Target Platform**: the developer's PC, Windows 11, PowerShell 5.1

**Project Type**: two commands for the existing web application

**Performance Goals**: from the command to the login in under 2 minutes (SC-001); the new tests in under 1 minute

**Constraints**: no old test changes; the normal start command and the settings file stay as they are

**Scale/Scope**: 228 records and 8 users, 2 commands, 1 line in the frontend

## Constitution Check

*GATE: checked before the research and again after the design.*

| Principle | How this plan complies | Result |
|---|---|---|
| I. Always working, in slices | The app itself changes by one line. Merged once, after Converged. | Pass |
| II. Spec first | Spec clarified (D1 to D19). No code before tasks.md is reviewed. | Pass |
| III. Security by default | Password only as a bcrypt hash; SQLAlchemy only; no endpoint; secrets stay in the settings file and are never printed. | Pass |
| III, central permission layer | **Accepted case (D16)**: the command has no logged-in user and writes directly, as the setup command of 001. It asks `permissions.py` for the owner of every record and stops before the commit when the answer is no. It works only on the demo database, and it is no endpoint. | Pass, accepted by the developer |
| IV. Keep it simple | No package, no setting, no migration. | Pass |
| V. Tested against the spec | Every scenario has a test or a check (Coverage). | Pass |
| VI. Original product | Invented names, searched once on the web (D18). | Pass |
| Technical constraints | One command per line. The address and the key come from the settings; only the name of the database changes. | Pass |
| Workflow | `/speckit-clarify` done. **`/speckit-checklist` is skipped**: small feature, optional by the constitution. `/speckit-analyze` is run. | Pass |

**After the design**: still Pass.

## Project Structure

### Documentation (this feature)

```text
specs/010-demo-data/
├── spec.md, plan.md, research.md, quickstart.md
├── data-model.md            # the demo data
├── contracts/commands.md    # the two commands
└── tasks.md                 # /speckit-tasks
```

### Source Code (repository root)

(n) = phase.

```text
backend/
├── demo/                        # new; next to app/, not inside it (research R1)
│   ├── __init__.py              # (1)
│   ├── target.py                # the safety check, the address, the signing key; for both commands (1)
│   ├── records.py               # the values of data-model.md, sections 2 to 8 (1)
│   ├── notes.py                 # the Japanese texts of the Activities (1)
│   ├── build.py                 # the day rules; remove, add and check in a given session (1)
│   ├── fill.py                  # command 1 (1)
│   └── run.py                   # command 2 (2)
└── tests/
    ├── test_demo_target.py      # new: the refusals, the key (1); the check before the start (2)
    └── test_demo_data.py        # new: the data on three days (1)

frontend/src/api.js              # cache: 'no-store' (2)
README.md                        # both commands (2)
```

**Structure Decision**: a folder of its own. `backend/app` stays as it is: `tests/test_texts.py` demands Japanese for every sentence in it, and
these messages are read only in the terminal. The commands import from `app`, never the other way round.

## Main functions

| Where | Function | Does |
|---|---|---|
| target.py | `demo_values(settings)` | the address and the key for the demo app, or `Refused`; changes nothing |
| | `use_demo_database()` | `load_settings()`, `demo_values`, then both values into the environment; called first by both commands |
| | `check_connection(db)` | `SELECT DATABASE()` is exactly `tecnos_crm_demo`, or `Refused` |
| build.py | `remove_all(db)` | data-model.md, section 11 |
| | `add_all(db, now, password_hash, users_only=False)` | adds the records, asks about the rights, checks, returns the numbers. No commit |
| fill.py | `replace_all(db, …)` | `remove_all` + `add_all` + commit; on any error rollback. The test uses it too |

## Phases

| # | Phase | Contains | Ends with |
|---|---|---|---|
| 1 | **Fill the database** (US1, US4) | the web search of D18 first; the safety check, the records, the notes, command 1, both test files | the new tests pass; the developer runs `--users-only` once and then the full command |
| 2 | **The demo app** (US2, US5) | command 2 with its check, `no-store`, README | the new tests pass, `npm test`, build; the developer changes once from the normal to the demo app and back |
| 3 | **The full check** (US3) | TC-01 to TC-08 by the developer, two reviews, fixes, the full suite once, documents, `/speckit-converge` | Converged, ready to merge |

Documents of phase 3: the closed points in `PROJECT_CONTEXT.md` (also 003, 004, 007, 013), `PROJECT_HISTORY.md`, and the results of TC-01 to TC-08.

## Tests

No test opens the demo database: the tests call `demo_values`, `check_connection` and `replace_all`, never `use_demo_database`.

| File | Tests |
|---|---|
| `test_demo_target.py` | refused: another host, a host inside the options of the address, `tecnos_crm_demo` as normal or as test database, also in other upper and lower case. Right: a password with `@ / : % #` is the same afterwards, only the name differs. The key: at least 32 characters, different from the normal one, the same each time; a token of one key is refused with the other (both ways). `check_connection` refuses the test database. No message contains the password. Not "yes", two different passwords, a too short password: nothing changes. A database without tables: no question about removing. The first session is closed before the migrations and before the start of the app (research R5) |
| `test_demo_data.py` | the three days 2027-01-15 10:00, 2027-03-01 **00:05** and 2026-12-31 10:00 (Japan): numbers, owners, each row of data-model.md section 9, the chart of section 10 through `get_expected_revenue`, no time in the future, the order of times (FR-021), one record for each Activity. Once: the field rules (research R8), the match of L11 through `duplicates.py`, no other match, users only. A second run gives the same records, and `app_locks` keeps its row. An owner who is the CEO, or an error in the middle: the old data is still there |

## Coverage

| Scenario | Checked by |
|---|---|
| US1-1, 3, 7, 8 | `test_demo_data.py`; the numbers on the screen and the typed password: first run by hand |
| US1-2, 4, 5 | `test_demo_target.py` |
| US1-6, 9 | `test_demo_data.py` |
| US2-1, 2, 3 | TC-01, and the key in `test_demo_target.py` |
| US2-4 | `test_demo_target.py`: no tables, an old version of the tables, no users (with a stand-in for the answers of the database) |
| US3 | TC-01 to TC-08 |
| US4-1, 3 | `test_demo_data.py` |
| US4-2 | TC-01, step 2 |
| US5-1 | TC-08 |

## Complexity Tracking

No violation. The accepted case of principle III is in the Constitution Check.
