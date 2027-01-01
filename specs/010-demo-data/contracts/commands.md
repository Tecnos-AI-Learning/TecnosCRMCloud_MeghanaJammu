# Contract: the Two Commands

Both are started in the folder `backend`. All messages are English. None contains a password, a key or an address of a database.

| Exit code | Meaning |
|---|---|
| 0 | done (command 2: stopped with Ctrl+C) |
| 1 | refused, not confirmed or failed |
| 2 | an unknown option (Python's own message) |
| 3 or 1 | command 2: the port is in use (from uvicorn) |

Normal lines go to the screen, refusals and failures to the error output.

## 1. Fill the database

```powershell
uv run python -m demo.fill
uv run python -m demo.fill --users-only
```

There is no option for the password, the address or "yes".

**Steps**

| # | Step | If it fails |
|---|---|---|
| 1 | Read the settings, check the address (research R2), choose the demo database | F1, F2 |
| 2 | Connect, check the name that the connection reports, count the users and records (a table that does not exist yet counts as 0), **close this session** (research R5) | F2, F3 |
| 3 | Only when there is at least one: question Q1 | F4 |
| 4 | Questions Q2 and Q3, check the password | F5 |
| 5 | Migrations, while no session of the command is open | F6 |
| 6 | A new session, one transaction: check the name again, remove, add, check, commit | F2, F7, F8 |
| 7 | Show the result | – |

Nothing is changed before step 5. The data is not changed before step 6.

**Questions**

- **Q1**: `The demo database has 8 users and 228 records. All of them will be removed. Type yes to continue: `
  Only exactly `yes` continues; `Yes`, `y` and an empty answer do not.
- **Q2**: `Password for all demo users: ` and **Q3**: `Password again: `. What is typed is not shown.

**Result**

```text
Demo database filled (tecnos_crm_demo), today is 2027-01-05.
  Users           8
  Accounts       20
  Contacts       30
  Opportunities  40
  Leads          20
  Activities    118
  aiko@example.com   Administrator
  sato@example.com   CEO
  ...
Start the demo app with: uv run python -m demo.run
Everybody must log in again.
```

With `--users-only` the other numbers are 0.

**Messages of a failure**

| No. | Message |
|---|---|
| F1 | `The demo command cannot start: <the message of the settings, as today>` |
| F2 | `Refused: this command works only on the database tecnos_crm_demo on this PC. <reason> Nothing was changed.` Reasons: `The address names another computer.` / `The address has options that are not allowed.` / `The settings use this database as the normal or the test database.` / `The open connection is to another database.` / `The address is not valid.` |
| F3 | `The database could not be reached (MySQL error 2003). Is the MySQL server running? Nothing was changed.` |
| F4 | `Not confirmed. Nothing was changed.` |
| F5 | `The two passwords do not match. Nothing was changed.` or the message of the password rule of 001 |
| F6 | `The tables could not be brought up to date (MySQL error <number>). The data was not changed.` Without a number when the error is not from MySQL |
| F7 | `The demo data could not be saved (MySQL error <number>). The old data is still there. Please run the command again.` |
| F8 | `The demo data is not right: <record>, <reason>. The old data is still there.` For example `O12, this user may not own it`. Only after a change of the code |
| F9 | Ctrl+C: `Stopped. The old data is still there.` |

## 2. Start the demo app

```powershell
uv run python -m demo.run
```

| # | Step | If it fails |
|---|---|---|
| 1 | as steps 1 and 2 above | F1, F2, F3 |
| 2 | The tables have the newest version, and there is at least one user. Then **close the session** (research R5) | G1 |
| 3 | Show the line below, start the app at `127.0.0.1:8000`, without `--reload` | uvicorn's own message |

```text
DEMO DATABASE (tecnos_crm_demo): invented data. Your normal data is not used. Stop with Ctrl+C.
```

- **G1**: `The demo database is not ready. Fill it first: uv run python -m demo.fill`

Command 2 changes nothing in the database by itself. The normal start command stays `uv run uvicorn app.main:app --reload`.

## 3. Inside

```text
demo_values(settings) -> DemoValues(database_url, jwt_secret)      raises Refused
use_demo_database() -> None                                       raises ConfigError, Refused
check_connection(db) -> None                                      raises Refused
remove_all(db) -> None                                            no commit
add_all(db, now, password_hash, users_only=False) -> dict         no commit; raises Refused (F8)
replace_all(db, now, password_hash, users_only=False) -> dict     commit, or rollback and the same error again
```

`replace_all` does not check the name of the database, so the tests can use it with the test database. `fill.py` calls `check_connection` with the same
session (the new one of step 6) directly before it.
