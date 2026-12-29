# Research: Roles and Access (005)

Decisions, why, and what was rejected. Everything not listed here is reused from 001–004 and 009
unchanged: error format, `get_current_user`, field rules, the locked fresh read (003 §9), Convert
(004 §4, §5), the Activity rules (009 §2), screen sizes and company style.

**Not tried yet**: nothing here was run against MySQL during planning. What this file says about
snapshots and locks follows the MySQL documentation and the behaviour already tested in 003, 004 and
009. The tests named in each section prove it before the phase is finished.

## 1. Database: `role` and `manager_id`

- **Decision**: migration `0007` ([data-model.md](./data-model.md)). `users.user_type` is replaced by
  `users.role` (VARCHAR(20), not null) and `users.manager_id` (nullable, foreign key to `users.id`).
- **The role is stored as its text**: "Sales Rep", "Sales Manager", "CEO", "Administrator", as the
  stages and industries (003 §3). So the screens need no second list of names. The old values `admin`
  and `standard` are not among them, so they are refused (US1-10).
- **Existing data** (FR-009): `admin` → Administrator. Everything else → Sales Rep, without a manager.
  An unexpected old value would so get the fewest rights, never the most.
- **MySQL saves every table change at once**, so a migration that stops in the middle is not undone. The
  steps are therefore in an order in which nothing is lost before the last one:
  1. create `app_locks` and its one row (§4);
  2. add `role` (null allowed) and `manager_id` with its index and foreign key;
  3. fill `role` from `user_type`;
  4. make `role` not null;
  5. drop `user_type`.
- **If it stops in the middle**: restore the backup and run it again. The backup is a fixed step of the
  [quickstart](./quickstart.md#1-back-up-the-development-database-first), also for the case that the
  migration works but something else is wrong. The backend is stopped during the migration.
- **Downgrade**: adds `user_type`, fills it (Administrator → `admin`, all others → `standard`), then drops
  the new columns and `app_locks`. **It loses for good**: who was Sales Manager, CEO or Sales Rep, and
  every manager. With the code of 009, a former CEO can change records again. It is meant for the
  development database only.
- **The foreign key has no ON DELETE action**, because users are never deleted. One effect on the tests:
  the `db` fixture empties all tables, and MySQL refuses to delete a manager before the Sales Reps. The
  fixture first sets every `manager_id` to null.
- **Rejected**: short codes such as `sales_rep` plus a list of labels (two lists); a MySQL ENUM (003 §3);
  a `roles` table (the roles are fixed, FR-001); steps that skip what already exists (more code in a file
  that runs once, and hard to test); keeping `user_type` as well (two truths).

## 2. One source of the rules

- **Decision**: one table in `permissions.py`. For each role, kind of record and action it holds a
  **reach**: `NONE`, `OWN`, `TEAM` (own and team) or `ALL`.

  | Action | Kinds | Sales Rep | Sales Manager | CEO | Administrator |
  |---|---|---|---|---|---|
  | `read` | all four | OWN | TEAM | ALL | ALL |
  | `create` | all four | allowed | allowed | NONE | allowed |
  | `edit` | all four | OWN | TEAM | NONE | ALL |
  | `delete` | Lead, Contact | OWN | TEAM | NONE | ALL |
  | `delete` | Account, Opportunity | **NONE** | TEAM | NONE | ALL |
  | `change_owner` (new) | all four | NONE | TEAM | NONE | ALL |

  `create` asks only "NONE or not", because a new record always belongs to its creator.
- **Everything reads this table**:
  - `can(user, action, kind, record)`: the reach, then the owner of the record;
  - `visible_records(user, kind, query)`: the reach of `read`, as an SQL condition;
  - `allowed(user, kind, record)`: the yes / no values for the screens (§6), made only with `can`;
  - `rights_overview()`: the page "Who can do what", made from the table (US7-5, SC-011).
- **The rows of an Activity on that page** *(2026-12-28, developer)*. An Activity has no line in the table above
  and **no "change owner"**, because its rights come from its Account or Opportunity (009 §2). The page shows
  four rows, worked out from the rights of the record, not written in a second table:

  | Row | From the record's | Sales Rep | Sales Manager | CEO | Administrator |
  |---|---|---|---|---|---|
  | See | `read` | On own records | On own and team records | On all records | On all records |
  | Log | `edit` | On own records | On own and team records | No | On all records |
  | Done and Not done | `edit` | On own records | On own and team records | No | On all records |
  | Delete | `edit` | On own records | On own and team records | No | On all records |

  Today `read` and `edit` are the same for an Account and an Opportunity. A test checks this, so one row is
  right for both; if they ever differ, the test fails and the page needs two rows.
- **No user, or an inactive one, may do and see nothing**, whatever the role says, as today. Inactive counts
  only for the user who asks; an inactive **owner** changes nothing about who sees the record.
  *(2026-12-28, checklist)*
- **How `can` knows the owner's role and manager**: from `record.owner`, which every record already has.
  No database parameter is needed.
  - OWN: `record.owner_id` is the user.
  - TEAM: OWN, or the owner is a Sales Rep whose `manager_id` is the user. Active or not does not count
    (FR-013).
  - In SQL the same: `owner_id = me OR owner_id IN (users with role Sales Rep and manager_id = me)`.
  - Without a record, `can` answers "with any record at all?" (lists, "New ...").
- **They can never disagree** (FR-016). A test compares `can(read)` with `visible_records` for every
  role (also an inactive user), every kind and every kind of owner: the user themselves; an active and an
  inactive member of the team; a Sales Rep of another team; one without a manager; the user's own Sales
  Manager; another Sales Manager; a CEO; an Administrator. The same for Activities, on Accounts and on
  Opportunities, logged by someone else.
- **Activities keep 009's rule**: `_can_activity` and the Activity part of `visible_records` do not change.
- **Owners are a separate question.** Three things must not be mixed:
  - *who sees which records*: the table above;
  - *who may be chosen as a new owner*: `visible_records(user, "user", query)`. This is the only meaning of
    the kind `"user"` from now on, as its only two callers already use it. Rule: the user themselves, plus
    the users within the reach of `change_owner`, and of these only **active users who are not a CEO**. So
    a Sales Rep gets only themselves, a CEO nobody (FR-021 to FR-023). *(2026-12-28, developer:)* the rule is
    written only as conditions on the columns of the `users` row itself, never with a subquery (§3). It
    changes in phase 3; until then `"user"` keeps the old rule. *(2026-12-28, build phase 3, developer:)* done;
    `"user"` is now a kind only of `visible_records`, and `can(..., "user")` is a `ValueError`: nothing called it;
  - *names* of owners, of people who logged an Activity or converted a Lead: never filtered (FR-019). They
    come with the record and never go through `visible_records`.
- **An unknown kind is now a programming mistake** (`ValueError`) in `can` and `visible_records`. Until now
  it was silently allowed.
- `can_manage_users` stays: active and Administrator. `test_permissions.py` stays the test of this file.
- **Rejected**: `can` with a database session (all callers and the test fixtures would change); reading the
  rule for one record through `visible_records` (one query for each row); a new function for the owner
  choice (clearer name, but the `spy` and `hide` fixtures and four test files would change for it); a class
  for each role (more code than a table).

## 3. Fresh data after a lock

- **The problem.** The login check reads the user first. This fixes the transaction's snapshot (003 §9).
  A locked read of a record gets the latest row of **that** table, but:
  - `record.owner` may already be in the session, with an old role or manager;
  - the subquery on `users` inside `visible_records` is not a locking read, so it still sees the old
    snapshot, also in a `FOR UPDATE` statement.
- **Decision**: after the record is locked, its owner is read again: `SELECT users ... FOR SHARE` with
  `populate_existing`, and set as `record.owner`. Then **both** questions are asked again in Python:
  `can(read)` (else 404), then `require(action)` (else 403).

  | Value used after the lock | Where it comes from | Fresh? |
  |---|---|---|
  | the record, also `owner_id` | locked read, `populate_existing` | yes |
  | role, manager, status of the **present** owner | `FOR SHARE`, `populate_existing` | yes, and it cannot change before the commit |
  | role, manager, status of the **new** owner | the same kind of read, through `visible_records("user")`, whose conditions are on the locked row itself (below) | yes, same |
  | the **chosen Account** of 16, 18, 24 and 27 | a normal read through `visible_records("account")`, as today; the foreign key checks at the save that it still exists | **only that it exists**. Whether it is still visible comes from the snapshot. **Accepted** *(2026-12-28, developer, Q2)*: the save may link to an Account that became hidden in the same moment (spec Edge Cases, "Links between records with different owners") |
  | the role of the user who acts | the login check of this request | as at the start of the request; accepted by the spec (Edge Cases: "may still finish with the old role") |

  When the user who acts is also the owner, their role is refreshed too. This is only stricter.
- **The rule for the new owner** *(2026-12-28, developer)*. `visible_records(user, "user", ...)` adds only
  conditions on the `users` row that is read:

  | Who asks | Conditions on the row |
  |---|---|
  | Sales Rep | `id = me` and `is_active` and `role <> 'CEO'` |
  | Sales Manager | (`id = me` or (`role = 'Sales Rep'` and `manager_id = me`)) and `is_active` and `role <> 'CEO'` |
  | Administrator | `is_active` and `role <> 'CEO'` |
  | CEO, inactive, nobody | none (no row) |

  `me` is the id from the login check, a plain number. **Never a subquery on `users`** such as `id IN (SELECT
  ...)`: the locked read would then take the row fresh but answer the subquery from the old snapshot, and a user
  who has just left the team would still be accepted.
- **The locked read still goes through `visible_records`.** The rule "every read" stays without an
  exception, and `hide` works in the tests. The old snapshot can only hide too much for one moment: the
  user gets 404 and the next try works.
- **A changed owner in one request**, in this order:
  1. the **present** owner decides the right to see and to edit (404, 403);
  2. `owner_id` not sent, or equal to the locked record's owner: not changed, nothing is checked (FR-024);
  3. otherwise `require(change_owner)`: 403 for a Sales Rep, whoever was sent (FR-020). This comes before the
     state rules (409) and field rules (422), as US3-8 says;
  4. the **new** owner is read through `visible_records("user")`, twice with the same conditions: first
     without a lock, then `FOR SHARE` and fresh. Not found in either: 422 "Choose an owner from the list."
     *(2026-12-28, checklist:)* the first read is there because a locked read by id waits for the row even when
     the conditions then refuse it. Someone could so notice that a user outside the choice exists (FR-023).
     The locked read decides. As above, the old snapshot can only refuse too much for one moment.
- **The answer is built after the flush and before the commit**, as in 009 §3. Today 13, 18, 27, 29 to 32,
  38, 40 and 41 read the record again after the commit. In that moment someone else may have deleted it (500)
  or hidden it. *(2026-12-28, checklist:)* the same is true for the creates 11, 16, 24 and 36 and for Convert
  (44), so they change in the same way.
  - *(2026-12-28, accepted by the developer:)* the name of an Account in an answer (of a Contact, an Opportunity)
    can be a moment old when someone renames the Account during the save. Nothing wrong is saved, and the next
    read shows the new name.
- **Tests**: with a session whose snapshot is older (as 003 §9), for an edit and a delete of each kind and
  for one Activity change: the record gets another owner; the owner changes team; the owner becomes CEO. Each
  gives 404 and nothing is saved.
- **Tests for the new owner** *(2026-12-28, developer)*, phase 3, also with an **older snapshot**: the session of
  the request has already read the users; then a second session deactivates the new owner, gives them another
  manager, or makes them CEO, and commits. For Mari and for Aiko (another manager only for Mari), for each
  of the four kinds: 422, and the owner is unchanged. In the old snapshot the user is still allowed, so the
  test fails when the rule is a subquery or the read is not locked. One more test: another session holds the
  row of a user outside the choice; the 422 comes in less than 1 second.
- **Rejected**: a normal read of the owner after the lock (old snapshot); ending the transaction before the
  lock (a second snapshot, but the owner could still change before the commit); the isolation level READ
  COMMITTED (changes every query of the app).

## 4. One lock for user changes

FR-012 and FR-044: two Administrators save at the same moment. The rules count or look at **other** users
(last Administrator, team, manager, seats), so locking only the changed user is not enough.

| Choice | Good | Bad |
|---|---|---|
| **A. One row in a small table `app_locks`** | belongs to the transaction, so commit and rollback free it; only user changes wait for it; the pattern exists (`attempt_limits`) | one very small table |
| B. MySQL's named lock (`GET_LOCK`) | no table | belongs to the connection, not to the transaction: it must be freed by hand after the commit, on every way out. A mistake leaves it on a pooled connection |
| C. Lock all `users` rows | no table | every new record needs a shared lock on its owner's row, so all creates of the app wait; several rows at once make deadlocks possible |
| D. Lock one fixed user, for example the first | no table | this user may own records. Convert can hold two users' rows, so a deadlock with a user change is possible |

- **Decision: A.** The table has one column, `name`, and one row, `user_changes`. It holds no data about
  users; the User itself gets only role and manager, as the spec says. The migration makes the row, and the
  code makes it again when it is missing (the tests empty all tables), with the same `INSERT ... ON DUPLICATE
  KEY UPDATE` and `SELECT ... FOR UPDATE` as `attempt_limits`.
- **Used by** create user (6) and edit user (8), always, also for a name only. One rule is easier than a list
  of cases. Set password (9) and My Password (4) change nothing that the rules look at, so they do not use it.
- **Steps of 6 and 8**:
  1. hash the starting password (6). This is the slow part;
  2. keep the acting user's id as a number, then `db.rollback()`. This ends the snapshot of the login check;
  3. take the lock row. **Another Administrator waits here, and holds nothing else**;
  4. the first normal read now gets a new snapshot, made after the lock. It contains everything the
     previous holder saved, because the lock is freed only by the commit. So plain counts are right;
  5. load the user, then all checks in the order of the spec;
  6. clear the old email's `login_attempts` row if needed, write the one `users` row, build the answer,
     commit.
- **A trap in step 2**: a rollback makes SQLAlchemy load the acting user again at the next use of any
  attribute. That would make the new snapshot **before** the lock. So nothing of the acting user may be
  used between step 2 and step 4 except the number. A test holds the lock in a second session, saves a change
  there, and checks that the waiting request sees it.
- *(2026-12-28, stop 1a, approved by the developer:)* **how the code does it.** It locks the row first with `SELECT ...
  FOR UPDATE`, and makes it only when it is missing, after a second rollback, because the `INSERT` also locks. The
  rollback of step 2 is inside `user_lock.py` (`start_user_change`), so 6 and 8 cannot forget it.
- **The acting user's own role is not checked again after the lock.** If two Administrators take each
  other's role away, the second must get "At least one active administrator must remain." (US1-14, 1-15).
  With a new check it would get "You do not have permission to do this." The spec accepts that a running
  request finishes with the old role.
- **Creating records**: a new record takes a shared lock on its owner's row. The row is locked by a user
  change only from its one UPDATE to the commit, never during the hashing or the waiting in step 3. So a
  create waits at most for this one short save. *(2026-12-28, checklist:)* one exception that exists since 001:
  My Password (4) makes the new hash while it holds the user's row (001 §18 (f) 1). Until then a create or an
  edit of that user's records waits, normally less than a second. Requests about hidden records do not
  wait, because they lock nothing (§5).

### The full lock order after 005

| # | Lock | Who takes it |
|---|---|---|
| 1 | `app_locks`, row `user_changes` | 6, 8 |
| 2 | `login_attempts` | login (2), 8 (new email), 9 |
| 3 | records: each action in its own order, see the next table *(corrected 2026-12-28, developer)* | the changes of records |
| 4 | `users`: records take **shared** locks (present owner, new owner, foreign keys); user changes one **exclusive** lock | nearly all |
| 5 | `password_change_attempts` | 4, 9 |

**The record locks of each action** *(2026-12-28, corrected: the first version said that all actions use the
order Lead → Account → Contact → Opportunity → Activity. This is true only for 44 and 47 to 50.)*

| Action | Order |
|---|---|
| 44 Convert | Lead → its owner → chosen Account (shared) → its owner → chosen Contact (shared) → its owner → the new rows |
| 47 to 50 Activity | its Account or Opportunity (shared) → the owner → the Activity |
| 13 edit Account | Account → present owner → new owner |
| 38 to 41 Lead | Lead → present owner → new owner (38). Never another record |
| 29 to 32 Opportunity | Opportunity → present owner. Never another record |
| **18 edit Contact, 27 edit Opportunity** | Contact or Opportunity → present owner → new owner → **when another Account is set: that Account (shared), by the foreign key, at the flush** |
| **14 delete Account** | **Account** → its owner → by the database, in its own order: its **Contacts**, the converted Leads that link to it, its Activities, and the check of its **Opportunities** |
| 19 delete Contact | Contact → its owner → by the database: the converted Leads that link to it |
| 28 delete Opportunity | Opportunity → its owner → by the database: the converted Leads that link to it, its Activities |
| 11, 16, 24, 36 create | the new row, which nobody else knows → by the foreign keys: the chosen Account (16, 24) and the creator, both shared |

- No transaction uses both 3 and any of 1, 2 or 5. **User changes never lock records.** So a user change and a
  record change can wait for each other only through `users`, and shared locks do not block each other.
- In a record change, the owner's row is locked right after its record (§5). Convert so takes Lead, its
  owner, Account, its owner, Contact, its owner. This differs from 004 §5, where the owner was last. It is
  safe for the same reason: whoever waits for a `users` row exclusively holds no record.
- When a Sales Rep gets a manager, the foreign key also takes a shared lock on the manager's row. Only one
  user change runs at a time, so two of them cannot cross.
- **What can still happen: two saves of records can go in opposite directions, and rings are possible, with
  two transactions or with more.** Accepted *(2026-12-28, developer)*: every action below has the safety net
  409 `try_again` (Convert: `convert_try_again`), and nothing is half saved, because each is one transaction.

  | Pair | Opposite directions? | Result |
  |---|---|---|
  | **14 and 18, 14 and 27**, when 18 or 27 sets another Account | **yes**: 14 has the Account and then needs Contacts and Opportunities; 18 and 27 have the Contact or Opportunity and then need the Account | normally one waits. The delete is first: 422 "Choose an Account from the list." The edit is first: the delete then sees the new state (a Contact loses its Account; an Opportunity refuses the delete). Otherwise 409 `try_again` |
  | **14 and 19** | **yes**, through a converted Lead that links to both, or the Contact itself | one waits, or 409 `try_again`. Possible today, without 005 |
  | **14 and 28** | **yes**, through a converted Lead that links to both | as 14 and 19 |
  | 14, 19 or 28 and 44 | yes, but they do not meet: the deletes need only **converted** Leads, and 44 refuses a converted Lead (409) before it locks an Account | one waits |
  | 18 and 44 | yes: 44 has the Account and needs the Contact, 18 has the Contact and needs the Account. Both take the Account shared, so two alone do not block each other | a ring only with a third save that waits for the same Account (13, 14) |
  | 47 to 50 and 14, 28 | no: both take the record first | one waits |
  | 13, 29 to 32, 38 to 41 and any other | no: after their own record they need only shared `users` rows | one waits |

  **How sure this is**: worked out by reading, not run. For 14 against 18 or 27 I found only a wait for exactly
  two saves, because 14 needs the Contacts that are already in its Account and 18 needs the Account the Contact
  goes to. A sure ring needs more, for example two such edits and two deletes in a circle. MySQL also locks
  parts of an index, which I did not work out. So the pair is treated as able to form a ring, and the test
  accepts both answers.
  *(2026-12-28, stop 2d, measured:)* **14 against 18 with the old Account is a real deadlock of two saves**, when
  the delete starts after 18 has locked the Contact and before 18 has written it. The delete holds the Contact's
  entry in the index on `account_id` and waits for the Contact; 18 then needs that entry. MySQL stopped 18 each
  time: 409 `try_again`, nothing half saved, and the delete was saved. In the other three pairs one side only waited.
- **Also possible: a ring through `users`** with three or more transactions. MySQL lets a new shared lock wait behind a
  waiting exclusive one. Example: a create holds the owner's row and waits for an Account; an Account delete
  holds the Account and waits for the owner's row behind an Administrator, who waits for the create. All
  three must meet on the same user and Account within milliseconds. Between one user change and one record
  change I found no ring.
- **Safety net**: every save answers MySQL 1213 and 1205 with the existing `409 try_again`, by putting the
  whole action into `try_again_on_lock_conflict`. New for 4, 6, 8, 9, 11, 13, 16, 18, 19, 24, 27, 29 to 32,
  36, 38 to 41. Already so: 14, 28, 47 to 50; Convert keeps `convert_try_again`. Nothing is saved then.
  What the user sees: §8, "A save that is refused with `try_again`" (FR-049).
- **Tests** (`at_once`, repeated): US1-15, US1-16, US9-6; an email change and a login; a create during a
  waiting user change is answered at once.
- **Tests of the pairs** *(2026-12-28, developer)*, `at_once`, repeated, in `test_hidden_no_wait.py`, phase 2:
  **14 against 18**, and **14 against 27**, each once with the delete of the **new** Account and once with the
  delete of the **old** one.
  - Allowed answers: 18 and 27: 200, 422 `account_id` or 409 `try_again`. 14: 204, 409 `try_again`, and against
    27 also 409 `account_has_opportunities`. **Never a 500**, and no thread hangs.
  - **Never half saved**: the edit sends another field too (the phone, the amount). Either all of the edit is
    saved or nothing. Afterwards no Contact and no Opportunity links to an Account that does not exist, and a
    refused delete has left the Account, its Contacts' links and its Activities.
- **Tests of the safety net** *(2026-12-28, checklist)*: for every endpoint that is new in the list above, 1213
  and 1205 are raised once, as in 009 §3: 409 `try_again`, nothing saved. Another number stays 500.

## 5. Hidden records without waiting

- **Decision**: one helper for all, `services/record_access.py`:
  1. **the id**: larger than MySQL's INT (2,147,483,647) or below 1 → 404 (FR-038);
  2. **read without a lock** through `visible_records` → 404;
  3. **`require(action)`** → 403. A CEO is refused here, without waiting (US8-3);
  4. **lock** the record, fresh, through `visible_records` → 404 when it is gone;
  5. **its owner**, fresh and shared (§3); then `can(read)` → 404 and `require(action)` → 403 again.

  Steps 1 to 3 are `find`, all five are `get_locked`. The lock is `FOR UPDATE`, or `FOR SHARE` for a record
  that is only used and not changed.
- **Who uses it**:

  | Endpoints | Lock |
  |---|---|
  | 13, 14 Account; 18, 19 Contact; 27, 28, 29–32 Opportunity; 38–41 Lead | `FOR UPDATE` |
  | 44 Convert: the Lead | `FOR UPDATE` |
  | 44 Convert: the chosen Account and Contact | `FOR SHARE`; not found is 422 as today, not 404 |
  | 47–50: the Account or Opportunity of the Activity | `FOR SHARE`, then the Activity `FOR UPDATE` as today |

- `lead_service.get_locked` and `opportunity_service.get_locked` keep their names and arguments and call the
  helper, because tests replace them. Accounts and Contacts get the same small function.
- **Convert**: the chosen Account and Contact are first read without a lock too. When one is hidden, it is not
  locked. The order of the answers stays 404, 403, 409, 422 (004): both are looked at only after the Lead's
  checks.
- **47 to 50**: the right is asked before the first lock and after it (FR-037). For 48 to 50 the Activity's
  link is read without a lock first, as today.
- **Too large ids** in `?account_id=` or in a body count as unknown: `[]`, or 422 "Choose an Account from the
  list." / "Choose an owner from the list."
  - *(2026-12-28, build phase 7)* The one check is `is_id` in `schemas/fields.py`. In Convert (44) a too large
    `account_id` or `contact_id` now goes to the service like every whole number, so it gets the same answer as an unknown
    one, also the error at the Contact. 24 and 27 still refuse it with the rules for one value (step 2 of "Order of
    checks", 003), so there it is 422 before a 403 or 404. That shows nothing about any record.
  - *(2026-12-29, developer)* **Accepted**: an id with more than 4300 digits in an address gets 422, not 404, because
    Python does not read such a long number. It shows nothing about any record and is never a server error.
- **Accepted (FR-036)** *(2026-12-28, developer, Q3: a general rule)*: a save or delete of a **visible** record can
  wait for someone else's save of a record that is linked to it, or is just being linked to it, also when that other
  record is hidden. The wait shows only that something is linked. Examples: 19 and a converted Lead; 14 and an
  Opportunity that is being moved (27); 13 while someone adds a Contact to the Account (16). A request about a hidden
  record itself never waits.
- **Tests**: another session holds the lock; the answer for a hidden record comes in less than 1 second
  (SC-009) and is the same as for an unknown id; the same request on a visible record does wait. The pattern
  is in `test_activity_concurrency.py`.
- **Rejected**: `NOWAIT` or `SKIP LOCKED` (other answers for a locked record, so it can be noticed); a copy of
  the steps in each service (five copies today would become nine).

## 6. Answers to the screens

- **Decision**: one part `allowed`, with yes / no values, made by `permissions.allowed` with `can`. The
  screens only read these values and have no role rules (FR-027, FR-047).

  | Object | `allowed` |
  |---|---|
  | Lead | `edit`, `delete`, `change_owner`, `convert` |
  | Account, Opportunity | `edit`, `delete`, `change_owner`, `log_activity` |
  | Contact | `edit`, `delete`, `change_owner` |
  | Activity | `edit` (Done, Not done), `delete` |
  | the logged-in user | `manage_users`, `create`: `{lead, account, contact, opportunity}` |

  `convert` is "edit the Lead **and** create an Account, a Contact and an Opportunity" (FR-002).
- **`allowed` is only about rights, never about the state.** The screen shows a button when the state
  (as today) **and** `allowed` say yes (US5-9).
- **Which answers change**: [contracts/api.md](./contracts/api.md#changed-objects). In short: the four full
  objects, the Opportunity summary (list and board, because cards can be dragged), each Activity (46, 47, 49,
  50), and the user of login (2) and `/me` (3). Not the Lead list: its rows have no buttons.
- **The user comes with every page change**, because `RequireLogin` asks `/me` each time. So a changed role
  reaches the menu with the next page.
- **Present owner inactive** (FR-024): `owner` gets `is_active` in the four full objects, the same object as
  in 009. Lists of matches, choices and `logged_by` stay with id and name.
- **Hidden Account of a Contact** (FR-017): the Contact gets `account_hidden`. True: a link exists that the
  user may not see; `account` stays null. It is a field of the Contact only. The matches of the duplicate
  warning and of the Convert page have their own object without it, and a test checks that.
- **No extra query for each row**: the owner is already loaded together with every list, and `can` needs only
  the user and the owner. A test counts the queries of each list with 3 and with 30 records of several owners.
- **Rejected**: the role in the screens (role rules twice); an own endpoint for rights (one more request for
  each page); a list of words such as `["edit"]` (needs the same reading, less clear when a value is missing).

## 7. Choice of the new owner

- **Decision**: endpoint 21 and `owners.py` both ask `visible_records(user, "user", ...)` (§2). So the choice
  and the check cannot differ. The rule is only conditions on the `users` row that is read (table in §3), never a
  subquery on `users`: 21 reads it normally, the check reads it locked, and both use the same conditions
  *(2026-12-28, developer)*.
- **`owners.py` has two small functions**, both for all four kinds *(2026-12-28, developer)*, because their answers come
  at two places of the order of checks. When the owner is not changed (step 2 of §3), both do nothing:
  1. *the right to change the owner* (step 3): 403, before the state rules;
  2. *the new owner* (step 4): 422, together with the other field errors.
- **The Account and Contact forms use `OwnerSelect.jsx`** instead of their own copies. All three copies have
  the same mistake ("(inactive)" for every owner outside the choice), so it is corrected once.
- `OwnerSelect` shows the owner **as text** when `allowed.change_owner` is no, and does not ask for the
  choice then. Otherwise a present owner outside the choice is added first, with "(inactive)" only when
  `owner.is_active` is false. If the choice cannot be loaded, the present owner stays chosen.
- `owner_id` is sent only when changed, as today.
- **Rejected**: keeping the copies (three places to correct, and again for the next change).

## 8. Screens

| Button or link | Page | Shown when (besides the state) |
|---|---|---|
| "New Lead", "New Account", "New Contact", "New Opportunity" | the four lists, the board | `user.allowed.create.<kind>` |
| "New Contact", "New Opportunity" | sections of the Account's page | `user.allowed.create.<kind>` |
| "New Account" (no Accounts yet) | Opportunity form | `user.allowed.create.account` |
| Edit | the four record pages | `record.allowed.edit` |
| Delete | the four record pages | `record.allowed.delete` |
| Mark as Won, Mark as Lost, Reopen | Opportunity's page | `record.allowed.edit` |
| "Move to", dragging a card | board | `card.allowed.edit` |
| Mark as Not a fit, Reopen | Lead's page | `record.allowed.edit` |
| Convert | Lead's page | `record.allowed.convert` |
| "Log activity" | Activities on Account and Opportunity | `record.allowed.log_activity` |
| Done, Not done | each Activity | `activity.allowed.edit` |
| Delete | each Activity | `activity.allowed.delete` |
| the owner choice | the four edit forms | `record.allowed.change_owner` |
| "Users" | menu | `user.allowed.manage_users` |
| "Who can do what", "New user" | Users page | the page itself needs `manage_users` |

- **"Log activity" uses the record of the page**, not the answer of 46, because the form must also open when
  the section could not be loaded (009 US1-14).
- **On an Account's page** an Activity of an Opportunity follows its own Opportunity. So one Activity may have
  buttons and the next one none.
- **No permission** (FR-028): one small component `NoPermission.jsx` with the sentence and a link. Used by
  `RequireAdmin`, the four forms and the Convert page. A new record: `user.allowed.create` says no → link to
  the list. An edit: the record is loaded first, so a hidden one gives the not-found page; then
  `allowed.edit`. The Convert page keeps its 403 of 42 (004 US2-18).
- **Refused while a page is open** (US5-8): the pages already show the message of a 403 and load the record
  again for Lead and Opportunity. The Account and Contact pages do so too from now on, so the button goes away.
  *(2026-12-28, stop 4a: the Opportunity page did not load again after a refused delete; since stop 4a it does.)*
- **A save that is refused with `try_again`** (FR-049) *(2026-12-28, developer: checked for every form and page,
  by reading the code)*. The message is always the one of the answer. Nothing was saved, so nothing has to be
  loaded again before the next try.

  | Where | Message | What was typed | Save again | Change needed |
  |---|---|---|---|---|
  | User form: new user, details (6, 8) | top of the page | stays, also the passwords | the button works again | no |
  | User form: Deactivate, Reactivate (8) | top of the page | the details stay | the button works again | no |
  | User form: set a password (9); My Password (4) | top of the page | stays | the button works again | no |
  | Lead, Account, Contact, Opportunity form, new and edit | top of the form | stays, also the chosen Account and owner | the button works again. No link "Open the Lead": this is only for a changed state | no |
  | the same after "Save anyway" | top; the duplicate warning stays | stays | "Save anyway" again | no |
  | Record pages: delete | top of the page, after the 5 seconds; the focus goes to the heading | – | Delete again, with its question and 5 seconds | no |
  | Opportunity's page: Won | top of the page; the record is loaded again, as after every 409 | – | the button again | no |
  | **Questions for Lost, Not a fit and Reopen**, on the pages and the board | **inside the question, at its top** | **stays** | its button works again | **yes**: `ActionDialog.jsx` closes after every 409 today, so the typed reason and note are lost. With the code `try_again` it stays open, as after a lost connection. Every other 409 still closes it (003 FR-024) |
  | Board: "Move to", dragging, Won | top of the board; the card stays in its column, counts and totals too; the focus goes to its "Move to" | – | move again | no: `try_again` is not one of the codes that load the board again, and stays so |
  | Activity: log | in the form, as 009 | stays | the button works again | no |
  | Activity: Done, Not done, Delete | next to the Activity, as 009 | – | the button again | no |
  | Convert page | top, with `convert_try_again`, as 004 FR-018 | stays | Convert again | no |

  - With the locked forms (below) the fields must be usable again after this answer too.
  - A save that waits for another one can take up to MySQL's limit (50 seconds) before this message comes. The
    button says "Saving…" for so long. This is rare, because every save is short.
- **Locked while saving** (FR-039): one `<fieldset disabled>` around the fields of the Lead, Account, Contact,
  Opportunity and user forms and My Password, as in 009 §8 (p). The login page is not a save and stays.
  - **A trap**: `focusFirstError` sets the focus at once. At that moment the fields are still disabled, so the
    focus would be lost. It must run after the render, as the Convert page already does. The duplicate
    warning's own focus runs after the render today, and its links and "Save anyway" keep their rules
    (004 §12).
  - *(2026-12-28, developer)* **A disabled field loses the focus.** After a save that leaves the form open, the focus
    goes back to the field it was in, unless the first wrong field or the duplicate warning gets it.
  - *(2026-12-29, developer, after the reviews; both mistakes are older than 005)* **D. A late answer does nothing.**
    The menu and Cancel still work during a save. When the user has left the form before the answer comes, there is no
    change of page, no message and no focus. The record may be saved. This holds for the Lead, Account, Contact and
    Opportunity forms and a new user, as on the Convert page. `goToLogin` still runs after administrators change their
    own email or password, because their login has ended.
  - *(2026-12-29, developer)* **E. Deactivate and Reactivate keep what was typed** in the user form. Decided for each
    field: a field the user has not changed gets the new saved value, and only a really changed one keeps the typed
    value. Otherwise the next save could undo a role that another Administrator has changed meanwhile. "Save changes"
    still fills the form from the answer.
- **User form**: the server sends the roles with `needs_manager` and the active Sales Managers (endpoint 54),
  so the form does not know which role has a manager. No role is chosen in advance. "There is no active Sales
  Manager yet. Create one first." when the list is empty.
- **"Who can do what"**: a table (one row for each kind and action, one column for each role) and below it the
  team tree as plain nested lists.
  - 1280 and 768 px: the table with five columns. The words are short ("Own and team").
  - 375 px: each row is a card, "Sales Rep: Own", as the other tables of the app (003 §16).
  - Nothing can be chosen on it, so the keyboard needs only the back link and normal scrolling. Row and column
    headings are real `<th>`, so a screen reader reads them.
  - The rows of an Activity are See, Log, Done and Not done, Delete, with the words of §2 ("On own records", ...).
    There is no row "Change owner" for it.
  - *(2026-12-28, developer)* A group of the team tree without anybody is not shown.
- **Rejected**: disabled buttons with a hint (the spec says "not shown"); hiding buttons with CSS.

## 9. Old tests

- **The problem**: `make_user()` makes a standard user, and most tests let this user work with records of
  others. As a Sales Rep they would get 404 everywhere.
- **Decision, one rule**: **`make_user()` makes an Administrator. A test that is about a right names the role.**
  "Everything is allowed" was the meaning of the old default, and only the Administrator still has it. So the
  tests keep checking exactly what they checked.
- **Nothing is weakened**:
  - no test is deleted, and no expected status changes to make a test pass; the only reasons for a change are the
    four of SC-012 *(2026-12-28, developer)*. *(2026-12-28, developer:)* a fifth, only for
    `test_create_answers_an_error_from_the_flush_as_one_from_the_commit` in `test_contacts.py` and
    `test_opportunities.py`: the fake session cannot read data, and the answer is built before the commit (§3), so the
    test may replace the function that builds it. Cases and expected results stay. Changed in stop 2d;
  - every test about user management names the role of each user, also where the default would do. Otherwise a
    second Administrator could be there by accident, and "last Administrator" would test nothing;
  - `test_standard_user_is_refused` becomes a test for each of the other three roles.
- **The fixtures**: `make_user` gets `role` and `manager`; `spy`, `refuse` and `hide` do not change. The `db`
  fixture empties `manager_id` first (§1).

**Files that change** (counted with a search, not by running anything): `conftest.py` and **24 of 44** test files.

| Why | Files |
|---|---|
| user type → role (12) | `test_access_rules` (also the new endpoints), `test_choices`, `test_health`, `test_login`, `test_login_blocking`, `test_own_password`, `test_password_change_blocking`, `test_permissions`, `test_seed`, `test_sessions`, `test_unsaveable_text`, `test_users_admin` |
| new text for a refused owner (5) | `test_lead_fields`, `test_lead_permissions`, `test_opportunities`, `test_owners`, `test_record_permissions` |
| *(2026-12-28, build phase 3, approved by the developer)* reason 2, "every active user may do everything" (2 tests) | `test_choices`: `test_owners_lists_active_users_sorted_by_full_name` (a Sales Rep gets only themselves); `test_permissions`: `test_the_kind_user_keeps_the_old_rule_until_phase_3` (now a test of the new rule) |
| answers compared as a whole: new fields (7) | `test_accounts`, `test_contacts`, `test_leads`, `test_lead_stages`, `test_lead_convert`, `test_board`, `test_activities` |

- Four of the second group also compare whole owners or answers; `test_opportunities` compares all fields, so it changes
  already in phase 2 *(2026-12-28, analysis)*. `test_permissions` loses the sentence "every
  active user may do every action"; the new matrix takes its place.
- **The three files about saves at the same moment** (`test_activity_concurrency`, `test_opportunity_concurrency`,
  `test_lead_concurrency`) are expected to pass unchanged: by reading, they look for the statements they need, so an
  added read should not matter. If one fails: stop and ask, because SC-012 does not name this reason *(corrected
  2026-12-28, analysis)*.
  - *(2026-12-28, approved by the developer:)* **one repair of the test tool** in `test_activity_concurrency.py`,
    `break_statement`: the simulated lost connection at the commit left its transaction open, so the connection went
    back into the pool with its locks. It is now undone first, as MySQL does and as in `test_user_concurrency.py`. No
    case and no expected result changed. For all later stops this file must pass unchanged.
- **New test files**: `test_role_matrix.py` (the comparison of §2, and the tables of User Stories 2 and 3 with
  direct requests, for each role), `test_user_roles.py`, `test_user_concurrency.py`, `test_new_owner.py`,
  `test_allowed.py`, `test_role_convert.py`, `test_who_can_do_what.py`, `test_hidden_no_wait.py`,
  `test_licenses.py`.
- **Rejected**: the default Sales Rep with every record moved to the user (hundreds of changed lines, and tests
  with two owners lose their point); switching the rules off for old tests (they would test an app that does
  not exist).

## 10. Phases

In [plan.md](./plan.md#build-order). Two points differ from the pure order of the stories:

- The helper of §5 is built with User Stories 2 and 3, not with User Story 8. From that phase on the right
  depends on the owner, so every check after a lock needs the fresh owner at once.
- User Story 8 then holds the rest: too large ids, locked forms, the password text, and the waiting tests of
  all endpoints.

## 11. Connected effects

**001–004 and 009 part 1**

| Where | What changes |
|---|---|
| 001 | user type → role and manager; Users page, user form, setup command, menu; last Administrator is safe at the same moment; new passwords use the text of `saveable_text` |
| 002 | rights by role; 13, 14, 18, 19 locked and fresh; "Account not available" on a Contact; both forms use `OwnerSelect`; the message of a refused edit or delete reloads the page |
| 003 | rights by role; summary with `allowed`; hidden records do not wait |
| 004 | as 003; Convert: a CEO as owner counts like an inactive one; the owner is locked right after the Lead |
| 009 part 1 | buttons by `allowed`; the right is checked before the locks |

**What later features must know**

- **013 Activities page**: use `visible_records(user, "activity", ...)`. Links and names come from the visible
  records. A CEO sees all.
- **008 AI assistant**: reading works without changes. Saving an Activity goes through `add_activity`, which
  asks for the right to edit the record, so a CEO is refused. Tests with each role belong to 008.
- **010 Demo data**: write Sales Managers before their Sales Reps. The database does not check that a manager is
  an active Sales Manager or that only a Sales Rep has one; the command must do this itself. 4 of 4 and 4 of 5
  seats.
- **009 part 2**: "own" stays `owner_id`. My Day needs `allowed.edit` for Done. A CEO sees only own records there,
  without Done. 53 uses the helper of §5 like 48 to 50. Numbers 51 to 53 stay reserved.
- **Anyone who adds a kind of record** adds it to the table of rights; without this it fails loudly (§2).

**Notes in older documents.** The specs already have theirs. In the other files, a note is written only where a
sentence becomes untrue. As in 004 and 009, each is written **in the phase that makes it true**, because until
then the old sentence is right:

| File | Sentence | Phase |
|---|---|---|
| 001 `data-model.md` | `user_type`; self-protection; "with no row locking ... accepted risk" | 1 |
| 001 `contracts/api.md` | User object, 6, 8; 403 row; the new codes; who uses `try_again` | 1, 2 |
| 001 `research.md` §7, §14 | `can_manage_users` by user type; the last Administrator without a lock | 1 |
| 001 `quickstart.md` M4 to M6 | administrator / standard user | 1 |
| 002 `contracts/api.md` | "everything for active users"; 13, 14, 18, 19; 21; owner text | 2, 3 |
| 002 `research.md` §1, §2, §9; `data-model.md` | owner choice for everyone; owner text; null for a hidden Account | 3, 4 |
| 003 `contracts/api.md`, `research.md` §1, §9, `data-model.md` | everyone may do everything; the owner "loaded with a normal query (not locked)"; owner text | 2, 3 |
| 003 `research.md` §14, `contracts/api.md` (Errors) | a question closes after every 409: not after `try_again` | 4 |
| 004 `contracts/api.md`, `research.md` §4, §5, `data-model.md` | inactive owner only; the lock order; "other actions keep today's behaviour" after 1213 and 1205; owner text | 2, 3, 5 |
| 009 `research.md` §3, `contracts/api.md` | the older endpoints are not changed; the order of checks; "all other actions keep today's behaviour" | 2 |
| `REVIEW.md` | locked reads of Accounts and Contacts; one more written exception (Contact) | last |

## 12. Licenses (last phase)

- **Decision**: a table role → license and license → seats in `services/licenses.py`, not in `permissions.py`,
  because a license gives no rights (FR-041). The check runs last, under the lock of §4, with the count of active
  users.
- A seat is needed when the saved user is active and was not active with the same license before. This covers
  create, reactivate and a new role in one rule. A saved name never needs one (US9-4), also above the limit.
- **Can be cut without changing anything else**: its own service, its own endpoint (56), two lines on the Users
  page and one call in `user_service`.
- *(2026-12-29, developer)* The "License" line in the spec's Key Entities and "no free license" in its Edge Cases
  are also left for later.

## 13. Libraries

None.

## 14. Where the spec and the code or the spec itself do not fit

| # | Point | Solution / recommendation |
|---|---|---|
| 1 | SC-012 allows old tests to change only for the user type or "everything is allowed". The new owner text (FR-023) and the new fields of the answers (FR-024, FR-027) also change whole-answer tests | **Closed** *(2026-12-28, developer: approved)*: SC-012 names these two reasons (also FR-017), and no expected result may become less strict |
| 2 | Key Entities: "Nothing else changes" about the User. `app_locks` is a new table | no conflict: it holds nothing about users (§4). Named here so that it is not a surprise |
| 3 | FR-012 needs the last-Administrator text, but after the lock the second Administrator has lost the role | the role is not checked again (§4); the spec's Edge Cases accept it |
| 4 | 004 §5 locks the Lead's owner last; the shared helper locks it right after the Lead | changed, with a note in 004 (§4) |
| 5 | FR-038 "every kind of record"; user ids are not named | the same check for users (7, 8, 9), because it is one line |
| 6 | FR-006: what if name **and** status are sent together (only directly)? | it is a save of the details, so the manager is needed |
| 7 | US1-6: a Sales Manager who becomes a Sales Rep with **themselves** as manager is an active Sales Manager until the save | refused: the rules count for the result (Edge Cases) |
| 8 | US1-1, SC-004: the migration cannot be tested with pytest, because the tests build the tables without Alembic | a written check with numbers before and after (quickstart), as constitution V allows |
| 9 | 003 FR-024 names when a question closes or stays open, but not for `try_again` | it stays open (§8): nothing was refused because of the record's state, so it is like a lost connection *(2026-12-28)* |
