# Research: Demo Data

Each point: the decision, why, and what was rejected.

## R1. The code is in `backend/demo/`, not in `backend/app/`

**Why**: `tests/test_texts.py` reads every file of `backend/app` and demands Japanese in `ja.json` for each sentence. The messages of the commands are
read only in the terminal. Inside `app` this old test would have to change, which the spec forbids (SC-007). It also keeps the demo data out of the app.
**Rejected**: `app/demo/` with new exceptions in `test_texts.py`; Japanese for terminal messages.

## R2. The address of the demo database

**Decision**: `make_url(normal address).set(database="tecnos_crm_demo")`, then `render_as_string(hide_password=False)` for the environment. SQLAlchemy
writes special characters of the password in the right form again. `str(url)` would put `***` in place of the password.

The command refuses when:

1. the host is not `localhost`, `127.0.0.1`, `::1` or empty (= localhost);
2. the options after `?` contain anything except `charset`. PyMySQL lets an option such as `?host=` or `?unix_socket=` win over the address, so
   the host alone would prove nothing;
3. the normal or the test address names `tecnos_crm_demo`, in any upper and lower case, on any host (FR-003; stricter than needed, and simpler);
4. an open connection does not report exactly `tecnos_crm_demo` (`SELECT DATABASE()`): before the migrations, and again in the transaction before the `DELETE`.

**Rejected**: cutting text; a new setting; importing `tests/db_guard.py` (only the idea of its list of hosts is used).

## R3. Before anything reads the settings

**Decision**: `use_demo_database()` is the first call of both commands. It calls `load_settings()`, which is **not** cached and gives the same message as
today for a missing or wrong `JWT_SECRET`. Then it writes `DATABASE_URL` and `JWT_SECRET` into the environment, which wins over the settings file. Only
after that `get_settings`, `get_engine`, Alembic or `app.main` are used. `app.main` reads the settings when it is imported, so `run.py` imports it
inside the function. All other values (AI key, limits) stay as in the settings file.

## R4. The signing key

**Decision**: `hmac.new(normal key, b"tecnos-crm-demo", sha256).hexdigest()`: 64 characters, so it passes the check of the length. It is never printed and
never stored. A token of the other app has a wrong signature, so the answer is 401 `not_authenticated` and the login page appears (D12).
**Rejected**: a new setting; a random key for each start (every restart would log everybody out).

After a new run the old login in the demo app is not valid either: the users get new ids, because MySQL 8 goes on counting after a `DELETE`.

## R5. Migrations

**Decision**: `alembic.command.upgrade(Config("alembic.ini" in backend, as a full path), "head")`, with `alembic.ini` and `env.py` as they are. `env.py` reads
`get_settings()`, so it gets the demo address.

**No open session**: `env.py` makes its own second connection. A session that has read a table and is still in its transaction holds a metadata lock on
it, and an `ALTER TABLE` would wait for it: the command would wait for itself. So the session that checks the name and counts is **closed before the
questions**. The transaction of R6 uses a new session. Command 2 also closes the session of its checks before it starts the app, because
`demo.fill` may run while the demo app is open.

**The first run**: the empty database has no tables yet. A table that does not exist counts as 0; it is not an error.

**Messages**: `env.py` calls `fileConfig`, which sets up the root logger again and switches off loggers that exist already. Our messages use
`print`, so they are not touched. The lines `INFO [alembic…]` stay; they show that something happens. Command 2 never runs `env.py`, so the log of uvicorn
is not touched either.

Command 2 only **compares** the version: `MigrationContext.get_current_revision()` with the head of `ScriptDirectory`. Another version or no table: it does not start.

## R6. One transaction

**Decision**: check and count, close this session (R5) → questions → migrations → a **new session** with one transaction: the check of the name, `DELETE`,
insert, the checks, commit. MySQL saves table changes at once, so they come first. No `TRUNCATE`. Any error: rollback, a short message, exit code 1.

- The records are sent to the database kind by kind (`flush`), because the next kind needs the ids. "Saved" means the commit. The question about the
  rights comes before the flush of each record, and all checks come before the commit.
- A wait for a **row lock** ends after 50 seconds at most (`innodb_lock_wait_timeout`, MySQL 1205). This is not true for the **metadata locks** of
  the migrations: they use `lock_wait_timeout`, by default one year in MySQL 8.0. So no session of ours may be open then (R5). A deadlock (1213), a broken connection: the same short message with the number of the error.
- If the connection breaks exactly during the commit, nobody can know if it was saved. It is still all or nothing; the message says to run it again.
- An error of the database is never printed as it is, because it can contain the name of the user and the computer.

## R7. Times

**Decision**: the command reads `clock.utcnow()` **once** and gives it to `build.py`, which works out today with `clock.JST_OFFSET`. The prompt said
`clock.today_jst()` once; two calls of the clock could be on two sides of midnight, so there is only one.

Every time is `min(day + hour, now)`. This never changes an order, so all rules of FR-021 hold also at 00:05. `created_at` and `updated_at` are given for
every record, also for users, and nothing is updated after the insert. So the quiet days are right.

The rules (E) and (S) of data-model.md keep "this month" right on the first and on the last day. As a result, **the chart has the same sums on every day**.

A Won deal closed in the last 30 days is always one of **this month**. A fixed "today − 10" would be in this month on some days only, and the chart would change.

## R8. Rights and field rules

- **Rights**: `may_own_new(owner, [kind])` for Leads, Accounts, Contacts and Opportunities; `can(user, "create", "activity", record)` for the user who
  logged the Activity. That is the owner, or the Sales Manager of the owner. No: `Refused` with the number of the record, for example "O12".
- **Field rules**: the test gives each saved record to `UserCreate`, `AccountCreate`, `ContactCreate`, `LeadCreate`, `OpportunityCreate` and `ActivityCreate`,
  with the dates as text, and compares the values that come back with the saved ones. So the data is right, and it is in the form in which the app would save it.
  For what the create forms do not know, it uses the other existing rules: `OpportunityLost` and `is_lost_reason`, `LeadNotAFit` and `is_not_a_fit_reason`,
  `_check_next_action` of `activity_service.py`. No rule is copied. The clock of the test stands on the day of the run, because `activity_date` asks it.
- **The command itself** checks in each run only: rights, exactly one record for each Activity, no time after `now`, and that each amount and closed date of a Won deal is there.

## R9. How the data was checked for this plan

A small calculation outside the project, without a database: the chart for every day from 2026-12-01 to 2028-03-31 (487 days), once with its own
code and once with `_calculate` of 007: both gave the same sums. Also the field rules of Accounts, Contacts, Leads and Opportunities, double names and
emails, matches, the order of the days, quiet days. The Japanese notes do not exist yet; the tests check them.

## R10. The demo app and the port

**Decision**: `uvicorn.run(app, host="127.0.0.1", port=8000)` without `--reload`, as `tests/manual_ai.py`. So there is no second process that would need the
environment. When the port is in use, uvicorn writes the error and ends; the first app keeps running. This was read in the code of uvicorn, not tried: the
quickstart has a short step for it. The frontend does not change: it always asks port 8000.

## R11. `no-store`

**Decision**: `cache: 'no-store'` in the one `fetch` of `api.js`. The browser then neither reads nor keeps a copy (FR-027).
**Rejected**: a header from the server for every answer (more code, and tests for it).
