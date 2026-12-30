# Feature Specification: Opportunity Filters and Sorting

**Feature Branch**: `011-opportunity-filters`

**Created**: 2026-12-30

**Status**: Draft

**Input**: User description: "Filter and sort for Opportunities, on the list (`/opportunities/list`) and on the board
(`/opportunities`)." (Decisions D1 to D9 given by the developer on 2026-12-30.)

**Why**: a user with many Opportunities finds the right ones quickly, for example all overdue ones of one owner, or all in
Negotiation with the highest amount first. The stage filter is a must-have of the training guide.

## Clarifications

### Session 2026-12-30

Decisions of the developer, made before this spec was written:

- **D1**: Filters on both pages: owner, Account, amount from / to, expected close date from / to, "Overdue only". On the list
  also the stage: "All stages" or one of the six. The board has no stage filter. All filters work together, also with the
  search of the list and with "All" / "My Opportunities" of the board.
- **D2**: "Sort by", and on the list the stage, are always visible. The other filters open and close with a button "Filters"
  that shows how many of them are active, also when it is closed. One action clears all filters.
- **D3**: "Sort by": expected close date (earliest first, as today and the default; latest first), amount (highest first;
  lowest first). On the list open Opportunities always come before closed ones, as today. Without an amount = last in both
  directions of the amount. Equal ones keep the order of today. On the board each column is sorted by itself.
- **D4**: The number and the total amount of every board column, and the numbers of the stage buttons on a phone, follow the
  filters. The list shows the number of its shown Opportunities above the table. It counts only what is shown and never says
  that others are hidden from the user.
- **D5**: The choices for owner and Account come only from the Opportunities that the page has loaded, so no hidden record or
  person can appear. An Opportunity whose Account is not available never matches a chosen Account, and "Account not available"
  is not a choice.
- **D6**: Filters and sorting stay after a card is moved and the board is loaded again, after a search and after a switch of the
  language. They are not remembered after leaving the page (as in 013 D5), except for Back, Forward and a refresh (D10).
- **D7**: Limits are included ("from 1,000,000" also finds exactly 1,000,000). An Opportunity without an amount does not match
  when a limit of the amount is set. "From" above "to", or an amount that is no whole number of yen, shows a message at the
  field.
- **D8**: No match: a message of its own with the way to clear the filters, different from "No Opportunities yet." and from an
  empty search.
- **D9**: Read only: nothing is saved. The same for all four roles; the screen has no rule for a role.

Decisions of the developer in `/speckit-clarify`:

- **D10** (FR-014): When the user opens another page from the list or the board and comes back with the browser's Back or Forward
  button, the page has again: the filters that applied, "Sort by", the open or closed state of "Filters", and the search of the
  list or "All" / "My Opportunities" of the board. The same after a refresh of the browser page. The records are always loaded
  fresh. Opening the page in any other way (menu, "Show as list" / "Show as board", "← Back to Opportunities", an address) starts
  with the defaults. A wrong limit does not come back. The shown stage on a phone starts with New, as today. The values are not
  part of the address, and another user who logs in on the same browser never gets them. The link "← Back to Opportunities" stays
  as it is.
- **D11** (FR-007): While the page stays open, a chosen owner or Account stays chosen after a reload, a search and a change to "My
  Opportunities", also when it is no longer in the loaded Opportunities. It is still shown with its name in the list of choices.
  Exception: after Back, Forward or a refresh (D10), a choice that is not in the freshly loaded Opportunities goes back to "All
  owners" / "All Accounts", so no name of a record that is now hidden is shown.
- **D12** (FR-017): Yes, one short notice after a saved move when the card is not shown because of the filters. It is a neutral
  notice in the message area of the board, not an error. It goes away at the next action, like the other messages there. A screen
  reader is told it once.
- **D13** (FR-017): The notice of D12 comes only when the fresh answer of the server still contains the card and the card does not
  match the filters. When the answer does not contain it (deleted, no longer visible, no longer in this view), there is no notice,
  because it would be wrong or would hint at a hidden record. There is also no notice when the reload failed.
- **D14** (FR-013, FR-018): A date applies as soon as it is complete and valid. While the user is still typing (the browser then
  gives years such as 0002), there is no message. The messages "Enter a valid date." and "from above to" of the dates appear only
  when the user leaves the field, and go away as soon as the value is right. Typing never moves the focus.
- **D15** (FR-015, FR-018): An amount is applied when the user leaves the field, also when they leave it by pressing on a card, a
  link or "Move to…". This must never open, move or drag another card than the one that was pressed. If the pressed card
  disappears because of the new filter, nothing happens to it, and drag and drop still works afterwards. The plan decides how.
- **D16**: All Japanese texts of the table "New texts" are confirmed.

Decisions of the developer in the review of the plan:

- **D17** (Q1, FR-006): The controls appear with the first answer of the server. Before that there is only "Loading…", as with "All" /
  "My Opportunities" today.
- **D18** (Q2, FR-014): When the user opens the same address again and the browser makes a refresh out of it, the values stay as after
  F5. Accepted.
- **D19** (Q3, FR-019): After a search, a screen reader may be told the number again, also when it is the same.
- **D20** (Q4, FR-001): When the stages cannot be loaded, the list works. The stage has only "All stages", and the message is at the
  field. A stage that came back with Back goes to "All stages".

Decision of the developer after `/speckit-converge` (2026-12-31):

- **D21** (FR-013, US3-8): When "Clear" in the calendar of the browser empties a half date, the message "Enter a valid date." may stay
  until the field is left, because the browser tells the page nothing. Accepted.

## User Scenarios & Testing *(mandatory)*

*In all scenarios, Ken and Yui are Sales Reps in the team of the Sales Manager Mori.*

### User Story 1 - Filter and sort the list (Priority: P1)

A user opens the Opportunities list, chooses a stage or other filters and a sort order, and sees only the matching
Opportunities with their number.

**Why this priority**: it contains the stage filter, the must-have of the training guide, and is useful without the board.

**Independent Test**: with Opportunities of several owners, Accounts, stages, amounts (also equal and empty ones) and dates, try
every filter alone and several together, with each of the four sort orders and with a search, and compare rows, order and number.

**Acceptance Scenarios**:

1. **Given** the list was left with other choices, or was never open, **When** the user opens it with "Show as list" or its
   address, **Then** the search is empty, "All stages" and "Expected close date (earliest first)" are chosen, no filter is active,
   "Filters" is closed, and the rows and their order are the same as before this feature. (The same address opened again while the
   list is shown: D18.)
2. **Given** Opportunities in all six stages, **When** the user chooses "Negotiation" and "Amount (highest first)", **Then** only
   those in Negotiation are shown, the highest amount first, and the number above the table is the number of rows.
3. **Given** Mori sees Opportunities of Ken and Yui, **When** Mori opens "Filters" and chooses Ken and "Overdue only", **Then**
   only Ken's overdue Opportunities are shown and the button says "Filters (2)"; **When** Mori closes it, **Then** both filters
   still apply and the button still says "Filters (2)".
4. **Given** amounts of ¥999,999, ¥1,000,000, ¥2,000,000, ¥2,000,001 and an empty one, **When** the user sets the amount from
   1,000,000 to 2,000,000, **Then** exactly the two with ¥1,000,000 and ¥2,000,000 are shown.
5. **Given** expected close dates on the day before, on, between and after two limits, **When** the user sets both dates, **Then**
   those on and between the limits are shown. **Given** only one limit, **Then** the other side is open.
6. **Given** open and closed Opportunities, some without an amount, **When** the user chooses either order of the amount, **Then**
   all open ones come before all closed ones, and in each group those without an amount are last. ¥0 is an amount.
7. **Given** Opportunities with the same amount or the same date, **When** they are sorted, **Then** they keep the order of today
   among themselves.
8. **Given** a search for "kobe" and the stage "Proposal", **When** the list is shown, **Then** only Opportunities that match both
   are there; **When** the user clears the search, **Then** "Proposal" is still chosen.
9. **Given** loaded Opportunities of which none matches the filters, **When** the list is shown, **Then** it says "No
   Opportunities match the filters." with "Clear filters", without a table and without a number. **Given** the search itself
   finds nothing, **Then** the message and "Clear search" of today are shown. **Given** no Opportunity at all, **Then** "No
   Opportunities yet."
10. **Given** any active filter, **When** the user chooses "Clear filters", **Then** all filters, also the stage, are cleared; the
    search and "Sort by" stay.
11. **Given** Ken sees an Opportunity whose Account is hidden from them, **When** Ken opens the choices for Account, **Then** neither
    that Account nor "Account not available" is there; **When** Ken chooses any Account, **Then** that Opportunity is not shown.
12. **Given** each of the four roles, **When** they open the page, **Then** the filters and sort orders are the same, and the
    choices, the number and the messages name or count only what comes from Opportunities that the user may see.
13. **Given** the search "kobe", the stage "Proposal", Ken as owner, "Amount (highest first)" and "Filters" open, **When** the user
    opens an Opportunity and comes back with the browser's Back button, or refreshes the browser page, **Then** all of these are
    there again and the Opportunities are loaded fresh. The address of the page has none of these values. (D10)
14. **Given** the same choices and a wrong limit, **When** the user opens an Opportunity and comes back with Back, **Then** the
    field of the wrong limit is empty and has no message. (D10)
15. **Given** Ken left the list with filters and logged out, **When** Yui logs in on the same browser and reaches the list in any
    way, also with Back, **Then** it has the defaults, and nothing of Ken's choices is shown. (D10)
16. **Given** a chosen owner Ken, **When** the user searches for a text that finds only Opportunities of Yui, **Then** Ken is still
    chosen and shown by name in the choices, and the message for no match is shown; **When** the search is cleared, **Then** Ken's
    Opportunities are shown again. (D11)
17. **Given** a chosen Account, **When** the user opens another page, all Opportunities of this Account become hidden from them, and
    they come back with Back, **Then** "All Accounts" is chosen and the name of the Account is nowhere on the page. (D11)

---

### User Story 2 - Filter and sort the board (Priority: P1)

A user filters the board, reads the number and the amount of each stage for just these Opportunities, and keeps working with the
cards.

**Why this priority**: the board opens first in the menu and is used every day.

**Independent Test**: filter the board, compare the number and total of each column with its cards, move cards by dragging and
with "Move to…", also cards that no longer match afterwards, on a PC and on a phone.

**Acceptance Scenarios**:

1. **Given** the board is opened from the menu, also after it was left with other choices, **When** it is shown, **Then** it has
   "Sort by" and "Filters" with the same choices as the list, but no stage filter, "All" is chosen, no filter is active, and cards,
   order, numbers and totals are the same as before this feature.
2. **Given** a filter is active, **When** the board is shown, **Then** every column shows only matching cards, and its number and
   total amount are those of exactly these cards; an empty column says "0 Opportunities", "¥0" and "No Opportunities", as today.
3. **Given** a phone, **When** a filter is active, **Then** the numbers of all stage buttons follow it and the shown stage stays.
4. **Given** "Amount (lowest first)", **When** the board is shown, **Then** each column is sorted by itself, with cards without an
   amount last.
5. **Given** filters and a sort order, **When** the user changes between "All" and "My Opportunities", or a card is moved and the
   board is loaded again, **Then** they are still chosen and apply to the new cards.
6. **Given** "Overdue only" and an overdue card in Proposal, **When** the user moves it to Won and confirms, **Then** the
   Opportunity is Won, the card disappears, the numbers and totals follow, the notice "Moved to Won. The Opportunity is not shown
   because it does not match the filters." is in the message area, not as an error, and the focus is on the heading of the column
   "Won" (on a phone: on the heading of the stage that is shown). (D12)
7. **Given** a moved card that still matches, **When** the board is loaded again, **Then** the card is at its place in the chosen
   sort order and the focus is where 003 puts it.
8. **Given** active filters, **When** a card is dragged or moved with "Move to…", also to a column that shows no card, **Then** the
   rules, the Lost and Reopen questions and the messages are those of 003; after a cancel or a refusal the filters are unchanged.
9. **Given** the board has cards but none matches, **When** it is shown, **Then** "No Opportunities match the filters." with "Clear
   filters" is above the empty columns. **Given** the board itself has no cards, **Then** it looks as today, without this message.
10. **Given** "My Opportunities", an active filter, "Amount (lowest first)" and "Filters" open, **When** the user opens a card and
    comes back with the browser's Back button, or refreshes the browser page, **Then** all of these are there again and the board is
    loaded fresh; on a phone the shown stage is New. **When** the user comes back with "← Back to Opportunities" or the menu
    instead, **Then** the board has the defaults. (D10)
11. **Given** "All" and a chosen owner Yui, **When** Ken changes to "My Opportunities", **Then** Yui is still chosen and shown by name
    in the choices, and the message for no match is shown; **When** Ken changes back to "All", **Then** Yui's cards are shown. (D11)
12. **Given** the notice of scenario 6, **When** the user starts the next move, changes between "All" and "My Opportunities", or
    changes or clears a filter, **Then** the notice is gone. (D12)
13. **Given** an active filter and a saved move, **When** the fresh board does not contain the card (deleted, no longer visible, no
    longer in this view), or the board cannot be loaded again, **Then** there is no notice. **Given** a moved card that matches the
    filters but is in a stage that the phone does not show, **Then** there is no notice either. (D13)

---

### User Story 3 - Wrong input, keyboard and both languages (Priority: P2)

A user gets a clear message for a wrong limit and can use everything on every device, without a mouse, and in both languages.

**Why this priority**: it completes stories 1 and 2, which already work with correct input.

**Independent Test**: enter wrong limits; use both pages with only the keyboard and with a screen reader; repeat at 375, 768 and
1280 px in English and Japanese.

**Acceptance Scenarios**:

1. **Given** the amount "1.5", "-1" or "abc", **When** the user leaves the field or presses Enter, **Then** "Amount must be a whole
   number of yen, 0 or more." is at that field, this limit does not apply, and all other filters still apply.
2. **Given** an amount from 2,000,000 to 1,000,000, or a date "from" after the date "to", **When** the user leaves the field that was
   entered second, **Then** a message is at the "to" field and neither of the two limits applies; **When** one is corrected,
   **Then** the message is gone and both apply.
3. **Given** "1,000,000" or "１００００００" typed as an amount, **When** the field is left, **Then** it means 1,000,000.
4. **Given** only a keyboard, **When** the user opens "Filters", sets every filter, sorts and clears, **Then** everything can be
   reached and used in the order it is seen.
5. **Given** a screen reader, **When** the user changes a filter and the number of results changes, **Then** it says the new number
   once ("3 Opportunities"), or the message when nothing matches, and the focus stays where it is. It also says whether "Filters" is
   open or closed, and it reads a message at a field together with that field.
6. **Given** active filters and a message, **When** the language is switched, **Then** the app's texts change, and the filters, the
   sort order, the typed values and the shown Opportunities stay, without loading again.
7. **Given** 375, 768 or 1280 px, in both languages, **When** "Filters" is open or closed, **Then** the page does not scroll
   sideways; only the board's own box may, as today.
8. **Given** a date field, **When** the user types a date digit by digit, **Then** there is no message while typing, the focus stays in
   the field, and the limit applies as soon as the date is complete and valid, before the field is left. **When** the user leaves
   the field with an incomplete date or a year outside 2000 to 2100, **Then** "Enter a valid date." is at the field; **When** the
   date becomes right, **Then** the message goes away at once, before the field is left. (D14) Exception: after "Clear" in the
   calendar of the browser it may stay until the field is left. (D21)
9. **Given** a typed amount that is not applied yet, **When** the user presses on a card's name, a link or "Move to…", **Then** the
   amount applies, and only the pressed card or link can react, never another card that is now at that place. (D15)
10. **Given** a typed amount that does not match a card, **When** the user presses on this card or starts to drag it, **Then** the card
    may disappear, no card is opened or moved, no column stays marked, and the next drag of another card works. (D15)

---

### Edge Cases

- A chosen owner or Account is no longer in the loaded Opportunities after a reload, a search or a change to "My Opportunities": it
  stays chosen (D11). When the user then chooses something else, it is no longer in the choices.
- After Back, Forward or a refresh, names of an owner or Account appear only when the fresh Opportunities are loaded (D11).
- Two owners or two Accounts have the same name: each is its own choice, and a choice finds only its own Opportunities.
- Filters that can never match together, for example "Won" and "Overdue only": the message for no match.
- The board has only the Won and Lost Opportunities of the last 30 days (003 FR-022). So its choices and numbers can differ from
  those of the list, with the same filters.
- The page stays open past midnight in Japan: "Overdue" and "Overdue only" keep the state of the last load.
- A search finds nothing while filters are active: only the message of the search; the filters stay chosen.
- "Filters" is closed while a wrong limit is in it: the limit does not apply and is not counted. The message is still there when
  it is opened again.
- A date that is not complete, does not exist or has a year outside 2000 to 2100 (003 FR-011): "Enter a valid date." at the
  field, and the limit does not apply. An amount above 999,999,999,999: the message of 003 FR-009.
- The board cannot be loaded again after a move: the old board stays, as today, with the filters and without the notice (D13).
- The user goes from the list to the board or back with "Show as board" / "Show as list": the other page starts with the defaults.
  With the browser's Back or Forward button, the page has the values it was left with (D10).
- The user chooses the menu entry of the page that is already open: no page is opened, so everything stays, as today.
- Back or Forward goes directly from one entry of a page to another entry of the same page (for example, Back is held down and a record is
  jumped over): the page starts again with the values of that entry, and the Opportunities are loaded fresh (D10).
- The user leaves an amount field by pressing on a link: the amount applies first, so it is there again after Back (D10, D15).
- The user presses the mouse with a typed amount and releases it outside the window or on a disabled button, or the window loses the
  focus: the amount applies all the same, and nothing is opened or moved (D15).
- The user opens the same address again, and the browser makes a refresh out of it: the values stay (D18).
- The stages cannot be loaded: the Opportunities are shown, the stage has only "All stages", and "Something went wrong, please try
  again." is at the field. A stage that came back with Back goes to "All stages" (D20).

## Requirements *(mandatory)*

### Functional Requirements

**Filters**

- **FR-001**: The list and the board MUST have the filters owner, Account, amount from / to, expected close date from / to and
  "Overdue only". The list MUST also have the stage: "All stages" or one of the six. The board MUST NOT have a stage filter (D1).
  When the stages cannot be loaded, the list MUST still work: the stage then has only "All stages", with the message at the field, and a
  stage that came back (FR-014) goes to "All stages" (D20).
- **FR-002**: An Opportunity MUST be shown exactly when it matches all active filters and the search of the list, or the chosen
  "All" / "My Opportunities" of the board (D1).
- **FR-003**: Limits MUST be included, and each limit MUST work without the other. With a limit of the amount, an Opportunity
  without an amount MUST NOT match (D7).
- **FR-004**: "Overdue only" MUST show exactly the Opportunities that have the mark "Overdue" (003 FR-012: open, and before today
  in Japan, decided by the server). The date of the user's device MUST NOT matter.
- **FR-005**: The choices for owner and Account MUST come only from the Opportunities that the page has loaded, sorted by name,
  with "All owners" and "All Accounts" first. The only exception is the choice that is chosen now (FR-007). The other filters MUST
  NOT shorten them. "Account not available" MUST NOT be a choice, and such an Opportunity MUST NOT match a chosen Account (D5).
- **FR-006**: "Sort by" and, on the list, the stage MUST always be visible, from the first answer of the server on; before it there is only
  "Loading…" (D17). "Filters" MUST open and close the others, and it MUST
  be closed when the page opens, except after Back, Forward or a refresh (FR-014). When filters inside it are active, it
  MUST show their number, open or closed: owner, Account, amount, expected close date and "Overdue only" count 1 each, so 5 at
  most. The stage is not counted (D2).
- **FR-007**: While the page stays open, a chosen owner or Account MUST stay chosen after a reload, a search and a change to "My
  Opportunities", also when it is no longer in the loaded Opportunities, and MUST still be shown with its name in the choices. After
  Back, Forward or a refresh (FR-014), a choice that is not in the freshly loaded Opportunities MUST go back to "All owners" / "All
  Accounts", and its name MUST NOT be shown, also not while the page loads (D11).
- **FR-008**: While any filter is active, also only the stage, "Clear filters" MUST be there. It MUST clear all filters and all
  wrong limits, and MUST NOT change the search, "All" / "My Opportunities" or "Sort by". The focus MUST then go to "Filters".

**Sorting**

- **FR-009**: "Sort by" MUST offer: expected close date (earliest first; the default), expected close date (latest first), amount
  (highest first), amount (lowest first). Without an amount MUST be last in both orders of the amount. Equal ones MUST keep the
  order of today (expected close date, earliest first, then name, then id) (D3).
- **FR-010**: On the list, open Opportunities MUST come before closed ones in every order. On the board each column MUST be sorted by
  itself (D3).

**Numbers and messages**

- **FR-011**: The number and the total amount of each board column and the numbers of the stage buttons on a phone MUST be those of
  exactly the shown cards (003 FR-020). The list MUST show the number of its rows above the table, and no number when it has no
  rows. Nothing MUST say or hint that other Opportunities are hidden from the user (D4, 005 FR-016).
- **FR-012**: When Opportunities are loaded but none matches, the page MUST say "No Opportunities match the filters." with "Clear
  filters"; on the board above its columns. When nothing is loaded, the messages MUST be those of today (D8).
- **FR-013**: A wrong amount, a wrong date and "from" above "to" MUST show a message at the field (for "from" above "to": at the
  "to" field). A wrong limit MUST NOT apply and MUST NOT be counted; with "from" above "to" neither of the two applies. The amount
  MUST accept the same input as the form (003 FR-009) (D7). A message about a date MUST appear only when the user leaves the field,
  never while typing, and MUST go away as soon as the value is right (D14). Exception: when "Clear" in the calendar of the browser
  empties a half date, the message MAY stay until the field is left (D21).

**Staying and leaving**

- **FR-014**: Filters, sort order and the open or closed state of "Filters" MUST stay after a move, a reload of the board, a search,
  a change between "All" and "My Opportunities" and a switch of the language, which MUST NOT load again (D6). After the page is left:
  - when the user comes back with the browser's Back or Forward button, and after a refresh of the browser page, the page MUST have
    again the filters that applied, "Sort by", the open or closed state of "Filters", and the search of the list or "All" / "My
    Opportunities" of the board. The records MUST be loaded fresh. A wrong limit MUST NOT come back, and the shown stage on a phone
    MUST start with New (D10);
  - when the page is opened in any other way (menu, "Show as list" / "Show as board", "← Back to Opportunities", an address), it MUST
    start with the defaults: no filter, "Expected close date (earliest first)", "Filters" closed, no search, "All" (D10). When the same
    address is opened again and the browser makes a refresh out of it, the values MAY stay as after a refresh (D18);
  - the values MUST NOT be part of the address, and another user who logs in on the same browser MUST NOT get them (D10).

**The board**

- **FR-015**: Drag and drop, "Move to…", the Lost and Reopen questions, the messages and the rights on a card (003 FR-023, FR-024;
  005 FR-026) MUST NOT change. "Move to…" MUST offer all other stages. While a move runs, the filters and "Sort by" MUST NOT be
  changeable, like "All" / "My Opportunities" today. When an amount applies because the user presses on a card, a link or "Move to…"
  (FR-018), no other card than the pressed one MUST be opened, moved or dragged. If the pressed card disappears, nothing MUST happen
  to it, and drag and drop MUST still work afterwards (D15).
- **FR-016**: A moved card that no longer matches MUST disappear after the reload. The focus MUST go to the heading of the column it
  was moved to; on a phone, where the shown stage stays, to the heading of the shown stage. This is the rule of 003 for a card that
  is gone. The notice of FR-017 MUST NOT change it or take the focus.
- **FR-017**: After a saved move, when the fresh answer of the server contains the card and the card does not match the filters, the
  message area of the board MUST show one neutral notice, not an error: "Moved to {stage}. The Opportunity is not shown because it
  does not match the filters." It MUST go away at the next action: the next move, a change between "All" and "My Opportunities", or
  a change or clearing of the filters (D12). There MUST NOT be a notice when the answer does not contain the card, or when the reload
  failed (D13).

**Use, language, screen sizes**

- **FR-018**: A choice in a list, "Overdue only" and a complete, valid date MUST apply at once, a date also while the user is still in
  the field; an amount when the user leaves the field in any way or presses Enter. Typing MUST NOT move the focus. There MUST NOT be
  an extra button to apply (D14, D15).
- **FR-019**: When the number of results changes, a screen reader MUST be told the new number once (on the board: of all columns
  together), or the message for no match, without moving the focus. After a search it MAY be told again, also when the number is the
  same (D19). The notice of FR-017 MUST also be told once, in addition to the
  number, and the focus rule of FR-016 stays the same. Everything MUST work with only the keyboard. Every filter MUST
  have a name, and a message at a field MUST belong to that field for a screen reader.
- **FR-020**: All texts MUST exist in English and Japanese (table "New texts", rules in
  [015 contracts/texts.md](../015-japanese/contracts/texts.md)).
- **FR-021**: Both pages MUST follow 003 FR-038 at 375, 768 and 1280 px, with "Filters" open and closed. Only the board's own box may
  scroll sideways, as today.

**Permissions and existing features**

- **FR-022**: No record and no setting MUST be saved on the server; the values of FR-014 stay in the user's browser. The
  pages MUST show only what the central permission check allows, and the screen MUST NOT have a rule for a role (005 FR-027) (D9).
- **FR-023**: The Opportunities section on an Account's page (003 FR-027) MUST NOT change. No existing test MUST be deleted or made
  less strict.

### New texts

Only texts that do not exist in the app yet. Used as they are: "1 Opportunity" / "{count} Opportunities" (商談1件 / 商談{count}件, also
for the number above the list), "Owner", "Account", "Stage", "No Opportunities", "Clear search", "Enter a valid date." and both
messages for a wrong amount.

| English | Japanese | Where | State |
|---|---|---|---|
| Filters | 絞り込み | Button, no active filter in it | Decided |
| Filters ({count}) | 絞り込み（{count}） | Button, with active filters | Decided |
| Clear filters | 絞り込みをクリア | Button, also in the message for no match | Decided |
| All stages | すべてのフェーズ | First choice of the stage | Decided |
| All owners | すべての所有者 | First choice of the owner | Decided |
| All Accounts | すべての会社 | First choice of the Account | Decided |
| Amount from (¥) | 金額（下限・円） | Field | Decided |
| Amount to (¥) | 金額（上限・円） | Field | Decided |
| Expected close date from | 完了予定日（開始） | Field | Decided |
| Expected close date to | 完了予定日（終了） | Field | Decided |
| Overdue only | 期限切れのみ | Checkbox | Decided |
| Sort by | 並べ替え | Name of the list of sort orders | Decided |
| Expected close date (earliest first) | 完了予定日が早い順 | Sort order, default | Decided |
| Expected close date (latest first) | 完了予定日が遅い順 | Sort order | Decided |
| Amount (highest first) | 金額が高い順 | Sort order | Decided |
| Amount (lowest first) | 金額が低い順 | Sort order | Decided |
| No Opportunities match the filters. | 条件に一致する商談はありません。 | Message for no match | Decided |
| This amount must not be lower than "Amount from". | 金額は下限以上の値を入力してください。 | At "Amount to" | Decided |
| This date must not be before "Expected close date from". | 完了予定日は開始日以降の日付を入力してください。 | At "Expected close date to" | Decided |
| Moved to {stage}. The Opportunity is not shown because it does not match the filters. | フェーズを「{stage}」に変更しました。条件に一致しないため、この商談は表示されていません。 | Board, notice of FR-017 | Decided |

### Key Entities

- **Opportunity** (exists, 003): read only here. The filters use its owner, Account, stage, amount, expected close date and the mark
  "Overdue". This feature adds no field and no new entity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In 100% of the tests with every filter alone and with combinations, the list and the board show exactly the matching
  Opportunities, in the right order for each of the four sort orders.
- **SC-002**: In 100% of the tests, the number and the total of every board column, the numbers of the stage buttons and the number
  above the list equal the shown Opportunities.
- **SC-003**: In 100% of the tests with each of the four roles, no choice, number or message comes from a record hidden from the user.
  The only exception is a name that the user chose while the page is still open (D11).
- **SC-004**: From the open list, a user sees one stage with the highest amount first after 2 choices, and the overdue Opportunities of
  one owner after opening "Filters" and 2 choices.
- **SC-005**: With 1,000 Opportunities (as in 003 SC-003), a new filter or sort order is shown in under 1 second.
- **SC-006**: In the browser check at 375, 768 and 1280 px, in English and in Japanese, no page scrolls sideways and no text is in the
  wrong language.
- **SC-007**: All tests from before this feature still pass.

## Assumptions

- **Idea for the plan**: both pages already load all records they show. So filtering and sorting can happen in the browser, without a
  new endpoint and without a migration. The plan decides. Points for `/speckit-plan`, not decided here:
  1. A change of `location.key` starts `GET /api/me` in `RequireLogin.jsx` and also an effect in `Layout.jsx`. So keeping the values
     for D10 must not do that at every change of a filter.
  2. The pure filter and sort functions could be tested with Node's own test runner (Node 26 is installed), without a new package.
  3. A card that is removed from the page during a drag may not get "dragend" (D15).
  4. The server sorts the names. So equal ones keep the order of the answer, and the browser never sorts by the name of the
     Opportunity.
- "Filters" does not count the stage, because the stage is always visible.
- When the number of results stays the same after a change of a filter, a screen reader is told nothing new. After a search it may be told
  the number again (D19).
- An owner is shown with the full name only, as in the list, also when the user is inactive.

**Connected effects**

- **003**: gets a dated note when 011 is built, at US1-12, US1-13, US2-3, US2-4, US2-15, US9-4, US9-5, FR-005, FR-006, FR-020, FR-021,
  FR-024, FR-025 (also: after Back, Forward or a refresh the board opens with the view it was left with, D10) and FR-038 (the
  numbers in the stage chooser).
- **013**: its Activities page does not change; after Back it still opens with its defaults (013 D12). *(2026-12-30: only the
  layout of its cards changes, up to 3 next to each other (013 D19); not its filters and not what Back does.)*
- **007** (Forecast field): the filter, the sort order and the column totals use the full amount, not the expected revenue. Its spec
  decides whether Forecast gets a filter (now: no). A chart cannot open a filtered list, because the filters are not part of the
  address.
- **010** (demo data): it needs overdue Opportunities of at least two owners, several in Negotiation with different amounts, two with
  the same amount, some without an amount, closed ones inside and outside the last 30 days, and one whose Account its owner may not
  see.

**Out of scope**: saved filters; own conditions; filters for Leads, Accounts and Contacts; sorting by a click on a column heading;
export.

**Dependencies**: 003 (list, board, screen sizes), 005 (roles, the one permission check) and 015 (both languages).
