# Feature Specification: Opportunities and Pipeline Board

**Feature Branch**: `003-opportunities`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Opportunities and pipeline board. Logged-in users can create, view,
edit, delete and list Opportunities (possible sales to an Account), and follow them on a board by
stage. Fields: name (required), Account (required), stage, amount (optional), expected close date
(required), description (optional), owner. Created and last-changed times are shown as in 002.
Stages: a fixed list in this order, each with a fixed probability that users see but cannot edit:
New 10%, Discovery 25%, Proposal 50%, Negotiation 75% (open stages), Won 100%, Lost 0% (closed
stages). A new Opportunity starts in New; the user may choose any open stage, but not Won or Lost.
Amount: whole Japanese yen, 0 or more, always stored with a currency code (JPY only for now, no
currency choice on screen); empty is shown as '—' and counts as 0 in totals. Dates: 'Expected
close date' typed by the user, date only, may be in the past; 'Closed date' set by the app to
today in Japan time when marked Won or Lost, empty while open, never typed; winning or losing does
not change the expected close date; overdue = open and expected close date before today (JST).
Account: chosen from the Accounts the user may see; always present; deleting an Account that has
any Opportunity is refused ('This Account has Opportunities. Delete them or move them to another
Account first.'), also when the user may not see them, never saying how many. Owner: same rules
as 002. Board: one column per stage with count and total; cards with name, Account, amount,
expected close date, overdue mark, owner, sorted by earliest expected close date; moved by drag
and drop or a 'Move to' menu, same rules, all possible without drag and drop; refused or failed
moves return the card and show the reason; Won and Lost columns show only the last 30 days (board
display only) and say so; 'All' or 'My Opportunities'; counts and totals include only what the
column shows. List: every Opportunity the user may see, searched by name as in 002, sorted by
expected close date. Won, lost, reopen from the page and the board: Won asks for confirmation;
Lost requires a reason (Price, Competitor, No budget, No decision, Not a good fit, Other) and an
optional note; reopen means choosing an open stage and clears closed date, reason and note; Won
to Lost and Lost to Won are refused (reopen first). Account page: Opportunities section below
Contacts, open ones first, with 'New Opportunity'. Sidebar: 'Opportunities' after 'Contacts';
opens the board, which links to the list and back. A header button on every page hides and shows
the sidebar ('Hide menu' / 'Show menu'), keyboard-usable, remembered in that browser, shown the
first time. Permissions as in 002 through the central permission check. Our own wording and look.
Out of scope: Contacts on Opportunities, more currencies, products, editable stages or
probabilities, stage history, forecasting, weighted totals, charts (007), a horizontal menu. Open
questions for clarify: can other fields of a closed Opportunity still be edited; must an amount be
filled in before marking as Won; the largest allowed amount."

*Note (2027-01-01, 007): forecasting and charts were out of scope here; 007 adds the field Forecast and
one chart on Home (`specs/007-expected-revenue/spec.md`). The totals of the board stay the full amount.*

## Clarifications

### Session 2026-12-22

- Q: Can a closed Opportunity still be edited? → A: Yes: name, Account, amount, expected close
  date, description and owner; for a Lost one also the lost reason and note, with the same rules
  as when marking as Lost. Its stage changes only by reopening; the closed date can never be
  edited, and editing does not change it. The edit form shows the stage of a closed Opportunity as
  text, not as a choice.
- Q: Must an amount be filled in before marking as Won? → A: Yes; 0 is allowed. Otherwise it is
  refused, from the page and the board, with "Enter an amount before marking this Opportunity as
  Won." The amount of a Won Opportunity cannot be emptied by editing: "A Won Opportunity must have
  an amount."
- Q: What is the largest allowed amount? → A: 999,999,999,999 yen. Above that: "Amount must be at
  most 999,999,999,999 yen."
- Q: Does moving a closed card to an open column ask first? → A: Yes. For Won: "Reopen this
  Opportunity in <stage>? Its closed date will be cleared." For Lost: "Reopen this Opportunity in
  <stage>? Its closed date, lost reason and note will be cleared." Cancelling returns the card
  with nothing changed. Reopening from the page gives the same warning together with the stage
  choice.
- Q: Is a note required when the lost reason is Other? → A: Yes: "Write a note to explain the
  reason." It stays optional for the other reasons.
- Correction (developer review): a change made from a screen that shows an old state never
  silently reopens or re-closes an Opportunity. A stage change meant for an open Opportunity is
  refused once it is closed ("This Opportunity is already closed. Reopen it to change its
  stage."); marking a Won one as Won again or a Lost one as Lost again is refused ("This
  Opportunity is already Won." / "This Opportunity is already Lost."); reopening an open one is
  refused ("This Opportunity is already open.").
- Correction (developer review): after a move refused because the Opportunity was deleted, closed
  or reopened by someone else, the board shows the reason and reloads; any other refusal, a
  failure or a cancel returns the card to its old column.
- Correction (developer review): the Opportunities list shows open Opportunities first, then
  closed ones, each group sorted by expected close date (earliest first).
- Correction (developer review): an expected close date with a year before 2000 or after 2100 is
  refused with "Enter a valid date."
- Correction (developer review): Account delete checks permission first ("The requested item was
  not found." / "You do not have permission to do this."), and only then the Opportunities rule.
- Correction (developer review): the owner is listed among the editable fields in FR-003 (rules in
  FR-028).
- Decision (developer review): an edit form opened while the Opportunity was open and saved when
  it is closed is always refused, even if the stage was not touched: "This Opportunity is already
  closed. Reopen it to change its stage." Nothing is saved.
- Decision (developer review): an edit form opened while the Opportunity was closed (Won or Lost)
  and saved when it is open, or in the other closed stage (Won → Lost, Lost → Won), is always
  refused: "This Opportunity was reopened by someone else. Open it again to edit it." Nothing is
  saved.
- Decision (developer review): after a refusal because someone else closed or reopened the
  Opportunity, its page shows the message and reloads to the current state (like the board); the
  edit form shows the message, keeps what the user typed, and gives a link to the Opportunity's
  page, without reloading by itself. Ordinary edits where the Opportunity is still open at the
  save, or in the same closed stage as when the form was opened, still follow "last save wins".
- Decision (developer review): for an edit form, only two things count: the stage when the form
  was opened and the stage when it is saved. What happened in between is not tracked. A form
  opened on a closed Opportunity that is in the same closed stage at the save (for example Won,
  reopened, Won again) is accepted, and the last save wins.
- Decision (developer review): an edit form whose Opportunity was deleted by someone else is
  refused with "The requested item was not found."; the form keeps what the user typed and gives
  a link to the board, without reloading by itself.
- Decision (developer review): an action on the Opportunity's page (Won, Lost, Reopen or Delete)
  that fails because someone else deleted the Opportunity shows "The requested item was not
  found." and reloads the page, which gives the existing not-found page with a link to the board.
- Addition (developer, 2026-12-22): the app must work on a phone, a tablet and a PC, tested at
  375 px, 768 px and 1280 px wide, on the login page and every page after login, including the
  001 and 002 pages (User Story 9, FR-038, SC-011). On a phone the menu is hidden when a page
  opens; the remembered hide / show choice (User Story 8, FR-035) applies to tablet and PC only.
  On touch screens cards are moved with "Move to"; drag and drop is promised only for a mouse.
- Decisions (developer review of `checklists/pipeline.md`, 2026-12-23): (1) an edit form saved
  while the Opportunity stayed open keeps a colleague's change to stage, Account or owner unless
  the user changed that field; the other fields are saved as shown in the form. (2) Between open
  stages only "open or closed" is checked; of two moves, the later one wins. (3) Accepted:
  reopening from a screen that shows Won while the Opportunity is now Lost (or the reverse) is
  allowed and clears the closed date, lost reason and note, even if the warning did not mention
  them. (4) A move to Won refused for a missing amount reloads the board when the card showed an
  amount (someone else emptied it), and does not reload when the card showed none. (5) The edit
  form shows an Account the user may not see as "Account not available", chosen; leaving it
  counts as unchanged. (6) A board reload keeps the chosen "All" / "My Opportunities" view and,
  on a phone, the shown stage (also after a move); opening the board starts on "All". (7)
  Amounts: commas only between correct groups of three; "¥" refused; leading zeros allowed. (8)
  "Overdue" is also shown in the Account's Opportunities section. (9) At 1280 px with the menu
  shown all six board columns are visible; a narrower PC window may scroll inside the board.
  (10) On a tablet, long names and emails in tables wrap, amounts and dates never break, and a
  table that is still too wide scrolls inside its own box; the page never scrolls sideways. (11)
  Text is at least 14 px at every width; form fields at least 16 px on a phone. (12) The
  Opportunity delete question is "Delete <name>?"; an unknown board view gives "Choose All or My
  Opportunities.". (13) The Lost and Reopen questions stay open, keeping what was typed, after a
  field error, a lost connection or a server error, and close after a permission, not-found or
  state refusal. (14) A message after a refusal is shown at the top of the board or page, stays
  through the reload and goes away at the user's next action or page change. (15) "005
  Profiles" and "006 Roles" in this spec mean 005 Roles and access. Plan documents only: the
  header at 375 px, focus in dialogs and the phone menu, the start and end of each timing, and
  "Choose a stage from the list." (API only).
- Additions (developer, 2026-12-23, before phase 4): the board offers "New Opportunity" (FR-026);
  if the other board view cannot be loaded, the board shown stays, the message is shown and the
  chosen view goes back to the shown one (FR-025). Plan documents only (research.md §13, §16):
  one move at a time, switching views quickly, the "Move to" list inside the card, focus after
  a reload, and board text sizes.

## User Scenarios & Testing *(mandatory)*

The users are the same sales staff and administrators as in 001 and 002. In this feature, every
active logged-in user may do everything with Opportunities, because the central permission check
still allows everything. Later features (005 Profiles, 006 Roles) make it stricter without
changing anything in this feature.

*Note (2026-12-28, developer, 005): 005 Roles and access now does this
(`specs/005-roles-access/spec.md` FR-002, FR-013). The screens hide what the user may not use, also
"Move to" and dragging (FR-026).*

**Stages used throughout this spec** (fixed, in this order):

| Stage | Probability | Kind |
|---|---|---|
| New | 10% | open |
| Discovery | 25% | open |
| Proposal | 50% | open |
| Negotiation | 75% | open |
| Won | 100% | closed |
| Lost | 0% | closed |

"Today" always means today's date in Japan time (JST), whatever the user's computer is set to.

### User Story 1 - Record and manage Opportunities (Priority: P1)

A salesperson records a possible sale to an Account as an Opportunity, with an expected close
date and, if known, an amount. They open it later, correct it as the deal develops, and see all
Opportunities in one list.

**Why this priority**: Opportunities are the heart of a sales CRM; without them there is nothing
to put on a board.

**Independent Test**: log in, create an Opportunity with only the required fields, then one with
every field filled in; open each from the list, edit one, search the list, and check the list
order, the shown stage, probability, amount, dates and owner.

**Acceptance Scenarios**:

1. **Given** a logged-in user and an existing Account, **When** they create an Opportunity with a
   name, that Account and an expected close date only, **Then** it is saved in stage "New", its
   page is shown with probability "10%", amount "—", closed date empty, and its owner is the user
   who created it.
2. **Given** a user creating an Opportunity, **When** they fill in name, Account, stage
   "Proposal", amount 1200000, expected close date and description, **Then** all values are saved
   and the page shows stage "Proposal", probability "50%" and amount "¥1,200,000".
3. **Given** a user creating an Opportunity, **When** they look at the stage choice, **Then** it
   offers only New, Discovery, Proposal and Negotiation, with New already chosen; **When** a
   request to create one in Won or Lost is sent anyway, **Then** nothing is saved and "Choose an
   open stage." is shown next to the stage field.
4. **Given** a user creating or editing an Opportunity, **When** the name is empty (or only
   spaces), **Then** nothing is saved and "Opportunity name is required." is shown next to the
   name field.
5. **Given** a user creating or editing an Opportunity, **When** no Account is chosen, or the
   chosen Account does not exist or may not be seen by the user (for example, deleted by someone
   else in the meantime), **Then** nothing is saved and "Choose an Account from the list." is shown
   next to the Account field.
6. **Given** a user creating or editing an Opportunity, **When** the expected close date is empty,
   **Then** nothing is saved and "Expected close date is required." is shown next to the field;
   **When** it is not a real date (for example Feb 30), or its year is before 2000 or after 2100
   (for example the typing mistake 0026-12-25), **Then** nothing is saved and "Enter a valid
   date." is shown there.
7. **Given** a user creating or editing an Opportunity, **When** the amount is negative, has a
   decimal part, or is not a number, **Then** nothing is saved and "Amount must be a whole number
   of yen, 0 or more." is shown next to the amount field; **When** the amount is above
   999,999,999,999, **Then** nothing is saved and "Amount must be at most 999,999,999,999 yen." is
   shown there. An amount of exactly 999,999,999,999 is saved.
8. **Given** a user creating an Opportunity, **When** the expected close date is in the past (but
   not before 2000), **Then** it is saved, and the Opportunity is shown as overdue (FR-012).
9. **Given** an open Opportunity, **When** a user edits its name, Account, open stage, amount,
   expected close date or description and saves, **Then** the changes are shown on its page, in
   the list and on the board, and the owner does not change (owner changes: User Story 6).
10. **Given** a user editing an open Opportunity, **When** they look at the stage choice, **Then**
    it offers only the open stages; Won and Lost are reached only through "Mark as Won" and "Mark
    as Lost" (User Story 3).
11. **Given** an Opportunity's page, **When** a user looks at it, **Then** they see its name,
    Account (as a link to the Account's page), stage, probability, amount, expected close date,
    closed date, description, the owner's full name, when it was created and last changed (in
    JST), and, for a lost Opportunity, its lost reason and note.
12. **Given** several Opportunities, open and closed, **When** a user opens the Opportunities
    list, **Then** every Opportunity they may see is listed, whatever its stage or closed date:
    open Opportunities first, then closed ones, each group sorted by expected close date (earliest
    first), showing at least name, Account, stage, amount, expected close date and owner, each row
    linking to the Opportunity's page.
    *Note (2026-12-31, 011): this is the list as it opens; it now has filters, "Sort by" and its number.*
13. **Given** Opportunities "Kobe Steel renewal", "Osaka Foods trial" and "kobe bakery POS",
    **When** a user searches the list for "kobe", **Then** only the two Kobe Opportunities are
    shown, still in the list's order (open first, then closed, each by expected close date); a
    search that matches nothing says that no Opportunities match and offers a way to clear the
    search; spaces at the start and end of the search are ignored and an empty search shows the
    full list.
    *Note (2026-12-31, 011): the search works together with the filters and "Sort by", which stay chosen.*
14. **Given** a user editing an Opportunity, **When** they cancel, **Then** nothing is changed.
15. **Given** an amount field left empty on an open or Lost Opportunity, **When** it is saved,
    **Then** the amount is stored as empty (not 0) and shown as "—".

---

### User Story 2 - Follow the pipeline on a board (Priority: P1)

A salesperson opens a board with one column per stage, sees at a glance how many deals and how
much money sit in each stage, and moves a deal to its next stage by dragging its card or by using
a "Move to" menu.

**Why this priority**: the board is how salespeople work with their pipeline every day; it is the
main thing that makes the app a sales CRM.

**Independent Test**: with Opportunities in several stages (some overdue, some closed recently,
some closed more than 30 days ago, some owned by another user), open the board and check columns,
counts, totals, card contents and order; move cards with drag and drop and with "Move to", using
only the keyboard for the latter; switch between "All" and "My Opportunities"; with a second
browser, change Opportunities behind the first browser's back and move them on its board.

**Acceptance Scenarios**:

1. **Given** a logged-in user, **When** they open the board, **Then** it shows six columns in
   stage order (New, Discovery, Proposal, Negotiation, Won, Lost), each headed by the stage name,
   its probability, its number of Opportunities and its total amount. (On a phone one stage is
   shown at a time: User Story 9, scenario 4.)
2. **Given** Opportunities in a column, **When** the user looks at a card, **Then** it shows the
   name (linking to the Opportunity's page), the Account name, the amount (or "—"), the expected
   close date, the owner's full name, and "Overdue" when the Opportunity is overdue.
3. **Given** a column with several cards, **When** the board is shown, **Then** the cards are
   sorted by expected close date, earliest first.
   *Note (2026-12-31, 011): this is the default; "Sort by" offers three other orders.*
4. **Given** a column with amounts ¥1,000,000, ¥250,000 and one empty amount, **When** the board is
   shown, **Then** the column says "3 Opportunities" and its total is "¥1,250,000"; an empty
   column says "0 Opportunities" and "¥0".
   *Note (2026-12-31, 011): with filters, the number and the total are those of the cards that match.*
5. **Given** Won and Lost Opportunities closed today, 30 days ago and 31 days ago, **When** the
   board is shown, **Then** the Won and Lost columns show only those closed today and 30 days ago,
   each column says "Closed in the last 30 days", and its count and total include only the shown
   cards; the older ones still appear in the list and on their Account's page and are not changed.
6. **Given** an open Opportunity's card, **When** the user drags it to another open stage's column
   and drops it, **Then** the Opportunity's stage changes to that stage, the card appears in the
   new column, and both columns' counts and totals are updated.
7. **Given** a card, **When** the user opens its "Move to" menu, **Then** it lists every other
   stage; choosing a stage has the same result as dragging the card to that column.
8. **Given** a user who does not use a mouse, **When** they move to a card's "Move to" menu with
   the keyboard, open it, choose a stage and answer any question that follows, **Then** the move
   is made exactly as with drag and drop; everything on the board can be done without drag and
   drop.
9. **Given** an open Opportunity's card, **When** it is dropped on the Won column or "Won" is
   chosen in its "Move to" menu, **Then** the same confirmation as "Mark as Won" is asked (User
   Story 3); when it is dropped on the Lost column or "Lost" is chosen, **Then** the same lost
   reason question as "Mark as Lost" is asked. Cancelling either returns the card to its old
   column with nothing changed.
10. **Given** an open Opportunity's card with an empty amount, **When** it is moved to Won and the
    confirmation is accepted, **Then** the move is refused, the card returns to its old column, and
    "Enter an amount before marking this Opportunity as Won." is shown.
11. **Given** a Won card, **When** it is moved to an open stage (for example Proposal), **Then** the
    user is asked "Reopen this Opportunity in Proposal? Its closed date will be cleared."; for a
    Lost card the question is "Reopen this Opportunity in Proposal? Its closed date, lost reason
    and note will be cleared."; **When** they confirm, **Then** it is reopened in that stage (User
    Story 3, scenario 6); **When** they cancel, **Then** the card returns to its old column with
    nothing changed.
12. **Given** a Won card, **When** it is moved to Lost (or a Lost card to Won), **Then** the move is
    refused, the card returns to its old column, and "Reopen this Opportunity before marking it as
    Lost." (or "Reopen this Opportunity before marking it as Won.") is shown.
13. **Given** a board opened before someone else deleted, closed or reopened an Opportunity,
    **When** the user moves that Opportunity's card and the move is refused for that reason
    ("The requested item was not found.", "This Opportunity is already closed. Reopen it to change
    its stage.", "This Opportunity is already Won.", "This Opportunity is already Lost.", "This
    Opportunity is already open.", or a "Reopen this Opportunity before marking it as …" message
    for a card the board showed in an open column), **Then** the reason is shown and the board is
    reloaded, so every column, count and total shows the current state. The same happens when a
    move to Won is refused with "Enter an amount before marking this Opportunity as Won." for a
    card that showed an amount (someone else emptied it in the meantime).
14. **Given** a move refused for any other reason (for example "You do not have permission to do
    this.", a missing amount on a card that showed no amount, or a missing lost reason) or one
    that fails (for example the connection is lost: "Something went wrong, please try again."),
    **When** it is answered, **Then** the card returns to its old column, counts and totals are
    as before, and the reason is shown.
15. **Given** the board, **When** the user chooses "My Opportunities", **Then** only Opportunities
    they own are shown, and every count and total covers only those; **When** they choose "All",
    **Then** every Opportunity they may see is shown again. "All" is chosen when the board opens;
    a reload of the board after a move or a refusal keeps the chosen view.
    *Note (2026-12-31, 011): after Back, Forward or a refresh the board opens with the view it was left with.*
16. **Given** the board, **When** the user chooses the link to the list, **Then** the Opportunities
    list opens; the list has a link back to the board.
17. **Given** a card dropped back on its own column, **When** it is dropped, **Then** nothing
    changes.

---

### User Story 3 - Win, lose and reopen (Priority: P1)

When a deal ends, the salesperson marks it as Won or Lost. For a lost deal they say why, so the
team can learn why deals are lost. If a deal comes back to life, they reopen it. A closed deal's
details can still be corrected without reopening it.

**Why this priority**: closing deals is the result the whole pipeline exists for; without it the
board never shows outcomes.

**Independent Test**: from an Opportunity's page, mark one as Won (with and without an amount),
one as Lost (with and without a note, and with "Other"), try Won → Lost directly, edit a closed
one, then reopen each; repeat a Won, a Lost and a reopen from the board; with two browsers, act on
an Opportunity that the other browser has just closed or reopened.

**Acceptance Scenarios**:

1. **Given** an open Opportunity with an amount (0 or more), **When** the user chooses "Mark as
   Won" on its page, **Then** they are asked "Mark this Opportunity as Won?"; **When** they confirm,
   **Then** its stage becomes Won, its probability 100%, its closed date today, and its expected
   close date is unchanged; **When** they cancel, **Then** nothing changes.
2. **Given** an open Opportunity with an empty amount, **When** the user marks it as Won from its
   page or from the board and confirms, **Then** it is refused with "Enter an amount before marking
   this Opportunity as Won." and nothing changes. An amount of 0 is enough.
3. **Given** an open Opportunity's page, **When** the user chooses "Mark as Lost", **Then** they are
   asked for a lost reason, chosen from Price, Competitor, No budget, No decision, Not a good fit,
   Other (in this order, none chosen at first), and a note; **When** they confirm with a reason,
   **Then** its stage becomes Lost, its probability 0%, its closed date today, the reason and note
   are saved, and its expected close date is unchanged.
4. **Given** the lost reason question, **When** the user confirms without choosing a reason (or a
   request sends a reason not on the list), **Then** nothing is saved and "Choose a lost reason."
   is shown next to the reason; **When** the reason is "Other" and the note is empty (or only
   spaces), **Then** nothing is saved and "Write a note to explain the reason." is shown next to
   the note; for any other reason the note may be empty; **When** they cancel, **Then** nothing
   changes.
5. **Given** a Won Opportunity, **When** the user tries to mark it as Lost, **Then** it is refused
   with "Reopen this Opportunity before marking it as Lost." and nothing changes; likewise a Lost
   Opportunity marked as Won is refused with "Reopen this Opportunity before marking it as Won."
   On the page, a closed Opportunity offers "Reopen" instead of "Mark as Won" / "Mark as Lost".
6. **Given** a closed Opportunity's page, **When** the user chooses "Reopen", **Then** they are
   asked to choose an open stage, together with the same warning as on the board ("Reopen this
   Opportunity in <stage>? Its closed date will be cleared." for a Won one; "… Its closed date,
   lost reason and note will be cleared." for a Lost one, where <stage> is the chosen stage);
   **When** they confirm, **Then** its stage becomes that stage, its probability that stage's
   probability, and its closed date, lost reason and note are cleared; its expected close date and
   amount are unchanged (so it may now be overdue); **When** they cancel, **Then** nothing changes.
7. **Given** a user reopening an Opportunity, **When** they choose no stage or a closed stage,
   **Then** nothing is saved and "Choose an open stage." is shown.
8. **Given** a user who marks an Opportunity as Won or Lost, **When** it is saved, **Then** the
   closed date is set by the app and cannot be typed or changed by any user, on any screen or
   request.
9. **Given** a closed Opportunity, **When** a user edits its name, Account, amount, expected close
   date, description or owner and saves, **Then** the changes are saved with the same field rules
   as for an open one, and its stage and closed date do not change. The edit form shows the stage
   as text, not as a choice, and has no closed date field.
10. **Given** a Lost Opportunity, **When** a user edits its lost reason or note and saves, **Then**
    the change is saved with the same rules as when marking as Lost (scenario 4); the edit form of
    a Won or open Opportunity has no lost reason or note fields.
11. **Given** a Won Opportunity, **When** a user empties its amount and saves, **Then** nothing is
    saved and "A Won Opportunity must have an amount." is shown next to the amount field; changing
    it to another amount (0 or more) is saved.
12. **Given** a closed Opportunity, **When** a request tries to change its stage by editing, **Then**
    it is refused with "This Opportunity is already closed. Reopen it to change its stage." and
    nothing changes.
13. **Given** an edit form opened while the Opportunity was open, **When** someone else marks it as
    Won or Lost and the user then saves the form, whether or not they changed the stage, **Then**
    it is refused with "This Opportunity is already closed. Reopen it to change its stage.",
    nothing is saved, and it stays closed.
14. **Given** a page opened while an Opportunity was open, **When** someone else marks it as Won
    and the user then marks it as Won, **Then** it is refused with "This Opportunity is already
    Won." and its closed date stays as it was; likewise marking an already Lost one as Lost is
    refused with "This Opportunity is already Lost." and its closed date, reason and note stay as
    they were. (Marking it as the other closed stage gives the "Reopen this Opportunity before
    marking it as …" message of scenario 5.)
15. **Given** a page opened while an Opportunity was closed, **When** someone else reopens it and
    the user then chooses "Reopen", **Then** it is refused with "This Opportunity is already
    open." and its stage does not change.
16. **Given** a closed Opportunity, **When** it is shown anywhere, **Then** it is never marked as
    overdue.
17. **Given** an edit form opened while the Opportunity was closed (Won or Lost), **When** the user
    saves the form and the Opportunity is at that moment open (someone else reopened it), or in
    the other closed stage (it was Won and is now Lost, or was Lost and is now Won), **Then** it is
    refused with "This Opportunity was reopened by someone else. Open it again to edit it." and
    nothing is saved.
18. **Given** an edit form, **When** the user saves it and the Opportunity is open at the save
    after being open when the form was opened, or is in the same closed stage at the save as when
    the form was opened (also if someone else reopened it and closed it again in that same stage
    in between, for example Won, reopened, Won again), **Then** the save is accepted and the last
    save wins, as in 002. Only the stage when the form was opened and the stage at the save are
    compared; what happened in between is not tracked.
19. **Given** an Opportunity's page, **When** an action there (Mark as Won, Mark as Lost, Reopen)
    is refused because someone else closed or reopened the Opportunity in the meantime (scenarios
    14 and 15, or a "Reopen this Opportunity before marking it as …" message on a page that showed
    it as open), **Then** the message is shown and the page is reloaded to show the current state;
    **When** an action there (Mark as Won, Mark as Lost, Reopen or Delete) fails because someone
    else deleted the Opportunity, **Then** "The requested item was not found." is shown and the
    page is reloaded, which shows the not-found page with a link to the board. The message is
    shown at the top of the page, stays through the reload, and goes away at the user's next
    action on the page or when another page opens.
20. **Given** an edit form whose save is refused because someone else closed or reopened the
    Opportunity (scenarios 13 and 17), **When** the refusal is shown, **Then** the form keeps
    everything the user typed, shows the message, and gives a link to the Opportunity's page; the
    form does not reload by itself.
21. **Given** an edit form whose Opportunity was deleted by someone else, **When** the user saves
    it, **Then** it is refused with "The requested item was not found.", nothing is created or
    changed, and the form keeps everything the user typed and gives a link to the board; the form
    does not reload by itself.

---

### User Story 4 - Delete Opportunities, and keep Accounts with Opportunities (Priority: P1)

A salesperson removes an Opportunity entered by mistake. An Account that still has Opportunities
cannot be deleted, so that no Opportunity is ever left without an Account.

**Why this priority**: an Opportunity always has an Account; without this rule, deleting an
Account (possible since 002) would break Opportunities.

> **Note (2026-12-24, 004)**: from 004 on, after the delete question is confirmed on an
> Opportunity's or an Account's page, the page shows "Deleting <name>… Undo" for 5 seconds and
> only then sends the delete; "Undo", or leaving the page during the wait, deletes nothing. See
> `specs/004-leads/spec.md` (User Story 8, FR-037 to FR-039).

> **Note (2026-12-24, 009)**: from 009 on, deleting an Opportunity or an Account also deletes its
> Activities, whoever logged them, and the delete question of both pages always ends with "Its
> Activities will be deleted too." (without a number). An Account with Opportunities still cannot
> be deleted. See `specs/009-activities/spec.md` (User Story 1, FR-012, FR-013).

**Independent Test**: delete an Opportunity from its page; try to delete an Account with an open
Opportunity, one with only a closed Opportunity, and one with none; with automated tests that
make the central check refuse, check the order of the delete checks.

**Acceptance Scenarios**:

1. **Given** an Opportunity's page, **When** a user chooses "Delete" and confirms, **Then** the
   Opportunity is removed for good, the user is taken to the board (or back to the Account's page
   if they came from there), and it no longer appears in the list, on the board, in any count or
   total, or on the Account's page.
2. **Given** a user who chooses "Delete" on an Opportunity, **When** they cancel the confirmation,
   **Then** nothing is deleted.
3. **Given** an Account with at least one Opportunity, open or closed, **When** a user who may
   delete the Account tries to delete it and confirms, **Then** it is refused with "This Account has
   Opportunities. Delete them or move them to another Account first.", and nothing changes: the
   Account, its Contacts and its Opportunities all stay as they were.
   *Note (2026-12-24, 004): when the Account's page shows at least one Opportunity, this refusal
   is shown at once, without the question and without the 5-second wait, and the focus goes to
   the page heading; when its Opportunities are hidden or the section could not be loaded, the
   question and the wait come first and the refusal after the wait. "Delete" can be used only
   after both the Contacts and the Opportunities sections have loaded or failed to load
   (`specs/004-leads/spec.md` User Story 8 scenario 4, FR-039).*
4. **Given** an Account whose only Opportunities are ones the user may not see (once 006 hides
   some), **When** the user tries to delete the Account, **Then** it is refused with the same
   message, which never says how many Opportunities there are.
5. **Given** an Account with Opportunities, **When** a user who may not see the Account tries to
   delete it, **Then** they get "The requested item was not found."; **When** a user who may see it
   but may not delete it tries, **Then** they get "You do not have permission to do this."; in
   both cases the Opportunities rule is not checked or mentioned, and nothing changes.
6. **Given** an Account with no Opportunities, **When** a user deletes it and confirms, **Then** it
   is deleted exactly as in 002: removed for good, and its Contacts kept as Contacts with no
   Account.
7. **Given** an Opportunity deleted by someone else, **When** a user opens it, edits it, moves it,
   marks it as Won or Lost, or reopens it, **Then** they see "The requested item was not found."
   and nothing is created or changed.
8. **Given** an Account whose Opportunities have all been deleted or moved to another Account,
   **When** a user deletes the Account, **Then** it is deleted as in scenario 6.

---

### User Story 5 - See and add Opportunities from an Account's page (Priority: P2)

On an Account's page, the salesperson sees every deal with that company and can add a new one
there without choosing the Account again.

**Why this priority**: makes Accounts and Opportunities work together, but Opportunities are
already usable from the board and list without it.

**Independent Test**: open an Account with open and closed Opportunities and check its
Opportunities section; add an Opportunity from there and check where the user lands.

**Acceptance Scenarios**:

1. **Given** an Account with Opportunities, **When** a user opens the Account's page, **Then** an
   Opportunities section below the Contacts section lists the Account's Opportunities they may
   see, open and closed (whatever their closed date), with name (linking to the Opportunity's
   page), stage, amount, expected close date, owner and "Overdue" when overdue; open ones are
   listed first, each group sorted by expected close date, earliest first.
2. **Given** an Account with no Opportunities, **When** a user opens its page, **Then** the
   Opportunities section says there are no Opportunities yet and offers "New Opportunity".
3. **Given** an Account's page, **When** a user chooses "New Opportunity" there and saves, **Then**
   the Opportunity is linked to that Account (already filled in on the form), and the user returns
   to the Account's page, where the new Opportunity is listed; **When** they cancel, **Then** they
   return to the Account's page and nothing is created.

---

### User Story 6 - Owners and the central permission check (Priority: P1)

Every Opportunity belongs to an owner (a user), with the same owner rules as Accounts and Contacts
in 002. Every action on Opportunities, every list, board column, count, total and Account section,
goes through the central permission check from 001. Today it allows everything for active users;
later features only change that check.

**Why this priority**: required by the constitution (security by default, owner on every business
record), and it is what lets Profiles (005) and Roles (006) restrict access later without touching
these screens.

**Independent Test**: check that created Opportunities get the creator as owner; check (with
automated tests that make the central check refuse or hide records) that every list, page, board
column, count, total and action respects it; check that a logged-out visitor is refused.

**Acceptance Scenarios**:

1. **Given** a user who creates an Opportunity, **When** it is saved, **Then** its owner is that
   user, whatever the request asked for.
   *Note (2026-12-23, 004): an Opportunity created by converting a Lead is owned by the Lead's
   owner (by the converting user if that owner is inactive); see `specs/004-leads/spec.md`
   FR-017.*
2. **Given** an existing Opportunity, open or closed, **When** a user who may edit it chooses
   another **active** user as owner and saves, **Then** the new owner is saved and shown; **When**
   they edit other fields without touching the owner, **Then** the owner stays the same.
3. **Given** a user changing an Opportunity's owner, **When** the chosen user is inactive or does
   not exist, **Then** nothing is saved and "Choose an active user as owner." is shown next to the
   owner field. The owner choice lists only active users, sorted by full name; if the current
   owner is inactive, they are shown in the choice as their full name followed by "(inactive)".
   *Note (2026-12-28, developer, 005): in scenarios 2 and 3 the choice depends on the role, and the
   text becomes "Choose an owner from the list." (`specs/005-roles-access/spec.md` FR-020 to
   FR-024).*
4. **Given** an active logged-in user, **When** they read, create, edit, delete, move, mark as Won
   or Lost, reopen or list Opportunities, or open the board or an Account's Opportunities section,
   **Then** the central permission check is asked first, and in this feature it allows the action
   and shows all Opportunities.
   *Note (2026-12-28, developer, 005): ended by 005: the role decides. A Sales Rep and a CEO may not
   delete Opportunities (`specs/005-roles-access/spec.md` FR-002, FR-013).*
5. **Given** the central permission check refuses an action (as it will under 005 / 006), **When**
   a user tries that action (including a move, Won, Lost or reopen, which count as edits), **Then**
   it is refused with "You do not have permission to do this." in the standard error format, and
   nothing is changed.
6. **Given** the central permission check hides some Opportunities from a user (as it will under
   006), **When** that user opens the list, a search, the board (either view), or an Account's
   Opportunities section, **Then** the hidden Opportunities do not appear and are not included in
   any count or total; **When** they open a hidden Opportunity directly by its address, **Then**
   they get "The requested item was not found."
7. **Given** an Opportunity whose Account the user may not see (as it may be under 006), **When**
   the user sees that Opportunity anywhere (page, list, board card), **Then** the Account is shown
   as "Account not available", with no name and no link; the edit form's Account choice shows
   "Account not available" as the chosen entry; **When** they edit other fields and save while
   that entry is still chosen, **Then** it counts as unchanged, no Account is sent, and the
   Account stays the same.
8. **Given** an Opportunity whose owner has since been deactivated, **When** a user views it,
   **Then** it still shows that owner's full name, and the Opportunity can be used as normal.
9. **Given** a visitor who is not logged in, or a deactivated user, **When** they try any
   Opportunities page, the board or any Opportunities action, **Then** they are refused exactly as
   in 001 (sent to the login page, or "Please log in." / "You have been logged out. Please log in
   again.").

---

### User Story 7 - Sidebar entry (Priority: P1)

Every logged-in user finds Opportunities in the sidebar.

**Why this priority**: without a menu entry, nobody can reach the board.

**Independent Test**: log in as an administrator and as a standard user, and check the sidebar and
where "Opportunities" leads.

**Acceptance Scenarios**:

1. **Given** a logged-in standard user, **When** they look at the sidebar, **Then** it shows
   "Home", "Accounts", "Contacts", "Opportunities" and "My Password".
   *Note (2026-12-23, 004): "Leads" now comes between "Home" and "Accounts"
   (`specs/004-leads/spec.md` FR-034); the sidebar check is now 004 quickstart M1.*
2. **Given** a logged-in administrator, **When** they look at the sidebar, **Then** it shows
   "Home", "Accounts", "Contacts", "Opportunities", "Users" and "My Password".
   *Note (2026-12-23, 004): "Leads" now comes between "Home" and "Accounts"
   (`specs/004-leads/spec.md` FR-034); the sidebar check is now 004 quickstart M1.*
3. **Given** a logged-in user, **When** they choose "Opportunities", **Then** the board opens.
4. **Given** a user on the board, the list, an Opportunity's page or its form, **When** they look
   at the sidebar, **Then** "Opportunities" is marked as the current section.

---

### User Story 8 - Hide and show the sidebar (Priority: P3)

A user who wants more room (for example, for the six board columns) hides the sidebar with a
button in the header, and shows it again the same way.

**Why this priority**: makes the board easier to use on smaller screens, but everything works
with the sidebar always shown.

**Independent Test**: on several pages, hide and show the sidebar with the mouse and with the
keyboard; refresh, log out and log in again, and check that the choice is kept.

**Acceptance Scenarios**:

1. **Given** a logged-in user on any page, **When** they look at the header, **Then** there is a
   button labelled "Hide menu" while the sidebar is shown, and "Show menu" while it is hidden.
   *Note (2026-12-23, 001 T063, 001 research.md §17): the button now shows a three-lines icon
   without visible text; "Hide menu" / "Show menu" is its accessible name and tooltip, with the
   same rules.*
2. **Given** the sidebar is shown on a tablet or PC, **When** the user chooses "Hide menu", **Then**
   the sidebar is hidden and the page content uses the full width; **When** they choose "Show
   menu", **Then** the sidebar is shown again. (On a phone the menu opens over the page instead:
   User Story 9, scenarios 8 and 9.)
3. **Given** a keyboard-only user, **When** they move to the button with the keyboard and press
   Enter or Space, **Then** it works exactly as with a click, and the button's label says what it
   will do next.
4. **Given** a user who hid the sidebar on a tablet or PC, **When** they refresh the page, or log
   out and log in again in the same browser, **Then** the sidebar is still hidden; showing it again
   is likewise remembered.
5. **Given** a browser where the button has never been used, **When** a user logs in on a tablet
   or PC, **Then** the sidebar is shown.

---

### User Story 9 - Use the app on a phone, tablet or PC (Priority: P2)

A salesperson checks and updates deals on a phone between customer visits, on a tablet at a
customer's office, and on a PC at their desk. Every page works at each size, without the page
scrolling sideways.

**Why this priority**: sales staff are often away from their desk, but everything already works
on a PC without it.

**Independent Test**: in a browser window 375 px (phone), 768 px (tablet) and 1280 px (PC) wide,
and on a touch-screen phone or tablet if one is available, open the login page and every page
after login from 001, 002 and 003 (Home, Users and the user form, My Password, the Accounts and
Contacts lists, pages and forms, the board, the Opportunities list, page and form); check that
no page scrolls sideways as a whole, the lists and forms on a phone, the board at each size, the
menu on a phone, and "Move to" by touch.

**Acceptance Scenarios**:

1. **Given** a window 375 px, 768 px or 1280 px wide, **When** the user opens the login page or
   any page after login, **Then** the page as a whole never scrolls sideways, all text can be read
   without zooming, nothing is cut off or covered, and every button, link and field can be
   reached and used (by touch on a phone or tablet).
   *Note (2026-12-24, 009; corrected 2026-12-28): from part 2 of 009 on, on tablet and PC the floating "Quiet deals" panel may be
   over a part of the page while the user scrolls; everything can still be scrolled free of it and
   used (`specs/009-activities/spec.md` FR-034).*
2. **Given** a phone, **When** the user opens any list (Users, Accounts, Contacts, Opportunities,
   and the Contacts and Opportunities sections of an Account's page), **Then** each row is shown
   as a small card with labelled values (for example "Stage: Proposal") instead of a wide table,
   with the same values, order, links and "Overdue" mark as the table on a PC.
3. **Given** a phone, **When** the user opens any form (including the login page and My
   Password) or a record's page, **Then** its fields and values are shown in one column.
4. **Given** a phone, **When** the user opens the board, **Then** one stage is shown at a time,
   starting with New, with a stage chooser that lists every stage with its count; the shown
   column has its stage name, probability, count and total (and "Closed in the last 30 days" for
   Won and Lost); choosing another stage shows that stage's column. The counts follow the same
   rules as the columns on a PC ("All" or "My Opportunities", the 30-day limit for Won and Lost).
   *Note (2026-12-31, 011): the counts of the stage chooser follow the filters too.*
5. **Given** the board on a phone, **When** the user moves a card with "Move to", **Then** the
   move follows exactly the same rules, questions and messages as on a PC (User Stories 2 and 3),
   and the counts in the stage chooser and the shown column's count and total are updated;
   after the move (and after any reload) the board stays on the stage that was shown, even when
   the moved card has left it.
   *Note (2026-12-31, 011): a moved card that the filters hide is explained by a notice (011 FR-017).*
6. **Given** a tablet, **When** the user opens the board, **Then** its columns may scroll sideways
   inside the board, but the page as a whole (header, menu button, "All" / "My Opportunities",
   link to the list) does not.
7. **Given** a phone or tablet with a touch screen, **When** the user moves a card with its "Move
   to" menu, **Then** the move works exactly as on a PC; moving cards by dragging them with a
   finger is not required (drag and drop is promised only for a mouse).
8. **Given** a phone, **When** any page after login opens (also right after logging in, and after
   a refresh), **Then** the menu is hidden and the header button says "Show menu", whatever
   choice is remembered for tablet and PC.
   *Note (2026-12-23, 001 T063): "says" now means the button's accessible name and tooltip
   (the button shows only an icon).*
9. **Given** a phone with the menu hidden, **When** the user chooses "Show menu", **Then** the menu
   opens over the page and the button says "Hide menu"; **When** they choose a menu entry, **Then**
   the menu closes and that page opens; **When** they choose "Hide menu", **Then** the menu closes.
   *Note (2026-12-23, 001 T063): "says" now means the button's accessible name and tooltip. The
   opened phone menu starts with the user's full name (plain text, above "Home"), because on a
   phone the name is no longer in the header; the focus still goes to "Home".*
10. **Given** a hidden / shown choice remembered for tablet and PC, **When** the user opens or
    closes the menu on a phone, **Then** the remembered choice does not change.

---

### Edge Cases

- Text fields (name, description, lost reason note) are trimmed of spaces at the start and end
  before saving; a field that is empty after trimming is stored as empty, and for the name (and
  for the note when the reason is "Other") this is refused.
- Two Opportunities may have the same name, also on the same Account; no duplicate check is made.
- Amount typed with full-width digits (for example "１２０００００") or with thousands separators
  ("1,200,000" or "１，２００，０００") is converted to "1200000" before it is checked and saved.
  An amount of 0 is allowed and shown as "¥0" (not "—").
- Amount input in detail: commas are accepted only between correct groups of three digits
  ("1,200,000"); "1,5", "12,00" and "1,,000" are refused. A "¥" sign (also full-width "￥") is
  refused. Leading zeros are allowed ("007" is saved as 7). Spaces at the start and end are
  ignored. Each refusal gives "Amount must be a whole number of yen, 0 or more."
- Amounts are always shown as "¥" followed by the whole number with thousands separators (for
  example "¥1,200,000"); totals likewise. A column total may be larger than the largest allowed
  amount of a single Opportunity (999,999,999,999); it is still shown in full.
- A Won Opportunity always has an amount (FR-016, FR-003), so the Won column never contains "—".
  A Lost Opportunity may have an empty amount.
- Expected close date: years 2000 to 2100 (inclusive) are accepted; anything outside, or a date
  that does not exist, gives "Enter a valid date."
- Overdue is decided at the moment the page is shown, by comparing the expected close date with
  today: an open Opportunity whose expected close date is yesterday is overdue; one whose expected
  close date is today is not.
- The closed date is the JST date at the moment of marking Won or Lost: an Opportunity marked Won
  at 00:30 JST on Dec 23 (still Dec 22 in UTC) has closed date Dec 23. Editing a closed
  Opportunity never changes its closed date.
- "Closed in the last 30 days" means a closed date from 30 days before today up to today,
  inclusive (on Dec 22, closed dates from Nov 22 to Dec 22 are shown).
- Moving a card to another open stage changes only the stage (and so the probability); it does
  not change the expected close date, the amount or the owner.
- Sorting by expected close date: Opportunities with the same expected close date are sorted by
  name (ignoring upper/lower case), then in the order they were created. In the list and the
  Account's section, open Opportunities come first, then closed ones, each group sorted this way;
  each board column is sorted this way.
- Two users act on the same Opportunity at the same time: for an edit form, only the stage when
  the form was opened and the stage at the save are compared (nothing in between is tracked).
  When the Opportunity is open at the save after being open when the form was opened, or is in
  the same closed stage at the save as when the form was opened (even if it was reopened and
  closed again in that stage in between), the last save wins (as in 002). Changes between open
  and closed are always checked against the Opportunity as it is when the action is saved, never
  as an old screen showed it: a board move or edit-form save meant for an open Opportunity is
  refused when it is now closed ("This Opportunity is already closed. Reopen it to change its
  stage."); an edit-form save meant for a closed Opportunity is refused when it is now open, or
  now in the other closed stage ("This Opportunity was reopened by someone else. Open it again to
  edit it."); marking as Won or Lost
  is refused once it is closed (with "This Opportunity is already Won." / "This Opportunity is
  already Lost." or the "Reopen … first" message); reopening is refused once it is open ("This
  Opportunity is already open."). An Opportunity is only ever reopened by an explicit reopen, and
  only ever closed by an explicit Won or Lost.
- "Last save wins" for an edit form saved while the Opportunity stayed open, field by field: the
  form sends the stage, the Account and the owner only when the user changed them, so a change
  that someone else made to one of these in the meantime is kept unless the user changed that
  same field; the other fields (name, amount, expected close date, description) are saved as
  shown in the form.
- Between open stages only "open or closed" is checked, never the stage the screen showed: when
  two users move the same open card to different open stages, or a board shows a card in an
  older open stage than it now has, each move is accepted and the later move wins. A move to
  the stage the Opportunity already has changes nothing (as a drop on its own column).
- Accepted: a reopen is checked only for "closed", not for which closed stage the screen
  showed. Reopening from a screen that shows Won while the Opportunity is now Lost (or the
  reverse) is allowed and clears the closed date, lost reason and note, even if the warning shown
  did not mention the lost reason and note.
- After such a refusal, the board and the Opportunity's page reload to show the current state; the
  edit form keeps what the user typed, shows the message and links to the Opportunity's page,
  without reloading by itself (User Story 2, scenario 13; User Story 3, scenarios 19 and 20).
- An action on the Opportunity's page (Mark as Won, Mark as Lost, Reopen or Delete) that fails
  because someone else deleted the Opportunity shows "The requested item was not found." and
  reloads the page, which gives the not-found page with a link to the board (User Story 3,
  scenario 19).
- An edit form whose Opportunity was deleted by someone else: the save is refused with "The
  requested item was not found.", the form keeps what the user typed and links to the board,
  without reloading by itself (User Story 3, scenario 21).
- Marking as Won checks the amount as it is when the action is saved: if someone else emptied the
  amount in the meantime, it is refused with "Enter an amount before marking this Opportunity as
  Won." On the board this refusal reloads the board when the card showed an amount (so the
  emptied amount is shown), and does not reload it when the card showed none (FR-024).
- A user's board was opened before someone else changed an Opportunity: the board is not updated
  by itself; it shows the change when it is opened again, after the user's own next successful
  move, or when a move is refused because the Opportunity was deleted, closed or reopened by
  someone else, or because its amount was emptied by someone else while the card still showed
  one (the board is then reloaded, User Story 2, scenario 13).
- A user moves an Opportunity to another Account while someone deletes the new Account: saving is
  refused with "Choose an Account from the list." next to the Account field (as in 002).
- Someone creates an Opportunity on an Account at the same moment another user deletes that
  Account: either the Opportunity is saved and the Account delete is refused, or the Account is
  deleted and the Opportunity is refused with "Choose an Account from the list."; never both, and
  an Opportunity never points at an Account that no longer exists.
- Opening an address for an Opportunity that does not exist shows "The requested item was not
  found." inside the layout, with a link back to the board.
- No Accounts yet *(added 2026-12-23)*: when the user may see no Accounts at all, the New
  Opportunity form's Account list is empty, so no Opportunity can be created. The form then
  shows "You need an Account first." next to the Account field, with a link "New Account" that
  opens the new Account form. The server rules do not change (without an Account, saving is
  still refused with "Choose an Account from the list.").
- If the database cannot be reached, users see "Something went wrong, please try again." (as in
  001).
- The lost reason note is limited to 1,000 characters; longer is refused with "Note must be at
  most 1,000 characters." Other lengths: name 255 ("Opportunity name must be at most 255
  characters."), description 4,000 ("Description must be at most 4,000 characters.").
- An Opportunity's currency is always JPY in this feature; a request that sends any other currency
  is refused with "JPY is the only currency available." next to the amount field.

## Requirements *(mandatory)*

### Functional Requirements

**Opportunities**

- **FR-001**: Users MUST be able to create an Opportunity with a name (required), an Account
  (required), a stage (one of the open stages; New if not chosen), an amount (optional), an
  expected close date (required) and a description (optional).
  *Note (2026-12-23, 004): Opportunities can also be created on the Convert page of a Lead
  (always in stage New, with the field rules here); see `specs/004-leads/spec.md` FR-014.*
  *Note (2027-01-01, 007): an Opportunity also has the field Forecast, "By stage" if not chosen
  (`specs/007-expected-revenue/spec.md` FR-001, FR-002).*
- **FR-002**: Users MUST be able to view an Opportunity's page, showing all its fields, its stage
  and probability, its closed date, its lost reason and note (when Lost), its owner's full name,
  and when it was created and last changed, in JST.
- **FR-003**: Users MUST be able to edit an Opportunity's name, Account, amount, expected close
  date, description and owner (owner rules: FR-028), whether it is open or closed. For an open
  Opportunity they MUST also be able to change the stage to another open stage; for a Lost one,
  the lost reason and note, with the rules of FR-017. The stage of a closed Opportunity MUST
  change only by reopening (FR-018); the edit form MUST show it as text, not as a choice, and a
  stage change by editing MUST be refused with "This Opportunity is already closed. Reopen it to
  change its stage." The closed date MUST NOT be editable, and editing MUST NOT change it. The
  amount of a Won Opportunity MUST NOT be emptied: "A Won Opportunity must have an amount."
  *Note (2027-01-01, 007): the Forecast can also be changed, but only while the Opportunity is open
  (`specs/007-expected-revenue/spec.md` FR-003, FR-004).*
  *Note (2027-01-02, 012): the stage bar on the Opportunity's page also changes the open stage, with one click
  (`specs/012-stage-bar/spec.md` FR-007).*
- **FR-004**: Users MUST be able to delete an Opportunity after confirming the question "Delete
  <name>?" (with the Opportunity's name). Deletion is permanent and does not affect its Account.
  *Note (2026-12-24, 004): after the question is confirmed, the delete is sent only after a
  5-second wait with "Undo" (`specs/004-leads/spec.md` FR-037, FR-038).*
  *Note (2026-12-24, 009): the question is now "Delete <name>? Its Activities will be deleted too.",
  and the Opportunity's Activities are deleted with it (`specs/009-activities/spec.md` FR-012,
  FR-013).*
- **FR-005**: The Opportunities list MUST show every Opportunity the user may see, open and closed:
  open Opportunities first, then closed ones, each group sorted by expected close date (earliest
  first; ties per Edge Cases), with at least name, Account, stage, amount, expected close date and
  owner, each row linking to the Opportunity's page. It MUST link to the board.
  *Note (2026-12-31, 011): filters can shorten the list, and "Sort by" can change the order; open ones still come first.*
- **FR-006**: The list MUST have a search by name with the same rules as 002 (FR-013 there): part
  of the name, ignoring upper/lower case and spaces at the start and end; results keep the list's
  order; an empty search shows the full list; no matches shows a clear "no matches" message with a
  way to clear the search.
  *Note (2026-12-31, 011): results also follow the filters and "Sort by"; when only the filters match nothing, there is a message of its own.*

**Stages and probability**

- **FR-007**: The stages MUST be the fixed list New (10%), Discovery (25%), Proposal (50%),
  Negotiation (75%), Won (100%), Lost (0%), in this order. New to Negotiation are open; Won and
  Lost are closed. The probability MUST follow from the stage and MUST be shown on the
  Opportunity's page and in the board column headers; users MUST NOT be able to change stages or
  probabilities.
- **FR-008**: A stage outside the open stages MUST be refused on create, on edit and on reopen with
  "Choose an open stage." An Opportunity reaches Won or Lost only through marking it as Won or
  Lost (FR-016, FR-017), from its page or from the board.

**Amount and currency**

- **FR-009**: The amount, if given, MUST be a whole number of yen from 0 to 999,999,999,999.
  A negative, decimal or non-number amount MUST be refused with "Amount must be a whole number of
  yen, 0 or more."; a larger one with "Amount must be at most 999,999,999,999 yen." Full-width
  digits and thousands separators MUST be accepted and converted (Edge Cases).
- **FR-010**: Every Opportunity MUST be stored with a currency code, which in this feature is always
  JPY. There MUST be no currency choice on screen. An empty amount MUST be stored as empty, shown
  as "—", and counted as 0 in totals.

**Dates**

- **FR-011**: The expected close date MUST be a date without a time, typed or picked by the user,
  required, and MAY be in the past. Its year MUST be from 2000 to 2100; a date outside that range
  or one that does not exist MUST be refused with "Enter a valid date."; an empty one with
  "Expected close date is required." Marking as Won or Lost, or reopening, MUST NOT change it.
- **FR-012**: An Opportunity is overdue when it is open and its expected close date is before
  today in JST. Overdue Opportunities MUST be marked "Overdue" on their board card, on their page,
  in the list and in their Account's Opportunities section. Closed Opportunities are never
  overdue.
- **FR-013**: The closed date MUST be set by the app to today in JST when an Opportunity is marked
  Won or Lost, MUST be empty while it is open, and MUST NOT be settable or changeable by any user
  on any screen or request.

**Account**

- **FR-014**: The Account of an Opportunity MUST be chosen from the Accounts the user may see (by
  name); an Opportunity MUST always have an Account; an Account that does not exist or that the
  user may not see MUST be refused with "Choose an Account from the list." An Account the user may
  not see MUST never be named on an Opportunity: it is shown as "Account not available", with no
  link.
- **FR-015**: Deleting an Account MUST first go through the central permission check, as in 002: a
  user who may not see the Account MUST get "The requested item was not found.", and one who may
  not delete it MUST get "You do not have permission to do this." Only after that, deleting an
  Account that has any Opportunity, open or closed, MUST be refused with "This Account has
  Opportunities. Delete them or move them to another Account first.", and nothing MUST change.
  This refusal MUST also apply when the user may not see those Opportunities, and MUST NOT say how
  many there are. An Account without Opportunities MUST be deleted as in 002 (FR-004 there),
  keeping its Contacts.
  *Note (2026-12-24, 004): this server rule does not change. On the Account's page, when the page
  shows at least one Opportunity, the refusal is shown at once, without the question and without
  the wait; otherwise it comes after the 5-second wait (`specs/004-leads/spec.md` FR-039).*
  *Note (2026-12-24, 009): this rule does not change. When an Account without Opportunities is
  deleted, its Activities are deleted with it; its Contacts are still kept
  (`specs/009-activities/spec.md` FR-012).*

**Won, Lost, reopen**

- **FR-016**: Users MUST be able to mark an open Opportunity as Won, from its page or from the
  board, after confirming "Mark this Opportunity as Won?". It MUST have an amount (0 is allowed);
  otherwise marking as Won MUST be refused with "Enter an amount before marking this Opportunity
  as Won."
- **FR-017**: Users MUST be able to mark an open Opportunity as Lost, from its page or from the
  board, by choosing a lost reason from the fixed list Price, Competitor, No budget, No decision,
  Not a good fit, Other (in this order) and writing a note (up to 1,000 characters). A missing or
  unknown reason MUST be refused with "Choose a lost reason." The note is optional, except when
  the reason is "Other": then an empty note MUST be refused with "Write a note to explain the
  reason." The same rules apply when the reason or note of a Lost Opportunity is edited.
- **FR-018**: Users MUST be able to reopen a closed Opportunity, from its page or from the board, by
  choosing an open stage and confirming the warning "Reopen this Opportunity in <stage>? Its closed
  date will be cleared." (Won) or "Reopen this Opportunity in <stage>? Its closed date, lost reason
  and note will be cleared." (Lost). Cancelling MUST change nothing. Reopening MUST clear the
  closed date, the lost reason and the note.
  *Note (2027-01-01, 007): reopening also sets the Forecast back to "By stage"
  (`specs/007-expected-revenue/spec.md` FR-004).*
  *Note (2027-01-02, 012): reopening can also start from an open stage of the stage bar; the same question then opens with
  this stage already chosen (`specs/012-stage-bar/spec.md` FR-009).*
- **FR-019**: Marking a Won Opportunity as Lost MUST be refused with "Reopen this Opportunity before
  marking it as Lost."; marking a Lost Opportunity as Won MUST be refused with "Reopen this
  Opportunity before marking it as Won." Nothing MUST change. More generally, every change between
  open and closed MUST be checked against the Opportunity as it is when the action is saved, so
  that a screen showing an old state never silently reopens or re-closes it:
  - a board move of an open card to an open column, and every save of an edit form opened while
    the Opportunity was open (whether or not the stage was changed), MUST be refused when the
    Opportunity is closed at the save: "This Opportunity is already closed. Reopen it to change its
    stage."; nothing MUST be saved; only an explicit reopen (FR-018) may reopen it;
  - every save of an edit form opened while the Opportunity was closed MUST be refused when the
    Opportunity is open at the save, or in the other closed stage (opened as Won and now Lost, or
    opened as Lost and now Won): "This Opportunity was reopened by someone else. Open it again to
    edit it."; nothing MUST be saved;
  - marking a Won Opportunity as Won MUST be refused with "This Opportunity is already Won.", and a
    Lost one as Lost with "This Opportunity is already Lost."; the closed date, reason and note
    MUST stay as they were;
  - reopening an open Opportunity MUST be refused with "This Opportunity is already open."; its
    stage MUST NOT change;
  - after a refusal because someone else closed, reopened or deleted the Opportunity, the
    Opportunity's page MUST show the message and reload to the current state (for a deleted one,
    the not-found page with a link to the board; the board, and where the message is shown and
    for how long: FR-024); after a refusal because
    someone else closed or reopened it, the edit form MUST show the message, keep what the user
    typed and give a link to the Opportunity's page, and MUST NOT reload by itself;
  - a save of an edit form whose Opportunity was deleted MUST be refused with "The requested item
    was not found."; the form MUST keep what the user typed, give a link to the board, and MUST NOT
    reload by itself.
  For an edit form, only the stage when the form was opened and the stage at the save MUST be
  compared; what happened in between MUST NOT be tracked. A save where the Opportunity is open at
  both moments, or in the same closed stage at both moments (for example Won, reopened, Won
  again), MUST be accepted, and the last save wins.
  *Note (2027-01-02, 012): the rule for a board move of an open card to an open column also holds for a click on an open
  stage in the stage bar (`specs/012-stage-bar/spec.md` FR-007, FR-014).*

**Board**

- **FR-020**: The board MUST show one column per stage, in stage order, each with the stage name,
  its probability, its number of Opportunities ("1 Opportunity" / "N Opportunities") and its total
  amount. Counts and totals MUST include only the cards the column shows. On a phone the board
  MUST show one stage at a time instead (FR-038).
  *Note (2026-12-31, 011): counts and totals follow the filters, because a column shows only the cards that match.*
- **FR-021**: Each card MUST show the name (linking to the Opportunity's page), the Account, the
  amount, the expected close date, "Overdue" when overdue, and the owner's full name. Cards MUST be
  sorted by expected close date, earliest first (ties per Edge Cases).
  *Note (2026-12-31, 011): this is the default; "Sort by" offers three other orders, for each column by itself.*
- **FR-022**: The Won and Lost columns MUST show only Opportunities whose closed date is within the
  last 30 days (Edge Cases) and MUST say "Closed in the last 30 days". This limits the board only:
  older closed Opportunities MUST NOT be changed or deleted and MUST stay in the list and on their
  Account's page.
- **FR-023**: A card MUST be movable to another column both by drag and drop with a mouse and by a
  "Move to" menu on the card (the only way required on touch screens and on a phone, FR-038). Both MUST follow the same rules: a move of an open card to an open stage changes
  the stage; a move of a closed card to an open stage is a reopen, with the warning of FR-018; a
  move to Won or Lost is marking as Won or Lost, with the same confirmation or lost reason question
  (FR-016, FR-017); FR-019 applies. Every board action MUST be possible with the keyboard
  alone, without drag and drop.
  *Note (2026-12-28, developer, 005): only for a user who may edit the Opportunity; otherwise the
  card has no "Move to" and cannot be dragged (`specs/005-roles-access/spec.md` FR-026).*
- **FR-024**: If a move is refused because the Opportunity was deleted, closed or reopened by
  someone else since the board was shown (User Story 2, scenario 13), or a move to Won is refused
  for a missing amount while the card showed an amount (someone else emptied it), the reason MUST
  be shown and the board MUST be reloaded so that it shows the current state. If a move is
  refused for any other reason (including a missing amount on a card that showed none), fails or
  is cancelled, the card MUST return to its old column, counts and totals MUST be as before, and
  the reason (if any) MUST be shown. Also:
  - a reload MUST keep the chosen "All" / "My Opportunities" view and, on a phone, the shown
    stage (FR-025, FR-038);
  - the Lost and Reopen questions, on the board and on the Opportunity's page, MUST stay open
    and keep everything typed after a field error, a lost connection or a server error ("Something
    went wrong, please try again."), and MUST close after "You do not have permission to do
    this.", "The requested item was not found." or a refusal of FR-019; the board or page then
    follows the rules above and FR-019;
  - a message after a refused or failed action on the board or the Opportunity's page (outside
    an open Lost or Reopen question) MUST be shown at the top of the board or page, MUST stay
    visible through the reload, and MUST go away at the user's next action there or when another
    page opens.
  *Note (2026-12-31, 011): a reload also keeps the filters and "Sort by".*
  *Note (2027-01-02, 012): the confirm button of the Lost and Reopen questions ignores a click or tap in the first 500 ms
  after the question opened; the keyboard always works (`specs/012-stage-bar/spec.md` FR-011).*
- **FR-025**: The board MUST offer "All" (every Opportunity the user may see; chosen when the board
  opens) and "My Opportunities" (only those the user owns). A reload of the board after a move or
  a refusal MUST keep the chosen view. A request for any other view MUST be refused with "Choose
  All or My Opportunities." *(Added 2026-12-23, before phase 4:)* If the other view cannot be
  loaded, the board shown MUST stay, the message MUST be shown at the top of the board, and the
  chosen view MUST go back to the view of the board that is shown.
  *Note (2026-12-31, 011): after Back, Forward or a refresh the board opens with the view it was left with, not always with "All".*
- **FR-026**: The board MUST link to the Opportunities list. *(Added 2026-12-23, before phase
  4:)* The board MUST also offer "New Opportunity", which opens the new Opportunity form, as the
  list does.

**Account page**

- **FR-027**: An Account's page MUST show an Opportunities section below the Contacts section,
  listing the Account's Opportunities the user may see (open and closed) with name, stage, amount,
  expected close date, owner and "Overdue" when overdue (FR-012), open ones first, each group
  sorted by expected close date. It MUST
  offer "New Opportunity", which opens the Opportunity form with that Account already chosen and
  returns to the Account's page after saving or cancelling.

**Owner and permissions**

- **FR-028**: Every Opportunity MUST have an owner, with the same rules as 002 (FR-014 there): the
  creator on create, ignoring any owner sent with the request; a user who may edit the Opportunity
  (open or closed) may change the owner to any active user; an inactive or unknown user MUST be
  refused with "Choose an active user as owner."; editing other fields MUST NOT change the owner;
  an inactive current owner MUST be shown as their full name followed by "(inactive)" in the owner
  choice.
  *Note (2026-12-23, 004): one exception, only for Convert: an Opportunity created by converting a
  Lead is owned by the Lead's owner, or by the converting user if that owner is inactive
  (`specs/004-leads/spec.md` FR-017).*
  *Note (2026-12-28, developer, 005): "any active user" ends: the role decides who may be chosen,
  and the refusal text changes (`specs/005-roles-access/spec.md` FR-020 to FR-024).*
- **FR-029**: Every read, create, edit, delete, move, Won, Lost and reopen of an Opportunity MUST be
  decided by the central permission check from 001 before anything is shown or changed (moves,
  Won, Lost and reopen count as edits). A refusal MUST return "You do not have permission to do
  this." and change nothing.
- **FR-030**: Every list of Opportunities (the list, its search, each board column in both views,
  every count and total, and an Account's Opportunities section) MUST be limited to the
  Opportunities the central permission check says the user may see. Hidden Opportunities MUST NOT
  be counted or added to any total. A hidden Opportunity opened directly MUST be answered with "The
  requested item was not found."
- **FR-031**: In this feature the central permission check MUST keep its 001 behaviour: allow
  everything and show all records to every active logged-in user; refuse everyone else. No
  permission rule for Opportunities may live outside that one check.
  *Note (2026-12-28, developer, 005): ended by 005: the role decides
  (`specs/005-roles-access/spec.md` FR-002, FR-013).*
- **FR-032**: Every Opportunities page and request (board, list, page, form and actions) MUST
  require a logged-in active user, with the same refusals as 001 (FR-014, FR-020 there).

**Layout and navigation**

- **FR-033**: The sidebar MUST show "Opportunities" to every logged-in user, directly after
  "Contacts", opening the board, and MUST mark it as the current section on every Opportunities
  page.
- **FR-034**: Every page after login MUST show a button in the header that hides and shows the
  sidebar. Its label MUST be "Hide menu" while the sidebar is shown and "Show menu" while it is
  hidden. It MUST work with the keyboard (Enter and Space). On a tablet or PC, while the sidebar is
  hidden, the page content MUST use the full width. On a phone the menu MUST behave as in FR-038.
  *Note (2026-12-23, 001 T063, 001 research.md §17): the button now shows a three-lines icon at
  every width; "Hide menu" / "Show menu" is its accessible name (`aria-label`) and tooltip
  (`title`), with the same rules.*
- **FR-035**: On a tablet or PC, the hidden / shown choice MUST be remembered in that browser after
  a refresh, a logout and a new login; when the browser has no remembered choice, the sidebar MUST
  be shown. On a phone the remembered choice MUST NOT be used or changed (FR-038).

**Errors and wording**

- **FR-036**: All errors MUST use the app's standard error format from 001, with field problems
  shown next to their fields, and MUST NOT contain technical details.
- **FR-037**: All names, wording and look MUST be the app's own; no Salesforce names, logos or
  design may be used.

**Phone, tablet and PC**

- **FR-038**: The login page and every page after login, including the 001 and 002 pages, MUST
  work on a phone, a tablet and a PC, tested at 375 px, 768 px and 1280 px wide:
  - no page MUST scroll sideways as a whole at any of these widths, and all text, buttons, links
    and fields MUST stay readable and usable;
  - all text MUST be at least 14 px at every width, and the text in form fields at least 16 px
    on a phone;
  - on a phone, every list (including an Account's Contacts and Opportunities sections) MUST show
    each row as a small card with labelled values instead of a wide table;
  - on a tablet, long names and emails in tables MUST wrap, while amounts and dates MUST never
    break in the middle; a table that is still too wide MAY scroll sideways inside its own box,
    never the page;
  - on a phone, forms and record pages MUST use one column;
  - on a phone, the board MUST show one stage at a time, starting with New, with a stage chooser
    that shows each stage's count, and the shown column's total (FR-020 for counts and totals);
    after a move or a reload it MUST stay on the stage that was shown;
  - on a PC at 1280 px wide with the menu shown, all six board columns MUST be visible without
    scrolling; in a narrower PC window and on a tablet, the board's columns MAY scroll sideways
    inside the board only;
  - on touch screens, cards MUST be movable with "Move to"; drag and drop is required only with a
    mouse (FR-023);
  - on a phone, the menu MUST be hidden when a page opens; "Show menu" MUST open it over the page,
    choosing an entry MUST close it, and "Hide menu" MUST close it; the remembered hide / show
    choice (FR-035) MUST apply to tablet and PC only.
  *Note (2026-12-23, 001 T063, 001 research.md §17): "Show menu" and "Hide menu" are now the
  menu button's accessible name and tooltip (it shows an icon). On a phone the header is one row
  (menu icon, app name, Log out icon); the user's full name is at the top of the opened phone
  menu instead of in the header.*
  *Note (2026-12-24, 009): the lists of My Day, the Activities section and the "Quiet deals" panel are
  plain lists, not tables. On a phone each entry is one block in one column, without table labels
  (`specs/009-activities/research.md` §9). All other rules above apply to them. (2026-12-28: the
  Activities section exists from part 1 of 009; My Day and the panel come from part 2 of 009.)*
  *Note (2026-12-31, 011): the counts in the stage chooser follow the filters.*

### Key Entities

- **Opportunity**: a possible sale to an Account. Name (required), Account (required, exactly
  one), stage (one of the fixed stages), amount (optional whole yen from 0 to 999,999,999,999;
  required while Won) with its currency code (always JPY for now), expected close date (required,
  date only, years 2000–2100), closed date (set by the app; empty while open), lost reason and note
  (only while Lost; note required when the reason is "Other"), description, owner (a user), and
  when it was created and last changed. Its probability follows from its stage. Overdue follows
  from its stage and expected close date.
- **Stage**: a fixed, ordered list of six stages, each with a fixed probability and a kind (open or
  closed). Not stored or edited by users.
- **Lost reason**: a fixed list of six reasons (Price, Competitor, No budget, No decision, Not a
  good fit, Other).
- **Account** (from 002): has zero or more Opportunities; cannot be deleted while it has any.
- **User** (from 001): the owner of every Opportunity.
- **Permission check** (from 001): the one decision point for "may this user read, create, edit or
  delete this Opportunity?" and "which Opportunities may this user see?".
- **Sidebar choice**: whether the sidebar is hidden or shown, remembered per browser (not per user,
  not stored by the app's server), used on tablet and PC only.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can create an Opportunity from an Account's page (name, amount, expected close
  date) in under 1 minute.
- **SC-002**: A user can move a deal to its next stage in under 5 seconds with drag and drop, and in
  under 10 seconds with the keyboard only.
- **SC-003**: With 500 Accounts and 1,000 Opportunities (spread over all stages, including 300
  closed in the last 30 days), the board shows all columns with correct counts and totals in under
  2 seconds, and a list search shows matching rows in under 2 seconds.
- **SC-004**: 100% of board counts and totals equal the number and sum of the cards the column
  shows, in both "All" and "My Opportunities", checked with test data that includes empty amounts,
  closed Opportunities older than 30 days and Opportunities owned by others.
- **SC-005**: 100% of Opportunities pages and actions are refused to visitors who are not logged in
  (checked against the full list).
- **SC-006**: 100% of Opportunities actions, lists, board columns, counts, totals and Account
  sections consult the central permission check: when the check is made to refuse or to hide
  records in automated tests, every action is refused and every list, count and total leaves those
  records out, with no change to any screen or request.
- **SC-007**: 100% of attempts to delete an Account that has Opportunities are refused and change
  nothing, including when the user may not see those Opportunities.
- **SC-008**: A first-time user, given only their login details, can create an Opportunity with an
  amount for an existing Account, move it across the board to Won, and find it again in the list,
  without help.
- **SC-009**: All tests from 001 and 002 still pass after this feature (with the sidebar checks
  updated to include "Opportunities", and new Account delete checks added for FR-015; the
  existing 002 Account delete checks stay as they are).
- **SC-010**: In 100% of tested cases where two users act on the same Opportunity (one closes,
  reopens or deletes it while the other's board, page or edit form shows the old state), the
  second action is refused with the message of FR-019 (or "The requested item was not found."),
  nothing from it is saved, and the Opportunity is never reopened or closed by it; the board and
  page then show the current state, and the edit form still holds what the user typed.
- **SC-011**: At 375 px, 768 px and 1280 px wide, 100% of pages (the login page and every page
  after login from 001, 002 and 003) can be used without the page scrolling sideways as a whole,
  with all text readable without zooming and every button, link and field usable; checked by hand
  at each width against the full list of pages.

## Assumptions

- No Opportunity is ever without an Account, so FR-015's refusal is the only change to 002's
  Account delete. Contacts are still kept when an Account without Opportunities is deleted.
- "Move to another Account" (in the refusal message) is done by editing the Opportunity's Account
  (allowed for open and closed Opportunities); there is no bulk move.
- The stage of a closed Opportunity is changed only by reopening (or by moving its card to an open
  column and confirming, which is the same thing).
- "Overdue" is shown on the board card, the Opportunity's page, the list and the Account's
  Opportunities section (the description named only the card; the others were added so the mark
  is consistent; the Account's section was added on 2026-12-23).
- The board starts on "All" every time it is opened; the "All" / "My Opportunities" choice is not
  remembered when the board is opened again. Within one visit, a reload of the board after a move
  or a refusal keeps the chosen view and, on a phone, the shown stage (FR-024, FR-025).
- The board is not updated live while open; it reflects other users' changes when it is opened
  again, after the user's own next successful move, or when it is reloaded after a move refused
  because someone else deleted, closed or reopened the Opportunity, or emptied the amount of a
  card moved to Won (FR-024).
- The board shows all cards in a column on one page (no paging); the data is small enough
  (hundreds to a few thousand Opportunities).
- The list and the Account's section show the closed date only on the Opportunity's page, not as a
  column (the description listed their columns).
- An Account the user may not see is shown on an Opportunity as "Account not available".
- The sidebar choice is remembered per browser (shared by everyone who logs in on that browser),
  as the description says "in that browser"; it is used on tablet and PC only (FR-035).
- Lengths: name 255, description 4,000 (as in 002), lost reason note 1,000.
- Amounts are shown as "¥" with thousands separators; there is no "JPY" label on screen.
- Only English wording is needed. The app is used in a web browser on a phone, a tablet or a PC
  (User Story 9, FR-038); there is no separate phone app to install. *Corrected (2026-12-22): this
  line used to say "desktop browser".* Drag and drop is for mouse users; keyboard and touch-screen
  users use "Move to".
  *Note (2026-12-30, 015): English and Japanese since 015; see `specs/015-japanese/spec.md`.*
- Phone, tablet and PC are told apart by the width of the browser window, not by the device; the
  exact width limits are chosen in the plan, so that 375 px counts as a phone, 768 px as a tablet
  and 1280 px as a PC.
- Created and last-changed times, "today", the closed date and overdue all use Japan time (JST),
  as decided in PROJECT_CONTEXT.md.
- Out of scope: linking Contacts to an Opportunity (planned later), more currencies, products,
  editable stages or probabilities, stage history, forecasting, weighted totals, charts (007), a
  horizontal menu, Leads (004), Profiles (005), Roles (006), importing or exporting, audit history,
  and any Salesforce names or design.
  *Note (2027-01-01, 007): 007 adds the field Forecast and one chart on Home
  (`specs/007-expected-revenue/spec.md`). The totals of the board stay the full amount.*
- 001's sidebar rule (FR-018 there) allows the new entry; 003 also adds the header button that
  hides and shows the sidebar, noted at 001 FR-018, and the phone and tablet layout of every page
  (FR-038), noted at the "desktop browser" assumption of 001 and 002. 002's Account delete rule is
  changed only by FR-015, noted at 002 User Story 5 and FR-004.
- Dependencies: 001 Foundation (login, users, layout, central permission check, error format, owner
  column) and 002 Accounts and Contacts (Accounts, the Account page, the owner choice).
- *Note (2026-12-23): "005 Profiles" and "006 Roles" in this spec (for example "once 006 hides
  some", User Story 6, SC-006) mean 005 Roles and access, which replaces both; number 006 is not
  used (PROJECT_CONTEXT.md, section 4).*
