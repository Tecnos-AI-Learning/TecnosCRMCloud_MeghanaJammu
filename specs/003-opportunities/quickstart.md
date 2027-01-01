# Quickstart and Validation: Opportunities and Pipeline Board (003)

All commands are for PowerShell 5.1: run each command on its own line. Setup is the same as in
[001 quickstart](../001-foundation/quickstart.md); `backend/.env` needs no new settings.

## Update the database

```powershell
cd backend
uv run alembic upgrade head
uv run alembic current
```

Expected: migration `0003` runs, the table `opportunities` exists, and `alembic current` shows
`0003 (head)`.

## Backend tests

```powershell
cd backend
uv run pytest
```

Expected: all tests pass: 001's and 002's tests (with the changes listed in
[research.md](./research.md) §17) and the new 003 tests (SC-009).

## Frontend

```powershell
cd frontend
npm run build
npm run dev
```

Expected: the build finishes without errors; open `http://localhost:5173`.

## Test files

New: `test_opportunities.py` (create, read, edit, list, search, delete, owner),
`test_opportunity_fields.py` (field rules and messages), `test_opportunity_stages.py` (move, Won,
Lost, reopen, edit state rules), `test_opportunity_concurrency.py` (locked fresh reads, the
older-snapshot test), `test_board.py` (columns, counts, totals, 30 days, views, route, SC-003
timing), `test_opportunity_permissions.py` (spy, refuse, hide for 23–34), `test_clock.py`
(`today_jst`). Changed: `test_accounts.py` (Account delete rule), `test_access_rules.py`,
`test_record_permissions.py`, `test_choices.py`, `conftest.py`.

## Acceptance scenario coverage

**T** = pytest test, **M** = manual browser check below. US = user story, then the scenario
number in [spec.md](./spec.md).

| Scenario | How | Where |
|---|---|---|
| US1-1 create with required fields: New, 10%, "—", owner | T + M | test_opportunities.py; M2 |
| US1-2 create with every field, "¥1,200,000", 50% | T + M | test_opportunities.py; M2 |
| US1-3 stage choice open only; Won / Lost refused | T + M | test_opportunity_fields.py; M2 |
| US1-4 name required | T + M | test_opportunity_fields.py; M3 |
| US1-5 Account missing / unknown / hidden / deleted | T | test_opportunity_fields.py, test_opportunity_permissions.py, test_opportunities.py |
| US1-6 date required; Feb 30, years 0026 / 2101 | T + M | test_opportunity_fields.py; M3 |
| US1-7 amount rules, 999,999,999,999 accepted | T + M | test_opportunity_fields.py; M3 |
| US1-8 past date saved and overdue | T + M | test_opportunities.py; M2 |
| US1-9 edit open Opportunity, owner unchanged | T + M | test_opportunities.py; M2 |
| US1-10 edit stage choice open only | T + M | test_opportunity_stages.py; M2 |
| US1-11 page fields, JST times, Account link, lost reason | T + M | test_opportunities.py; M2, M7 |
| US1-12 list: open first, then closed, by date | T + M | test_opportunities.py; M2 (the closed part by hand once Won / Lost exist, tasks phase 3) |
| US1-13 search | T + M | test_opportunities.py; M2 |
| US1-14 cancel edit | M | M2 |
| US1-15 empty amount stored empty, "—" (open and Lost) | T + M | test_opportunities.py (open), test_opportunity_stages.py (Lost); M2 |
| US2-1 six columns, header with probability, count, total | T + M | test_board.py; M4 |
| US2-2 card contents, Overdue | T + M | test_board.py; M4 |
| US2-3 cards sorted by date, ties by name, id | T | test_board.py |
| US2-4 count / total, empty amount as 0, empty column | T + M | test_board.py; M4 |
| US2-5 Won / Lost last 30 days only, older still in list | T + M | test_board.py; M4 |
| US2-6 drag to another open stage | T (API) + M | test_opportunity_stages.py; M5 |
| US2-7 "Move to" lists every other stage | M | M5, M6 |
| US2-8 keyboard only | M | M6 |
| US2-9 to Won confirm / to Lost reason; cancel | M | M5 |
| US2-10 Won without amount from the board | T + M | test_opportunity_stages.py; M5 |
| US2-11 closed card to open column: warning; cancel | T (API) + M | test_opportunity_stages.py; M5 |
| US2-12 Won → Lost / Lost → Won refused | T + M | test_opportunity_stages.py; M5 |
| US2-13 changed by someone else: message and reload (also Won refused for a missing amount on a card that showed one) | T (API) + M | test_opportunity_stages.py, test_opportunity_concurrency.py; M8 |
| US2-14 other refusal / failure: card returns (missing amount on a card that showed none: no reload) | M | M5, M8 |
| US2-15 All / My Opportunities; a reload keeps the view | T + M | test_board.py; M4, M5 |
| US2-16 link to list and back | M | M4 |
| US2-17 drop on own column: nothing | T (API) + M | test_opportunity_stages.py (move to the same stage: nothing saved); M5 |
| US3-1 Mark as Won (confirm, cancel), closed date today, expected date unchanged | T + M | test_opportunity_stages.py; M7 |
| US3-2 Won without amount refused; 0 is enough | T + M | test_opportunity_stages.py; M7 |
| US3-3 Mark as Lost with reason and note | T + M | test_opportunity_stages.py; M7 |
| US3-4 no reason, unknown reason, "Other" without note, cancel | T + M | test_opportunity_stages.py; M7 |
| US3-5 Won ↔ Lost refused; page offers Reopen | T + M | test_opportunity_stages.py; M7 |
| US3-6 Reopen with stage choice and warning | T + M | test_opportunity_stages.py; M7 |
| US3-7 reopen without stage / closed stage | T + M | test_opportunity_stages.py; M7 |
| US3-8 closed date never from a request | T | test_opportunity_stages.py |
| US3-9 edit a closed Opportunity; stage as text | T + M | test_opportunity_stages.py; M7 |
| US3-10 edit lost reason / note (rules on the values after the edit, e.g. only "Other" sent with an empty saved note); no such fields on open / Won | T + M | test_opportunity_stages.py; M7 |
| US3-11 Won amount cannot be emptied | T + M | test_opportunity_stages.py; M7 |
| US3-12 stage change by edit on a closed one | T | test_opportunity_stages.py |
| US3-13 edit opened open, closed at the save | T + M | test_opportunity_stages.py, test_opportunity_concurrency.py; M8 |
| US3-14 already Won / already Lost | T + M | test_opportunity_stages.py; M8 |
| US3-15 already open | T + M | test_opportunity_stages.py; M8 |
| US3-16 closed never overdue | T | test_opportunity_stages.py, test_board.py |
| US3-17 edit opened closed, reopened / other closed stage | T + M | test_opportunity_stages.py; M8 |
| US3-18 same stage at both moments: accepted, last save wins | T | test_opportunity_stages.py |
| US3-19 page reloads after refusal, message at the top until the next action; deleted → not-found page | M | M7, M8, M9 |
| US3-20 edit form keeps typing, link to page | M | M8 |
| US3-21 edit form of a deleted Opportunity, link to board | T (API) + M | test_opportunities.py; M8 |
| US4-1 delete; to board or back to the Account | T + M | test_opportunities.py; M9 |
| US4-2 cancel delete | M | M9 |
| US4-3 Account with an open or only a closed Opportunity: refused; Account, Contacts (still linked) and Opportunities unchanged | T + M | test_accounts.py; M10 |
| US4-4 Account whose Opportunities are all hidden: refused, no count | T | test_accounts.py (with `hide("opportunity")`) |
| FR-015: only the Opportunities foreign key (1451 + `fk_opportunities_account_id_accounts`) gives 409; other database errors unchanged | T | test_accounts.py (unit test of the recognising function) |
| US4-5 404 / 403 before the Opportunities rule | T | test_accounts.py (with `hide`, `refuse`) |
| US4-6 Account without Opportunities deleted as in 002 | T + M | test_accounts.py; M10 |
| US4-7 deleted Opportunity: read, edit, move, Won, Lost, reopen → 404 | T | test_opportunities.py, test_opportunity_stages.py |
| US4-8 Account after its Opportunities are gone or moved | T | test_accounts.py |
| US5-1 Account's Opportunities section, open first, "Overdue" | T (API) + M | test_opportunities.py (`account_id`, `is_overdue`); M10 |
| US5-2 empty section with "New Opportunity" | M | M10 |
| US5-3 New Opportunity from the Account page, back there | M | M10 |
| US6-1 owner = creator, owner sent ignored | T | test_opportunities.py |
| US6-2 change owner; other fields keep it | T + M | test_opportunities.py; M11 |
| US6-3 inactive / unknown owner refused; "(inactive)" shown | T + M | test_opportunities.py; M11 |
| US6-4 every action asks the check | T | test_opportunity_permissions.py, test_record_permissions.py |
| US6-5 refused → 403, nothing changed (also move, Won, Lost, reopen) | T | test_opportunity_permissions.py |
| US6-6 hidden: not listed, not counted, 404 | T | test_opportunity_permissions.py |
| US6-7 hidden Account: `null`, "Account not available" (chosen in the edit form, not sent), kept on edit | T + M | test_opportunity_permissions.py (an edit without `account_id` keeps the hidden Account); M11 |
| US6-8 deactivated owner still shown | T + M | test_opportunities.py; M11 |
| US6-9 not logged in / deactivated | T + M | test_access_rules.py; M1 |
| US7-1..US7-4 sidebar entries, opens board, current section | M | M1 |
| US8-1..US8-5 hide / show menu, keyboard, remembered | M | M12 |
| US9-1 every page at 375 / 768 / 1280 without sideways page scroll; text at least 14 px, fields 16 px on a phone; header shows everything at 375 px *(2026-12-23, 001 T063: one row on a phone, the full name in the phone menu; 001 quickstart M9)* | M | M13, M14 |
| US9-2 lists as cards on a phone | M | M13 |
| US9-3 forms and pages in one column on a phone | M | M13 |
| US9-4 board one stage at a time on a phone | M | M13 |
| US9-5 "Move to" on a phone (stays on the shown stage after a move or any reload, focus on its heading) | M | M13 |
| US9-6 board scrolls inside itself on a tablet; all six columns at 1280 px with the menu shown | M | M14 |
| FR-038 tables on a tablet: names and emails wrap, amounts and dates never break, a too-wide table scrolls in its own box | M | M14 |
| Focus: dialogs and phone menu (first field or entry; back to the opening button) | M | M6, M7, M13 |
| US9-7 touch screen "Move to" | M | M15 (touch emulation; a real device optional) |
| US9-8..US9-10 menu on a phone; remembered choice unchanged | M | M13 |
| Edge: trim, same names, full-width amount, ¥0, totals over the max | T + M | test_opportunity_fields.py, test_board.py; M3 |
| Edge: amount input in detail (comma groups of three only, "¥" refused, leading zeros allowed, spaces at the ends ignored) | T + M | test_opportunity_fields.py; M3 |
| Edge: edit form saved while open keeps a colleague's stage / Account / owner change unless the user changed that field; other fields as shown | T | test_opportunity_stages.py (edit without `stage` / `account_id` / `owner_id` after a colleague changed them) |
| Edge: two moves between open stages, later one wins; board showing an older open stage | T + M | test_opportunity_stages.py; M8 |
| Edge: reopen from a screen showing the other closed stage clears date, reason and note (accepted) | T | test_opportunity_stages.py |
| Edge: overdue yesterday / today; closed date at 00:30 JST; 30-day limits | T | test_board.py, test_opportunity_stages.py, test_clock.py |
| Edge: move changes only the stage | T | test_opportunity_stages.py |
| Edge: Won checks the amount at the save | T | test_opportunity_stages.py |
| Edge: Account deleted while creating / editing (POST and PATCH) | T | test_opportunities.py |
| `?account_id=` of an Account the user may not see → `[]` (research §1) | T | test_opportunity_permissions.py |
| Edge: create and Account delete at the same time (never both) | T | test_accounts.py and test_opportunities.py (the foreign key decides: delete → 409, or create → 422 `account_id`) |
| Edge: unknown address → not-found with link to board | M | M9 |
| Edge: no Accounts yet → "You need an Account first." with "New Account" (2026-12-23) | M | M2 |
| Edge: lengths (name, description, note); currency other than JPY | T | test_opportunity_fields.py |
| FR-025 unknown board view: "Choose All or My Opportunities." | T | test_board.py |
| FR-004 delete question "Delete <name>?" | M | M9 |
| Edge: database down | T | 001 test_errors.py (unchanged) |
| SC-001 create from the Account page under 1 min | M | M10 |
| SC-002 move under 5 s (mouse) / 10 s (keyboard) | M | M5, M6 |
| SC-003 1,000 Opportunities / 500 Accounts: board and search under 2 s | T | test_board.py (bulk rows, test database); by hand later with the 010 demo data |
| SC-004 counts and totals = shown cards, both views | T | test_board.py |
| SC-005 every endpoint refused without login | T | test_access_rules.py |
| SC-006 refusal / hiding without screen changes | T | test_opportunity_permissions.py, test_record_permissions.py |
| SC-007 Account delete refused 100%, also hidden ones | T | test_accounts.py |
| SC-008 first-time user | M | M16 |
| SC-009 001 and 002 still work | T + M | full pytest run; M1, M13, M14 |
| SC-010 two users at the same time | T + M | test_opportunity_stages.py, test_opportunity_concurrency.py; M8 |
| SC-011 every page at three widths | M | M13, M14 |

## Manual browser checks

Use two users (an administrator and a standard user) and a few Accounts. Sample data: see the
end of this file.

- **M1 Sidebar (replaces 002 quickstart M1 and the sidebar part of 001 M4)**: as a standard user
  the sidebar shows Home, Accounts, Contacts, Opportunities, My Password; as an administrator
  Home, Accounts, Contacts, Opportunities, Users, My Password. "Opportunities" opens the board
  and is marked current on the board, the list, an Opportunity's page and its form. "Accounts" is
  marked current on every `/accounts/...` page (list, an Account's page, its form) and "Contacts"
  on every `/contacts/...` page (moved here from 002 quickstart M1, 2026-12-23). Log out and
  open `/opportunities`: you are sent to Login.
  *Note (2026-12-23, 004): "Leads" now comes between "Home" and "Accounts"
  (`specs/004-leads/spec.md` FR-034); the sidebar check is now 004 quickstart M1.*
- **M2 Create, list, edit (US1)**: create one with only name, Account and an expected close date:
  stage New, 10%, amount "—", closed date empty, owner = you. Create one with every field (stage
  Proposal, amount 1200000): 50%, "¥1,200,000". The stage choice offers only the four open
  stages, New chosen. Create one with a past date: "Overdue" on its page and in the list. Edit
  one (name, Account, stage, amount, date, description): changes shown on the page, list and
  board; owner unchanged. Start an edit and Cancel: nothing changes. The list shows open ones
  first, then closed, each by date; search "kobe", search for nothing (message and a way to
  clear), search " kobe " (spaces ignored). Leave the amount empty on an open one: "—".
  **No Accounts yet** (spec Edge Cases, 2026-12-23): in a database with no Accounts, open "New
  Opportunity": next to the Account field "You need an Account first." with a link "New
  Account", which opens the new Account form.
  *Note (2027-01-01, 010): "No Accounts yet" checked with the demo database without records (010, TC-01), OK.*
- **M3 Field input**: amount "１２０００００" and "1,200,000" are saved as ¥1,200,000; "007" is
  saved as ¥7; " 500 " (spaces at both ends) as ¥500; "1,5", "12,00", "¥100", "-5", "1.5" give
  "Amount must be a whole number of yen, 0 or more."; "1000000000000" gives the
  "at most" message; "999,999,999,999" is saved. Empty name: "Opportunity name is required." Type
  an impossible or half date (e.g. only the month): "Enter a valid date." (not "… is required.");
  a cleared date: "Expected close date is required."; year 0026: "Enter a valid date."
- **M4 Board (US2-1..5, US2-15, US2-16)**: six columns in stage order with probability,
  "N Opportunities" ("1 Opportunity") and the total; amounts ¥1,000,000 + ¥250,000 + empty →
  "3 Opportunities", "¥1,250,000"; an empty column "0 Opportunities", "¥0". Cards show name
  (link), Account, amount or "—", date, owner, "Overdue" when overdue, sorted by date. Won and
  Lost say "Closed in the last 30 days" (use sample data with older closed dates: they are in
  the list but not on the board). "My Opportunities" shows only yours, with matching counts and
  totals; "All" again shows everything; reopening the board starts on "All". Links to the list
  and back work. (SC-003, the board and search under 2 seconds with 500 Accounts and 1,000
  Opportunities, is checked by `test_board.py` in the test database, because that data exists
  only there; it is checked by hand later with the 010 demo data, not in 003.)
  *Added 2026-12-23, before phase 4 (research §13 (a), (c), (d)):*
  - **New Opportunity**: the board has a "New Opportunity" button; it opens the new
    Opportunity form.
  - **Switching quickly**: in DevTools → Network set "Slow 3G"; press "My Opportunities", then
    at once "All", then "My Opportunities" again: while it loads every "Move to…" is greyed
    out but the view buttons still work; at the end the board shows "My Opportunities" (the
    pressed button) and never jumps back to an older answer. Set "No throttling".
  - **A view that cannot be loaded**: on "All", block `*/api/opportunities/board?view=mine`
    in DevTools (Network → right-click → "Block request URL"); press "My Opportunities":
    "Something went wrong, please try again." at the top, the "All" board stays and the "All"
    button is pressed again. Remove the block.
- **M5 Board with the mouse (US2-6, US2-9..12, US2-14, US2-17, SC-002)**: drag an open card to
  another open column: it appears there after the reload, counts and totals change. Drop a card
  on its own column: nothing. Drag to Won: "Mark this Opportunity as Won?"; Cancel: the card
  stays. Drag one without an amount to Won and confirm: "Enter an amount before marking this
  Opportunity as Won.", the card stays, no reload. Drag to Lost: the lost reason dialog opens
  with the focus on the reason; Escape: the card stays and the focus is on the card's "Move
  to…"; confirm without a reason: "Choose a lost reason." in the dialog; "Other"
  without a note: "Write a note to explain the reason." Open the Lost dialog again, choose a
  reason and type a note, **stop the backend**, then confirm: the dialog stays open with
  "Something went wrong, please try again." inside it, and the reason and note are still there;
  start the backend again and confirm: the card moves to Lost. Drag a Won card to Proposal: "Reopen this
  Opportunity in Proposal? Its closed date will be cleared."; a Lost card: "… closed date, lost
  reason and note will be cleared."; Cancel keeps the card. Drag a Won card to Lost: "Reopen this
  Opportunity before marking it as Lost." at once, without a question. While a move is running
  the card shows "Moving…" and cannot be moved again. Stop the backend and move a card:
  "Something went wrong, please try again." at the top of the board, the card stays; start the
  backend again and move another card: the message goes away. Choose "My Opportunities" and
  move one of your cards: after the reload "My Opportunities" is still chosen. **Timing
  (SC-002, mouse)**: start the stopwatch when you press the mouse button on a card on the fully
  shown board; stop it when the card is shown in the next column with both columns' counts
  updated. Under 5 seconds.
  *Added 2026-12-23, before phase 4 (research §13 (b), (e)):*
  - **One move at a time**: with "Slow 3G", move a card: only that card shows "Moving…", and
    until the board has reloaded every other card's "Move to…" and the "All" / "My
    Opportunities" buttons are greyed out. Set "No throttling".
  - **The "Move to…" list**: it opens inside the card (the card grows), also on a card in the
    Lost column at the right end of the board at 768 px, where it is not cut off; opening the
    list of another card closes the first one.
  *Added 2026-12-23, before phase 5 (research §13 (a)–(f)):*
  - **(a) Message stays visible**: make the window low so the board scrolls; scroll down and
    drag a Won card far down the page onto Lost: "Reopen this Opportunity before marking it as
    Lost." is visible at the top of the window without scrolling back up, and it does not cover
    the card's "Move to…" button, which has the focus. On other pages (list, Opportunity's page)
    the message area scrolls away with the page as before.
  - **(b) Equal columns**: with one long column and one empty column, the empty column is as
    tall as the long one, and a card dropped near the bottom of the empty column moves there.
  - **(c) When dragging works**: while a card shows "Moving…" ("Slow 3G"), and while a view
    change loads, no card can be dragged; at 375 px no card can be dragged ("Move to" only).
  - **(d) Only our cards**: drag a file from the desktop, a piece of selected text and a link
    onto a column: no column is marked, nothing moves, no message.
  - **(e) The mark**: while dragging, the column under the pointer is marked; it does not
    flicker when the pointer passes over the cards inside it; the card's own column is never
    marked and a drop there does nothing. Press Escape during a drag, and drop a card outside
    the board (on the menu or the header): the mark goes away and nothing moves.
  - **(f) After a drop**: a question or dialog opened by a drop works like one opened with
    "Move to…" (after Cancel or Escape the focus is on the card's "Move to…"), and the next
    drag starts normally.
- **M6 Board with the keyboard only (US2-7, US2-8, SC-002)**: with Tab reach a card's "Move
  to…", press Enter: a list of every other stage; arrow keys do not move anything by
  themselves; Escape closes it and the focus is back on "Move to…". Choose a stage with Enter:
  the card moves and the focus is on its "Move to…" in the new column. Do a Won, a Lost (dialog
  with the keyboard) and a reopen the same way: when the Lost dialog opens the focus is on the
  reason, when the Reopen dialog opens it is on the stage choice; Escape closes the dialog and
  the focus is back on the card's "Move to…". **Timing (SC-002, keyboard)**: start the stopwatch
  when the focus is on the card's name link (reached with Tab); stop it when the card is shown
  in the next column with both columns' counts updated. Under 10 seconds.
  *Added 2026-12-23, before phase 4 (research §13 (f)):* move a Won card to Proposal with the
  keyboard, and in the Reopen dialog choose Negotiation instead and confirm: the focus is on
  the card's "Move to…" in the **Negotiation** column. Move a card whose Opportunity was
  deleted in another tab: after the message and the reload the focus is on the heading of the
  column you chose. **Saved, but the reload fails**: in DevTools block
  `*/api/opportunities/board*` (Network → right-click → "Block request URL"; the move request
  itself is not blocked), then move a card with the keyboard: "Something went wrong, please
  try again." at the top, the old board stays, and the focus is on that card's "Move to…".
  Remove the block and refresh: the card is in its new column.
- **M7 Opportunity's page (US3-1..11)**: Mark as Won with an amount: confirm → Won, 100%, closed
  date today (JST), expected date unchanged; Cancel → nothing. With no amount: refused; with 0:
  works. Mark as Lost: reason list in order, none chosen; with a reason → Lost, 0%, reason and
  note shown. A closed one offers "Reopen" instead of Won / Lost; Reopen shows the stage choice,
  and the warning appears once a stage is chosen; confirm → the stage, closed date / reason /
  note cleared, amount and date unchanged (may show "Overdue"). Edit a Won one: stage shown as
  text, no closed date field, no lost fields; emptying the amount: "A Won Opportunity must have
  an amount." Edit a Lost one: reason and note fields with the same rules. Focus: "Mark as Lost"
  opens the dialog with the focus on the reason, "Reopen" with the focus on the stage choice;
  Cancel or Escape puts the focus back on the button that opened it; after a successful Lost or
  Reopen the focus is on the page's heading. With no amount, Mark as Won: the message is at the
  top of the page, still there after the page has reloaded, and gone after the next action
  (for example Mark as Lost, then Cancel).
  *Added 2026-12-23, before phase 3 (research §14):*
  - **While a request runs**: in DevTools → Network, set throttling to "Slow 3G". Mark as Lost
    with a reason and press Confirm: until the answer, Confirm and Cancel are greyed out,
    Escape does not close the dialog, and on the page Edit, Mark as Won, Mark as Lost and
    Delete cannot be used. Likewise Mark as Won (after OK in the question), Reopen and Delete:
    the page's buttons cannot be used until the answer. Set throttling back to "No throttling".
    *(2026-12-24, developer, from 004)* For Delete, the request is sent 5 seconds after the
    confirmation, with "Undo" (004 quickstart M12).
  - **The page stays while it is fetched again**: on an open one with no amount choose Mark as
    Won: the page does not turn into "Loading…"; the message appears and the page is shown
    again. Then in DevTools → Network → right-click → "Block request URL", block
    `*/api/opportunities/<id>` (the page's own address, not `/won`); Mark as Won again: the
    refusal message stays, "Something went wrong, please try again." is added below it, and
    the old page is still shown. Remove the block.
  - **Mark as Won fails**: stop the backend, choose Mark as Won and OK: "Something went wrong,
    please try again." at the top; the page stays as it was and is not fetched again. Start
    the backend again.
  - **The dialog's list cannot be loaded**: refresh the page, block
    `*/api/choices/lost-reasons` in DevTools, choose Mark as Lost: the dialog shows "Something
    went wrong, please try again." inside it. Cancel, remove the block, choose Mark as Lost
    again: the reasons are there. The same on a closed one with Reopen and
    `*/api/choices/stages` (refresh the page first, so the stages are not already loaded).
  *Added 2026-12-23, phase 8 review (research §14):*
  - **Focus after a failed Mark as Won or Delete**: stop the backend. On an open Opportunity's
    page, choose Mark as Won with the keyboard (Tab to it, Enter, then Enter on OK): the
    message is at the top; press Tab: the focus goes to "Edit", not to the start of the page.
    The same with Delete (Tab to it, Enter, then Enter on OK). Start the backend again.
    *(2026-12-24, developer, from 004)* For Delete, the request is sent 5 seconds after the
    confirmation, with "Undo", so the message comes after that wait (004 quickstart M12).
    Use the keyboard also for Cancel in the dialogs (Tab and Enter, or Escape) to see the focus
    border: after a mouse click on Cancel the button has the focus, but the browser may show no
    border.
- **M8 Two browsers (US2-13, US2-14, US3-13..21, SC-010)**: browser A and browser B (another
  user or a private window) on the same Opportunity:
  1. A's board shows it open; B marks it Won; A drags it to another open column: "This
     Opportunity is already closed. Reopen it to change its stage." and A's board reloads.
  2. A's page shows it open; B marks it Won; A chooses Mark as Won: "This Opportunity is already
     Won.", the page reloads; likewise Lost.
  3. A's page shows it closed; B reopens it; A chooses Reopen: "This Opportunity is already
     open.", the page reloads.
  4. A opens the edit form while it is open; B marks it Lost; A changes only the description and
     saves: "This Opportunity is already closed. …"; A's typing is kept, with a link to the
     page; the form does not reload.
  5. A opens the edit form while it is Won; B reopens it; A saves: "This Opportunity was reopened
     by someone else. Open it again to edit it."
  6. A opens the edit form; B deletes it; A saves: "The requested item was not found.", typing
     kept, link to the board.
  7. A's page is open; B deletes it; A chooses Mark as Won: the not-found page with a link to
     the board (the message is not shown twice).
  8. A's board shows a card; B deletes it; A moves it: "The requested item was not found." and
     the board reloads.
  9. A's board shows an open card; A drags it to Lost and the dialog opens; B marks it Won; A
     confirms the dialog: the dialog closes, "Reopen this Opportunity before marking it as
     Lost." is shown and the board reloads (the card is now in Won).
  10. A's board shows an open card with an amount; B empties the amount; A drags it to Won and
      confirms: "Enter an amount before marking this Opportunity as Won." at the top of the
      board, and the board reloads (the card now shows "—"). A moves another card: the message
      goes away.
  11. A's and B's boards show the same card in New; B moves it to Proposal; A (whose board
      still shows it in New) moves it to Discovery: accepted, it is now in Discovery (the later
      move wins).
  12. A chooses "My Opportunities", then repeats step 1 with one of A's own cards: after the
      reload A's board still shows "My Opportunities".
- **M9 Delete (US4-1, US4-2, US4-7, FR-004)**: Delete asks "Delete <name>?" with the
  Opportunity's name. Delete from the page (confirm): you land on the board, and
  it is gone from the list, the board, the totals and the Account's section. Open one from an
  Account's section and delete it: you are back on that Account's page. Delete and Cancel:
  nothing. Open `/opportunities/999999` and `/opportunities/abc`: "The requested item was not
  found." with a link to the board. Open an Opportunity's page in two tabs, delete it in one, then press Delete in the
  other: the not-found page.
  *(2026-12-24, developer, from 004)* The delete is sent 5 seconds after the confirmation, with
  "Undo" (004 quickstart M12).
  *(2026-12-28, from 009)* The question is now "Delete <name>? Its Activities will be deleted
  too.", also when the Opportunity has no Activities (009 FR-013, 009 quickstart M4).
- **M10 Account page (US4-3, US4-6, US5, SC-001)**: an Account with Opportunities shows them
  below Contacts (open first, each by date) with name, stage, amount, date, owner, and
  "Overdue" on an open one with a past expected close date; one with none
  says so and offers "New Opportunity". From there create one (the Account is already chosen):
  you are back on the Account's page and it is listed; Cancel also comes back. Delete an Account
  with a Contact and only a closed Opportunity: "This Account has Opportunities. Delete them or
  move them to another Account first.", and the Account, its Contacts (still linked to it) and
  its Opportunities are unchanged. *(2026-12-24, developer, from 004:)* when the page shows an
  Opportunity, this refusal comes at once, without the question and without the wait (004
  FR-039). *(2026-12-28, from 009:)* when an Account is deleted, the question ends with "Its
  Activities will be deleted too."; when it is refused, no Activity is deleted (009 FR-012,
  FR-013). Move
  that Opportunity to another Account and delete the first Account: deleted as in 002 (its
  Contacts kept). **Timing (SC-001)**: start the stopwatch when you press "New Opportunity" on
  the fully shown Account's page; fill in name, amount and expected close date and save; stop it
  when the Account's page is shown again with the new Opportunity in its section. Under 1
  minute.
  *Added 2026-12-23, before phase 6 (research §14 (a), (b)):*
  - **(a) The section loads by itself**: block `*/api/opportunities?account_id=*` in DevTools
    (Network → right-click → "Block request URL") and open an Account's page: "Something went
    wrong, please try again." inside the Opportunities section; the Account's fields and the
    Contacts section are shown, and Delete works (asks its question). Remove the block.
  - **(b) `?accountId=`**: from an Account's section press "New Opportunity", choose **another**
    Account in the form and save: you are back on the Account you came from (the new
    Opportunity is listed on the other Account). Open `/opportunities/new?accountId=999999` and
    `/opportunities/new?accountId=abc`: no Account is chosen, and Cancel and the back link go to
    the board, as when opened from the board.
- **M11 Owner (US6-2, US6-3, US6-7, US6-8)**: change an Opportunity's owner to another active
  user: shown. The owner list shows only active users, no emails. Deactivate a user who owns an
  Opportunity: their name is still shown; the edit form shows them as "(inactive)"; changing only
  the description keeps them as owner. ("Account not available", also as the chosen entry of
  the edit form, cannot be seen by hand in 003, because 003 hides no Accounts: the automated
  tests check that the answer gives `"account": null` and that an edit without `account_id`
  keeps the Account. It can be seen by hand once 005 hides Accounts.)
- **M12 Hide / show menu on tablet and PC (US8)**: at 1280 px and 768 px: the header button
  says "Hide menu"; click it: the menu is hidden, the page uses the full width, the button says
  "Show menu"; the hidden menu cannot be reached with Tab. Use it with Tab + Enter and Tab +
  Space. Refresh, and log out and in again: still hidden; show it again: remembered too. In a
  browser profile where it was never used, the menu is shown. With storage refused (in the
  DevTools console: `Storage.prototype.setItem = () => { throw new Error('blocked') }`), the
  button still hides and shows the menu.
  *Added 2026-12-23, before phase 6 (research §15 (g)):* with the menu hidden, refresh several
  pages (also the board): the menu never appears for a moment before it is hidden.
  *Note (2026-12-23, 001 T063):* the button now shows a three-lines icon; "says Hide menu /
  Show menu" means its tooltip (hover) and accessible name. Header check: 001 quickstart M9.
- **M13 Phone, 375 px (US9-1..5, US9-8..10, SC-011)**: in the browser's device mode at 375 px,
  open every page: Login, Home, Users and the user form, My Password, Accounts list / page /
  form, Contacts list / page / form, the board, the Opportunities list / page / form. On each:
  no sideways page scroll, text readable without zooming, nothing cut off, every button, link and
  field usable. Lists (Users, Accounts, Contacts, Opportunities, an Account's Contacts and
  Opportunities sections) show each row as a card with labels ("Stage: Proposal"), same values,
  order, links and "Overdue". Forms and record pages use one column; fields do not make the page
  zoom in (16 px text). **Text sizes**: in DevTools (Elements → Computed → font-size), the
  smallest texts (a field hint, a field error, the Active / Inactive badge on Users, "Overdue",
  "Closed in the last 30 days") are at least 14 px, and form fields are 16 px. **Header**: the
  app name, your full name, the menu button and Log out are all shown, none cut off (the header
  may use two rows); log in as a user with a long full name to check. The board shows one stage
  at a time, starting with New, with stage buttons showing counts; the shown column has name,
  probability, count, total (and "Closed in the last 30 days" for Won / Lost); "Move to" works
  with the same questions and messages, and the counts update; after a move the board **stays
  on the stage that was shown** and the focus is on that stage's heading; after a refused move
  that reloads the board (M8 step 1 at 375 px) it also stays on that stage. The menu is hidden
  on every page opening (also right after login and after a refresh), "Show menu" opens it over
  the page with the focus on its first entry, choosing an entry closes it and opens that page;
  choosing the entry of **the page already open** also closes it, and the focus is back on the
  menu button; "Hide menu" and Escape close it, focus back on the menu button. Then widen to
  1280 px: the remembered choice is unchanged. The lost reason, reopen and Won questions fit the
  screen.
  *Note (2026-12-23, 001 T063):* the **Header** check above is replaced: at 375 px the header is
  one row (menu icon, app name, Log out icon) and your full name is at the top of the opened
  menu, above Home; the button's "Show menu" / "Hide menu" is its tooltip and accessible name.
  The menu focus still goes to Home. Full header check: 001 quickstart M9.
  *Added 2026-12-23, before phase 4 (research §13 (f), §16):* on the board at 375 px, after a
  move or a refused move that reloads the board, the focus is on the heading of the shown
  stage; after a Cancel it is on the card's "Move to…". In DevTools the board's smallest texts
  (card details, "Moving…", "Closed in the last 30 days", the stage buttons, the "Move to…"
  list) are at least 14 px.
  *Added 2026-12-23, before phase 6 (research §15 (c), (d), (f), §16 (e)):*
  - **(c) The page behind the open menu**: open the menu; press Tab repeatedly: the focus goes
    through the menu entries and the header (menu button, Log out), never into the page behind;
    tapping a link or button of the page behind does nothing. Tap the dimmed page outside the
    menu: the menu closes and the focus is on the menu button.
  - **(d) Widening**: open the menu at 375 px, widen to 1280 px, then narrow to 375 px again:
    the menu is closed and the button says "Show menu".
  - **(e) Where the menu opens**: with a long full name the header uses two rows; open the menu:
    it starts directly below the header, without a gap and without covering the header. On the
    board, after a refused move that shows the sticky message, open the menu: the menu lies
    above the message.
    *Note (2026-12-23, 001 T063):* a long full name no longer makes the phone header two rows
    (the name is in the menu, where it wraps); the menu still starts directly below the header.
  - **(f) Same page or not**: on an Opportunity's page (`/opportunities/5`), open the menu and
    choose "Opportunities": the board opens (a page change). On the board, open the menu and
    choose "Opportunities": the menu closes and the focus is on the menu button.
  *Added 2026-12-23, before phase 7 (research §16 (a)–(e)):* test data first: an Account and a
  Contact with long names (with spaces), an Account whose name is one long word without spaces
  (up to 255 characters), a Contact with a long email (up to 254 characters) and an Account with
  only a name (every other field empty).
  - **(a) Long text without spaces**: open the Account with the name without spaces, its edit
    form, the Accounts list and a Contact linked to it: no sideways page scroll; the heading
    wraps inside the page and takes its own row, with Edit and Delete below it, not squeezed
    next to them; a message (`.alert`) with that name also wraps.
  - **(b) Empty values**: in the Accounts list, the card of the Account with only a name shows
    "Industry —", "Phone —", "City —"; the same for an empty Job title, Email, Phone or Account
    on the Contacts cards, and an empty Job title, Email or Phone in the Account's Contacts
    section.
  - **(c) Home**: the text reads "This is Tecnos CRM Cloud. Use the menu to get started."
    *Note (2027-01-01, 009, phase 4): no longer valid. Home is now My Day and this sentence is gone.*
  - **(d) Users cards**: labels "Full name", "Email", "Type", "Status", "Actions"; the Edit link
    is on the "Actions" line; a long phone number on an Account or Contact card wraps inside the
    card.
- **M14 Tablet 768 px and PC 1280 px (US9-1, US9-6, FR-038, SC-011)**: open the same pages at
  768 px and 1280 px: no sideways page scroll; long names and emails in tables wrap (use an
  Account and a Contact with long names and a long email); amounts and dates in the
  Opportunities list and the Account's Opportunities section never break in the middle; at
  768 px with the menu shown, a table that is still too wide scrolls sideways inside its own
  box, never the page. At 1280 px with the
  menu shown, **all six board columns are visible without scrolling**. At 768 px (and in a PC
  window narrower than 1280 px, for example 1100 px) the board's columns may scroll sideways inside the board, while
  the header, the menu button, "All" / "My Opportunities" and the link to the list stay in
  place. 768 px is the narrowest tablet width: the menu is shown (not the phone overlay).
  *Added 2026-12-23, before phase 7 (research §16 (a)–(e)), with the test data of M13:*
  - **(a)** the pages of the Account and Contact with long names, and of the name without
    spaces: no sideways page scroll; a heading longer than the row takes its own row, the
    buttons below it. The board, the Opportunities list, an Opportunity's page (four buttons)
    and the Account's two sections still look as before (`.page-header` is shared).
  - **(b)** the tables on tablet and PC show empty cells empty (no "—"), as before.
  - **(d)** Users table at 768 px with the menu shown: "Administrator", "Standard User",
    "Active" / "Inactive" and "Edit" never break in the middle; if the table is too wide it
    scrolls inside its own box.
  - **(e)** Users page at 768 px with the menu shown: the page itself never scrolls sideways
    (the hidden "Actions" heading stays inside the table box); only the table box may.
- **M15 Touch screen (US9-7)**: the normal check uses **touch emulation** in the browser's device
  mode (DevTools device toolbar, a phone or tablet preset, which sends touch events): move a card
  with "Move to" by touch: same result as on the PC. A real phone or tablet is **optional**: it
  needs `npx vite --host` in the `frontend` folder, which **opens the app to everyone on the same
  network**. Use it only on a network you trust, log in only with test users, and stop it
  (Ctrl+C) right afterwards.
- **M16 First-time user (SC-008)**: give someone who has not used the app only their login
  details; without help they create an Opportunity with an amount for an existing Account, move
  it across the board to Won, and find it again in the list.
- **M17 Japan time and dates (US1-11, FR-011..FR-013)**: set the PC's time zone to something
  far from Japan (e.g. Pacific Time) and reload: an expected close date of 25 Dec 2026 still
  shows as 25 Dec 2026 on the page, list, board and in the edit form; created / last-changed
  times show JST; "Overdue" and the closed date follow the date in Japan, not the PC's date.

### Sample data

- For M2–M11, create by hand a few Accounts ("Kobe Steel Works", "kobe bakery", "Osaka Foods")
  and Opportunities ("Kobe Steel renewal", "Osaka Foods trial", "kobe bakery POS") in several
  stages, one with an empty amount and one with a past expected close date.
- Closed dates older than 30 days cannot be made from the screen (the app sets them). For M4,
  set one directly in the **real development database** with the MySQL client, e.g.
  `UPDATE opportunities SET closed_date = '2026-11-01' WHERE id = <id>;` on a Won one.
- SC-003 timing with 500 Accounts and 1,000 Opportunities (300 closed in the last 30 days) is
  checked by `test_board.py` in the **test** database (bulk insert, as 002's SC-002 test).
  *Note (2027-01-01, 010): checked by hand with the demo data (40 Opportunities, 20 Accounts), under 2 seconds (010, TC-02 and TC-04; D19 of 010). The large amount is covered by the automated test in `test_board.py`.*
