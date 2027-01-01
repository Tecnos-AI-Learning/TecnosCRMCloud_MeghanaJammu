# Feature Specification: Foundation (Login, Users, App Layout)

**Feature Branch**: `001-foundation`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Feature 001 of Tecnos CRM Cloud: the foundation every later feature
builds on (login, users, app layout). Login with email and password, first administrator created
by a setup step, user management by administrators, app layout with header and sidebar, access
rules with one central permission check, and changing one's own password."

## Clarifications

### Session 2026-12-21

- Q: When may the setup step create the first administrator? → A: Only when no users exist at
  all; if any user exists, it creates nothing and reports that setup was already done.
- Q: Which changes end a user's existing logins? → A: When an administrator sets a new password
  for a user, changes their email, or deactivates them, all of that user's existing logins end
  and they must log in again; this also applies when an administrator does this to their own
  account on the Users page. When users change their own password on "My Password", they stay
  logged in.
- Q: Is blocking login per email (5 failed tries in 15 minutes) acceptable, given that someone
  could block a colleague on purpose? → A: Yes, accepted for this internal app.
- Q: Should a login expire a fixed 8 hours after logging in, or after 8 hours without use? → A:
  Fixed: 8 hours after logging in, whatever the user is doing; using the app does not extend it.
- Q: Can an administrator lift a login block early? → A: Yes, only indirectly: when an
  administrator sets a new password for the user, the block on that user's email is lifted. There
  is no separate unblock button.
- Q: Is there a maximum password length? → A: Yes, 72 bytes in UTF-8 (a Japanese character
  counts as 3 bytes), everywhere a password is set. Message: "Password must be at most 72 bytes
  (fewer if it has non-English characters)."
- Q: Does deactivating a user end their logins? → A: Yes. After reactivation they must always
  log in again.
- Q: Are there safety rules for running the system? → A: Yes: the system refuses to start
  without a proper login-signing secret, and automated tests refuse to run against the real
  database.

### Session 2026-12-21 (security checklist review)

Decisions from the reviewer of [checklists/security.md](./checklists/security.md):

- Q: Does an inactive user who enters the correct password count as a failed attempt? → A: Yes.
- Q: What happens to a block when an administrator changes a user's email? → A: Any failed-attempt
  count and block on the old email are cleared.
- Q: Does the central permission check also decide which records a user sees in lists? → A: Yes.
- Q: Does the administrators-only rule for user management go through the central permission
  check? → A: Yes.
- Q: Can the last active administrator be deactivated or demoted? → A: No. Message: "At least one
  active administrator must remain." A simple count before the change is enough; two
  administrators removing each other at the same moment is an accepted risk.
  *Note (2026-12-28, developer, 005): 005 ends this risk: changes of role, manager and status at the
  same moment can no longer leave the app without an active administrator
  (`specs/005-roles-access/spec.md` FR-012).*
- Q: Is the starting password typed twice when an administrator creates a user? → A: Yes,
  checked on the screen only, as on "My Password".

## User Scenarios & Testing *(mandatory)*

The users are sales staff and administrators in one company. There is no public sign-up: every
account is created either by the setup step (the first administrator) or by an administrator.

### User Story 1 - Log in and log out (Priority: P1)

A user opens the app, enters their email and password, and reaches the home page. They stay
logged in while they work, until they log out or their login expires.

**Why this priority**: nothing else in the app can be used without logging in.

**Independent Test**: with one existing active user, log in with the right email and password,
see the home page, log out, and confirm the app pages can no longer be opened.

**Acceptance Scenarios**:

1. **Given** an active user, **When** they enter their correct email and password, **Then** they
   are taken to the home page.
2. **Given** an active user, **When** they enter their email with a wrong password, **Then** login
   fails with the message "Email or password is incorrect."
3. **Given** no user has the entered email, **When** someone tries to log in with it, **Then**
   login fails with exactly the same message as in scenario 2.
4. **Given** 5 failed login attempts for the same email within 15 minutes, **When** a 6th attempt
   is made for that email (even with the correct password), **Then** it is refused with the
   message "Too many failed attempts. Login is blocked for 15 minutes; please try again later."
   (with the default settings)
5. **Given** login for an email was blocked, **When** 15 minutes have passed since the block
   started, **Then** the user can log in again with the correct password.
6. **Given** login for a user's email is blocked, **When** an administrator sets a new password
   for that user, **Then** the block is lifted at once and the user can log in with the new
   password.
7. **Given** a logged-in user, **When** they click "Log out", **Then** they return to the login
   page, and the app pages cannot be opened (for example with the browser's Back button) without
   logging in again.
8. **Given** a logged-in user whose login has expired, **When** they take any action, **Then**
   they are sent to the login page with the message "Your session has expired. Please log in
   again."
9. **Given** a user who is already logged in, **When** they open the login page, **Then** they are
   sent to the home page.
10. **Given** an inactive user, **When** they enter their correct email and password, **Then**
    login fails with "Email or password is incorrect." and the attempt counts as a failed attempt
    toward the block.
11. **Given** an email that belongs to no user, **When** 5 failed attempts are made with it
    within 15 minutes, **Then** the 6th attempt gets the same "Too many failed attempts..."
    message as a real email would.

---

### User Story 2 - First administrator from the setup step (Priority: P1)

When the app is installed, the person installing it runs a setup step that creates one
Administrator account, so the very first login is possible without any sign-up page.

**Why this priority**: without a first user, nobody could log in to create other users.

**Independent Test**: on an empty installation, run the setup step, then log in as the created
administrator.

**Acceptance Scenarios**:

1. **Given** a new installation with no users, **When** the setup step is run with an
   administrator name, email and password, **Then** one active Administrator user exists
   and can log in.
   *Note (2026-12-28, developer, 005): from 005 on, this user has the role Administrator
   (`specs/005-roles-access/spec.md` FR-010).*
2. **Given** at least one user of any type already exists, **When** the setup step is run (with
   any name, email and password), **Then** no account is created or changed, and the step reports
   that setup was already done.
3. **Given** the setup step has not been run, **When** anyone looks at the login page, **Then**
   there is no sign-up or "create account" option.

---

### User Story 3 - App layout (Priority: P1)

After logging in, every page has the same frame: a header with the app name, the logged-in
user's name and a "Log out" button, and a sidebar menu on the left. The home page is a simple
welcome page.

**Why this priority**: every later feature (accounts, opportunities, ...) adds its pages inside
this frame and its entry to this sidebar.

**Independent Test**: log in as an administrator and as a standard user, and check the header,
sidebar entries and home page for each.

**Acceptance Scenarios**:

1. **Given** a logged-in user, **When** any app page is shown, **Then** the header shows
   "Tecnos CRM Cloud", the user's full name, and a "Log out" button.
   *Note (2026-12-23, T063, research.md §17): from now on, on a phone (up to 767 px) the full
   name is at the top of the opened menu instead of in the header, and "Log out" is an icon
   whose accessible name and tooltip are "Log out". On tablet and PC this scenario is
   unchanged.*
2. **Given** a logged-in standard user, **When** they look at the sidebar, **Then** it shows only
   "Home" and "My Password".
3. **Given** a logged-in administrator, **When** they look at the sidebar, **Then** it shows
   "Home", "Users" and "My Password".
   *Note (2026-12-28, developer, 005): "standard user" now means a Sales Rep, a Sales Manager or a
   CEO: only the role Administrator has "Users" (`specs/005-roles-access/spec.md` FR-004).*
4. **Given** a logged-in user, **When** they open the home page, **Then** they see a welcome
   message that includes their name.
5. **Given** a feature that is not built yet (such as Accounts), **When** any user looks at the
   sidebar, **Then** there is no entry for it.
6. **Given** a logged-in user, **When** they open an address that does not exist in the app,
   **Then** they see a "Page not found" message inside the layout with a link back to Home.

---

### User Story 4 - Access rules and the central permission check (Priority: P1)

Everything except the login page and the system health check needs a logged-in, active user.
Every action on business records (added by later features), every decision about which records
a user sees in lists, and the administrators-only rule for user management go through one
central permission check. In this feature the check allows every active logged-in user to do
everything with business records, and lets only active administrators manage users.

*Note (2026-12-28, developer, 005): from 005 on, the check no longer allows everything: the role
decides (`specs/005-roles-access/spec.md` FR-002, FR-013). This also ends scenario 4 below.*

**Why this priority**: the constitution requires security by default, and later Profiles and
Roles features must be able to make the check stricter without changing other features.

**Independent Test**: try to open app pages and data without logging in (refused); call the
health check without logging in (works); confirm a deactivated user is refused by the check.

**Acceptance Scenarios**:

1. **Given** a visitor who is not logged in, **When** they open any app page other than the login
   page, **Then** they are sent to the login page.
2. **Given** a visitor who is not logged in, **When** they request any app data or action other
   than login and the health check, **Then** the request is refused with "Please log in.", using
   the app's standard error format.
3. **Given** no one is logged in, **When** the health check is requested, **Then** it answers that
   the system is running, and whether the database can be reached, without revealing any user or
   business data.
4. **Given** an active logged-in user, **When** the central permission check is asked whether they
   may read, create, edit or delete a business record, **Then** it answers "allowed", and when
   asked which records they may see in a list, it answers "all of them".
5. **Given** a user who has been deactivated, **When** the central permission check is asked
   about any action by them, **Then** it answers "not allowed".
6. **Given** a standard user, **When** they try to open the Users page or perform any user
   management action directly (not through the menu), **Then** they are refused with "You do not
   have permission to do this.", and nothing is changed.

---

### User Story 5 - User management by administrators (Priority: P2)

Administrators create users, see a list of all users, edit them, and deactivate or reactivate
them. Users are never deleted, because later features make them owners of records.

**Why this priority**: the company needs more than one user, but the app shell and login are
useful (and demonstrable) with only the first administrator.

**Independent Test**: as an administrator, create a standard user, log in as that user, then as
the administrator deactivate them and confirm they can no longer log in; reactivate and confirm
they can.

**Acceptance Scenarios**:

1. **Given** an administrator on the Users page, **When** they look at the list, **Then** they see
   every user (active and inactive) with full name, email, user type (Administrator or Standard
   User) and status (Active or Inactive), sorted by full name.
2. **Given** an administrator, **When** they create a user with full name, email, starting
   password (typed twice) and user type, **Then** the new user appears in the list as Active and
   can log in with that email and password.
   *Note (2026-12-28, developer, 005): in scenarios 1 and 2 the role, and for a Sales Rep the
   manager, replace the user type (`specs/005-roles-access/spec.md` FR-001, FR-006, FR-029).*
3. **Given** an existing user with email `a@example.com`, **When** an administrator creates or
   edits another user with email `A@Example.com`, **Then** it is refused with the message "This
   email is already used by another user."
4. **Given** an administrator creating a user, **When** a required field is empty, the email is
   not a valid email address, the starting password and its confirmation do not match, or the
   starting password is shorter than 8 characters or longer than 72 bytes, **Then** the user is
   not created and each problem is shown next to its field.
5. **Given** an existing user, **When** an administrator changes their full name or user type,
   **Then** the change is saved and shown in the list; the user stays logged in, and the new type
   takes effect at their next action. An administrator who is changed to Standard User while on
   an administrator-only page gets "You do not have permission to do this." at their next action
   there.
   *Note (2026-12-28, developer, 005): the role replaces the user type; a changed role or manager
   counts from the next request (`specs/005-roles-access/spec.md` FR-005). In scenarios 10 and 12,
   "Standard User" now means any other role.*
6. **Given** a logged-in user, **When** an administrator changes that user's email, **Then** the
   change is saved, all of that user's existing logins end (their next action sends them to the
   login page with "You have been logged out. Please log in again."), and they can log in only
   with the new email.
7. **Given** a logged-in user, **When** an administrator sets a new password for them (typing it
   twice), **Then** all of that user's existing logins end (their next action sends them to the
   login page with "You have been logged out. Please log in again."), and they can log in only
   with the new password.
8. **Given** an active user, **When** an administrator deactivates them, **Then** their status
   becomes Inactive, they cannot log in (they get the same "Email or password is incorrect."
   message), and all of their existing logins end (their next action sends them to the login
   page with "You have been logged out. Please log in again.").
9. **Given** an inactive user, **When** an administrator reactivates them, **Then** their status
   becomes Active, no login from before the deactivation works again, and they can log in again
   with their existing password.
10. **Given** an administrator, **When** they try to deactivate their own account or change their
    own user type to Standard User, **Then** it is refused with "Administrators cannot remove
    their own access."
11. **Given** any user, **When** anyone looks for a way to delete a user, **Then** no delete option
    exists.
12. **Given** exactly one active administrator, **When** any change would leave no active
    administrator (deactivating them or changing them to Standard User), **Then** it is refused
    with "At least one active administrator must remain." and nothing is changed.
13. **Given** a logged-in administrator, **When** they set their own password or change their own
    email on the Users page, **Then** the change is saved and all of their own existing logins
    end, including the current one, so they must log in again.
14. **Given** a user whose email has failed attempts or a block, **When** an administrator changes
    that user's email, **Then** the failed-attempt count and block on the old email are cleared.

---

### User Story 6 - Change own password (Priority: P3)

A logged-in user changes their own password by entering their current password first.

**Why this priority**: useful (for example, to replace the starting password given by an
administrator), but the app works without it because administrators can set passwords.

**Independent Test**: as any user, change the password on the "My Password" page, log out, and
log in with the new password.

**Acceptance Scenarios**:

1. **Given** a logged-in user, **When** they enter their correct current password and a new
   password (at least 8 characters) twice, **Then** the password is changed and a success message
   is shown, and they stay logged in.
2. **Given** a logged-in user, **When** they enter a wrong current password, **Then** the password
   is not changed and the message "Current password is incorrect." is shown.
3. **Given** a logged-in user, **When** the new password and its confirmation do not match, or
   the new password is shorter than 8 characters or longer than 72 bytes, **Then** the password
   is not changed and the problem is shown.
4. **Given** a user who changed their password, **When** they later log in, **Then** only the new
   password works.
5. *(Added 2026-12-23, review fix (b), T065)* **Given** a logged-in user who entered a wrong
   current password 5 times within 15 minutes, **When** they try again during the next 15
   minutes, even with the correct current password, **Then** the password is not changed and
   the message "Too many wrong attempts. Changing your password is blocked for 15 minutes;
   please try again later." is shown (with the default settings). The 5th wrong try itself
   still shows "Current password is incorrect.". The user stays logged in, and logging in is
   not blocked.
6. *(Added 2026-12-23, review fix (b), T065)* **Given** a user whose password change is blocked
   as in scenario 5, **When** an administrator sets a new password for them, **Then** the block
   is lifted: the user logs in with the new password and can change it on "My Password" again.

---

### Edge Cases

- Email is matched without regard to upper/lower case and with spaces at the start and end
  ignored, both at login and when checking for duplicates.
- Passwords are used exactly as typed, everywhere (login, setting, changing): they are never
  trimmed or changed in case.
- Failed-login counting is per email address, including emails that do not exist, so that
  blocking behaves the same for real and unknown emails (nobody can learn which emails exist).
- The 15-minute counting window starts at the first failed attempt (a fixed window, not a
  sliding one). When it has passed without a block, the next failure starts a new window.
- Attempts made during a block are refused without checking the password; they neither count as
  failures nor make the block longer.
- A successful login resets the failed-attempt count for that email.
- Failed attempts by an inactive user count the same as any other failed attempt, and so does an
  inactive user entering the correct password.
- Deactivating or reactivating a user does not change any failed-attempt count or block on their
  email.
- Two administrators edit the same user at the same time: the last save wins. (Two
  administrators removing each other at the same moment is an accepted risk; see Assumptions.)
  *Note (2026-12-28, developer, 005): no longer accepted, see `specs/005-roles-access/spec.md`
  FR-012.*
- If the database cannot be reached, users see "Something went wrong, please try again." (not
  technical details), and the health check reports the database as unreachable.
- If the setup step is run without a valid email, or with a password shorter than 8 characters
  or longer than 72 bytes, it refuses and creates nothing.
- Password length: the minimum counts characters (8 Japanese characters are enough), the maximum
  counts UTF-8 bytes: 72 English letters are allowed, but 25 Japanese characters (75 bytes) are
  refused with "Password must be at most 72 bytes (fewer if it has non-English characters)."
- If the setup step is run when only inactive users exist, it still refuses (setup was already
  done); an administrator account is never created a second time by the setup step.
- Passwords are never shown anywhere after they are entered, including the Users list, error
  messages, error reports and logs.
- *(Added 2026-12-23, review fix (a), T064)* Several failed logins for the same email at the
  same moment are all counted, without a lost count and without an error, but never more than
  the limit: an attempt that finds the email blocked after its password check gets the "Too
  many failed attempts..." message and is not counted. An attempt with the correct password
  whose email becomes blocked while its password is being checked gets that message too.
- *(Added 2026-12-23, review fix (b), T065)* The limit on "My Password" is separate from login
  blocking in both directions: wrong current passwords never count toward a login block, and a
  blocked login never blocks "My Password". Several tries on "My Password" at the same moment
  are counted the same way as failed logins (no lost count, never more than the limit). A new
  password that is refused for its length does not count as a wrong try.
- *(Added 2026-12-23, review fix (c), T066)* A user who logs out while a page is still loading
  stays on the login page: a late answer that belongs to the login before the logout never
  logs them back in, never sends them back and forth between the login page and Home, and
  never ends a new login made after it.
- *(Added 2026-12-23, independent review, T069)* A user changes their password on "My
  Password" while, at the same moment, an administrator sets a new password for them, changes
  their email or deactivates them: the administrator's change wins. Nothing of the user's
  change is saved, and the user gets "You have been logged out. Please log in again.". If the
  same user changes the password in two windows at the same moment, the first one is saved
  and the other gets "Current password is incorrect." without counting as a wrong try.
- *(Added 2026-12-28, developer, T070)* Two tabs of one browser: when someone logs in in one tab, every
  other open tab of the app loads again by itself and shows the user who is logged in now. Text typed in
  the other tab and not saved is lost; this is accepted. A logout in one tab changes nothing in the other
  tab until its next action, which goes to the login page as before.
- *(Added 2026-12-28, developer, T071)* A full name, a password at login or a current password on "My
  Password" that contains half of a character pair (only a direct request can send it) is refused next to
  its field with "This text contains a character that cannot be saved.", never with a server error. Such a
  login does not count as a failed login, and such a try on "My Password" does not count as a wrong try.

## Requirements *(mandatory)*

### Functional Requirements

**Login and sessions**

- **FR-001**: The system MUST let a user log in with email and password. The password MUST be used
  exactly as typed (never trimmed).
- **FR-002**: The system MUST give the same message, "Email or password is incorrect.", for an
  unknown email, a wrong password, and an inactive user (even with the correct password). The
  answer MUST take about the same time in all three cases, so timing does not reveal which emails
  exist.
- **FR-003**: The system MUST block login for an email for 15 minutes after 5 failed attempts for
  that email within a fixed 15-minute window that starts at the first failure (these three
  numbers are configured defaults; see Assumptions). During the block every attempt MUST be
  refused with "Too many failed attempts. Login is blocked for N minutes; please try again
  later.", where N is the configured block length (15 by default), without checking the password; these attempts MUST NOT count as
  failures or extend the block. This applies equally to emails that belong to no user. An inactive
  user's attempt counts as a failure even with the correct password. A successful login resets the
  count. When an administrator sets a new password for a user, the system MUST lift any block on
  that user's email and reset its count; when an administrator changes a user's email, the system
  MUST clear any count and block on the old email. Deactivation and reactivation MUST NOT change
  counts or blocks.
  *Note (2026-12-23, review fix (a), T064, research.md §18): failed attempts MUST be counted
  without lost updates, also when several arrive at the same moment; two first failures for an
  email MUST NOT cause an error. After the password check, every attempt (wrong or correct
  password) MUST check the block again; an attempt that finds the email blocked by then MUST be
  refused with the block message, without counting and without extending the block, so a burst
  of guesses at the same moment can never get past the limit. The attempt that reaches the
  limit still gets "Email or password is incorrect.". All other rules above stay the same.
  (Review fix (e), T068: after a failure has been counted, rows whose window has passed and
  whose block, if any, has ended are deleted; this changes no answer.)*
- **FR-004**: A login MUST expire 8 hours after the user logs in (a default that can be changed in
  configuration); using the app MUST NOT extend it. After expiry, the user's next action MUST send
  them to the login page with the message "Your session has expired. Please log in again."
- **FR-005**: The system MUST let a logged-in user log out, after which the app pages MUST NOT be
  usable in that browser without logging in again. Logout happens in the browser only (see
  Assumptions).
- **FR-006**: The system MUST NOT offer any self-registration or sign-up.

**First administrator**

- **FR-007**: The system MUST provide a setup step, run by the person installing the app, that
  creates one active Administrator (user type Administrator) with a given full name, email and
  password.
- **FR-008**: The setup step MUST work only when no users exist. If any user exists, it MUST
  create and change nothing and MUST report that setup was already done.

**Users**

- **FR-009**: Each user MUST have a full name, a unique email (case-insensitive), a password, a
  user type (Administrator or Standard User) and a status (Active or Inactive).
  *Note (2026-12-28, developer, 005): the user type is replaced by one of four roles, and a Sales
  Rep has a manager (`specs/005-roles-access/spec.md` FR-001, FR-006). The same is so in FR-007,
  FR-010 and FR-025.*
- **FR-010**: Administrators MUST be able to list all users, create users, edit a user's full
  name, email and user type, set a new password for a user, and deactivate or reactivate a user.
  When creating a user or setting a password, the administrator MUST type the password twice; the
  two entries are compared on the screen only.
- **FR-011**: Users MUST NOT be deletable by anyone.
- **FR-012**: An administrator MUST NOT be able to deactivate themselves or change their own user
  type to Standard User; the system MUST refuse with "Administrators cannot remove their own
  access."
  *Note (2026-12-28, developer, 005): "Standard User" now means any other role; the rule stays
  (`specs/005-roles-access/spec.md` FR-011).*
- **FR-028**: The system MUST refuse any change that would leave no active administrator
  (deactivating or demoting the last active one), with "At least one active administrator must
  remain." The check counts active administrators just before the change; changes happening at
  the same moment are not guarded (see Assumptions).
  *Note (2026-12-28, developer, 005): they are guarded from 005 on (`specs/005-roles-access/spec.md`
  FR-012).*
- **FR-013**: Standard users MUST NOT be able to view the Users page or perform any user
  management action; they MUST be refused with "You do not have permission to do this." This
  administrators-only rule MUST be decided by the central permission check (FR-022).
  *Note (2026-12-28, developer, 005): "standard users" now means Sales Reps, Sales Managers and CEOs
  (`specs/005-roles-access/spec.md` FR-004).*
- **FR-014**: An inactive user MUST NOT be able to log in, and an inactive user who is still
  logged in MUST be refused and sent to the login page at their next action.
- **FR-015**: Passwords MUST be at least 8 characters (Unicode characters) and at most 72 bytes in
  UTF-8 long, wherever a password is set (creating a user, an administrator setting a password,
  changing one's own password, the setup step). A shorter password MUST be refused with "Password
  must be at least 8 characters." and a longer one with "Password must be at most 72 bytes (fewer
  if it has non-English characters)." Passwords MUST be stored only in a protected (one-way
  hashed) form, never as plain text, and MUST NOT appear in any screen, error response, error
  report or log.

**Own password**

- **FR-016**: A logged-in user MUST be able to change their own password on "My Password" by
  entering their current password and the new password twice. A wrong current password MUST be
  refused with "Current password is incorrect." Changing their own password there MUST NOT end
  any of their existing logins.
  *Note (2026-12-23, review fix (b), T065, research.md §18): 5 wrong current passwords within a
  fixed 15-minute window that starts at the first wrong one MUST block changing the user's own
  password for 15 minutes (the same three configured numbers as FR-003, no new settings).
  During the block every try MUST be refused without checking the password, also with the
  correct one, with "Too many wrong attempts. Changing your password is blocked for N minutes;
  please try again later." (N = the configured block length); these tries MUST NOT count or
  extend the block. The 5th wrong try still gets "Current password is incorrect.". This limit
  is per user and MUST be separate from login blocking in both directions; the user stays
  logged in. A successful change, and an administrator setting a new password for the user,
  MUST clear the count and any block. A new password refused for its length (FR-015) MUST NOT
  count. Tries at the same moment are counted as in the FR-003 note (locked re-check).*
  *Note (2026-12-23, independent review, T069, research.md §18 (f)): the administrator's change
  always wins. If the current password was correct, but while it was being checked an
  administrator set a new password for the user, changed their email or deactivated them,
  nothing MUST be saved and the answer MUST be "You have been logged out. Please log in
  again." (as FR-025). If instead the user changed their password in another window at the
  same moment, nothing MUST be saved and the answer MUST be "Current password is incorrect.";
  this try MUST NOT count as a wrong try.*

**Ending logins**

- **FR-025**: When an administrator sets a new password for a user, changes a user's email, or
  deactivates a user, the system MUST end all of that user's existing logins, so their next
  action sends them to the login page with "You have been logged out. Please log in again.";
  logins ended this way MUST NOT work again, even after reactivation. This also applies when an
  administrator does this to their own account on the Users page (their current login ends too).
  Changes to full name or user type MUST NOT end logins.

**Safe operation**

- **FR-026**: The system MUST refuse to start if its login-signing secret is missing, shorter
  than 32 characters, or still the example value from the settings template.
  *Note (2026-12-23, review fix (d), T067, research.md §12): the system and the setup step MUST
  also refuse to start when the login length (`JWT_EXPIRE_MINUTES`) or one of the three
  blocking numbers (`LOGIN_MAX_FAILURES`, `LOGIN_WINDOW_MINUTES`, `LOGIN_BLOCK_MINUTES`) is
  below 1; the message names the setting.*
- **FR-027**: The automated tests MUST refuse to run if no separate test database is configured,
  or if the test database is the same as the real one, so tests can never empty the real data.

**App layout**

- **FR-017**: Every page after login MUST show a header with the app name "Tecnos CRM Cloud", the
  logged-in user's full name, and a "Log out" button, and a sidebar menu.
  *Note (2026-12-23, T063): from now on, on a phone the full name is shown at the top of the
  opened menu, not in the header, and "Log out" is an icon with "Log out" as its accessible
  name and tooltip. On tablet and PC the header shows the full name (after a small person
  icon) and "Log out" (with an icon). Details: research.md §17.*
  *Note (2026-12-28, developer, T072–T074): the app's own logo is shown directly before the app
  name, at every width. It is decoration, not a link. Every menu entry has an icon before its
  text; the text always stays, and no name changes. Details: research.md §19.*
- **FR-018**: The sidebar MUST show only sections that exist and that the user may use: "Home" and
  "My Password" for everyone, plus "Users" for administrators. Later features add their own
  entries.
  *Note (2026-12-28, developer, 005): the server tells the screen whether "Users" is shown; the menu
  has no role rule of its own (`specs/005-roles-access/spec.md` FR-027).*
  *Note (2026-12-22, 003): 003 adds a header button that hides and shows the sidebar; see
  `specs/003-opportunities/spec.md` FR-034, FR-035.*
- **FR-019**: The home page MUST be a welcome page that greets the user by name.
  *Note (2026-12-24, 009; corrected 2026-12-28): from part 2 of 009 on, Home is My Day (until then the
  welcome page stays; part 1 of 009 has only the Activities section): it still greets the user by name and shows
  their follow-ups due, overdue deals and quiet deals; see `specs/009-activities/spec.md` User Story 3,
  FR-020.*
  *Note (2027-01-01, 007): Home also shows the expected revenue, one chart by month, under the welcome
  (`specs/007-expected-revenue/spec.md` FR-014).*

**Access rules**

- **FR-020**: Every page and every data request MUST require a logged-in active user, except the
  login page, the login action and the health check. A request without a valid login MUST be
  refused with "Please log in."
- **FR-021**: The system MUST provide a health check, usable without logging in, that reports
  whether the system is running and whether the database can be reached, and reveals no user or
  business data.
- **FR-022**: The system MUST have one central permission check that decides (a) whether a user
  may perform an action on a kind of business record, where the actions are read, create, edit
  and delete; (b) which business records a user may see in lists; and (c) whether a user may
  manage users. Every later feature MUST use it for these decisions. In this feature it MUST allow
  every action and show all records to every active logged-in user, refuse everyone else, and let
  only active administrators manage users.
  *Note (2026-12-28, developer, 005): from 005 on, the check decides by role, manager and owner
  (`specs/005-roles-access/spec.md` FR-002, FR-013).*
- **FR-023**: All errors returned by the system MUST use the app's one standard error format
  (constitution, Technical Constraints), so screens can show error messages the same way
  everywhere. Error responses MUST NOT contain technical details (such as internal error traces,
  database messages or internal codes beyond the documented error code).

**Look and wording**

- **FR-024**: All names, wording and look MUST be the app's own; no Salesforce names, logos or
  design may be used.
  *Note (2026-12-23, company style): the app uses the look of our company's PowerPoint template:
  wine red as the main colour, a white background, dark grey text and the font Meiryo UI. The
  colour for errors, Delete and "Overdue" is clearly different from the wine red. Text has a
  contrast of at least 4.5:1 against its background. The company logo is not used unless the
  manager allows it. Details: research.md §16.*
  *Note (2026-12-28, developer, T072–T075): the app has its own logo, "Rising steps" (three rising
  steps and a dot, in our colours), in the header, on the login page and in the browser tab. It is
  not the company logo; the rule above for the company logo stays. Icons of one style stand before
  the text in the menu, on the most used buttons, at the types of Activities, at section headings and
  in empty lists. They come from a free icon library, only repeat what the text says, and are never
  shown without the text (except the menu button, and "Log out" on a phone, as in FR-017). No star
  and no crown is used. Some hints are shorter. Details: research.md §19.*

### Key Entities

- **User**: a person who can log in. Full name, email (unique, case-insensitive), protected
  password, user type (Administrator or Standard User), status (Active or Inactive), and when the
  user was created and last changed. Never deleted. Later features make users the owners of
  business records, and the Profiles feature replaces the user type.
  *Note (2026-12-28, developer, 005): this is now 005 Roles and access: a role and, for a Sales Rep,
  a manager.*
- **Login attempt record**: the failed-login count, window start and block time for an email
  address, used to enforce FR-003.
- **Password change attempt record** *(added 2026-12-23, review fix (b))*: the same three values
  for one user's wrong current passwords on "My Password", used to enforce the FR-016 limit.
- **Permission check**: not stored data but one central decision point: "may this user read,
  create, edit or delete this kind of record?", "which of these records may this user see?" and
  "may this user manage users?". In this feature: everything for every active user, and user
  management for active administrators only.
  *Note (2026-12-28, developer, 005): from 005 on, by role, manager and owner.*

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with valid credentials gets from the login page to the home page in under
  10 seconds, including typing.
- **SC-002**: An administrator can create a new user in under 1 minute, and that user can log in
  immediately afterwards.
- **SC-003**: 100% of app pages and data requests, other than login and the health check, are
  refused to visitors who are not logged in (checked against the full list of pages and requests).
- **SC-004**: The login error message and behaviour, including roughly the same response time,
  are identical for unknown emails and wrong passwords in 100% of tested cases.
- **SC-005**: After an administrator sets a user's password, changes their email or deactivates
  them, that user's very next action is refused, with no waiting period.
- **SC-006**: A first-time user, given only the app address and their login details, can log in,
  find the home page and log out without help.
- **SC-007**: A later feature can add a sidebar entry and use the central permission check without
  changing any page or rule defined in this feature.

## Assumptions

- Lockout limits (5 failed attempts in 15 minutes, 15-minute block) and session length (8 hours,
  about one working day) are defaults for an internal company app; they can be changed in
  configuration.
- Accepted risk: because blocking is per email, anyone who knows a colleague's email could block
  that colleague's login for 15 minutes by entering wrong passwords on purpose. This is accepted
  for an internal company app.
- Accepted risk: logout happens in the browser only. A login copied from the browser before
  logout would keep working until it expires (at most 8 hours). This is accepted for an internal
  company app.
- Accepted risk: if exactly two active administrators deactivate or demote each other at the
  same moment, both changes may succeed and leave no active administrator. This is very unlikely
  in one small company. Recovery is done by hand in the database (the setup step cannot help,
  because users already exist): set one administrator back to active.
  *Note (2026-12-28, developer, 005): this risk ends with 005 (`specs/005-roles-access/spec.md`
  FR-012).*
- When a login expires or is ended in the middle of a task, any unsaved input on the screen is
  lost; the user logs in again and re-enters it.
- There are no password rules beyond the length limits (no required mix of letters and digits,
  no ban on reusing the current password). Spaces are allowed and kept as typed.
- Security events (failed logins, blocks, deactivations) are not logged in this feature; audit
  history is out of scope.
- The app runs over plain HTTP only on the developer's PC. Any deployment beyond that MUST use
  HTTPS, because passwords and login tokens are sent with every request.
- An administrator is not forced to change the starting password; users can change it themselves
  with "My Password".
- There is no "remember me" option; closing and reopening the browser keeps the user logged in
  until the login expires or they log out.
- The user list is small (one company, fewer than 100 users), so no search or paging is needed in
  this feature.
- Only English wording is needed.
  *Note (2026-12-30, 015): English and Japanese since 015; see `specs/015-japanese/spec.md`.*
- The app is used in a desktop browser; a phone layout is not required.
  *Note (2026-12-22, 003): from 003 on, the login page and every page after login, including the
  001 pages, must work on a phone, a tablet and a PC; see `specs/003-opportunities/spec.md`
  User Story 9, FR-038.*
- Setting another user's password is part of "edit" because there is no email-based password
  reset (out of scope).
- Out of scope: accounts, contacts, opportunities, leads, profiles, roles, password reset by email,
  self-registration, audit history, and any Salesforce names or design.
- Dependencies: none (this is the first feature). Features 002 to 007 depend on this one
  (see PROJECT_CONTEXT.md section 4).
