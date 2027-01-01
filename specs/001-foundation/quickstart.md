# Quickstart and Validation: Foundation (001)

All commands are for PowerShell 5.1: run each command on its own line.

## Prerequisites

- uv, Node.js LTS, and MySQL 8 running locally.
- Two empty databases, created once in the MySQL client (type the root password into the
  terminal, never into chat):
  ```sql
  CREATE DATABASE tecnos_crm CHARACTER SET utf8mb4;
  CREATE DATABASE tecnos_crm_test CHARACTER SET utf8mb4;
  ```

## Backend setup

```powershell
cd backend
Copy-Item .env.example .env
```

Fill in `.env` (`DATABASE_URL`, `TEST_DATABASE_URL`, `JWT_SECRET`; see `.env.example` for the list).
`TEST_DATABASE_URL` must point at `tecnos_crm_test`, never at the real database, or the tests
refuse to run. Make a `JWT_SECRET` with the command below and paste the output into `.env`; the
backend refuses to start with a missing, short (under 32 characters) or placeholder secret.

```powershell
uv run python -c "import secrets; print(secrets.token_urlsafe(48))"
```

```powershell
uv sync
uv run alembic upgrade head
uv run python -m app.seed --name "Your Name" --email you@example.com
uv run uvicorn app.main:app --reload
```

Check: open `http://localhost:8000/api/health` and expect `{"status":"ok","database":"ok"}`.

## Backend tests

```powershell
cd backend
uv run pytest
```

Expected: all tests pass.

## Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Acceptance scenario coverage

Every acceptance scenario has either a pytest test (**T**) or a manual browser check (**M**).
US = user story; the number after it is the scenario number in spec.md.

| Scenario | How | Where |
|---|---|---|
| US1-1 correct login | T + M | test_login.py; M1 |
| US1-2, US1-3 same message | T | test_login.py |
| US1-4, US1-5 block and unblock | T | test_login_blocking.py |
| US1-6 admin password set lifts block | T | test_login_blocking.py |
| US1-7 logout, Back button | M | M2 |
| US1-8 expiry message | T + M | test_sessions.py; M3 |
| US1-9 login page while logged in | M | M1 |
| US1-10 inactive user, correct password, counts as failure | T | test_login_blocking.py |
| US1-11 unknown emails blocked the same way | T | test_login_blocking.py |
| US2-1, US2-2 setup command | T | test_seed.py |
| US2-3 no sign-up | M | M1 |
| US3-1..US3-6 layout, sidebar, home, 404 | M (US3-6 API part: T) | M4; test_errors.py |
| US4-1 pages redirect to login | M | M2 |
| US4-2 requests refused | T | test_access_rules.py |
| US4-3 health | T | test_health.py |
| US4-4, US4-5 permission check | T | test_permissions.py |
| US4-6 standard user refused | T + M | test_users_admin.py; M5 |
| US5-1..US5-11 user management | T + M | test_users_admin.py, test_sessions.py; M6 |
| US5-12 last active administrator (one change at a time; simultaneous changes are an accepted risk, not tested) *(2026-12-28, 005, phase 1: simultaneous changes are no longer an accepted risk; they are tested)* | T | test_users_admin.py; test_user_concurrency.py *(005, phase 1)* |
| US5-13 admin changes own password / email on Users page | T + M | test_sessions.py; M6 |
| US5-14 email change clears block on old email | T | test_login_blocking.py |
| FR-002 similar response time | T | test_login.py (unknown email still runs one password check) |
| FR-022 list visibility, user-management rule | T | test_permissions.py |
| US6-1..US6-4 own password | T + M | test_own_password.py; M7 |
| FR-015 72-byte maximum (incl. Japanese) | T | test_users_admin.py, test_own_password.py, test_seed.py |
| SC-001 login under 10 s, SC-006 first-time user | M | M1 |
| SC-002 create a user under 1 min | M | M6 |
| FR-026 JWT_SECRET startup check | T | test_config.py |
| FR-027 test-database guard | T | test_config.py |
| FR-024 own look; company style *(2026-12-23)* | M | M8 |
| US3-1, FR-017 header with icons; full name in the phone menu *(2026-12-23, T063)* | M | M9 |
| FR-003 failures at the same moment counted without lost updates; locked re-check *(2026-12-23, T064)* | T + M | test_login_blocking.py; M10 (5) |
| US6-5, US6-6, FR-016 limit on My Password *(2026-12-23, T065)* | T + M | test_password_change_blocking.py, test_own_password.py; M10 (2–4) |
| Logout race, late answers *(2026-12-23, T066)* | M | M10 (1, 6–8) |
| FR-026 numbers at least 1 *(2026-12-23, T067)* | T | test_config.py |
| Expired rows deleted *(2026-12-23, T068)* | T | test_attempt_cleanup.py |
| FR-016 note: no slow work for a correct guess during a block; the administrator's change wins over My Password; a change in another window *(2026-12-23, T069)* | T + M | test_password_change_blocking.py; M11 (2, 3) |
| One lock order (endpoint 9, email change) *(2026-12-23, T069)* | T + M | test_users_admin.py; M11 (3) |
| A row that gets a new failure during the cleanup is kept *(2026-12-23, T069)* | T | test_attempt_cleanup.py |
| A login email longer than 254 characters after lower-casing → 422, never 500 *(2026-12-23, T069)* | T | test_login.py |
| Late answers in a second tab, late 401 of a request without a token *(2026-12-23, T069)* | M | M11 (4, 5) |
| A login in another tab loads this tab again *(2026-12-28, T070)* | M | M12 |
| Half of a character pair in a full name or password → 422, never 500, not counted *(2026-12-28, T071)* | T | test_unsaveable_text.py |
| FR-017, FR-024 icons and our own logo *(2026-12-28, T072–T074)* | M | M13 (1–9) |
| FR-024 shorter hints *(2026-12-28, T075)* | M | M13 (10) |
| FR-024 the line under page headings in the built version; 003 FR-038 the board at 768 px *(2026-12-28, T076)* | M | M13 (11, 12) |

## Manual browser checks

- **M1 Login page**: no sign-up link. A wrong password shows "Email or password is incorrect.".
  The right password goes to Home. Opening `/login` again goes straight to Home.
  **Timing (SC-001)**: from the empty login page to Home, including typing, takes under 10
  seconds.
  **First-time user (SC-006)**: give someone who has not seen the app only the address and their
  login details; without help they log in, find Home and log out.
- **M2 Logout**: click "Log out", land on Login, press Back: you stay on Login. Typing
  `http://localhost:5173/users` sends you to Login.
- **M3 Expiry**: in DevTools, replace the saved token with an expired one (or set
  `JWT_EXPIRE_MINUTES=1` in `.env` and wait), click any menu entry, and see "Your session has
  expired. Please log in again." on Login.
- **M4 Layout**: the header shows "Tecnos CRM Cloud", your full name and "Log out". As an
  administrator the sidebar shows Home, Users, My Password; as a standard user it shows Home and
  My Password. Home greets you by name. `/nothing-here` shows "Page not found" inside the layout,
  with a link to Home.
  *(2026-12-23)* Since 003 the sidebar check is 003 quickstart M1 (Home, Accounts, Contacts,
  Opportunities, [Users], My Password), and the menu button, phone and tablet checks are 003
  quickstart M12–M14.
  *(2026-12-23, T063)* The header now uses icons: on tablet and PC it shows the menu icon,
  "Tecnos CRM Cloud", a person icon with your full name, and an icon with "Log out"; on a phone
  your full name is at the top of the opened menu and Log out is an icon. Checked in M9.
  *Note (2026-12-28, 005, phase 1)*: "Users" is in the menu only for the role Administrator. "A standard user" is now a
  Sales Rep, a Sales Manager or a CEO, here and in M5.
  *Note (2027-01-01, 009, phase 4)*: Home is now My Day. It still greets you by name ("Welcome, <full name>"); the sentence
  "Use the menu to get started." is gone. The menu entry is still "Home".
- **M5 Standard user**: typing `/users` shows "You do not have permission to do this.".
  *Note (2026-12-28, 005, phase 1)*: the same for each of the three other roles (005 quickstart M1).
- **M6 Users**: create a standard user and check it in the list (sorted by name, shows type and
  status). **Timing (SC-002)**: from clicking "New user" to the saved user in the list takes
  under 1 minute, and the new user can log in straight away. A duplicate email in different case shows the error next to Email. Then, with the new
  user logged in in another browser: change their email, then their password, then deactivate
  them. After each change, their next click goes to Login. Reactivate them: their old browser
tab still goes to Login, and they must log in again.
  Your own row offers no way to deactivate or demote yourself, and no user has a delete option.
  Set your own password on the Users page: you are sent to Login and must log in with it.
  *Note (2026-12-28, 005, phase 1)*: create a Sales Rep with a manager instead of a standard user (first make a Sales
  Manager). The list shows role and manager instead of the type. "Demote yourself" is now "change your own role". The
  checks of role and manager are 005 quickstart M1.
- **M7 My Password**: a wrong current password shows "Current password is incorrect.";
  confirmation that does not match shows an error; a valid change shows success and you stay
  logged in. Log out, and only the new password works.
- **M8 Company style** *(added 2026-12-23, T062, research.md §16)*:
  1. Login page: wine red button, a line under the heading. A wrong password shows a burnt
     orange message, clearly different from the button.
  2. Every page after login: no green left, except success messages and the "Active" badge.
     White page, font Meiryo UI (DevTools, Elements, Computed, "Rendered Fonts").
  3. A line under the page heading on a list, a record page, a form, Home and My Password. No
     line under "Contacts" and "Opportunities" on an Account's page.
  4. An Account's page: Edit (wine red) and Delete (burnt orange) are easy to tell apart. The
     same for an Opportunity.
  5. "Overdue" on the board, in the Opportunities list, in an Account's Opportunities section
     and on the Opportunity's page is burnt orange.
  6. Table headings, the "Inactive" badge and the hover on menu entries and white buttons are
     visible on white.
  7. Board at 1280 px with the menu shown: all six columns without sideways scrolling, no stage
     name broken, and a very large amount readable.
  8. Board: open "Move to..." and move the mouse over a stage (light wine red). Drag a card: the
     target column is marked.
  9. 375 px: the header shows the app name, full name, menu button and Log out, nothing cut
     off. The open menu and the cards look right.
     *(2026-12-23, T063:)* from now on the full name is at the top of the opened menu, not in
     the header, and the header is one row: see M9.
  10. 768 px: Users, Accounts, Contacts and Opportunities: no sideways page scroll, no normal
      word broken in the middle.
  11. Keyboard only: Tab through a form and the board; the focus is always visible.
- **M9 Header** *(added 2026-12-23, T063, research.md §17)*:
  1. 1280 px: menu icon, app name, person icon with your full name, icon with "Log out". All in
     one line and centred vertically.
  2. The menu icon hides and shows the menu. Its tooltip says "Hide menu" or "Show menu". The
     choice is remembered after a refresh.
  3. 768 px: the same as at 1280 px, nothing cut off.
  4. 375 px: one row with the menu icon, the app name and the Log out icon at the right edge.
     Nothing cut off.
  5. 375 px: open the menu: your full name is at the top, then Home and the other entries. A tap
     outside the menu closes it.
  6. A user with a very long full name: the name wraps in the header (PC) and in the menu
     (phone), never cut off.
  7. Log out works on PC and on a phone. The Back button stays on the login page.
  8. Keyboard only: Tab reaches the menu icon and Log out, each with a visible white ring. Enter
     and Space work. Escape closes the phone menu and the focus returns to the menu icon.
  9. The board at 375 px: the menu opens directly below the header and above the board.
- **M10 Review fixes** *(added 2026-12-23, T064–T068, research.md §18)*:
  1. Log in and out as usual. After the login you are on Home.
  2. As a test user on My Password: 5 times a wrong current password shows "Current password
     is incorrect.". The 6th try, with the correct one, shows "Too many wrong attempts.
     Changing your password is blocked for 15 minutes; please try again later.".
  3. The same user is still logged in, other pages work, and the user can log in from a private
     window.
  4. As an administrator, set a new password for this user. The user is logged out, logs in
     with the new password, and can change the password on My Password again.
  5. 5 wrong logins for a test user: the 6th try, with the correct password, is blocked. An
     administrator's new password lifts it.
  6. Logout race: DevTools, Network, "Slow 4G". Click "Accounts" and then at once Log out. You
     stay on the login page, without flicker or jumping. Repeat 3 times. Then set "No
     throttling" again.
  7. Log out and log in as another user: the header shows the new user's name.
  8. In a second browser, an administrator deactivates the logged-in test user. The user's next
     click goes to the login page with "You have been logged out. Please log in again."
     Reactivate the user afterwards.
- **M11 After the review** *(added 2026-12-23, T069, research.md §18 (f))*:
  1. Log in and out as usual, at 1280 px and 375 px.
  2. My Password: change the password of a test user. You stay logged in, and after a logout
     only the new password works.
  3. As an administrator: change the email of a test user, then set a new password. Both work.
     Afterwards the user can log in only with the new email and the new password.
  4. Two tabs with the same login. In tab A: DevTools, Network, "Slow 4G", reload the page.
     While it loads, log out and log in again in tab B. Tab A shows the page or the login page,
     and never stays on "Loading…". Then set "No throttling" again.
  5. Click "Accounts" and at once Log out, with "Slow 4G": you stay on the login page. Then
     set "No throttling" again.
- **M12 A login in another tab** *(added 2026-12-28, T070, research.md §18 (g))*. Two tabs of the same
  browser, both logged in as user A:
  1. Tab 1 on an Account's page. In tab 2 log out: tab 1 does not load again. Log in as user B in tab 2:
     tab 1 loads again by itself and shows B's name in the header. It loads only once.
  2. The same with an open form with typed text in tab 1: the page loads again, the text is lost
     (accepted).
  3. Tab 1 on the page of a test record. Log out in tab 2 and type B's login there, but do not send it yet.
     Tab 1: Delete and confirm. Within the 5 seconds choose "Log in" in tab 2: tab 1 loads again, and the
     record is still there.
  4. Log out in tab 2 and choose a menu entry in tab 1: the login page.
  5. Tab 1 on the login page, log in in tab 2: tab 1 goes to Home.
  6. A normal login in one tab does not load the page a second time.

- **M13 Icons, logo and shorter hints** *(added 2026-12-28, T072–T075, research.md §19)*:
  1. Browser tab: the logo (wine red square, white steps, amber dot). If the old sign is still there, close the
     tab and open the app in a new one.
  2. Login page: the logo above "Tecnos CRM Cloud", and the line under the name as before.
  3. Header at 375, 768 and 1280 px: a white logo directly before the app name, in one row; nothing is cut
     off. A click on the logo does nothing. The menu icon, the person and Log out look and work as before
     (short M9).
  4. Menu at 1280 px and on a phone: an icon before every entry, all texts in one line below each other.
     The current entry is still marked.
  5. Buttons: a plus on every "New ..." and "Log activity"; a pencil on Edit; a bin on Delete, also of an
     Activity; a disk on every save button, also while it says "Saving…"; a magnifying glass on Search. The
     icon is in the middle of the text's height, and the buttons are as tall as Cancel or Clear next to
     them.
  6. Without icons: board cards and columns, table rows, page titles, dialogs, Cancel, Clear, Undo, Mark as
     Won, Mark as Lost, Mark as Not a fit, Reopen, Convert, Done, Not done, Save anyway, Move to.
  7. An Account's page: icons at Activities, Contacts and Opportunities. Log a Call, a Visit, an Email and a
     Note: each has its own icon before the type; the form's drop-down has none. The Convert page: icons at
     Account, Contact and Opportunity.
  8. Empty lists: a grey icon before "No Contacts yet." (a new Account), and in an empty group of the Leads
     list. "No records match your search." has no icon.
  9. Keyboard and sizes: Tab through a record page and a form: only the buttons and links get the focus, never
     an icon. "Done" and "Show all" still put the focus where they did (009 M5, short). 375, 768 and
     1280 px: no sideways page scroll; the board at 1280 px still shows all six columns.
  10. Texts: the Website hint, My Password, and the user page of yourself and of another user (research.md
      §19 (e)). The empty lists no longer say 'Use "New ..." ...'.
  11. *(T076)* The built version (`npm run build`, then `npm run preview`): on the Accounts list, one wine red
      line under "Accounts" and its button, over the full width.
  12. *(T076)* The board at 768 px: only the board box scrolls sideways, not the page.

  *Result (developer, 2026-12-28)*: items 1 to 10 passed, except the board at 768 px in item 9 (T076,
  checked again in item 12). Items 11 and 12 passed (developer, 2026-12-28), so **all of M13 passed**.
