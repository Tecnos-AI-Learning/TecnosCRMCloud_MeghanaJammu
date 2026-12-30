# Feature Specification: Roles and Access

**Feature Branch**: `005-roles-access`

**Created**: 2026-12-28

**Status**: Draft

**Input**: User description: "Four fixed roles replace the user type of 001: Sales Rep (own records;
cannot delete Accounts or Opportunities), Sales Manager (own records and those of the team), CEO (sees
everything, changes nothing), Administrator (everything, and manages users). Each record counts by its
own owner; Activities follow their Account or Opportunity; a hidden record behaves like one that does
not exist. Who may give a record to whom. Each Sales Rep has a manager, an active Sales Manager. Buttons
and links the user may not use are not shown, and the server always checks again. A read-only page 'Who
can do what' with the rights and the team tree. Convert and the duplicate warning with each role. Older
points of the reviews of 009 part 1 are closed. Licenses with a seat limit as the last part, the first
to be cut. Out of scope: roles made or changed in the app, deeper team levels, sharing, rights for
single fields, a team view." (Full list of decisions A to J given by the developer on 2026-12-28.)

## Clarifications

### Session 2026-12-28

All points are decisions of the developer (2026-12-28).

- Q: Who owns the new records when the converted Lead belongs to a CEO? → A: The user who converts. Such
  an owner is treated like an inactive one, and the role is checked at the moment of converting, as
  "active" is today (FR-032).
- Q: Which text does a refused owner get? → A: "Choose an owner from the list." for every refused owner. A
  Sales Rep who sends another owner gets "You do not have permission to do this." (FR-020, FR-023).
- Q: Do Deactivate, Reactivate and setting a password work for a Sales Rep without a manager? → A: Yes
  (FR-009).
- Q: Who owns a record that a Sales Manager creates? → A: Always the creator. The forms for a new record
  have no owner field; the Sales Manager gives the record away afterwards with Edit (FR-025).
- Q: What does a Contact show when its Account is hidden? → A: "Account not available", on its page, in the
  list and in its form; not in the duplicate warning and not on the Convert page (FR-017, FR-018).
- Addition: a Sales Rep who gets another role keeps their records, but the former manager no longer sees
  them (Edge Cases, "Special users").
- Addition: the order of the messages when several user rules are broken (Edge Cases, "Wrong values sent
  directly").
- Addition: "(inactive)" is shown only for an owner who really is inactive; the screen must be told so
  (FR-024, "For the plan").
- Addition: accepted, a record may end with an owner who is no longer in the choice, when that user changes
  at the same moment (Edge Cases, "Role or manager changes while someone works").

Smaller points settled from the existing documents *(2026-12-28, developer: all approved, also that record
numbers show roughly how many records exist)*:

- A value that is wrong by itself is answered before the permission, as in 002 to 004 and 009 (User Story
  3, scenario 8).
- The list of possible owners, asked for directly, has only the users the asking user may choose (FR-023).
- The hidden Account of a Contact, sent directly, is refused like an unknown one (FR-018).
- An Account that becomes hidden while a Contact form is open: the save is refused (Edge Cases, "Owner
  changes").
- Only an Administrator acting at the same moment as another one can meet the last-Administrator message
  (User Story 1, scenario 14).
- The numbers of Leads, Accounts, Contacts and Opportunities show roughly how many exist, as those of
  Activities do (FR-017).

### Checklist, 2026-12-28

Decided by the developer, or following from a decision that already exists (`checklists/access.md`):

- SC-012: two more reasons for which an old test may change *(developer)*.
- A save that the database stops because of another save: message, nothing saved, everything typed stays
  (FR-049). The plan had this already; the spec did not say it.
- A CEO or an Administrator who gets another role: written out in Edge Cases, "Special users". It follows
  from FR-002, FR-005 and FR-013.
- A refused new owner is answered without waiting (FR-023), because the answer must not show whether that
  user exists.

## User Scenarios & Testing *(mandatory)*

Until now every active user may do everything with business records. From this feature on, the **role**
decides what a user may do, and the role together with the **owner of the record** decides what a user
may see.

The examples use these people:

| Person | Role | Manager |
|---|---|---|
| Ken, Yui | Sales Rep | Mari |
| Taro | Sales Rep | Jun |
| Nao | Sales Rep | none ("No manager", existing user) |
| Mari, Jun | Sales Manager | - |
| Sato | CEO | - |
| Aiko | Administrator | - |

"Directly" means: with a request that does not use the screen. "Record" means a Lead, Account, Contact
or Opportunity. "Team" means the Sales Reps whose manager is that Sales Manager.

### User Story 1 - Roles and managers of users (Priority: P1)

An Administrator gives every user one of four roles, and every Sales Rep a manager. This replaces the
user type of 001. Everyone who could log in before can still log in.

**Why this priority**: every other story needs the role and the manager.

**Independent Test**: update an app that has administrators and standard users; check their new roles;
then create and change users with each role, and try every forbidden change on the screen and directly.

**Acceptance Scenarios**:

1. **Given** an app with administrators and standard users, active and inactive, **When** it is updated,
   **Then** every administrator is an Administrator, every standard user is a Sales Rep without a
   manager, and their emails, passwords, status and records are unchanged.
2. **Given** Nao, a Sales Rep without a manager after the update, **When** Nao logs in, **Then** the
   login works and Nao can work with their own records; the Users page shows "No manager" for Nao.
3. **Given** a new installation, **When** the setup step of 001 is run, **Then** the first user is an
   Administrator.
4. **Given** Aiko on "New User", **When** Aiko chooses **Sales Rep**, **Then** the form shows a manager
   choice with the active Sales Managers, sorted by name; **When** Aiko saves with a manager, **Then** the
   user is created and the Users page shows the role and the manager.
5. **Given** Aiko on "New User", **When** Aiko chooses **Sales Manager**, **CEO** or **Administrator**,
   **Then** there is no manager choice, and the user is created without a manager.
6. **Given** a Sales Rep, new or existing, **When** the details are saved without a manager, or directly
   with a manager who is unknown, inactive, or not a Sales Manager, **Then** nothing is saved and
   "Choose an active Sales Manager as manager." is shown next to the manager.
7. **Given** Nao without a manager, **When** Aiko changes only Nao's full name and saves, **Then** it is
   refused as in scenario 6; **When** Aiko also chooses a manager, or another role, **Then** it is saved.
8. **Given** Ken with manager Mari, **When** Aiko makes Ken a Sales Manager, a CEO or an Administrator,
   **Then** Ken has no manager any more; **When** Ken becomes a Sales Rep again, **Then** a manager must
   be chosen again.
9. **Given** a request with a manager for a Sales Manager, a CEO or an Administrator, **When** it is
   sent directly, **Then** nothing is saved and the answer is "Only a Sales Rep has a manager."
10. **Given** a request with no role or an unknown role (also the old values of the user type), **When**
    it is sent directly, **Then** nothing is saved and "Choose a role." is shown next to the role.
11. **Given** Mari, who is the manager of at least one Sales Rep, active or not, **When** Aiko
    deactivates Mari or gives Mari another role, **Then** nothing is saved and the message is "This Sales
    Manager still has a team. Give the team another manager first."
12. **Given** Mari without any Sales Rep left, **When** Aiko deactivates Mari or gives Mari another role,
    **Then** it is saved.
13. **Given** Aiko, **When** Aiko deactivates themselves or gives themselves another role (as Sales Rep:
    with a correct manager), on the screen or directly, **Then** it is refused with "Administrators cannot
    remove their own access."
14. **Given** exactly one active Administrator, **When** a change would leave none, **Then** it is refused
    with "At least one active administrator must remain." An Administrator who tries this on themselves
    gets the message of scenario 13 first, so this message is seen only in scenario 15.
15. **Given** two Administrators, **When** each takes the other's role away or deactivates the other at
    the same moment, **Then** exactly one change is saved and one active Administrator remains.
16. **Given** Mari without a team, **When** at the same moment one Administrator deactivates Mari and
    another chooses Mari as the manager of Ken, **Then** exactly one change is saved; Ken never has an
    inactive manager.
17. **Given** a **Sales Rep**, a **Sales Manager** and a **CEO**, **When** each opens the Users page, a
    user form or sends any user request directly, also about themselves, **Then** each is refused with
    "You do not have permission to do this." and nothing changes; **Given** an **Administrator**, **Then**
    all of it works.
18. **Given** a user with any role, **When** they open "My Password", **Then** it works as in 001.
19. **Given** a user who is logged in, **When** an Administrator changes their role or manager, **Then**
    they stay logged in and the change counts from their next request.
20. **Given** no active Sales Manager, **When** Aiko chooses the role Sales Rep, **Then** the form says
    "There is no active Sales Manager yet. Create one first."

---

### User Story 2 - Everyone sees only the records they may see (Priority: P1)

A Sales Rep sees own records, a Sales Manager also those of the team, a CEO and an Administrator all.
Everything else behaves as if it did not exist.

**Why this priority**: this is the main reason for roles: customers and deals of others stay private.

**Independent Test**: give Ken, Yui, Taro, Mari, Sato and Aiko one record of each kind; log in as each
role and compare every list, search, board, total, choice and direct address with the table.

| Owner of the record | Ken (Sales Rep) | Mari (Sales Manager of Ken, Yui) | Sato (CEO) | Aiko (Administrator) |
|---|---|---|---|---|
| Ken | sees | sees | sees | sees |
| Yui (also when inactive) | hidden | sees | sees | sees |
| Taro (other team), Nao (no manager) | hidden | hidden | sees | sees |
| Mari | hidden | sees | sees | sees |
| Jun, Sato, Aiko | hidden | hidden | sees | sees |

**Acceptance Scenarios**:

1. **Given** the records of the table, **When** the **Sales Rep** Ken opens the lists, searches, the board
   and the choices, **Then** only Ken's own records are there, and every count and total covers only them.
2. **Given** the same, **When** the **Sales Manager** Mari does this, **Then** the records of Mari, Ken and
   Yui are there, also when Yui is inactive, and no others.
3. **Given** the same, **When** the **CEO** Sato does this, **Then** all records are there.
4. **Given** the same, **When** the **Administrator** Aiko does this, **Then** all records are there.
5. **Given** a record hidden from **Ken** or **Mari**, **When** they open its page or its form by address, or
   read, edit, delete, move, close, reopen or convert it directly, **Then** the answer is "The requested
   item was not found.", exactly as for a record that does not exist, and nothing changes. For **Sato** and
   **Aiko** no record is hidden.
6. **Given** Ken's Account with a Contact and an Opportunity of Taro, **When** Ken opens the Account,
   **Then** neither is shown or counted, and nothing says that something is missing.
7. **Given** Ken's Opportunity on an Account of Taro, **When** Ken sees it on its page, in the list or on
   the board, **Then** the Account is "Account not available", without name or link. The same is so for
   Ken's Contact on that Account, on its page, in the list and in its form.
8. **Given** Ken's Contact on a hidden Account, **When** Ken changes only the phone number and saves,
   **Then** it is saved and the Account stays linked; **When** Ken chooses another Account or "No
   Account", **Then** that is saved.
9. **Given** Ken's converted Lead whose Account Ken may not see, **When** Ken opens the Lead, **Then** the
   link is "Not available", as in 004.
10. **Given** an Activity that Taro logged on Ken's Account, **When** Ken opens the Account, **Then** the
    Activity is shown; Taro, who may not see the Account, gets "The requested item was not found." for it.
11. **Given** Sato as CEO without own records, **When** Sato chooses "My Opportunities" on the board,
    **Then** every column is empty with count 0, and there is no error.
12. **Given** a Sales Manager without a team, **When** they open the lists, **Then** they see only their
    own records.

---

### User Story 3 - Everyone does only what their role allows (Priority: P1)

The role decides what a user may do with a record they can see. The server refuses everything else, also
without the screen.

**Why this priority**: a rule that exists only on the screen protects nothing.

**Independent Test**: as each role, send every action directly for an own record, a record of the team
and a record of someone else, and compare with the table.

| Action on a visible record | Sales Rep | Sales Manager | CEO | Administrator |
|---|---|---|---|---|
| Create a record | yes | yes | no | yes |
| Edit | own | own and team | no | all |
| Move, Won, Lost, reopen an Opportunity | own | own and team | no | all |
| Mark as Not a fit, reopen, convert a Lead | own | own and team | no | all |
| Delete a Lead or Contact | own | own and team | no | all |
| Delete an Account or Opportunity | **no** | own and team | no | all |
| Log, delete, Done, Not done of an Activity | on own records | on own and team records | no | on all |

**Acceptance Scenarios**:

1. **Given** the **Sales Rep** Ken, **When** Ken creates a record, and edits, moves, wins, loses, reopens,
   marks as Not a fit or converts own records, **Then** each works.
2. **Given** Ken, **When** Ken deletes an own Lead or Contact, **Then** it is deleted; **When** Ken
   deletes an own Account or Opportunity directly, **Then** it is refused with "You do not have permission
   to do this." and nothing changes, also none of its Activities.
3. **Given** the **Sales Manager** Mari, **When** Mari does any action of the table on an own record or a
   record of Ken or Yui, **Then** it works, also deleting Accounts and Opportunities.
4. **Given** the **CEO** Sato, **When** Sato sends any action of the table directly, also for a record that
   Sato owns, **Then** each is refused with "You do not have permission to do this." and nothing changes.
   Reading works.
5. **Given** the **Administrator** Aiko, **When** Aiko does any action of the table on any record, **Then**
   it works.
6. **Given** an Activity that Ken logged on a record Ken can still see but not edit (Ken became CEO),
   **When** Ken marks it as Done or deletes it, **Then** it is refused as in scenario 4.
7. **Given** an Activity that someone else logged on Ken's Account, **When** Ken deletes it, **Then** it
   works, because the right follows the Account.
8. **Given** any role, **When** an action breaks another rule of 002 to 004 or 009 (for example deleting an
   Account that has Opportunities, or editing a converted Lead), **Then** the messages of those specs
   stay, and the permission is checked before all rules about the record or about other records. Only a
   value that is wrong by itself (for example an empty name) is answered before the permission, for
   everyone and also for a hidden record, as today; this shows nothing about any record.

---

### User Story 4 - The new owner of a record (Priority: P1)

A user can give a record only to someone they may give it to, so nobody loses sight of a record by saving.

**Why this priority**: without it, the owner choice shows every user, and a saved record can disappear
for the person who saved it (003 phase 8 review).

**Independent Test**: as each role, open the form of a record of each kind and check the owner; then send
every kind of owner directly.

**Acceptance Scenarios**:

1. **Given** the **Sales Rep** Ken, **When** Ken opens the form of an own record, **Then** the owner is
   shown as text, without a choice; **When** Ken sends any other owner directly, also Mari, **Then**
   nothing is saved and the answer is "You do not have permission to do this."
2. **Given** the **Sales Manager** Mari, **When** Mari opens a form, **Then** the owner choice has Mari, Ken
   and Yui (only active ones), sorted by name; **When** Mari chooses one of them, **Then** it is saved and
   Mari still sees the record.
3. **Given** Mari, **When** Mari directly sends Taro, Nao, Jun, Sato, Aiko, an inactive member of the team
   or an unknown user, **Then** nothing is saved and "Choose an owner from the list." is shown next to the
   owner, the same text for each.
4. **Given** the **CEO** Sato, **When** Sato sends a new owner directly, **Then** it is refused with "You do
   not have permission to do this."
5. **Given** the **Administrator** Aiko, **When** Aiko opens a form, **Then** the choice has every active
   user except a CEO; **When** Aiko directly sends a CEO, an inactive or an unknown user, **Then** it is
   refused as in scenario 3.
6. **Given** a record whose owner is inactive, became CEO, or is not in the choice for another reason,
   **When** a user who may edit it saves other fields, **Then** it is saved and the owner stays. The choice
   shows that owner first, with "(inactive)" only when the owner is inactive; a CEO has only the name.
7. **Given** a request that sends the present owner again, **When** it is saved, **Then** it counts as "not
   changed", for every role that may edit the record.
8. **Given** a user who creates a record with any role that may create, **When** it is saved, **Then** the
   creator is the owner, whatever was sent (002 FR-014). The form for a new record has no owner field.

---

### User Story 5 - Screens show only what the user may do (Priority: P1)

Nobody sees a button that would only answer "You do not have permission to do this."

**Why this priority**: without it, a CEO sees dozens of buttons that never work.

**Independent Test**: log in as each role, open every page at 375, 768 and 1280 px, and compare the
buttons with the table of User Story 3; then open every form by its address.

**Acceptance Scenarios**:

1. **Given** the **Sales Rep** Ken on an own Lead or Contact, **Then** "Edit" and "Delete" are shown; on an
   own Account or Opportunity, "Edit" but no "Delete"; every Activity on them has "Delete".
2. **Given** the **Sales Manager** Mari, **Then** every action is shown on own records and those of the team.
3. **Given** the **CEO** Sato, **Then** no page shows "New ...", Edit, Delete, "Move to", Mark as Won, Mark as
   Lost, Reopen, Mark as Not a fit, Convert, "Log activity", Done or Not done, and no card on the board can
   be dragged. Lists, searches, the board, pages and the Activities can be read.
4. **Given** the **Administrator** Aiko, **Then** every action is shown on every record, and only Aiko has
   "Users" in the menu.
5. **Given** Sato, **When** Sato opens "New Account" (or New Lead, Contact, Opportunity) or the form of a
   visible record by its address, **Then** the page shows "You do not have permission to do this." with a
   link to the list or to the record, and no form.
6. **Given** Sato, **When** Sato opens the Convert page of an open Lead by its address, **Then** the page
   shows the same message with a link to the Lead, and no form (004 US2-18, now also checked in the
   browser).
7. **Given** a hidden record, **When** Ken opens its form or Convert page by address, **Then** the page
   shows "The requested item was not found.", not the message of scenario 5.
8. **Given** a page that is open while the rights change, **When** the user chooses an action they may no
   longer use, **Then** the server refuses it, the message is shown as in 002 to 004 and 009, and after
   the page is loaded again the button is gone.
9. **Given** a state rule of an older spec (for example a converted Lead), **Then** an action is shown only
   when both the state and the right allow it.

---

### User Story 6 - Convert and the duplicate warning with each role (Priority: P2)

Converting a Lead and the duplicate warning keep their rules of 004, and are correct when records are
hidden.

**Why this priority**: both read records of other owners, so here a mistake would reveal something. The
rules exist since 004; this story proves them with real roles.

**Independent Test**: prepare a visible and a hidden Account, Contact and Lead with the same name and
email, and create and convert as each role.

**Acceptance Scenarios**:

1. **Given** Ken's Lead, **When** the **Sales Manager** Mari converts it, **Then** the new records belong to
   Ken, and both Mari and Ken see all of them.
2. **Given** Ken's Lead, **When** the **Sales Rep** Ken converts it, **Then** the new records belong to Ken.
3. **Given** Ken's Lead, **When** the **Administrator** Aiko converts it and chooses an existing Account of
   Taro, **Then** it works; Ken then sees "Account not available" on the new Opportunity. This is accepted.
4. **Given** Ken's Lead, **When** the **CEO** Sato converts it directly, **Then** it is refused with "You do
   not have permission to do this." and nothing is created.
5. **Given** a Lead whose owner became CEO, also after Aiko opened the Convert page, **When** Aiko converts
   it, **Then** the new records belong to Aiko.
6. **Given** an Account "Hikari Foods" of Taro, **When** Ken or Mari creates an Account with this name, or
   opens the Convert page of a Lead of this company, **Then** only the sentence "An Account with this name
   already exists, but you do not have access to it. Ask your manager." is shown; **When** Aiko does this,
   **Then** Aiko sees the Account itself and not the sentence; **When** Sato sends the create directly,
   **Then** Sato gets "You do not have permission to do this." and nothing about duplicates.
7. **Given** a Contact and an open Lead of Taro, **When** Ken or Mari creates one with the same email,
   **Then** it is saved without a warning, and nothing says that another one exists; **When** Aiko does
   this, **Then** Aiko sees the warning with the match.
8. **Given** a wrong conversion by Ken, **When** the new Account and Opportunity must be deleted, **Then**
   Ken cannot do it, and Mari or Aiko can.

---

### User Story 7 - "Who can do what" (Priority: P2)

An Administrator sees on one read-only page what each role may do and who is in which team.

**Why this priority**: it helps to give the right role and to explain the rules, but the rules work
without it.

**Independent Test**: open the page from the Users page as Administrator, compare the table with User
Story 3 and the tree with the Users page; try to open it as the other three roles.

**Acceptance Scenarios**:

1. **Given** the **Administrator** Aiko on the Users page, **When** Aiko chooses "Who can do what", **Then**
   a page opens with the rights of the four roles in a table and, below it, the team tree. Nothing on it
   can be changed.
2. **Given** the example people, **Then** the tree shows, in this order: each Sales Manager with their
   Sales Reps, the Sales Reps without a manager under "No manager", then the CEO, then the Administrators,
   each group sorted by name.
3. **Given** a Sales Manager without a team, **Then** they are shown with "No Sales Reps yet."; inactive
   users are shown with "(inactive)".
4. **Given** the **Sales Rep**, **Sales Manager** and **CEO**, **When** each opens the page by its address or
   asks for its data directly, **Then** each gets "You do not have permission to do this."
5. **Given** the table, **When** each right in it is compared with what the server allows, **Then** they are
   the same, because both come from the same rules.
6. **Given** a screen of 375, 768 or 1280 px, **Then** the page itself does not scroll sideways, and all
   rights and names can be read, also with only the keyboard.

---

### User Story 8 - Safe answers when people work at the same moment (Priority: P2)

Now that records can be hidden and rights can change, a few older weak points must be closed.

**Why this priority**: they are rare, but they could change a record without the right to do it, or show
by waiting that a hidden record exists.

**Independent Test**: automated tests that change the owner between opening and saving, that hold a
hidden record in another save, and that send wrong values directly.

**Acceptance Scenarios**:

1. **Given** Ken saves or deletes an own Account or Contact, **When** its owner changes at the same moment to
   someone whose records Ken may not see, **Then** either Ken's change is saved first, or Ken gets "The
   requested item was not found." and nothing of Ken's request is saved.
2. **Given** a hidden Opportunity, Lead, Account or Contact that someone is saving at this moment, **When**
   Ken sends a change for it, or names it in a conversion, **Then** Ken gets the answer for a hidden record
   at once, without waiting for the other save.
3. **Given** Sato (CEO) and an Account that someone is saving at this moment, **When** Sato logs an Activity
   or marks one as Done directly, **Then** Sato is refused at once, without waiting.
4. **Given** an address or request with an id that is far too large, **When** it is sent for any record,
   **Then** the answer is "The requested item was not found.", never "Something went wrong".
5. **Given** any form of 001 to 004, **When** a save is running, **Then** its fields cannot be changed; after
   a refused save they can be changed again and keep everything typed.
6. **Given** a new password with a character that cannot be saved, **When** it is sent directly, **Then** the
   answer is "This text contains a character that cannot be saved." next to the password.

---

### User Story 9 - Licenses with a seat limit (Priority: P3, own last build phase, cut first)

> *(2026-12-29, developer)* **Left for later, not part of 005.** Nothing else needs the licenses, and 015 Japanese is
> more important. This story, FR-041 to FR-046, the seat part of SC-008 and T074 to T077 no longer belong to 005. 005 is
> reviewed, converged and merged without them. They are built last, after 014, with their own small spec in
> `specs/016-licenses`, which starts from the texts here. The "License" line in Key Entities and "no free license"
> in the Edge Cases are also left for later.

The role decides which license a user has. Each license has a fixed number of seats. A license gives or
removes no rights.

**Why this priority**: it shows how a company controls its number of users, but everything else works
without it.

**Independent Test**: fill the seats of each license, then try to create, reactivate and change users;
compare the numbers on the Users page.

| License | Seats | Roles |
|---|---|---|
| CRM Platform | 4 | Administrator, CEO, Sales Manager |
| Standard | 5 | Sales Rep |

**Acceptance Scenarios**:

1. **Given** four active Sales Reps and one inactive one, **When** Aiko opens the Users page, **Then** it says
   "Standard: 4 of 5 used", and the same kind of line for CRM Platform.
2. **Given** five active Sales Reps, **When** Aiko creates a **Sales Rep**, reactivates one, or gives this role
   to an active user with another license, **Then** nothing is saved and the message is "No Standard license
   is free (5 of 5 used). Deactivate other users with this license first."
3. **Given** four active users with CRM Platform, **When** Aiko does the same with a **Sales Manager**, a
   **CEO** or an **Administrator**, **Then** nothing is saved and the message is "No CRM Platform license is
   free (4 of 4 used). Deactivate other users with this license first."
4. **Given** full seats, **When** a Sales Manager becomes CEO, or an inactive user gets another role, or a
   name is changed, **Then** it is saved, because no new seat is used.
5. **Given** full seats, **When** a user with this license is deactivated, **Then** the seat is free at once.
6. **Given** one free seat, **When** two Administrators each save a user for it at the same moment, **Then**
   exactly one is saved, and the other gets the message of scenario 2 or 3.
7. **Given** seven active standard users when 005 starts, **Then** all seven can log in and work, the Users
   page says "Standard: 7 of 5 used", and only new use of a seat is refused.

### Edge Cases

**Owner changes**

- A record gets another owner while someone has its page or form open, and is now hidden from them: their
  next action is answered with "The requested item was not found.", nothing is saved, and a form keeps
  what was typed.
- The same while a delete waits its 5 seconds (004 User Story 8): the delete is refused, and the not-found
  page is shown.
- Mari gives Ken's record to Yui: Ken no longer sees it from the next request; Mari does.
- An Account gets a new owner: its Contacts, Opportunities and their owners do not change (002 FR-014). Its
  Activities follow the Account, so the new owner sees them and the old one does not.
- The Account of Ken's Contact becomes hidden from Ken while Ken has the Contact's form open: the save is
  refused with "Choose an Account from the list." next to the Account, as for a deleted Account (002 User
  Story 2, scenario 6). When the form is opened again it says "Account not available", and saving works.
  Accepted.

**Role or manager changes while someone works**

- A Sales Rep becomes CEO with an open form: the save is refused with "You do not have permission to do
  this.", and what was typed stays.
- An Administrator loses the role while on the Users page: the next action there is refused with the same
  message, and "Users" leaves the menu with the next page.
- Ken moves from Mari's team to Jun's team: all of Ken's records move with Ken. Mari no longer sees them,
  Jun does, and Ken notices nothing.
- A request that is already running when the role changes may still finish with the old role. The next one
  uses the new role.
- A user becomes CEO, is deactivated or changes team at the same moment as someone gives them a record: the
  record may end with an owner who is no longer in the choice. Accepted. Nothing breaks: the present owner
  may stay (FR-024), and an Administrator can change it. A Sales Manager may then no longer see the record.

**Special users**

- A user who became CEO keeps their records. They see them, but cannot change them. An Administrator can
  give them to someone else, one by one.
- A Sales Rep who becomes a Sales Manager, a CEO or an Administrator keeps their records. The former manager
  no longer sees them, because the user is no longer in the team. An Administrator can give single records
  to someone else.
- A Sales Manager who becomes a Sales Rep (after the team has another manager) keeps their own records, and
  the new manager sees them.
- *(2026-12-28, checklist:)* A CEO or an Administrator who gets another role keeps their own records, and
  from the next request sees and changes only what the new role allows. As a Sales Rep: only their own
  records, which the new manager sees too. As a Sales Manager: their own records; the team is empty until
  Sales Reps get them as manager. A former CEO can change their own records again.
- A Sales Rep without a manager: only they, a CEO and an Administrator see their records.
- A deactivated Sales Rep keeps the manager, so the Sales Manager can give their records to others.
- A Sales Manager or a Sales Rep without a manager also reads "Ask your manager." in the hidden-Account
  sentence of 004. The text stays: they ask their own superior.
- A company without a CEO, or with several, is allowed.

**Two saves that block each other** *(2026-12-28, checklist)*

- Two people save connected records or users at the same moment, and the database stops one of the saves, or
  a save waits too long for another one (rare): nothing of it is saved, and the message is "Someone else
  changed these records at the same moment. Please try again." Everything typed stays, and the user can save
  again at once (FR-049).

**Links between records with different owners**

- Deleting an Account with visible Opportunities of others, or with hidden ones, is refused as in 003, and
  never says how many are hidden.
- The question before deleting an Account counts only the Contacts the user may see (002 FR-004).
- "New Contact" on an Account of the team: the Contact belongs to the Sales Manager who creates it. The
  Sales Rep does not see it until the Sales Manager changes the owner with Edit (FR-025).
- *(2026-12-28, developer:)* A Contact or an Opportunity that is being saved may be linked to an Account that
  became hidden in the same moment; this is accepted, because the result is the same as when the save comes one
  moment earlier ("Account not available").

**Wrong values sent directly**

- A wrong role, a wrong manager, a manager together with another role: User Story 1, scenarios 6, 9, 10.
- A Sales Rep as their own manager: refused as in User Story 1, scenario 6.
- Role, manager and status sent together: the rules count for the result of the whole request, and either
  everything is saved or nothing.
- When several rules are broken, the message is the first of: a wrong field (also a wrong role or
  manager); own access; last Administrator; the team; email already used; no free license.

## Requirements *(mandatory)*

### Functional Requirements

**Roles**

- **FR-001**: Every user MUST have exactly one role: Sales Rep, Sales Manager, CEO or Administrator. The
  role replaces the user type of 001. The roles and their rights MUST be fixed and MUST NOT be editable in
  the app. A missing or unknown role MUST be refused with "Choose a role."; the form for a new user MUST
  NOT choose a role in advance.
- **FR-002**: Each role MUST have exactly the rights of the table in User Story 3. Moving, Won, Lost,
  reopening, Not a fit and converting need the right to edit; converting also needs the right to create
  (004 FR-023).
- **FR-003**: A CEO MUST NOT be able to create or change any record or Activity, also not their own.
- **FR-004**: Only Administrators MUST be able to see the Users pages and use any user action, and see "Who
  can do what". Everyone else MUST get "You do not have permission to do this." "My Password" MUST stay for
  everyone.
- **FR-005**: A changed role, manager or owner MUST count from the next request, without a new login, and
  MUST NOT end a login (001 FR-025).

**Managers**

- **FR-006**: A Sales Rep MUST have a manager, who MUST be an active Sales Manager. It MUST be checked when
  a user is created and whenever the details of a user are saved. A missing or wrong manager MUST be
  refused with "Choose an active Sales Manager as manager."
- **FR-007**: Users with another role MUST NOT have a manager. When a Sales Rep gets another role, the
  manager MUST be removed. A manager sent for another role MUST be refused with "Only a Sales Rep has a
  manager."
- **FR-008**: A Sales Manager who is the manager of any Sales Rep, active or not, MUST NOT be deactivated or
  get another role: "This Sales Manager still has a team. Give the team another manager first."
- **FR-009**: When 005 starts, administrators MUST become Administrators and standard users MUST become
  Sales Reps without a manager. They MUST be able to log in and work with their own records. The Users page
  MUST show "No manager" for them. The next save of their details MUST need a manager or another role.
  Deactivate, Reactivate and setting a password are not a save of the details and MUST work without a
  manager.
- **FR-010**: The setup step of 001 MUST create an Administrator.
- **FR-011**: The rules of 001 MUST stay: Administrators cannot remove their own access (001 FR-012), and at
  least one active Administrator remains (001 FR-028).
- **FR-012**: FR-006 to FR-008 and FR-011 MUST also hold when several Administrators save at the same
  moment. This ends the accepted risk of 001.

**Who sees what**

- **FR-013**: A user MUST see a record exactly when: they are its owner; or they are a Sales Manager and
  its owner is a Sales Rep whose manager they are, active or not; or they are a CEO or an Administrator.
  There MUST be no deeper team levels.
- **FR-014**: Each record MUST count by its own owner. A visible Account MUST NOT make its Contacts or
  Opportunities visible, and the other way round.
- **FR-015**: An Activity MUST follow its Account or Opportunity (009 FR-037), never the user who logged it.
- **FR-016**: A hidden record MUST behave like one that does not exist, on its page, its direct address, in
  lists, searches, the board, counts, totals, choices and messages. "May read" and "is in the list" MUST
  always agree, for every kind of record and Activity.
- **FR-017**: Only these written exceptions to FR-016 MUST exist:
  1. The sentence about a hidden Account with the same name, on creating an Account and on the Convert page
     (004 FR-027, FR-028).
  2. "Account not available" on an Opportunity (003 FR-014), and on an Opportunity on My Day (009 FR-039).
  3. "Not available" for a link of a converted Lead (004 FR-022).
  4. Deleting an Account is refused because of hidden Opportunities, without saying how many (003 FR-015).
  5. Deleting an Account unlinks hidden Contacts (002 Edge Cases) and deletes hidden Activities (009
     FR-012).
  6. "Account not available" on a Contact, on its page, in the list and in its form. This is new. In the
     duplicate warning and on the Convert page a hidden Account of a Contact MUST still not be mentioned
     at all (004 FR-013, FR-027).

  The accepted risk of 009 (research §3) also stays: the number of an Activity shows roughly how many
  Activities exist. The same is so for the number in the address of a Lead, Account, Contact or
  Opportunity.
- **FR-018**: In the form of a Contact with a hidden Account, "Account not available" MUST be the chosen
  entry. Saving without changing it MUST keep the link. Another visible Account or "No Account" MAY be
  chosen. A request that names a hidden Account MUST be refused with "Choose an Account from the list.",
  also when it is the present one, so nobody can find out which Account it is.
- **FR-019**: The names of users who own a visible record, logged a visible Activity or converted a visible
  Lead MUST be shown to everyone who sees it, whatever team they are in.

**New owner of a record**

- **FR-020**: A Sales Rep MUST NOT be able to change an owner. The form MUST show the owner as text. Another
  owner sent directly, whoever it is, MUST be refused with "You do not have permission to do this."
- **FR-021**: A Sales Manager MUST be able to choose themselves and the active Sales Reps of their team.
- **FR-022**: An Administrator MUST be able to choose every active user except a CEO.
- **FR-023**: The server MUST check the new owner with the same rules that make the choice. Every refused
  owner (inactive, unknown, a CEO, or not in the choice for another reason) MUST get the same text next to
  the field: "Choose an owner from the list." So the answer does not show whether that user exists. Only a
  Sales Rep gets the answer of FR-020 instead, and a CEO may not edit at all (FR-003). The choice asked for
  directly MUST have only the users the asking user may choose: for a Sales Rep only themselves, for a CEO
  nobody. *(2026-12-28, checklist:)* A refused owner MUST be answered without waiting for someone else's
  change of that user.
- **FR-024**: The present owner MUST always be able to stay, also when inactive or not in the choice. They
  MUST be shown in the choice, with "(inactive)" only when they are inactive. The server MUST tell the
  screen whether the present owner is inactive; the screen MUST NOT conclude it from the choice.
- **FR-025**: The creator MUST always be the owner of a new record, for every role that may create (002
  FR-014, 003 FR-028, 004 FR-029), except for Convert (FR-032). The forms for a new record MUST NOT have an
  owner field. A Sales Manager or an Administrator gives the record to someone else afterwards with Edit.

**Screens**

- **FR-026**: A button, link or dragging that the user may not use MUST NOT be shown or possible: "New ...",
  Edit, Delete, "Move to", dragging a card, Mark as Won, Mark as Lost, Reopen, Mark as Not a fit, Convert,
  "Log activity", Done and Not done.
- **FR-027**: The server MUST tell the screens what is allowed, for the user and for each record, from the
  one permission check. The screens MUST NOT have role rules of their own, also not for the menu. The
  server MUST always check again.
- **FR-028**: A form or the Convert page opened by its address without the right MUST show "You do not have
  permission to do this." with a link to the record (or to the list, for a new record), and no form. For a
  hidden record "The requested item was not found." MUST come first.
- **FR-029**: The Users page MUST show the role and the manager of every user instead of the user type. The
  user form MUST have the role and, only for a Sales Rep, the manager: the active Sales Managers, sorted by
  name. Without any, it MUST say "There is no active Sales Manager yet. Create one first."
- **FR-030**: The page "Who can do what" MUST be reached from the Users page, MUST be read-only, and MUST
  show the rights of the four roles and the team tree in the order of User Story 7. The table MUST come from
  the same rules as the permission check, so the two cannot differ.
- **FR-031**: Every new or changed page MUST work at 375, 768 and 1280 px and with the keyboard (003 FR-038),
  with the styles and icons the app already has.

**Convert and duplicates**

- **FR-032**: The new records of a conversion MUST belong to the owner of the Lead (004 FR-017). When that
  owner is inactive or a CEO at the moment of converting, they MUST belong to the user who converts.
- **FR-033**: The user who converts MAY choose any existing Account and Contact they see, also when the
  Lead's owner may not see it. The Lead's owner then sees "Account not available". This is accepted.
- **FR-034**: The duplicate warning and the hidden-Account sentence MUST follow 004 FR-026 to FR-028 for each
  role: hidden Contacts and Leads are never mentioned, a hidden Account only with the one sentence.

**Safe saving**

- **FR-035**: Every edit and delete of an Account or Contact MUST check the right again against the record as
  it is at the moment of saving, as Opportunities and Leads already do (003, 004 FR-019). The last save
  still wins for the fields (002 Edge Cases).
- **FR-036**: A request about a hidden record MUST be answered at once and MUST NOT wait for someone else's
  save of that record. This MUST hold for every change of an Account, Contact, Opportunity or Lead and for
  the Account and Contact chosen on the Convert page. *Accepted (2026-12-28, developer: a general rule
  instead of single cases):* a save or delete of a **visible** record can wait for someone else's save of a
  record that is linked to it, or is just being linked to it, also when that other record is hidden. The wait
  shows only that something is linked. Examples: deleting a Contact and a converted Lead; deleting an Account
  and an Opportunity that is being moved; editing an Account while someone adds a Contact to it.
- **FR-037**: Logging, deleting, Done and Not done of an Activity MUST check the right before waiting for
  any other save, and again at the moment of saving.
- **FR-038**: An id that is too large MUST be answered like an unknown one, for every kind of record.
  *(2026-12-29, developer)* One accepted difference, for more than 4300 digits: research.md §5, "Too large ids".
- **FR-039**: The fields of the forms of 001 to 004 MUST be locked while a save runs, as in the Activity form
  (009).
- **FR-040**: A new password with a character that cannot be saved MUST be refused with "This text contains a
  character that cannot be saved.", wherever a password is set.
- **FR-049** *(2026-12-28, checklist)*: When the database stops a save because of another save at the same
  moment (a deadlock, or a wait that is too long), nothing of it MUST be saved and the answer MUST be "Someone
  else changed these records at the same moment. Please try again.", never "Something went wrong". This MUST
  hold for every save of a record, an Activity, a user or a password. The screen MUST show the message, keep
  everything typed and chosen (also in the questions for Lost, Not a fit and Reopen), and let the user save
  again. There MUST be no automatic retry. Until now this was so only for Convert (004 FR-018), Activities and
  the deletes of an Account or Opportunity (009 FR-040).

**Licenses** *(User Story 9, own last build phase, cut first)*

*(2026-12-29, developer)* Left for later, not part of 005: see the note at User Story 9.

- **FR-041**: The role MUST decide the license; nobody MUST be able to choose it: CRM Platform with 4 seats
  for Administrator, CEO and Sales Manager; Standard with 5 seats for Sales Rep. The limits MUST be fixed. A
  license MUST NOT give or remove any right.
- **FR-042**: Only active users MUST use a seat. Deactivating a user MUST free it.
- **FR-043**: When a user is created, reactivated, or an active user gets a role with the other license, a
  free seat MUST be needed. Without one, nothing MUST be saved, with "No <license> license is free (<used>
  of <seats> used). Deactivate other users with this license first." The setup step needs no other rule: it
  runs only when there are no users.
- **FR-044**: Two Administrators saving at the same moment MUST NOT both take the last seat.
- **FR-045**: Users who exist when 005 starts MUST never be locked out, also above the limit.
- **FR-046**: The Users page MUST show the used seats of both licenses, for example "Standard: 4 of 5 used".

**General**

- **FR-047**: All rules about roles MUST exist only in the one permission check (001 FR-022). A changed
  right MUST NOT need a change in a screen or in another feature.
- **FR-048**: All names, texts and the look MUST be our own (constitution, principle VI).

### Key Entities

- **User** (from 001): now has a **role** instead of the user type and, only for a Sales Rep, a **manager**
  (another user, an active Sales Manager). Nothing else changes.
- **Role**: one of four fixed values with fixed rights. Not a record; nobody can make or change one.
- **Team**: not stored. It is the Sales Reps whose manager is a Sales Manager, active or not.
- **License**: not stored. It follows from the role: CRM Platform (4 seats) or Standard (5 seats).
- **Lead, Account, Contact, Opportunity, Activity**: unchanged. They already have an owner.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For each of the four roles, 100% of the cells of the tables in User Stories 2 and 3 are tested
  with direct requests, for every kind of record, and give the written answer.
- **SC-002**: In 100% of the tested lists, searches, board columns, counts, totals and choices, no hidden
  record appears for a Sales Rep or a Sales Manager.
- **SC-003**: For every request about one record, the answer for a hidden record and for a record that does
  not exist is the same in 100% of tested cases, except for the exceptions of FR-017.
- **SC-004**: After an update of an app with existing users, 100% of the active users can log in with their
  old password, and no record has lost or changed its owner.
- **SC-005**: After a change of role, manager or owner, the very next request follows the new rule in 100%
  of tested cases, without a new login.
- **SC-006**: In 100% of tested cases, a user who saved a new owner still sees the record afterwards (except
  when that owner changes at the same moment, Edge Cases).
- **SC-007**: On every page, as each role and at 375, 768 and 1280 px, there is no button that the server
  would refuse because of the role.
- **SC-008**: With two changes at the same moment, there is always at least one active Administrator, no
  Sales Rep with an inactive or wrong manager, and (User Story 9) no seat taken twice, in every repetition of
  the tests. *(2026-12-29, developer)* The seat part is left for later: see the note at User Story 9.
- **SC-009**: A request about a hidden record that someone else is saving is answered in less than 1 second
  in 100% of tested cases.
- **SC-010**: An Administrator finds out in less than 30 seconds, starting on the Users page, whether a Sales
  Rep may delete an Opportunity and who is in a team.
- **SC-011**: The rights on "Who can do what" and the decisions of the server are the same in 100% of an
  automated comparison.
- **SC-012**: All tests of 001 to 004 and 009 still pass. An old test may change only for one of these
  reasons *(the third and the fourth: 2026-12-28, developer)*:
  - it describes the replaced user type;
  - it describes the old rule "every active user may do everything";
  - the new text of a refused owner (FR-023);
  - the new fields in the answers (FR-017, FR-024, FR-027);
  - *(2026-12-28, developer)* only for `test_create_answers_an_error_from_the_flush_as_one_from_the_commit` in
    `test_contacts.py` and in `test_opportunities.py`: their fake session cannot read data, and the answer is now
    built before the commit. The test may replace the function that builds the answer. Its cases and expected
    results stay the same.

  No expected result may become less strict.

## Assumptions

- **Safe stops**: the stories are built in their order, and the app works after each. After User Story 1
  every active user still has all rights on records, as before; User Stories 2 to 5 belong together, and
  the feature is not shown to others before User Story 5 is done.
- The rules decide by role, manager and owner only. There is no right for a single user or a single record.
- The names of the roles are English and are written exactly as in FR-001.
  *Note (2026-12-30, 015): English and Japanese since 015. The names stay English in the data and are shown in both
  languages; see `specs/015-japanese/spec.md` FR-010.*
- An Administrator cannot do more than one thing at a time with a team: every Sales Rep gets a new manager in
  their own user form.
- The user list stays small (001), so the page "Who can do what" needs no search and no pages.
- Seeing the present role and team is enough; there is no history of role changes.

**Out of scope**: roles made or changed in the app, deeper team levels, sharing single records, rights for
single fields, a team view or team filter, moving many records at once, a history of role changes, the AI
assistant (008), the Activities page (013), demo data (010).

**Changes to earlier features** (dated notes of 2026-12-28 in those specs)

- 001: the role replaces the user type (FR-007, FR-009, FR-010, FR-012, FR-013, FR-018, FR-022); the accepted
  risk of FR-028 ends.
- 002, 003, 004: "every active user may do everything" ends; the choice and the check of a new owner follow
  FR-020 to FR-024; buttons follow FR-026.
- 002: a Contact with a hidden Account says "Account not available" (FR-017, FR-018).
- 004: a Lead of a CEO is converted like one of an inactive owner (FR-032).
- 009: "Log activity", Done, Not done and Delete are shown only with the right to edit the record.

**Connected effects**

- **008** (AI assistant) is now built after 005. Its tests with each role belong to the spec of 008, not to
  this one.
- **013** (Activities page), **010** (demo data) and **009 part 2** (My Day, panel) use the same permission
  check. My Day of a CEO will show only the records the CEO owns; Done and Not done are not shown to them.
- **010**: the planned demo users (one Administrator, one CEO, two Sales Managers, four Sales Reps) use 4 of 4
  CRM Platform seats and 4 of 5 Standard seats. *(2026-12-29, developer)* The seats count only when the licenses are
  built: see the note at User Story 9.

**For the plan** (points of the reviews of 009 part 1; the numbers are those of the contracts)

- FR-012 and FR-044: one lock for all changes of role, manager and active status.
- FR-035: 13 and 18 (edit), 14 and 19 (delete) read the record locked and fresh. The developer named 13, 14
  and 18; 19 (delete a Contact) is added here, because it has the same gap.
- FR-036: 27, 29 to 32, 38 to 41 and 44 first read without a lock, and so do the newly locked 13, 14, 18, 19.
- FR-037: 47 to 50. FR-016: also the list 46. FR-038: all endpoints of 002 to 004.
- FR-024: today `OwnerSelect.jsx`, `AccountFormPage.jsx` and `ContactFormPage.jsx` call every present owner
  who is not in the choice "(inactive)". This becomes wrong for a CEO or any other owner outside the choice.
  The Lead form and the Opportunity form have the same problem, because both use `OwnerSelect.jsx`. The
  answers of 002 to 004 give only the id and the name of the owner, so the screen needs to be told whether
  the owner is inactive. The list of Activities (46) already gives this for the owner of the record.
- FR-024, User Story 4 scenario 7: today a request that sends the present owner again is checked like a new
  owner, so an inactive present owner is refused. It must count as "not changed".
- FR-023: the choice of owners (21) gives every active user to everyone today.
- FR-017, FR-018: today the answer for a Contact is the same for "no Account" and for a hidden Account. The
  screen needs to know the difference on the page, in the list and in the form, but the duplicate warning
  and the Convert page must not show it.

**Dependencies**: 001 (users, login, the one permission check), 002, 003, 004 and 009 part 1.
