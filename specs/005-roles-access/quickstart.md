# Quickstart: Roles and Access (005)

How to back up, set up, test and check 005 by hand. Commands for PowerShell 5.1, one per line. Never open or
print `backend/.env`. No password is written in a command or in a document; every command below asks for it.

## 1. Back up the development database first

MySQL cannot undo a half-finished migration. Do this **before** `alembic upgrade head`. Replace `YOUR_USER`.

1. Stop the backend.
2. Write down how it is now:

   ```powershell
   & "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u YOUR_USER -p tecnos_crm
   ```

   ```sql
   SELECT user_type, is_active, COUNT(*) FROM users GROUP BY user_type, is_active;
   SELECT COUNT(*), SUM(owner_id) FROM leads;
   SELECT COUNT(*), SUM(owner_id) FROM accounts;
   SELECT COUNT(*), SUM(owner_id) FROM contacts;
   SELECT COUNT(*), SUM(owner_id) FROM opportunities;
   SELECT COUNT(*), SUM(owner_id) FROM activities;
   exit
   ```

3. Make the backup, **outside the project folder**, because it contains customer data and password hashes:

   ```powershell
   New-Item -ItemType Directory -Force "$env:USERPROFILE\crm-backup"
   & "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqldump.exe" -u YOUR_USER -p --databases tecnos_crm --add-drop-database --single-transaction --no-tablespaces --default-character-set=utf8mb4 --result-file="$env:USERPROFILE\crm-backup\before-0007.sql"
   Get-Item "$env:USERPROFILE\crm-backup\before-0007.sql"
   Get-Content "$env:USERPROFILE\crm-backup\before-0007.sql" -Tail 1
   ```

   The last line must say "Dump completed". Do not use `>` for this: PowerShell would change the encoding. If your
   user may not do it, use the MySQL administrator user.

**Restore** (only if something went wrong). This **replaces the whole database** `tecnos_crm` with the backup.
Stop the backend first. If your user may not do it, use the MySQL administrator user. Use `/` in the path:

```powershell
$file = "$env:USERPROFILE\crm-backup\before-0007.sql".Replace("\", "/")
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u YOUR_USER -p --default-character-set=utf8mb4 -e "source $file"
```

Then `uv run alembic current` says `0006`. Delete the backup file when 005 is merged.

## 2. Setup and tests

```powershell
cd backend
uv run alembic upgrade head
uv run alembic current
uv run alembic check
uv run pytest
cd ..\frontend
npm run build
npm run dev
```

Expected: `0007 (head)`, no differences, every test passes, the frontend builds.

**Check the update** (US1-1, SC-004), in the MySQL client as above:

```sql
SELECT role, is_active, COUNT(*) FROM users GROUP BY role, is_active;
SELECT COUNT(*) FROM users WHERE manager_id IS NOT NULL;
```

The numbers of `admin` are now those of Administrator, `standard` those of Sales Rep; the second answer is 0. The
five lines about records are the same as before. Compare **only the numbers** now: the backend is still stopped. The login
comes at the end of this section.

**Check the way back** *(2026-12-28, checklist)*, once, **now**, before you make the try-out users of section 3:
later it would lose their roles and managers for good. The backup of section 1 must exist. The backend stays stopped.

```powershell
uv run alembic downgrade 0006
```

In the MySQL client, the first `SELECT` of section 1 (`user_type`) gives the same numbers as before the update, and so
do the five lines about records. Then update again and repeat "Check the update":

```powershell
uv run alembic upgrade head
```

**Log in** *(2026-12-28, developer)*, only now, when all numbers are right: start the backend and log in with an old
administrator and an old standard user.

## 3. Try-out users

The demo data (010) comes later, so make these once, by hand, after phase 1. Use invented emails, for example
`mari@example.com`, and passwords only you know. Do not write the passwords down in the project.

1. Log in as your own Administrator. This is **Aiko** in the checks.
2. Users → New user, in this order, because a Sales Rep needs a manager:
   1. **Mari**: Sales Manager
   2. **Jun**: Sales Manager
   3. **Sato**: first Sales Manager. Log in as Sato, create "Sato Account", then change Sato to CEO as Aiko. A CEO
      cannot create records, and checks M2 to M4 need one that a CEO owns
   4. **Ken** and **Yui**: Sales Rep, manager Mari
   5. **Taro**: Sales Rep, manager Jun
3. **Nao** (Sales Rep without a manager) cannot be made in the app. Use a standard user from before 005 and do not
   save their details. If there is none, only pytest checks this case.
4. As Ken, Yui, Taro, Mari and Aiko create one Lead, Account, Contact and Opportunity each, with the name of the
   person in it ("Ken Account").
5. **Links across owners**: as Aiko, put "Ken Opportunity" and "Ken Contact" on "Taro Account".

Four roles at once: a normal window, a private window, and the same in a second browser.

**Licenses (phase 8)**: Aiko, Mari, Jun and Sato use 4 of 4 CRM Platform seats. With other active administrators
you are above the limit; this is allowed (US9-7), but a new one is refused.
*(2026-12-29, developer)* Left for later, not part of 005 (spec.md, User Story 9).

## 4. Coverage

**T** = pytest file in `backend/tests/`: `matrix` = `test_role_matrix.py`, `users` = `test_user_roles.py`, `conc` =
`test_user_concurrency.py`, `owner` = `test_new_owner.py`, `allowed` = `test_allowed.py`, `convert` =
`test_role_convert.py`, `page` = `test_who_can_do_what.py`, `wait` = `test_hidden_no_wait.py`, `lic` =
`test_licenses.py`. **M** = check below. **L** = license phase.
*(2026-12-29, developer)* Everything marked **L** is left for later and is not part of 005.

| Spec item | Test | Manual |
|---|---|---|
| US1-1 (update) | — (section 2) | M1 |
| US1-2 (Sales Rep without a manager) | T users, matrix | M1 |
| US1-3 (setup command) | T `test_seed.py` | — |
| US1-4..1-10 (roles, managers, refused values) | T users | M1 |
| US1-11, 1-12 (team) | T users | M1 |
| US1-13, 1-14 (own access, last Administrator) | T users, `test_users_admin.py` | M1 |
| US1-15, 1-16 (same moment) | T conc | — |
| US1-17 (only Administrators) | T users, for each role | M1 |
| US1-18, 1-19 (My Password, login stays) | T `test_own_password.py`, users | M1 |
| US1-20 (no Sales Manager) | T users (empty list) | M1 if possible |
| US2-1..2-5, 2-12 (table, lists, board, direct) | T matrix, for each role and kind | M2 |
| US2-6 (nothing says that something is missing) | T matrix | M2 |
| US2-7, 2-8 (hidden Account) | T matrix, allowed | M4 |
| US2-9, 2-10, 2-11 | T matrix | M2 |
| US3-1..3-7 (table, direct requests) | T matrix, for each role and action | — (M4 for the buttons) |
| US3-8 (order of the answers) | T matrix | — |
| US4-1..4-8 | T owner, for each role and kind of owner | M3 |
| US5-1..5-7, 5-9 | T allowed | M4 |
| US5-8 (rights change on an open page) | T matrix (refused) | M4 |
| US6-1..6-8 | T convert | M5 |
| US7-1..7-3, 7-6 | T page (order, texts) | M6 |
| US7-4 | T page, for each role | M6 |
| US7-5 (table = server) | T page: every cell against a direct request | — |
| US8-1 (owner changes at the same moment) | T wait | — |
| US8-2, 8-3 (no waiting) | T wait, for each endpoint | — |
| US8-4 (too large id) | T wait | — |
| US8-5 (locked forms) | — | M7 |
| US8-6 (password) | T `test_unsaveable_text.py` | — |
| US9-1..9-7 **L** | T lic, conc (9-6) | M8 **L** |
| Edge cases: owner changes, open forms, delete during the 5 seconds | T wait, owner | M4 |
| Edge cases: role or team changes | T matrix (next request) | M1, M2, M4 |
| Edge cases: "Special users" (new role, former CEO, former Administrator, former Sales Manager, no manager, deactivated) | T matrix | M2 |
| Edge cases: "Links between records" (delete with hidden Opportunities, hidden Contacts; the question counts only visible Contacts; a new Contact on an Account of the team) | T matrix | M4 |
| Edge cases: several user rules broken; sent together | T users (order) | — |
| Edge cases: "Two saves that block each other", FR-049 | T wait (14 against 18 and 27; 1213 and 1205 for every save), conc (users) | M4 |
| FR-001–FR-011 | T users | M1 |
| FR-012, FR-044 **L** | T conc | — |
| FR-013–FR-016 | T matrix (`can` = `visible_records`) | M2 |
| FR-017, one test for each exception: 1 | T convert | M5 |
| FR-017: 2 (Opportunity; My Day belongs to 009 part 2), 3, 4, 5 | T matrix | M4 |
| FR-017: 6, FR-018 | T matrix, allowed (matches do not have it) | M4, M5 |
| FR-019 (names) | T matrix | M2 |
| FR-020–FR-025 | T owner (the new owner also with an older snapshot, and refused without waiting) | M3 |
| FR-026–FR-031 | T allowed, page | M4, M6 |
| FR-032–FR-034 | T convert | M5 |
| FR-035–FR-038, FR-040 | T wait, `test_unsaveable_text.py` | — |
| FR-039 | — | M7 |
| FR-041–FR-046 **L** | T lic | M8 **L** |
| FR-047, FR-048 | review (`permissions.py` is the only place) | — |
| The same number of queries with 3 and 30 records | T allowed | — |
| SC-001, SC-002, SC-003, SC-005, SC-006 | T matrix, owner | — |
| SC-004 | — (section 2) | M1 |
| SC-007 | T allowed | M4 |
| SC-008, SC-009, SC-011 | T conc, wait, page | — |
| SC-010 | — | M6 |
| SC-012 | full suite | — |

## 5. Manual checks

At **375, 768 and 1280 px** unless a check says otherwise. No sideways page scroll, everything also with the
keyboard, focus always visible.

- **M1 Users** (phase 1): the Users page shows role and manager, "No manager" for old Sales Reps. New user: no role
  chosen; save → "Choose a role."; Sales Rep → the manager choice with Jun and Mari; another role → it goes away.
  Change only the name of an old Sales Rep → "Choose an active Sales Manager as manager." Deactivate and
  reactivate the same user → works. Mari with a team: deactivate, and another role → "This Sales Manager still has
  a team. ..." Your own page: no way to change your role or deactivate yourself. As Ken, Mari and Sato: no
  "Users" in the menu, `/users` by address → no permission. Change Ken's manager while Ken is logged in: Ken stays
  logged in; then give Ken back to Mari. Make Sato an Administrator for a moment; Sato opens the Users page; make Sato
  CEO again; Sato chooses a user there → "You do not have permission to do this.", and "Users" leaves the menu with the
  next page.
- **M2 Who sees what** (phase 2): as each role, open the four lists, search "Account", the board (all and mine) and
  the Accounts in the Contact form; compare with the table of User Story 2. As Ken, open the address of "Taro
  Account" → not found, exactly like `/accounts/999999`. "Ken Account" with a Contact of Taro: Ken sees nothing of
  it. Move Ken to Jun's team: Mari's next page no longer has Ken's records, Jun's has. Move Ken back.
- **M3 New owner** (phase 3), one record of each kind: as Ken the owner is text. As Mari the choice has Ken, Mari
  and Yui. Give "Ken Lead" to Yui: Mari still sees it, Ken does not. As Aiko: everyone active except Sato.
  Deactivate Yui: Yui's record shows "Yui (inactive)" first, and saving another field works. "Sato Account" as
  Aiko: "Sato" without "(inactive)". **At the end**: reactivate Yui and give "Ken Lead" back to Ken; M4 and M5 need both.
- **M4 Buttons** (phase 4): as each role on every page, compare with the table in research §8. Sato: no button that
  changes something, no card can be dragged (also with "Move to"), but everything can be read. Ken: no Delete on
  Account and Opportunity. An Account of Ken with an Opportunity of Yui, as Mari and as Ken: the Activities have the
  right buttons. As Sato by address: the four "new" pages, a form, the Convert page → the sentence, a link, no
  form. As Ken by address: a hidden form and Convert page → not found. "Ken Contact": "Account not available" on
  the page, in the list and in the form; save the phone only, then "No Account". Open "Ken Account" as Ken, give it
  to Yui as Mari, then choose Edit and save as Ken → not found, the text stays. The same during the 5 seconds of a
  delete.
  **A save that must be tried again** (FR-049), at one width. In the MySQL client hold a row, with the id of "Ken
  Opportunity" for `1`:

  ```sql
  START TRANSACTION;
  SELECT id FROM opportunities WHERE id = 1 FOR UPDATE;
  ```

  As Ken save its form; in other windows move its card on the board, and choose Mark as Lost with a reason and a note.
  After about 50 seconds each shows "Someone else changed these records at the same moment. Please try again."; what
  was typed is still there, also in the question for Lost, and the card is in its old column. Type `ROLLBACK;` and
  save again → works. The same for the user form as Aiko with `SELECT name FROM app_locks WHERE name =
  'user_changes' FOR UPDATE;`. Always end with `ROLLBACK;`.
  **Rights that change on an open page** (US5-8): as Aiko make Sato a Sales Manager. As Sato create "Sato Contact", then
  open in three tabs: the page of "Sato Account", the page of "Sato Contact", and the form of "Sato Account" with a
  changed phone. As Aiko make Sato CEO again. As Sato: Delete on both pages → after the 5 seconds "You do not have
  permission to do this.", and Edit and Delete are gone; save the form → the same message, the typed phone stays.
- **M5 Convert and duplicates** (phase 5): as Mari convert "Ken Lead" → the new records are Ken's. As Aiko convert
  another Lead of Ken with "Taro Account" → Ken sees "Account not available" on the new Opportunity. As Ken create
  an Account named "Taro Account" → only the sentence "... Ask your manager."; as Aiko → the Account itself. As Ken
  create a Contact with the email of Taro's Contact → saved without a warning.
- **M6 Who can do what** (phase 6): from the Users page. Compare with User Story 3 and the tree with the Users page.
  An Activity has See, Log, Done and Not done, Delete, and no "Change owner".
  Answer the two questions of SC-010 in less than 30 seconds. As Ken by address → no permission. At 375 px each
  row is a card.
- **M7 Locked forms** (phase 7): "Slow 4G" in DevTools. Lead, Account, Contact, Opportunity (new and edit), user form,
  My Password: during "Saving..." no field can be changed. Refused save (empty name; backend stopped): everything
  typed is there and can be changed. New Account with a duplicate name: the focus goes to the warning. Then type the
  postal code `123/4567` (the warning stays) and click "Save anyway": the focus goes to the postal code *(corrected
  2026-12-29, developer: with an empty name this is not possible, because changing the name removes the warning)*. *(2026-12-28, developer)* Press Enter in a field with the
  backend stopped: after the message the focus is in the same field again.
  *(2026-12-29, developer)* Two more:
  1. "Slow 4G": save an Account, click "Leads" in the menu during "Saving...", then "New Lead", and type: the page stays,
     and the typed text too.
  2. User form: type another name for Ken, then Deactivate and confirm: the typed name is still there. Reactivate, and
     do not save the name.
- **M8 Licenses** **L** (phase 8): the Users page shows both lines. Fill the Standard seats and create one more →
  the message; deactivate one → it works. A name can be changed above the limit. *(2026-12-29, developer)* Left for later, not
  part of 005.
- **M9 Full round** (last phase): M1 to M7 *(2026-12-29, developer: without M8)* once more in short, and the old checks that now depend on the role: 001 M4
  to M6, 003 M9 and M10, 004 M12, 009 M4 and M5.
