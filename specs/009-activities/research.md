# Research: Activities and My Day (009)

Decisions, why, and what else was considered. Everything not listed here is reused from 001–004
unchanged: error format, `get_current_user`, owner rules, field rules, the locked fresh read
(003 §9, 004 §3), screen sizes and text sizes (003 §16), company style, the 5-second undo.

## 1. The table: two nullable links, no CHECK

- **Decision**: one table `activities`, migration `0006`. Two nullable links, `account_id` and
  `opportunity_id`, **both ON DELETE CASCADE**. The names of the foreign keys and indexes are
  written out in the model and in the migration ([data-model.md](./data-model.md)).
- **"Exactly one link" is checked only in the service, not by a database CHECK.** Our server is
  MySQL 8.0.46, and MySQL enforces CHECK from 8.0.16. But the MySQL 8.0 manual ("CHECK
  Constraints") says that foreign key actions (`ON UPDATE`, `ON DELETE`) are not allowed on
  columns used in a CHECK. Our CHECK would need exactly the two columns with ON DELETE CASCADE.
  - The manual does not name CASCADE by itself, and this was **not tried on our server**. We
    follow the documented rule instead of depending on something it forbids.
  - The guard is one function, `activity_service.add_activity`, which gets **one record** (an
    Account or an Opportunity), never two ids. The edit has no field for the link. So no code path
    in the app can save both or none.
  - *(2026-12-24, developer, Q1: decided.)* No CHECK. The demo data of 010 writes to the tables
    directly, so it must also set exactly one link (§13, PROJECT_CONTEXT.md section 4).
- **Deleting a record does not load its Activities in Python.** `Activity` has many-to-one
  relationships to Account and Opportunity; `Account` and `Opportunity` get **no** `activities`
  collection (as in 002 §1). SQLAlchemy sends one DELETE, and MySQL deletes the Activities in the
  same statement, also those of other users and those the user may not see (FR-012, US4-9).
- **"Account has Opportunities" (003 §10) stays correct.** It looks for MySQL error 1451 naming
  `fk_opportunities_account_id_accounts`. A CASCADE link never refuses a delete, so it never gives
  1451. When the Opportunities refuse the delete, MySQL undoes the whole statement, so the Account's
  own Activities are still there. A test covers this (US1-21).
- **Alternatives**: a link table or two tables (more joins, two of everything); `record_type` +
  `record_id` (no foreign key, so Activities without a record would be possible); triggers instead
  of the CHECK (cascades do not fire triggers, and it is a hidden rule).

## 2. Permissions: the Activity follows its record

- **Decision**: object type `"activity"`. Its rules are only in `permissions.py` (FR-037):
  - `visible_records(user, "activity", query)` keeps the Activities whose `account_id` is in
    `visible_records(user, "account", select(Account.id))` **or** whose `opportunity_id` is in
    `visible_records(user, "opportunity", select(Opportunity.id))`.
  - `can(user, action, "activity", record)`: **`record` is always the Account or Opportunity the
    Activity belongs to**, never the Activity. `read` asks `can(user, "read", …)` on that record;
    `create`, `edit` and `delete` all ask `can(user, "edit", …)` on it.
  - Without a record, only `read` is asked (My Day, panel): the user must be allowed to read both
    kinds. `create`, `edit` and `delete` without a record are always refused *(2026-12-24, analyze)*.
  - *(2026-12-24, developer, analyze review.)* A record that is neither an Account nor an Opportunity (for
    example the Activity itself) is a programming mistake: `can` raises `ValueError`, as for an unknown
    action.
- **Why the record and not the Activity**: `can` has no database session, and when an Activity is
  logged there is no Activity yet. One rule for all cases.
- **`spy`, `refuse`, `hide` keep working**: both functions call `can` / `visible_records` by the
  module's own name (as `hidden_account_named` does), so the test helpers also change the inner
  calls. `hide("account")` or `hide("opportunity")` also hides the Activities, and
  `refuse("opportunity", "edit")` also refuses log, edit, delete, Done and Not done.
  `conftest.py` gets `ID_COLUMNS["activity"]` and `make_activity`.
  - A second `hide` or `refuse` in one test **replaces** the first (true since 002). FR-042's
    cases need only one each: hide one Opportunity of an Account, or hide the Account of an
    Opportunity.
- **005** changes only the rules of Account and Opportunity; Activities follow.
- **Alternatives**: visibility by the Activity's owner (against FR-037); a check in the service (a
  second place for the rule).

## 3. Locks and changes at the same moment

- **Every change locks in one order: the record first, then the Activity.**

  | Action | Steps (one transaction) |
  |---|---|
  | Log (47) | read the record (no lock) → 404 if unknown or hidden → record `FOR SHARE`, fresh → 404 if gone → 403 → insert |
  | Done, Not done, delete, edit (48, 49, 50, 53) | read the Activity's link (no lock) → record `FOR SHARE`, fresh → Activity `FOR UPDATE`, fresh → 404 at each step → 403 → change |
  | Delete an Opportunity (28) | read the Opportunity (no lock) → 404 if unknown or hidden → Opportunity `FOR UPDATE` (as today) → DELETE, MySQL deletes its Activities |
  | Delete an Account (14) | DELETE locks the Account (as today) → MySQL deletes its Activities, or refuses because of Opportunities |
  | Move an Opportunity to another Account (27) | Opportunity `FOR UPDATE` (as today); Activities are not touched |

  *(2026-12-28, 005 build phase 2)* **For 47 to 50 the right (403) is now asked twice**: after the first read
  without a lock, so a refused user never waits, and again after the lock. After the record its owner is
  locked too (`FOR SHARE`, fresh). The order is record → owner → Activity. The record is read by
  `services/record_access.py`; `_locked_shared` of Convert no longer exists. The deletes 14 and 28 also read
  the record first without a lock, then `FOR UPDATE` with its owner (005 research §4, §5).
- `activity_service.get_locked(db, user, activity_id, action)` does the second row. All reads go
  through `visible_records`, with `of=<own table>` and `populate_existing`, as 003 §9. The shared
  lock is the pattern of `lead_convert._locked_shared` (004 §5).
- **Reading the link without a lock is safe**, because it never changes (FR-002).
- *(2026-12-24, analyze.)* **A hidden record is never locked.** The first read has no lock and goes
  through `visible_records`: the record in 47 and 28, the Activity's link in 48, 49, 50 and 53, the
  Account in 14 (as today). So a hidden record gives 404 at once, exactly as an unknown one. If the
  first read took the lock, a request could wait for a hidden record that someone else is changing and
  then answer `try_again`, which would show that the record exists (FR-039, SC-006). The locked read
  afterwards still decides about a record deleted in between.
  - *(2026-12-24, developer, analyze review Q2: decided.)* The older endpoints 27, 29 to 32, 38 to 41 and 44 are not changed in 009; 005 does it (PROJECT_CONTEXT.md section 4, "Connected effects", 005). *(2026-12-28: done in 005 build phase 2.)*
- **Why the record is locked first**: a delete of the record takes the record and then its
  Activities. If Done took the Activity first, the two could wait for each other.
- **Results**: log against delete: either the Activity is saved and then deleted with the record,
  or the log waits, finds no record and answers 404. No Activity without a record, and no 500. The
  lock lasts until the commit, so the insert cannot fail on the record's foreign key.
- *(2026-12-24, developer, review before phase 2a.)* **The answer of a log (47) is built after the
  flush and before the commit.** After the commit the locks are gone, and someone else may delete the
  record and its Activities before the answer is read again, which would give a 500. The same is true
  for Done, Not done and edit (49, 50, 53).
  *(2026-12-28, phase 3:)* `get_locked` also puts the record it has just locked on the Activity. Without
  this, SQLAlchemy can read the record again for the answer without a lock, from the older snapshot (for
  example its old name).
- **An Activity on an Opportunity never locks the Account**, so moving the Opportunity can only make
  it wait for a moment.
- **Shared, not exclusive, on the record**: two users can log on the same record at once, and the
  record is not changed ("Last changed" stays, FR-027).
- **Deadlock (1213) and lock wait timeout (1205)**: this order should prevent them between the
  actions above, but MySQL may still report one. For 47–50 and 53, **and for the deletes 14 and
  28**, both errors give a rollback and `409 try_again`: "Someone else changed these records at the
  same moment. Please try again." (the sentence of 004 Convert).
  - 14 and 28 are included because their one statement now also deletes Activities. *(2026-12-24,
    developer, Q2: decided; note at spec FR-040.)*
  - The check for the two numbers exists in `lead_convert.py`. It moves to a small shared file
    `app/db_errors.py` and keeps its name `is_lock_conflict`; `lead_convert.py` imports it, because a
    004 test calls `lead_convert.is_lock_conflict`. Convert keeps its own code `convert_try_again` and
    its behaviour.
  - All other actions of 001–004 keep today's behaviour. *(2026-12-28, 005 build phase 2)* No longer: every
    save of a record, a user or a password now answers both errors with `409 try_again` (005 FR-049).
- **Tests**: the older-snapshot test of 003 §9 for Done, Not done, delete and edit; log on a record
  deleted in between; `at_once` for log against delete and Done against delete; unit tests for 1213
  and 1205 (409) and another number (500); a hidden record locked by another transaction → 404 without
  waiting (47, 48 and 28; Done and edit use the same `get_locked` as 48).
- *(2026-12-28, developer, after the reviews of part 1.)* **Accepted risks**, no change:
  1. **The name of the record's owner is read without a lock** in the answers of 47, 49 and 50. In a very rare
     case (a new user is created and made the owner of the record within the same moment) this gives a 500.
     Nothing is saved then, and the next try works. *(2026-12-28, 005 build phase 2)* No longer possible: the
     owner is now read fresh and with a shared lock, right after the record.
  2. **Activity ids show roughly how many Activities were logged**, also hidden ones, because they are counted
     up. It is the same in all tables of 001 to 004. An id shows nothing about a record.

## 4. Endpoints: eight, starting at 46

- **Decision** ([contracts/api.md](./contracts/api.md)): 46 list of a record, 47 log, 48 delete, 49
  Done, 50 Not done, 51 My Day, 52 quiet deals for the panel, 53 edit. **Edit has the last number**, so
  cutting it leaves no gap in the lists of the tests.
  *(2027-01-01, developer, E1:)* 53 is **not built** and its number stays unused. The sentences about 53 and the edit
  form in this file (§1, §3, §5, §8) are only for a later feature.
- **46 sends all visible Activities**; the page shows 5 and "Show all (N)". SC-003 needs 200 within 2
  seconds; "Show all" then needs no request at all, and the number cannot disagree with the list. A
  timing test checks it.
- **46 also sends the record's owner** with `is_active`, also when there are no Activities, and each
  Activity sends its own record with owner (FR-019: Ken, not Yui, on the Account's page).
- **46 for a hidden or unknown record gives 404** (US4-3). Lists 15 and 23 answer `[]` there; they do
  not change.
- **Alternatives**: a limit and a separate count (two requests, two numbers); one endpoint "set done
  true / false" (two clear actions are easier to test, as Won and Lost).

## 5. Field rules

- Simple rules are in the request model through `schemas/fields.py`: type, text, next action, both
  dates, and "not in the future" (it needs only the one value and `clock.today_jst()`). The date part of
  `expected_close_date` (text `YYYY-MM-DD`, a real date, years 2000 to 2100) is first taken out into a
  small helper in the same file. All three dates use it; `expected_close_date` keeps its messages and
  behaviour *(2026-12-24, analyze)*.
- Rules with two fields are in the service, **on the values after the edit**: next action without due
  date (field `due_date`), due date without next action (field `next_action`), due date before the
  date (field `due_date`). As 003 §2, so the message is next to the right field.
- The link: both or none gives 422 on the field `record`: "Choose one Account or one Opportunity."
  (API only; the screen always sends one.)
- An edit that empties next action and due date also sets `is_done` to false (FR-015).
- *(2026-12-28, developer, fix after the reviews; note at spec FR-044.)* **Half of a character pair gives 422,
  not 500.** An emoji is sent in JSON as a pair, for example `"\ud83d\ude00"`. Only one half (`"\ud83d"`) is a
  text that Python can hold, but it has no UTF-8 form, so saving it failed with a 500.
  - The check is one function in `schemas/fields.py`, `saveable_text`. The shared helper `_trim_or_none` calls
    it, so every text field of 002 to 004 and 009 that uses the helpers has it, also email, website, phone,
    postal code and industry. The message is "This text contains a character that cannot be saved."
  - It tries the very thing that failed (`encode("utf-8")`), so there is no list of characters to keep right.
    Whole emojis and Japanese text pass.
  - Fields that do not use the helpers (types, stages, dates, amounts) already refuse such a text with their own
    message.
  - The browser's forms do not normally send such a text; a direct request can. 001 uses the same function
    (001 research §18 (h)).

## 6. The quiet rule and the overdue rule, once each

- **Decision**: new file `app/services/deals.py` with
  - `last_contact(updated_at, newest_activity_date)`: the later of the day in Japan of `updated_at`
    and the newest Activity date;
  - `QUIET_AFTER_DAYS = 14`, and `quiet_deals(db, user)`: the user's quiet deals in the right order.
    My Day uses all of them, the panel the first 3, so they cannot differ (SC-005).
- The day in Japan comes from a new helper `clock.jst_date(utc_time)`; `today_jst()` uses it too.
  Today still comes only from `clock.today_jst()`.
- Overdue uses the existing `opportunity_service.is_overdue`.
- **Order**: the database sorts by name and id (its rules for upper / lower case and Japanese);
  Python then sorts by days or date. Python's sort keeps the earlier order for equal values.
- **Why in Python and not in SQL**: a few hundred open deals per user; one readable function that a
  test can call with a date.
- **Alternative**: a stored `last_contact` column (it would have to follow every delete and date
  change).

## 7. My Day, the panel and the section: a fixed number of queries

- **51 My Day, 4 queries** besides the login: (1) the user's own visible open Opportunities; (2) the
  newest Activity date for each of them; (3) the follow-ups due on the user's own visible records,
  with the record's name; (4) the visible Account names for all three lists.
- **52 panel, 2 queries**: (1) and (2) only.
- A test counts the queries with 3 and with 30 rows: the number must be the same.
- *(2027-01-01, developer, E8.)* **51 with `allowed` still needs 4 queries.** Checked in `backend/app/permissions.py`:
  - `allowed(user, "activity", record)` asks `can` for `edit` and `delete`; both ask for the right to edit the record.
  - `can` compares `record.owner_id` with the user **before** it looks at the team. Only for a Sales Manager and a record
    of **another** user does it read `record.owner`, and only this could need a query.
  - My Day has only own records. So `allowed` needs no query for any role, also not for a Sales Manager, and the owner
    need not be loaded. For a CEO the answer is "no" at once.
  - **Condition**: query (3) loads the record of each follow-up as an object (Account or Opportunity), in the same query.
    `can` refuses anything else with `ValueError`, and a record loaded later would be one query for each row.
  - The test with 3 and with 30 rows also runs as a Sales Manager.
- *(2026-12-24, developer, plan review.)* **46 Activities of a record** also needs a fixed number of
  queries, for any number of Activities, Opportunities and people. The people who logged, the records'
  names and the records' owners are loaded with the Activities, never one query for each. A test
  counts the queries for an Account with 3 and with 30 Activities, on several of its Opportunities and
  logged by several people. In the larger case there are also more Opportunities, owners and people
  who logged: SQLAlchemy loads the same user or Opportunity only once, so with the same few people a
  query for each of them would not be found.
- "Own" = `owner_id` is the user, added **after** `visible_records` (FR-020, US4-8).
- Follow-ups: due date, then the record's name, then the Activity's id. Both kinds of record are
  sorted in one list by the database.
- An Account the user may not see is `null`; the screen says "Account not available".

## 8. The Activities section (one shared component)

- **`components/ActivitiesSection.jsx`** is used by both pages, with `ActivityForm.jsx` for log and
  edit. It gets the record's kind and id, the page's owner, and `disabled`.
- **Always loads again after a successful save**, also when the first load had failed, so the new
  Activity is visible. If the Activity is not among the first 5, the section shows all. If this
  load fails, the form still closes, and the message says "The Activity was saved, but the list could
  not be loaded. Please open this page again." Without it the user might log it twice. *(2026-12-24,
  developer, Q3: decided; note at spec FR-008.)*
- **Done, Not done and Delete do not load again**: the answer replaces the Activity in the list, or
  the row is removed. After a 404 the section loads again (FR-047).
- **How an open form survives**:
  - a load of the section: the typed values are in the section's state, not in the list. The old list
    stays while a load runs. An edit form whose Activity is gone moves to the top of the section;
  - a load of the page (for example after a refused Mark as Won): the Opportunity's page keeps the old
    page while it loads, so the section is not removed; the Account's page never loads itself again.
    The section's React key is only the record's id;
  - the 5-second wait: the section gets `disabled` and stays; after Undo everything is as before;
  - **not when the page itself gets a 404**: it then becomes the not-found page (003 §14). The record
    is gone, so the text could not be saved anyway. Saving the form on a deleted record is
    different: the page stays, the form keeps the text and offers the link (US1-16).
- **`disabled` comes from `delayedDelete.active`**, not from the page's `busy`: a running Mark as Won
  need not block a form. **While the section is disabled it never moves the focus**, so a late
  answer cannot take the focus away from "Undo".
- **Older answers are ignored** (request numbers, as on the board).
- *(2026-12-24, developer, plan review.)* **A load never overwrites a newer change.** Example: the user
  logs an Activity, the section loads again, and at once the user chooses Done on another Activity.
  The load may have read the list before the Done was saved, but its answer may come after the
  Done's.
  - **Rule**: the section counts the successful answers of Done, Not done, Delete and save. Each load
    remembers the count at its start. If the count is different when the load's answer comes, that
    answer is ignored and the section loads again.
  - The new load does what the ignored one was for: after a save it still shows all when the saved
    Activity is not among the first 5, and if it fails it shows the message "The Activity was saved,
    but …" above.
  - The new load never moves the focus and never closes a form. It ends, because only another change
    by the user starts one more.
- **Today in the form**: a new helper `todayInJapan()` in `dates.js` with `Intl` and `Asia/Tokyo`. It
  only fills in the field; the server decides. With a wrong PC clock the user sees "Date cannot be
  in the future." and can correct it.
- **The four types are a small list in the frontend** (`activityTypes.js`), checked by the server. A
  choices endpoint (as in 003) would make the form wait, and the form must open also when loading
  failed (US1-14). It differs from 002 §4 and is accepted here for four fixed words.
- **The My Day sentence** uses the owner from 46. If the section failed to load, it uses the page's
  owner, without "(inactive)", because the pages do not know it (§12). *(2026-12-28: switched off until My Day
  exists, (n) below.)*
- **Focus and messages**: as the spec says. A message at an Activity is scrolled into view with room
  for the panel.
- *(2026-12-24, developer, analyze review Q1: decided; note at spec FR-011.)* **A failed save without a
  field error** (403, 404, 409, lost connection, 500 or above), in the log form and the edit form:
  - the message is inside the form, directly above "Save" and "Cancel", with `role="alert"`. For 404 the
    link to the Accounts list or the board is part of the message. Everything typed is kept;
  - the focus goes back to "Save" when it can be used again (it is disabled while the save runs, and a
    disabled button cannot get the focus). With field errors it goes to the first wrong field, as before;
  - while the section is `disabled`, the focus is not moved (rule above).
- *(2026-12-28, before the code of phase 2b.)* **Details of the rules above**; no rule changes:
  - (a) **"Nothing can be used" while `disabled`** also means the links to the Opportunities in the
    section. The whole section is `inert`, and its buttons and fields are disabled, so it also looks so.
    A focus move that comes due during this time is dropped, not kept for later.
  - (b) **The job of a save** (show all, or the text "The Activity was saved, but …") belongs to the
    section, not to one load. The first load whose answer is used does it, also when the load of the
    save was ignored because a newer load had started (for example after a 404 on Delete).
  - (c) **A new load that fails keeps the old list**, as the board does (003 §13). "No Activities yet."
    is never shown while a load runs or after it failed; an empty section shows "Loading…" then.
  - (d) "The Activity was saved, but …" goes away at the next action in the section (spec Edge Cases).
    The normal message of the failed load then takes its place, until a load works.
  - (e) **A field error that has no field in the form** (`record`) is shown as the message above "Save"
    and "Cancel", so it never disappears silently.
  - (f) **A failed Delete whose Activity is no longer among the first 5** (a load moved it down): the
    section shows all, so the message is still at that Activity. If the Activity is no longer in the
    list at all, the message is at the top of the section and the heading gets the focus.
  - (g) **A half-typed date** has an empty value in the browser. The form shows "Enter a valid date."
    next to it and sends nothing, as in 003's Opportunity form.
- *(2026-12-28, developer, before the code of phase 3.)* **Done, Not done and Delete, two rules**:
  - (h) **The focus stays in the form.** When an answer of Done, Not done or Delete arrives while the focus
    is inside the open Activity form, the focus stays there and the page does not scroll. The message is
    still shown. In every other case the focus rules stay as they are (note at spec FR-047).
  - (i) **Double click.** The second click of a double click on "Done" must not choose the "Not done" that
    has just taken its place, and the other way round. The buttons ignore a click that the browser counts
    as the second (or a later) one of a double click (`event.detail` above 1). Two separate clicks, and the
    keyboard (`detail` 0), work as normal.
- *(2026-12-28, details found while phase 3 was built; no rule changes.)*
  - (j) "Done" and "Not done" are one button with a fixed smallest width, so "Delete" does not move under
    the mouse when the name changes.
  - (k) **A saved Done or Not done whose Activity is no longer shown** changes nothing in the list. The
    section's heading gets the focus only when the focus would be lost.
  - (l) **A failed Done or Not done whose button is gone** (a load brought the Activity without its next
    action): the message is at the Activity, and the Activity itself gets the focus.
  - (m) After a 404 the message at the top of the section is above an open form, so the form moves down by
    the height of the message. The page itself does not scroll.
- *(2026-12-28, developer, fixes after the reviews of part 1.)*
  - (n) **The My Day sentence is switched off until My Day exists** (note at spec FR-019). The code stays. The
    one switch is the constant `MY_DAY_EXISTS` at the top of `ActivitiesSection.jsx`; it is `false` in part 1.
    T035 sets it to `true`, and M6 checks the sentence.
  - (o) **Fast double tap on a phone.** Phones may count every tap as 1, so the rule (i) does not see the second
    tap. With a fast server, "Not done" is already there when it comes. So, in addition to (i): for 500 ms after
    a successful answer of Done or Not done, a click by mouse or touch (`detail` 1) on the mark button of that
    same Activity is ignored.
    - The keyboard (`detail` 0) works as before. The button is not disabled, so the focus stays on it.
    - The time is measured with `performance.now()`, not with the PC's date, which can be changed.
    - After a failure there is no pause: the button still has its old name, so a second tap only tries again.
    - A user who really wants to take back "Done" waits half a second at most.
  - (p) **Nothing can be typed while the form saves.** The form's whole fieldset is disabled then. Before, only
    "Save" and "Cancel" were, and a text typed during the save was lost when the form closed. `saving` ends
    together with the failure (one render), so the focus rules after a failed save work as before; after a
    successful save the form closes and "Log activity" gets the focus.

## 9. My Day page

- `pages/HomePage.jsx` becomes My Day: title "My Day", "Welcome, <full name>", three lists. It loads
  on every opening of "/", also when "Home" is chosen on Home (`location.key`), so done rows go away.
- Rows are plain lists that wrap, not tables: the row needs a button and room for its message.
  *(2027-01-01, developer, E9: replaced. The three lists are three cards in a CSS grid, side by side, or in one column where
  the page area is narrower than 880 px (a container query, so a shown or hidden menu counts too). The rows inside a card are
  still a list, with a thin line between them. My Day has its own classes, `.my-day__…`, and does not use `.activity`.)*
- A Done answer changes only its row. A 404 puts the message in the row and removes its buttons; the
  row gets the focus.
- *(2026-12-24, developer, plan review.)* **The rule of §8 "A load never overwrites a newer change" is
  also needed here**: the user can choose Done and at once "Home", so a load and a Done run at the same
  time. My Day uses the same rule. A successful Done answer for a row that is no longer in the list
  changes nothing.
  - *(2027-01-01, developer, analyze A2.)* **"Not done" is different**: when it succeeds and its row is no longer in the list, My
    Day loads again, once. Otherwise a list that was read before the save and arrived first would leave out a follow-up that is
    open again. A **failed** answer (Done or Not done) for a row that is gone shows nothing.
- *(2027-01-01, developer, E6 to E8.)* **With the chart of 007 on the same page**:
  - the order is: title, the line "Only your own records are shown here.", the greeting, the three lists, the chart
    *(E9: the greeting now stands next to the title, before the line)*;
  - `ExpectedRevenue.jsx` loads by itself already. My Day keeps its own state for loading and for its error, so neither
    waits for the other. "Home" on Home loads the lists again and does not need to load the chart again;
  - the row shows "Done" / "Not done" only with `allowed.edit`, as `ActivitiesSection.jsx` does;
  - the sentence "This is Tecnos CRM Cloud. Use the menu to get started." is removed from the page and from `ja.json`.

## 10. The quiet panel in the Layout

- **Where**: `components/QuietPanel.jsx`, inside `<main>`, before the page. `Layout` stays when the
  page changes, so the panel stays too (FR-048). Inside `<main>` it is also `inert` behind the open
  phone menu. It is not on Home and not on the login page.
- **Loading**: on every page change except to Home (`location.key`), with a request number; only the
  newest answer counts. An error or an empty list removes the panel. The old content stays until the
  answer arrives.
- **Forgetting**: the content is kept together with the **login token** it was loaded with, and is
  shown only while that token is still the stored one (as `auth.jsx`, 001 §18). A new login has a new
  token, also for the same user. After a logout the Layout is gone, and its state with it. This is
  needed because a login in a second tab does **not** remove the Layout in the first.
  - Until the first tab does something, it still shows its whole old page, as in 001 today. At its
    next page change the old panel is not drawn.
- **Small / open, left / right** (tablet and PC): two keys in `localStorage`, in `try/catch`, read
  before the first display, exactly as `tecnos_crm_menu_hidden`.
  *(2027-01-01, E3: the second key now holds the place, see "Dragging" below.)*
- **Phone**: part of the page at the top. "Open" is remembered only for the present `location.key`, so
  a new page shows it small at once, without a flash.
- **Tablet and PC**: `position: fixed` at the bottom. Right: the window's right edge. Left: the
  sidebar's width plus a gap, or only the gap when the menu is hidden.
  *(2027-01-01, E3: both are measured from the page area, and there are free places; see "Dragging" below.)*
- **Nothing becomes unusable** (FR-034):
  - the panel's real height is measured (`ResizeObserver`) and written to a CSS variable. `<main>`
    gets this height plus a gap as bottom padding, so the last button can be scrolled above it;
  - the page gets the same value as `scroll-padding-bottom`. In addition, one `focusin` listener in
    the panel scrolls the page when the focused element really overlaps the panel. This one place
    covers the board and long forms;
  - `z-index: 1`: below the board's message (2) and the phone menu (9, 10). Dialogs are above
    everything by themselves;
  - page messages and the undo bar are at the top of the page; "Undo" gets the focus, so the rule
    above also covers it.
    *(2027-01-01, E3: no longer enough, because the panel can be dragged to the top. See "Layers" below.)*
- *(2026-12-24, developer, plan review.)* **Maximum height** (floating panel only, tablet and PC):
  - the panel is at most about half of the window high (`max-height: 50vh`). Three deals with very long
    names could otherwise fill the page area;
  - **its content scrolls inside the panel**, also with the keyboard: Tab to a deal's link scrolls it
    into view, and the arrow keys scroll while a link has the focus;
  - the title line and its buttons are outside the scrolling part, so they are always visible;
  - **the free space at the end of the page follows the panel**: it always comes from the measured
    height. When the panel is small, the space is small; when the panel is gone, or on Home or a phone,
    there is none.
- **Focus in the panel**: if the focused link goes away (new content, small on a phone), the focus goes
  to the panel's button; if the panel goes away, to the page's heading. It never takes the focus when
  it appears.
  - *(2026-12-24, analyze.)* Only the record pages and the Convert page have a heading that can get the
    focus. So the panel sets `tabindex="-1"` on the page's `h1` before it focuses it. A screen without an
    `h1` ("The requested item was not found.", a page still loading) uses `<main>` in the same way.
- *(2027-01-01, developer, E2, E3.)* **Dragging** (tablet and PC):
  - **Pointer events**, one code for mouse and finger: `pointerdown` on the title line, `setPointerCapture`, `pointermove`,
    `pointerup`. A `pointerdown` on a button is ignored. A drag begins only after 5 px. `pointercancel` ends the drag at the
    last place. The title line has `touch-action: none`, otherwise the finger scrolls the page, and `user-select: none`.
  - **The page area is measured**: left = the left edge of `<main>` (so the sidebar, shown or hidden, is counted); top = the
    height of the header; right and bottom = the edges of the window without its scroll bars. The header is not sticky
    and scrolls away, but the top limit stays: otherwise the panel would cover it when the user scrolls back.
  - **Measured again** when the window, the header, `<main>` or the panel changes its size (`ResizeObserver` and `resize`).
    Then the shown place is moved inside. The saved place does not change.
  - **The same small gap to the edges everywhere.** So a panel dragged completely into a bottom corner is exactly in that
    corner. It is then saved as this corner, and the rules of the corner are valid.
  - **Saved**: one key, `left`, `right`, or two numbers for a free place (the distance of the upper left corner of the panel
    from the left and the top of the window). Saved at the end of a drag and by the button. Anything that is not one of
    the two words or two finite numbers means bottom right.
  - **In a corner** the panel is fixed to the bottom, so it grows upwards. At a free place it grows downwards and is moved
    up when it would leave the page area.
  - **The maximum height** is never more than the space between the header and the bottom of the window.
  - *(2027-01-01, developer, analyze A3.)* **A window that is too small for the panel**: the top and left limits win. The panel never
    covers the header or the menu, and it may go past the bottom or right edge.
  - The calculation is in small functions without React (`frontend/src/panelPlace.js`), so `npm test` can check it.
- *(2027-01-01, developer, E3.)* **Free space and focus with a free place**: the free space at the end of the page follows the
  height of the panel **in every place**. `scroll-padding-bottom` and the `focusin` rule are used only in the two bottom
  corners; at a free place the page does not scroll by itself.
- *(2027-01-01, developer, E3.)* **Layers.** In `styles.css` today only three things have a layer: the board's message area (2),
  the dimmed page (9) and the phone menu (10). The panel gets 1, so it would cover everything without a layer.
  - **These get `position: relative` and `z-index: 2`**: `.undo-bar`; `.alert` (the messages at the top of a page, in a form, at
    an Activity, and the notices); `.duplicate-warning` (the warning about duplicates, which does not use `.alert`).
  - They stay below 9 and 10, so the open phone menu is still above them. `<main>` has no layer of its own, so all these
    numbers are compared directly.
  - The board's message area keeps 2. An `.alert` inside it stays inside its layer.
  - Dialogs are opened with `showModal()` and are above everything without a number.
  - The small error next to a form field is a part of the page, not a message in this sense. It gets no layer.
- *(2027-01-01, built in phase 7.)* **How it was built**, where the text above leaves it open:
  - **Small: 220 px**, not 210 px. Calculated: 113 px for the border, the grip, the gaps and the two buttons, and 98 px for
    動きのない商談 (7 characters of 14 px).
  - The place is written directly to the element, so a drag does not render the page. Both corners use a measured `left` too; only
    `bottom` or `top` is different. The gap of 16 px is now only in `panelPlace.js` (`GAP`).
  - Key `tecnos_crm_quiet_panel_place`: `left`, `right` or whole numbers such as `120,300`.
  - `--quiet-panel-space` is only the free space at the end of the page. `scroll-padding-bottom` has its own
    `--quiet-panel-scroll`, which is 0 at a free place and during a drag.
  - When the window becomes a phone during a drag, the drag ends and nothing is saved.
  - The `focusin` rule also ends its "mouse button is down" at a `keydown`: after a drop-down list was opened with the mouse, the
    browser may send no `pointerup`.
- *(2027-01-01, developer, E10; built in phase 5.)* **Layout and icon buttons**:
  - 290 px wide, small 210 px (phase 7: 220 px), 16 px to the edges of the window; white with a thin wine red border. The title line is wine red
    with white text and has room for the grip and a second button (phase 7), also when it is small and in Japanese.
  - One button with only a chevron (down "Make small", up "Open"), from `Icons.jsx`. Its name is the `aria-label` and the
    `title`. 32 x 32 px, on a phone 44 x 44 px, with a white ring inside the wine red line.
  - The free space is the measured height plus 24 px (`--quiet-panel-space` on `<html>`): 16 px under the panel and 8 px above it.
  - The `focusin` rule measures one frame later, after the browser and the page have scrolled. It does nothing while a
    mouse button is down: the page would move away under the click, and the list of a drop-down would close.
- **Alternatives**: a panel in every page (reloads and flickers); content in a module variable
  (survives a logout); a fixed bottom padding (wrong with long names or larger text).

## 11. Delete questions and Home: what changes in 001–004

- **Account**: "Its Activities will be deleted too." is added at the end of all four texts of
  `deleteQuestion` (Contacts failed to load, none, 1, several). **Opportunity**: "Delete <name>? Its
  Activities will be deleted too." Contacts and Leads keep "Delete <name>?". Delete does not wait for
  the Activities.
- **Documents with dated notes.** The notes in the earlier **specs** are already written. The others are
  written in the phase that makes them true, as in 004:

  | File | Change | Phase |
  |---|---|---|
  | 002 `quickstart.md` M5; 003 `quickstart.md` M9, M10; 004 `quickstart.md` M12 | the new questions | 2 |
  | 002 `contracts/api.md` (14), 003 `contracts/api.md` (28) | Activities are deleted too; `409 try_again`; the question | 2 |
  | 004 `research.md` §5 | 14 and 28 now also answer a deadlock with `409 try_again` | 2 |
  | 003 `research.md` §14 | the Opportunity's new question | 2 |
  | 001 `contracts/api.md` Errors | the two new 409 codes | 2 (`try_again`), 3 (`activity_no_next_action`) |
  | 001 `quickstart.md` M4; 003 `quickstart.md` M13 (c) | Home is My Day; "Use the menu to get started." is gone | 4 |
  | 003 `research.md` §16 (c) | the Home text is gone | 4 |

- **Tests that change**: `test_access_rules.py` (46–53) and `test_record_permissions.py` (46–53, a fifth
  argument for the request builders, the list test renamed), each with the phase that adds the
  endpoint. `conftest.py` gets `make_activity`. No other 001–004 test changes. There are no automated
  frontend tests, so no test checks the old Home text or the questions.
  *(2027-01-01:)* 53 is cut, so the lists end at 52. Frontend tests (`npm test`) exist since 011; none of them checks
  the Home text.
- **REVIEW.md** (phase 8): the locked read of Activities; an Activity's rules follow its record.

## 12. Where the spec and today's code do not fit

| # | Spec | Code today | Solution |
|---|---|---|---|
| 1 | "(inactive)" after an owner's name (FR-019) | the `owner` in all answers has only `id` and `full_name` | 46 and each Activity send their own owner object with `is_active`; the 002–004 answers do not change. *(2026-12-28: since 005 phase 3 the four full objects also have `owner.is_active`.)* |
| 2 | today in Japan in the form (US1-1) | the frontend has no "today" (003 §6 leaves it to the server) | `todayInJapan()`, only to fill in the field |
| 3 | hidden record → "not found" (US4-3) | lists 15 and 23 answer `[]` | 46 answers 404; 15 and 23 stay |
| 4 | never a server error (FR-040) | a deadlock gives 500 outside Convert | `409 try_again` for 47–50, 53, 14, 28 |
| 5 | nothing of the old user is shown after another login (FR-048) | a login in a second tab does not remove the Layout | content tied to the token (§10) |
| 6 | a reload keeps the open form (FR-011) | a 404 on the page's own reload replaces the whole page | accepted (§8) |
| 7 | the day in Japan of the last change (FR-026) | `clock.py` has only "today" | `clock.jst_date()` |
| 8 | focus on the section's heading (FR-047) | only `h1` has the "no ring" style for this | the same style for the section's `h2` |
| 9 | four question texts | the spec shows the text with 2 Contacts only | the sentence is added to all four |
| 10 | the form works when the section failed (US1-14) | fixed lists are loaded from the server | the types are in the frontend (§8) |

## 13. Later features

Nothing is built for them now.

- **008** can call `activity_service.list_for_record(db, user, record)` (newest first, only visible
  ones) and `deals.last_contact`.
- **010** can insert Activities with old dates through the model, and set `updated_at` directly (it is
  only set in Python, when no value is given). Logging does not change `updated_at`, so the order does
  not matter. There is no CHECK, so the script must set exactly one link.
- **005** changes only `permissions.py` for the rights. It may later hide buttons the user may not use.

## 14. Libraries

None. `ResizeObserver` and `Intl` are built into the browser.
