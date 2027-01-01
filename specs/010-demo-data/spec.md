# Feature Specification: Demo Data and a Full Check of the App

**Feature Branch**: `010-demo-data`

**Created**: 2027-01-01

**Status**: Clarified (D1 to D19)

**Input**: User description: "Demo data and a full check of the app. A command fills a separate demo database with invented
Japanese sales data, and a second command starts the app with this database." (Decisions D1 to D14 given by the developer on
2027-01-01.)

**Why**: on January 5, 2027 the app is presented. Every screen must look like a real sales team uses it, and the data of the
developer's daily work must stay untouched. The same data is used for one last check of the whole app.

## Clarifications

### Session 2027-01-01

Decisions of the developer, made before this spec was written:

- **D1**: The demo database is `tecnos_crm_demo`. It exists, is empty, and the normal database user has all rights on it.
- **D2**: The records are in Japanese: companies, people, deal names, notes of Activities. Stored fixed values (stages, types,
  Forecast) stay English as today. All names are invented, no real company; email addresses use only example.com.
- **D3**: Medium amount: about 20 Accounts, 30 Contacts, 40 Opportunities, 20 Leads, and the Activities that D8 needs.
- **D4**: Eight users: 1 Administrator, 1 CEO, 2 Sales Managers, 4 Sales Reps. The known people stay: Sato (CEO), Mari (Sales
  Manager of Ken and Rin), Ken, Rin and Taro (Sales Reps). New: the Administrator, a second Sales Manager (Taro's manager) and a
  fourth Sales Rep in the team of Taro.
- **D5**: One password for all demo users. It is typed twice in the terminal when the command runs, with the password rules of 001.
  It is never in code, documents, output or logs.
- **D6**: The command works only on the database with exactly the name `tecnos_crm_demo` on this PC. For every other one, also the
  normal and the test database, it refuses before it changes anything.
- **D7**: It can run again at any time. Before it removes the old demo data it asks for a clear confirmation. Afterwards the result
  is complete, or nothing has changed that leaves half of the data without a message.
- **D8**: The data contains at least:
  - from 011: overdue Opportunities of at least two owners, several in Negotiation with different amounts, two with the same amount,
    some without an amount, closed ones inside and outside the last 30 days, one whose Account its owner may not see;
  - from 007: each Forecast choice, an overdue deal with an amount, an open deal without an amount, a Won deal of this month, one
    after the last month of the chart, and money in each of the six months;
  - from 008: some deals with a realistic history in Japanese, one old open next action, one deal with more than 30 Activities;
  - from 013: one user who sees more than 50 Activities;
  - from 004: Leads in every stage, also converted ones with their Account, Contact and Opportunity, and one open Lead that matches
    an existing Account or Contact (duplicate warning);
  - for 009 part 2: follow-ups due today, overdue and later, done and not done, and quiet deals (open, no change and no Activity for
    14 days).
- **D9**: All dates are counted from today in Japan time, and the data is right on every day of a month, also on the first and the
  last one. No Activity, closed date or creation time is in the future. The records are the same in each run; only the dates move.
- **D10**: Each Activity belongs to exactly one Account or one Opportunity. The command makes sure of it, and a test checks it.
- **D11**: A second command starts the app with the demo database on the normal port. The normal start command does not change, and
  nobody has to edit a settings file to change between the two.
- **D12**: A login of the normal app is not valid in the demo app, and the other way round. Otherwise the browser could be logged in
  as another person after the change.
- **D13**: The command can also create only the eight users, without records. This is for the open check "No Accounts yet" (003
  quickstart M2).
- **D14**: The answers of the API are not kept by the browser (the open point "Cache-Control" in `PROJECT_CONTEXT.md`), with the
  smallest change.

Answers of the developer to the five open questions of the first version (`/speckit-clarify`):

- **D15**: The eight users have invented Japanese full names, as all other records, and short Latin email addresses: aiko, sato,
  mari, jun, ken, rin, taro and nao, each @example.com. The three new people of D4 are Aiko (Administrator), Jun (Sales Manager of Taro
  and Nao) and Nao (Sales Rep). The plan fixes the full names.
- **D16**: The command has no logged-in user, so it writes directly, like the setup command of 001. For every record it asks the central
  permission layer if this user may own it, and it stops before it saves anything when the answer is no. The plan records this in its
  Constitution Check as an accepted case of principle III: it is a command on the developer's PC and no endpoint, and it works only on
  the demo database.
- **D17**: Ken is the main login in the presentation; then Mari and Sato show the roles. Ken owns the deals with the best histories, the
  deal with more than 30 Activities, the old open next action, follow-ups due today and four quiet deals. One deal of Ken has both a
  good history and the old open next action (TC-07).
- **D18**: The plan lists all invented company names. Each one is searched once on the web before the code is written, at most 10
  minutes together, and a name that a real company uses is replaced. Only the name itself is searched, nothing about this project.
- **D19**: SC-003 of 003 and SC-003 of 004 are checked by hand with the demo data and then closed. The automated tests of 003 and 004
  already measure the large amounts.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Fill the demo database (Priority: P1)

The developer runs one command, types a password twice, and the demo database contains a small, realistic Japanese sales company.

**Why this priority**: without the data there is nothing to present and nothing to check.

**Independent Test**: run the command on the empty demo database, and compare the numbers and the special records with FR-009 to FR-018.

**Acceptance Scenarios**:

1. **Given** the empty demo database, **When** the developer runs the command and types the same valid password twice, **Then** all
   records are there, and the command shows how many of each kind it made and the email addresses of the eight users, but no password.
2. **Given** a database with any other name, also the normal or the test database, or a database on another computer, **When** the
   command runs, **Then** it refuses with a message, and nothing in that database has changed.
3. **Given** the demo database with data, some of it changed by hand, **When** the developer runs the command again and confirms,
   **Then** the old data is gone and exactly the same records as in the first run are there, with the dates counted from today.
4. **Given** the demo database with data, **When** the developer does not confirm, **Then** nothing changes and a message says so.
5. **Given** two different passwords, or one that breaks the rules of 001, **When** they are typed, **Then** a message says what is
   wrong, and the old data is still there.
6. **Given** a run that fails while it fills the data, **When** it ends, **Then** a message says that it failed, and the data from
   before is unchanged.
7. **Given** today is a normal day, the first or the last day of a month, **When** the command runs, **Then** every special record of
   FR-013 to FR-018 is there and no date breaks FR-019 to FR-021.
8. **Given** the filled database, **When** all Activities are checked, **Then** each one has exactly one Account or one Opportunity,
   never both and never none.
9. **Given** the data names an owner who may not own such a record (for example the CEO), **When** the command runs, **Then** it stops
   with a message, and the data from before is unchanged.

---

### User Story 2 - Start the app with the demo data (Priority: P1)

The developer stops the normal app, starts the demo app with one command and presents it: first as Ken, then as Mari and Sato to
show the roles (D17). Later the normal app is started as always.

**Why this priority**: the data is only useful when the app shows it, and a mistake in front of the audience must be impossible.

**Independent Test**: log in to the normal app, change to the demo app, and back.

**Acceptance Scenarios**:

1. **Given** the filled demo database, **When** the developer starts the demo app, **Then** the same address in the browser shows the
   app with the demo data, and the terminal says clearly that this is the demo database.
2. **Given** a user logged in to the normal app, **When** the demo app runs instead and the page is used or refreshed, **Then** the
   login page appears and no data is shown; the other way round it is the same.
3. **Given** the demo app was used, **When** the normal app is started with its normal command, **Then** it shows the normal data, and
   no settings file was edited.
4. **Given** the demo database has no tables or no users yet, **When** the demo app is started, **Then** it does not start and a message
   says to fill the database first.

---

### User Story 3 - Check the whole app once (Priority: P1)

The developer goes through one short list, TC-01 to TC-08, with the demo data and writes down each result.

**Why this priority**: each feature was checked alone. This is the one check of everything together before the presentation.

**Independent Test**: the list in "The full check of the app", in at most about 30 minutes.

**Acceptance Scenarios**:

1. **Given** the demo app, **When** the developer does TC-01 to TC-08, **Then** each has a written result (OK, or what was wrong).
2. **Given** a result that is wrong, **When** it stops or confuses the presentation, **Then** it is fixed before the merge; any other
   one is written down and the developer decides.

---

### User Story 4 - Only the users, without records (Priority: P2)

**Why this priority**: one open check of 003 needs an app without any Account. It takes one minute, but is not possible otherwise.

**Independent Test**: create only the users, log in and open "New Opportunity".

**Acceptance Scenarios**:

1. **Given** the demo database, **When** the developer runs the command for users only, **Then** the eight users exist, there is no
   Account, Contact, Opportunity, Lead or Activity, and every rule of User Story 1 about refusal, password and confirmation holds.
2. **Given** only the users, **When** Ken opens "New Opportunity", **Then** the page says "You need an Account first." with the link
   "New Account".
3. **Given** only the users, **When** the developer then runs the command for all data and confirms, **Then** the result is the same as
   in User Story 1.

---

### User Story 5 - Answers are not kept on the PC (Priority: P3)

**Why this priority**: customer data must not stay in the browser's storage on a shared PC. It is a small change of an open point.

**Independent Test**: open some pages and look at the browser's list of requests.

**Acceptance Scenarios**:

1. **Given** a logged-in user, **When** pages are opened, left and opened again, **Then** every answer comes from the server and none from
   a copy that the browser kept; the app works as before.

### Edge Cases

- The settings of the normal app or of the tests already name `tecnos_crm_demo`: the command refuses, because this database would then
  be the normal or the test database (D6).
- A similar name, such as `tecnos_crm_demo2`, or the right name on another computer: refused.
- The command runs shortly after midnight in Japan: nothing that happened "today" gets a time later than now.
- On the first day of a month a Won deal of this month is closed today, because no other day of this month has passed.
- On the last day of a month an open deal of this month is expected today. It is not overdue.
- The chart goes over the end of a year, and the months have 28 to 31 days: the dates follow calendar months, not a fixed number of days.
- The demo data gets older: a follow-up "due today" is overdue tomorrow. The special records are right on the day of the run (FR-022).
- A demo user was blocked after wrong passwords, or got another password during practice: a new run repairs it.
- The demo app is open while the command runs: afterwards everybody logs in again, or the run fails with a message and changes nothing.
- The normal app still runs when the demo app is started (or the other way round): the second one does not start, because the port is in
  use, and the first one keeps running.
- The MySQL server is not running: a short message, without the address or the password of the database.

## Requirements *(mandatory)*

### Functional Requirements

**The command and its safety**

- **FR-001**: There MUST be one command that fills the demo database, and a choice in it to create only the eight users (D13).
- **FR-002**: The command MUST work only on the database with exactly the name `tecnos_crm_demo` on this PC. It MUST check this before
  every change, also before it makes tables, and refuse every other database with a message (D6).
- **FR-003**: It MUST also refuse when the settings name this database as the normal or the test database.
- **FR-004**: When the demo database already has users or records, the command MUST say that they will be removed and ask for a
  confirmation. Only the typed word `yes` continues; everything else, also an empty answer, ends it without a change.
- **FR-005**: The password MUST be typed twice without being shown and follow the rules of 001. It MUST NOT be in the code, the
  documents, the output, the logs or the command line. Only its hash is stored (D5).
- **FR-006**: All questions MUST come before the first change of data. Removing the old data and writing the new data MUST happen
  together: both, or neither with a message (D7).
- **FR-007**: The command MUST bring the tables of the demo database up to date by itself, also when it is empty. When this step fails,
  the message MUST say so.
- **FR-008**: No message may show the password or the address of the database with its password. At the end the command MUST show the
  number of records of each kind and the eight email addresses with their roles.

**The users and the records**

- **FR-009**: The data MUST have exactly these eight active users (D4, D15): Aiko (Administrator), Sato (CEO), Mari and Jun (Sales
  Managers), Ken and Rin (Sales Reps under Mari), Taro and Nao (Sales Reps under Jun). Each has an invented Japanese full name and the
  short Latin name as email address (`ken@example.com`). All have the same password.
- **FR-010**: The data MUST have 18 to 22 Accounts, 27 to 33 Contacts, 36 to 44 Opportunities, 18 to 22 Leads and 80 to 130 Activities.
  The exact numbers are fixed in the plan and are the same in each run.
- **FR-011**: All texts that users would type MUST be Japanese, and all names invented. Email addresses and websites MUST use only
  example.com. Phone numbers MUST be clearly not real (for example 03-0000-0001). Fixed values stay English as stored today (D2).
  No company name may be the name of a real company, also not in a Lead; each one is checked before the code is written (D18).
- **FR-012**: Every record MUST follow the rules of the app, as if it had been typed in: allowed values, lengths, an amount and a closed
  date for a Won deal, a reason for a Lost deal and for "Not a fit", no due date without a next action. Its owner MUST be a user who may
  own such a record; so the CEO owns nothing and logged no Activity. The command MUST ask the central permission
  layer about this for every record, and stop with a message before it saves anything when the answer is no (D16). Each Sales Rep MUST have own records of every kind.

**The special records** (D8; one record may serve several points)

- **FR-013** (011): overdue Opportunities of at least two owners in Mari's team (TC-04); at least three in Negotiation with different
  amounts, also in her team; two with the same amount; at least two without an amount; at least two closed in the last 30 days and two closed earlier, each time Won and Lost; one
  whose Account its owner may not see.
- **FR-014** (007): at least one open deal with each Forecast choice; an overdue one with an amount that counts; an open one without an
  amount; a Won one of this month; one expected after the last month of the chart. In the chart of the CEO each of the six months MUST be
  more than ¥0, and the chart of each Sales Rep MUST NOT be empty.
- **FR-015** (008): at least three open deals with a history in Japanese of five or more Activities that fit together as a story; one of
  these three also has an open next action that was due more than 30 days ago; one deal with more than 30 Activities. All of them
  belong to Ken (D17).
- **FR-016** (013): the CEO MUST see more than 50 Activities, and every type (call, visit, email, note) MUST be there.
- **FR-017** (004): Leads in each of the five stages; at least two converted ones, each with its Account, Contact and Opportunity; one
  open Lead whose match with an existing Account or Contact its owner can see.
- **FR-018** (009 part 2): follow-ups due today, overdue and later, and some marked as Done, on Accounts and on Opportunities, and at
  least two of those due today belong to Ken (D17); at least five quiet deals, four of them of Ken, so that the
  panel with the top 3 has to choose. At least one open deal MUST NOT be quiet.

**The dates**

- **FR-019**: All dates MUST be counted from today in Japan time. All special records MUST be there on every day of a month, also on the
  first and the last one (D9).
- **FR-020**: No Activity date, closed date, creation time, change time or time of a conversion may be in the future.
- **FR-021**: The times MUST fit together: a record is not older than the Account it belongs to, an Activity is not before its record was
  created, a closed date is not before the creation, and a change is not before the creation.
- **FR-022**: The records, their texts, amounts and owners MUST be the same in each run; only the dates and times move. The special
  records are right on the day of the run, so the command is run again on the day they are needed.
- **FR-023**: Every Activity MUST belong to exactly one Account or one Opportunity. The command MUST check this before the data is
  saved (D10).

**The demo app**

- **FR-024**: A second command MUST start the app with the demo database at the normal address. The normal start command and the settings
  file stay as they are (D11).
- **FR-025**: The second command MUST say in the terminal that the demo database is used. It MUST NOT start when this database does not
  pass FR-002 and FR-003, or when its tables or users are missing; the message then names the command of FR-001.
- **FR-026**: A login of the normal app MUST NOT be valid in the demo app, and the other way round. The user then sees the login page (D12).

**The answers of the API**

- **FR-027**: The browser MUST NOT keep a copy of the answers of the API. Nothing else about the app changes (D14).

### Key Entities

- **Demo database**: a third database next to the normal and the test database. Its content is invented and can be replaced at any time.
- **Demo data**: the fixed set of users, Accounts, Contacts, Opportunities, Leads and Activities. Nothing new is stored about them: no
  new field and no mark "demo".

## The full check of the app

By hand, with the demo data, at most about 30 minutes together. The names of the records for each step stand in the quickstart, which
the plan writes. Old checks are not repeated. Start: the command for users only, then the demo app.

| No. | What | Steps | Expected result | Min. |
|---|---|---|---|---|
| TC-01 | Login and roles | 1. Be logged in to the normal app, change to the demo app, refresh. 2. Log in as Ken; open "New Opportunity" (users only). 3. Run the command for all data. 4. Log in as Ken, Mari, Sato and Aiko; look at the menu and the Opportunities. | 1. Login page, no data. 2. "You need an Account first." with "New Account". 3. Numbers and eight users, no password. 4. Ken sees only own records, Mari those of her team, Sato and Aiko (Administrator) all; only Aiko has "Users"; Sato has no "New" and no "Edit". | 6 |
| TC-02 | Accounts and Contacts | As Ken: 1. Open the list, search a part of a Japanese name. 2. Open an Account with Contacts. 3. Create a Contact there, edit it, delete it. | 1. Only matching rows, in under 2 seconds. 2. Contacts, Opportunities and Activities are there. 3. Each change is shown; the delete can be undone for 5 seconds. | 3 |
| TC-03 | Leads and Convert | As the owner of the matching Lead: 1. Look at each group of the list and search. 2. Open a converted Lead. 3. Open Convert for the matching Lead. 4. Convert it into the existing Account. | 1. Leads in every stage, each list in under 2 seconds. 2. Links to Account, Contact and Opportunity. 3. The match is shown in under 2 seconds. 4. The new Opportunity has the stage New and the existing Account. | 4 |
| TC-04 | Opportunities, board and filters | As Mari: 1. List: stage Negotiation, highest amount first. 2. "Overdue only", then one owner. 3. Board: compare one column with its number and total; move a card. 4. Mark a deal as Won. 5. As its owner, open the deal with the hidden Account. | 1. Right order. 2. Only overdue ones, of two owners, then of one. 3. Number and total fit, before and after; board and search in under 2 seconds. 4. Closed today, in the column Won; deals closed more than 30 days ago are only in the list. 5. "Account not available". | 5 |
| TC-05 | Activities | 1. As Sato: open Activities, "Show more", one filter. 2. As Ken: open the deal with more than 30 Activities; log a call with a next action for tomorrow; mark it as Done. | 1. The first 50, then the rest; the total number is right. 2. All are there, newest first; the new one is on top and Done. | 3 |
| TC-06 | Chart on Home | Open Home as Ken, Mari, Sato and Aiko. As Ken, change the Forecast of one deal to "Not counted". | There in under 2 seconds each time (007 SC-005). "Overdue" and money in six months for Sato; Sato and Aiko have the same sums, Mari and Ken smaller ones; both lines under the chart are there. The bar of Ken gets smaller. | 4 |
| TC-07 | AI assistant | As Ken: 1. "Prepare me for a visit" on the deal with a good history and the old open next action. 2. A rough note in "Log activity", then Cancel. | 1. A summary that fits the history and names the old open next action. 2. The form is filled in; nothing is saved. | 3 |
| TC-08 | Japanese and the phone width | Switch to 日本語. Open Home, the board, an Account, a Lead and Activities at 375 px. With F12 open, go to a list, away and back. | All texts of the app are Japanese, nothing scrolls sideways, no long name breaks the layout. Every answer of the API comes from the server, none from the browser's cache. | 2 |

**Open points that this list closes** ("With the demo data (010)" in `PROJECT_CONTEXT.md`): "No Accounts yet" = TC-01; SC-003 of 003 =
TC-02 and TC-04; SC-003 of 004 = TC-03 (both by hand with this amount of data, D19); API answers in the
browser = TC-08; SC-005 of 007 = TC-06. "Run 010 again" stays open until after
009 part 2 and January 4 or 5.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: From the start of the command to the login in the demo app, a developer needs under 2 minutes, without the time for typing
  the password.
- **SC-002**: In 100% of the tests with another database, the command refuses and that database is unchanged.
- **SC-003**: In the tests for a normal day, the first and the last day of a month, 100% of the special records are there and no date is
  in the future.
- **SC-004**: Two runs give the same records: same number, names, amounts and owners.
- **SC-005**: No screen of the presentation is empty for Ken, Mari and Sato.
- **SC-006**: TC-01 to TC-08 take at most about 30 minutes, and each one has a written result.
- **SC-007**: All tests from before this feature pass, and none of them was changed.

## Tests and checks

- **pytest**, short: the refusal of other databases (FR-002, FR-003); the numbers and the special records (FR-009 to FR-018); the dates on
  a normal day, the first and the last day of a month (FR-019 to FR-021); exactly one Account or Opportunity for each Activity (FR-023);
  an owner who may not own the record (FR-012);
  the second run (FR-004, FR-006, FR-022). The tests use the test database, never the demo database.
- **By hand**: TC-01 to TC-08. They also cover the demo app (FR-024 to FR-026) and FR-027. The typed password (FR-005) is checked when
  the command runs for the first time.
- No old test changes. If one would have to change: stop and ask. The full suite runs once, before the merge.

## Assumptions

- The app runs on the developer's PC only, also in the presentation.
- The demo app uses the same AI key as the normal app. This is allowed, because all demo data is invented. TC-07 makes two real calls.
- For the first run on an empty database no confirmation is needed, because nothing is removed.
- Dates may fall on a weekend or a holiday. This is accepted.
- The demo data is written by the command itself and not through the screens, so its tests check the rules of FR-012.
  Who may own a record is also checked in each run, by the central permission layer (D16).
- `/speckit-checklist` is optional, because this is a small feature; `plan.md` records the choice.

**Out of scope**: a new screen, a button or a mark in the app for the demo data; an import; a new package; a migration; demo data in
English; large amounts of data for measuring speed (D19).

**Connected effects**

- **009 part 2** (My Day, quiet panel): the records of FR-018 are ready for it. After it is built, the command is run again and My Day and
  the panel are checked with each role. My Day shows only records that the user owns, so the follow-ups need owners who log in.
- **012** (stage bar): needs Leads and Opportunities in every stage, also Lost and "Not a fit". They are in the data (FR-013, FR-017).
  Each open stage of an Opportunity is there too.
- **014** (log of stage changes): the demo deals will have no automatic entries, because the command does not use the screens. Its spec
  decides if the command adds some, and if they count for the number of Activities in FR-010 and FR-015.
- **016** (licenses): the eight users use 4 of 4 CRM Platform seats and 4 of 5 Standard seats, so one more Sales Rep fits and a second
  CEO does not. The command must then keep within the seats.
- **Every later feature with a new required field or a migration** must also change the demo data. The command itself brings the tables up
  to date.
- **Practice**: demo data that was changed during practice is repaired by running the command again. It is run again on January 4 or 5,
  best in the morning of January 5, because "due today" is only right on the day of the run.
- **001**: the demo app is a second way to start the app; the README gets both commands when 010 is built.
- **003, 004, 007 and 013**: their open points are closed by the list above.
- **008**: `tests/manual_ai.py` (the stand-in for the AI) still uses the normal data and does not change.

**Dependencies**: 001 (users, password rules), 002, 003, 004, 005, 007, 008, 009 part 1, 011, 013, 015. All are merged.

## Notes for the plan

Technical points, given by the developer or found in the code. They are no requirements.

- The environment wins over the settings file, as `tests/manual_ai.py` already uses it. Proposal: take the address of the normal database
  and change only its name, so no new setting is needed. The password in it must never be printed.
- With this proposal the name is always right, so the check needs more than the name: the computer in the address (this PC only), FR-003,
  and the name that the open connection itself reports. `tests/db_guard.py` shows how addresses are compared, but the app must not
  import from `tests`.
- `get_settings` and `get_engine` are cached, so the database must be chosen before anything of the app reads the settings.
- The tables come from the migrations, with `alembic/env.py` as it is, not from `create_all`. It reads the address from the settings.
- MySQL saves changes of tables at once and cannot take them back. So the migrations run first, and then the data is removed and written
  in one transaction. `TRUNCATE` also saves at once, so the rows are removed with `DELETE`.
- The row in `app_locks` comes from migration 0007 and must stay. `login_attempts` and `password_change_attempts` are emptied too.
- `updated_at` is set to now by default, so quiet deals need their own times. An update after the insert would set it to now again.
- The part that fills the data should take a session and a date, so pytest can use it with the test database. The check of the name stays
  in the command. It also needs the time of now (FR-020), for a run shortly after midnight.
- The signing key of the logins for D12 can be derived for the demo app, without a new setting. It must still pass the check of its
  length, and it must never be printed.
- The normal start command uses `--reload`, which starts a second process. If the demo command does this too, the choice of the database
  must reach it.
- For FR-012 and D16, `permissions.may_own_new` answers who may own a new Lead, Account, Contact or Opportunity. It does not know
  Activities (the answer is always no). For them the same layer is asked with `can(user, "create", "activity", record)`, where `record`
  is the Account or Opportunity.
- The Constitution Check records D16 as an accepted case of principle III.
- The plan fixes the full names of the eight users (D15) and lists all company names, also those of the Leads, for the search of D18.
- D14: the smallest change is `cache: 'no-store'` at the one `fetch` in `frontend/src/api.js`.
