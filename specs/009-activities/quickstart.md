# Quickstart: Activities and My Day (009)

How to set up, test and check 009 by hand. Commands for PowerShell 5.1, one per line. Never open or
print `backend/.env`.

## Setup and tests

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

Expected: `alembic current` = `0006 (head)`, `alembic check` finds no differences, every test passes
(001–004 included, SC-011), the frontend builds.

## Test data: make a deal quiet

New deals are only a few days old, so for M6 to M10 and M12 a few **test** Opportunities get an older
"last changed" time, directly in the database `tecnos_crm`. Do this only with deals made for testing.

*(2026-12-24, developer, plan review.)* **Make them once, in phase 4, and use them again in phases 5 to
8.** Before each later phase, do "Before a later phase" below.

1. In the app, create five Opportunities named "Quiet test 1" to "Quiet test 5", owned by the test user.
2. Open the MySQL client. Replace `YOUR_USER`; the password is asked for and is never written in the
   command or in a file:

   ```powershell
   & "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u YOUR_USER -p tecnos_crm
   ```

3. Find the ids, and check name, owner and stage:

   ```sql
   SELECT o.id, o.name, u.full_name AS owner, o.stage, o.updated_at,
          (SELECT MAX(a.activity_date) FROM activities a WHERE a.opportunity_id = o.id) AS newest_activity
   FROM opportunities o JOIN users u ON u.id = o.owner_id
   WHERE o.name LIKE 'Quiet test%' ORDER BY o.id;
   ```

4. Change **one id at a time** (here id 41, 30 days). `ROW_COUNT()` must say 1; if not, type
   `ROLLBACK;`:

   ```sql
   START TRANSACTION;
   UPDATE opportunities SET updated_at = UTC_TIMESTAMP(6) - INTERVAL 30 DAY WHERE id = 41;
   SELECT ROW_COUNT();
   SELECT id, name, updated_at FROM opportunities WHERE id = 41;
   COMMIT;
   ```

5. Use 30, 22, 18, 14 and 13 days for the five deals. The last one is not quiet.
6. `exit`, then load My Day again.

**What wakes such a deal:**

- **Any saved change in the app** (edit, move, Won, Lost, reopen, new owner) sets its "last changed" time
  to now. To make it quiet again, do step 4 for this one id.
- **An Activity on the deal with a newer date** wakes it too. Delete this Activity, and the deal is quiet
  again. Step 4 is not needed.
- A change by SQL does not wake it: only the app sets the time.

**Before a later phase** (5, 6, 7, 8), check that the deals are still quiet:

1. Log in as the test user and open My Day. "Quiet deals" must show "Quiet test 1" to "Quiet test 4", in
   this order.
2. If one is missing, run the SELECT of step 3. `updated_at` shows a change in the app,
   `newest_activity` a newer Activity, `stage` a closed deal, `owner` another owner. Repair it as above.
3. The number of days grows by 1 each day. So "Quiet test 5" (13 days) is quiet from the next day on.
   Only M6 needs it at 13 days: repeat step 4 for it when M6 is done again on a later day.

**Very long names** (for M8), without waking the deal. Do it for the ids of "Quiet test 1", "2" and "3",
one at a time, with the same START TRANSACTION, ROW_COUNT and COMMIT as in step 4:

```sql
UPDATE opportunities SET name = CONCAT('Quiet test 1 ', REPEAT('very long name ', 16)) WHERE id = 41;
```

Afterwards set the short name again in the same way (`SET name = 'Quiet test 1'`).

## Coverage

**T** = pytest file in `backend/tests/` (`act` = `test_activities.py`, `fields` =
`test_activity_fields.py`, `done` = `test_activity_done.py`, `edit` = `test_activity_edit.py`, `conc` =
`test_activity_concurrency.py`, `perm` = `test_activity_permissions.py`, `del` =
`test_activity_cascade.py`, `day` = `test_my_day.py`, `quiet` = `test_quiet_deals.py`, `timing` =
`test_activity_timing.py`, `access` = `test_access_rules.py`). **M** = manual check below.
**E** = edit phase, **V** = move phase (left out if cut).

| Spec item | Test | Manual |
|---|---|---|
| US1-1, 1-2, 1-3 (form, save, all fields) | T act | M1 |
| US1-4..1-7 (field rules) | T fields | M2 |
| US1-8 (closed Opportunity) | T act | M1 |
| US1-9, 1-10, 1-11 (order, Account's list, Opportunity's list) | T act | M1 |
| US1-12 (Opportunity moved to another Account) | T act | — |
| US1-13, 1-14 (empty; section cannot be loaded) | T act (empty) | M1, M3 |
| US1-15, 1-16 (failed save, record deleted) | T act, conc (404) | M3 |
| US1-17, 1-18 (questions, deletes) | T del | M4 |
| US1-19, 1-20 (always the same sentence; Undo) | — | M4 |
| US1-21 (Account with Opportunities refused, no Activity deleted) | T del | M4 |
| US1-22 ("Last changed" stays) | T act | — |
| US1-23, 1-24, 1-25 (5, "Show all") | T act (all are sent) | M1 |
| Endpoint 46: the same number of queries with 3 and with 30 Activities, several Opportunities and people (research §7) *(2026-12-24)* | T act | — |
| US1-26 (one form, survives) | — | M3 |
| US2-1, 2-2, 2-3, 2-4, 2-5 (Done, Not done, none, same twice) | T done | M5 |
| US2-6 (sentence, inactive owner) | T act (owner in the answer) | M5 |
| US2-7, 2-8 (failures) | T done, conc (404), perm (403) | M5, M6 |
| US3-1, 3-13, 3-16 (greeting, empty texts, load failed) | — | M6 |
| US3-2, 3-3, 3-5, 3-17 (follow-ups) | T day | M6 |
| US3-4 (Done stays until loaded again) | T day | M6 |
| US3-6 (overdue) | T day | M6 |
| US3-7..3-11 (quiet, 13 / 14 / 20 days, midnight in Japan) | T quiet | M6 |
| US3-12, 3-14 (two lists; other owners, Leads) | T day | — |
| US3-15 (Account not available) | T perm | — (tests only before 005) |
| US4-1, 4-2 (owner; both or no record) | T act, fields | — |
| US4-3..4-9 (hidden, refused) | T perm, del | — (tests only before 005) |
| US4-10 (not logged in) | T access | — |
| US5-1, 5-2 (sizes, long text) | — | M9 |
| US5-3, 5-4 (keyboard, focus) | — | M10 |
| US5-5 (disabled during the wait) | — | M4 |
| US5-6 (sidebar) | — | M6 |
| US6-1, 6-2 (delete, of another user) | T act | M5 |
| US6-3, 6-4 (failures) | T conc (404) | M5 |
| US6-5, 6-6 (quiet again; gone from My Day) | T quiet, day | — |
| US7-1, 7-12 (first three; hidden, other owners) | T quiet, perm | M7 |
| US7-2..7-10, 7-13, 7-14 (place, small, storage, free space, focus, layers) | — | M7, M8 |
| US7-11 (right on the next page) | T quiet | M7 |
| US7-15, 7-16, 7-17 (stays; phone; other login) | — | M8 |
| US8-1 (edit, order, show all) **E** | T edit | M11 **E** |
| US8-2, 8-4, 8-5, 8-6 **E** | T edit, conc | M11 **E** |
| US8-3, 8-9, 8-10, 8-11 (form, sentence, one form) **E** | T edit (owner, record ignored) | M11 **E** |
| US8-7 (deleted) **E** | T conc | M11 **E** |
| US8-8 (quiet again) **E** | T quiet | — |
| US9-1..9-4 **V** | — | M12 **V** |
| Edge cases: trimming, lengths, date limits | T fields | — |
| Edge cases: same date and time; same text twice | T act | — |
| Edge cases: log against delete; deadlock | T conc | — |
| A hidden record locked by someone else: 404 at once (research §3) *(2026-12-24)* | T conc | — |
| A fast double tap on Done or Not done (research §8 (o)); nothing can be typed during a save (§8 (p)) *(2026-12-28)* | — | M5; M3 (f) |
| Half of a character pair in a text: 422 next to its field, never 500 (research §5) *(2026-12-28)* | T `test_unsaveable_text.py` | — |
| Edge cases: double click; a link in the panel during the wait; the link of a deleted record *(2026-12-24)* | — | M5; M8; M6 |
| Edge cases: next action emptied by someone else | T done, conc | — |
| Edge cases: inactive owner | T day | — |
| Edge cases: a save without a change; a new deal; a changed owner | T quiet | — |
| Edge cases: "Show all" after a delete; messages go away | — | M5 |
| An older load never overwrites a newer Done, Not done, Delete or save (research §8, §9) *(2026-12-24)* | — | M5, M6 |
| The panel's maximum height, scrolling inside, free space follows (research §10) *(2026-12-24)* | — | M8 |
| Edge cases: quick page changes, focus in the panel, width change, "Page not found", expired login | — | M8; expired login: 001 M3 |
| Edge cases: database down | — | M3, M6 |
| FR-001–FR-007 | T act, fields | M1, M2 |
| FR-008–FR-011, FR-046, FR-049 | T act | M1, M3 |
| FR-012, FR-013 | T del | M4 |
| FR-014, FR-016, FR-019, FR-047 | T act, done | M5, M6 |
| FR-015 **E** | T edit | M11 **E** |
| FR-017, FR-018, FR-020–FR-025 | T day | M6 |
| FR-026–FR-028 | T quiet | M6 |
| FR-029–FR-035, FR-048 | T quiet (the answer) | M7, M8 |
| FR-036 **V** | — | M12 **V** |
| FR-037–FR-042 | T perm, conc, access | — |
| FR-043, FR-044 | — (errors: every T file) | M9, M10 |
| FR-045 | T act (old dates through `make_activity`) | — |
| SC-001 | — | M1 |
| SC-002, SC-003 | T timing | — |
| SC-004, SC-005 | T day, quiet | — |
| SC-006, SC-007 | T perm, access | — |
| SC-008 | T del | M4 |
| SC-009 | — | M8, M9 |
| SC-010 | — | M10 |
| SC-011 | full suite | — |
| SC-012 | — | M13 |
| SC-013 | — | M5, M6 |
| SC-014 | — | M8 |

Hidden and refused records cannot be produced in the browser before 005: only pytest (`hide`,
`refuse`) tests them.

## Manual checks

At **375, 768 and 1280 px** unless a check says otherwise. No sideways page scroll, text at least 14
px, phone fields 16 px, company style.

- **M1 Log and read**: on an Account's page the Activities section is above Contacts. "No Activities
  yet." → "Log activity": Call and today are filled in, the focus is in the text. Save: it is shown with
  "Logged by" and your name; the focus is on "Log activity". Log a Visit with yesterday's date, a next
  action and a due date. The same on an open and on a Won Opportunity. The Account's page shows the
  Opportunities' Activities with links; the Opportunity's page only its own. With 6 or more: 5 and "Show
  all (6)"; choose it: all are shown, the focus is on the sixth. Open the page again and log one with an
  old date: all are shown. **Timing (SC-001)**, 1280 px: as in the spec, at most 15 seconds.
- **M2 Wrong input**: empty text; empty date; tomorrow; only a next action; only a due date; a due date
  before the date. Each time the message is next to the field, the focus is on the first wrong field, and
  everything typed is kept.
- **M3 The form survives**: open the form, type a text. (a) Delete another Activity: the text is still
  there, "Log activity" cannot be used. (b) Stop the backend and save: message, text kept; start it, save:
  works. *(2026-12-24, developer, analyze review Q1:)* The message is inside the form, directly above "Save"
  and "Cancel", and the focus is on "Save" again. (c) On an Opportunity's page with typed text, mark it as Won in a second browser, then choose
  Mark as Won in the first: the page loads again, the text is still there. (d) Delete the record in a
  second browser and save the form: "The requested item was not found.", text kept, link to the Accounts
  list or the board. *(2026-12-24, developer, analyze review Q1:)* Message and link are together, directly
  above "Save" and "Cancel", and the focus is on "Save" again. (e) Block `*/api/activities?*` in DevTools and open a page: only the section shows
  the message; Contacts, Delete and "Log activity" work. Save one: it is saved, and a message says that
  the list could not be loaded. *(2026-12-28, developer, research §8 (p):)* (f) "Slow 4G", save: during "Saving…"
  no field can be changed; afterwards the focus is on "Log activity". The same with the backend stopped: the text
  is there again and can be changed, and the focus is on "Save".
- **M4 Delete the record**: Opportunity: "Delete <name>? Its Activities will be deleted too." Account with
  no, 1 and 2 Contacts: the sentence about Contacts first, then this one. The question is the same without
  Activities and with the section blocked. During the 5 seconds the section and a typed form cannot be
  used; Undo: everything is back, the text too. Leave the page during the wait: record and Activities are
  kept. Let it end: gone. An Account with an Opportunity: refused at once, Activities kept.
- **M5 Done, Not done, Delete in the section**: Done → marked, "Not done" has the focus; and back. No next
  action: neither button. Next action on a record of another owner: "This follow-up will appear in <full
  name>'s My Day."; with an inactive owner "(inactive)"; own record: nothing. Delete: "Delete this
  Activity?", Cancel, then confirm: gone at once, focus on the section's heading. With 6 Activities, delete
  one of the first 5: the next one moves up and "Show all" is gone. Backend stopped: Done and Delete each
  show the message at that Activity, focus on the button; the next action removes the message. Delete the
  Activity in a second browser, then Done and Delete here: "The requested item was not found." at the top
  of the section, focus on its heading. *(Added 2026-12-24, plan review, research §8:)* **"Slow 4G"** in
  DevTools: log an Activity and, as soon as the form closes, choose Done on another one. When everything
  has loaded, both are right: the new Activity is in the list and the other one is marked "Done". It
  never offers "Done" again. The same with Delete on another one: it does not come back.
  *(2026-12-24, analyze:)* Double-click Save, and later Done: one Activity is saved, and it stays done.
  *(2026-12-28, developer, research §8 (h), (i):)* Open the form, choose Done on an Activity and at once click
  into the text and type: when the answer comes, the focus and the typed text stay and the page does not
  scroll. The same with Delete. Then set "No throttling" again. Without throttling, double-click Done and
  then Not done: each changes only once.
  *(2026-12-28, developer, research §8 (n), (o):)* **Until part 2 of 009, "This follow-up will appear in …'s My
  Day." is never shown**, also not for another owner's record; the follow-up is saved all the same. From T035 on
  the sentence is checked in M6. Fast double tap in DevTools device mode at 375 px on Done and then on Not done:
  each changes only once. Two slow clicks (about one second apart) and the keyboard change it twice.
- **M6 My Day** (test data above): after login the title is "My Day" with "Welcome, <full name>"; "Home" is
  marked in the sidebar; "Use the menu to get started." is gone. Follow-ups due yesterday ("Late") and
  today are shown, tomorrow's is not. Overdue deals, earliest first. Quiet deals: 30, 22, 18 and 14 days;
  the one with 13 is missing. Each link opens its record; deals show their Account. Done: the row stays with
  "Not done"; choose "Home" again: the row is gone. An Activity deleted in a second browser: message in the
  row, no buttons, focus on the row. Backend stopped: Done shows the message in the row; choose "Home":
  greeting and message, no "No …" texts. A user without records: the three empty texts. *(Added
  2026-12-24, plan review, research §9:)* "Slow 4G": choose Done and at once "Home": at the end the row is
  marked "Done" or gone, and never offers "Done" again. Then set "No throttling" again. *(2026-12-24,
  analyze:)* Delete a deal of the lists in a second browser (not a "Quiet test" deal), then choose its link
  here: the not-found page. *(2026-12-28, developer:)* The My Day sentence of the form is shown again (T035): on a
  record of another owner, with an inactive owner "(inactive)", and nothing on an own record (the sentence part of
  M5).
- **M7 Panel** (768 and 1280 px first): on every page except Home: the three quietest deals with days, open,
  at the bottom right, not over the sidebar or header, with the menu shown and hidden. Make it small: only
  the title line; it stays small on the next page, after a refresh and after logging in again; there is no
  close button. Block the browser's storage for `localhost`: it still works for this visit. Log an Activity
  dated today on one of the deals: gone from the panel on the next page (delete this Activity afterwards, so
  the deal is quiet again). A user without quiet deals: no
  panel. Block `*/quiet-deals`: no panel, no message. **375 px**: at the top of the page, small, no floating;
  open it: the page moves down.
- **M8 Panel, nothing is covered**: panel open, at 768 and 1280 px, on every page (Leads list / page / form /
  Convert, Accounts and Contacts list / page / form, board, Opportunities list / page / form, Users list /
  form, My Password, "Page not found"): scroll to the end, the last button is above the panel and works. Tab
  through a long form and the board: the focus is never behind the panel. Lost dialog, undo bar, the board's
  sticky message, a message at the last Activity: not covered; at 375 px the open phone menu too. "Slow 4G",
  go from page to page: the panel stays and does not flicker; at 375 px it is small at once and the page does
  not jump. Open it with the focus on a link and choose the link: the focus is not lost. Click quickly
  through three pages: the last answer counts. Log out and log in as another user, and the same with the
  second login in another tab, then change the page in the first: never a deal of the first user. Change the
  window from 1280 to 375 and back: the remembered choice is unchanged. *(Added 2026-12-24, plan review,
  research §10:)* **Three very long names** (see "Test data"), at 768 and 1280 px, also in a low window
  (about 500 px high): the panel is at most about half of the window high; its title line and its buttons
  stay visible; the deals scroll inside the panel, with the mouse and with Tab and the arrow keys; the last
  button of the page can still be scrolled above the panel. *(2026-12-24, analyze:)* Delete a test record and
  choose a link in the panel during the 5 seconds: the record is kept. Make the panel small: the free space at the
  end of the page gets small too. Log in as a user without quiet deals: no free space is left.
- **M9 Screen sizes**: My Day, both sections and the form at the three widths. A text of several lines keeps
  them; a long word without spaces wraps.
- **M10 Keyboard only**: log, a refused field, cancel, "Show all", Done, Not done, delete, every link of My
  Day, the panel's button and links. The focus is always visible.
- **M11 Edit** **E**: edit every field; the order changes with the date. "Logged by" and the record are not in
  the form. Edit a done one: still done. Empty next action and due date: no "Done" any more. While the form is
  open, "Log activity" and the other "Edit" cannot be used, Done and Delete of others can. Delete the edited
  Activity in a second browser and save: message, text kept. On an Account of Yui with an Opportunity of Ken:
  the sentence names Ken.
- **M12 Move the panel** **V** (768 and 1280 px): the button moves it to the left and back, by mouse and
  keyboard, and keeps the focus. Never over the sidebar, with the menu shown and hidden. Remembered after a
  refresh and a new login. Repeat the main steps of M8 on the left. No button at 375 px.
- **M13 First-time user** (SC-012, before the presentation): with only login details, log a call with a next
  action due today on an own Opportunity, find it on My Day, mark it as done.
