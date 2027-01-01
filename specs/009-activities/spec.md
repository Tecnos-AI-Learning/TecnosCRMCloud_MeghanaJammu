# Feature Specification: Activities and My Day

**Feature Branch**: `009-activities`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Activities and My Day. A salesperson logs a call, visit, email or note
in about 10 seconds, with an optional next action and due date, and sees every day what to do:
follow-ups due, overdue deals and quiet deals. An Activity belongs to exactly one Account or exactly
one Opportunity and is logged on that record's page. Home becomes My Day, with three lists for the
records the user owns. On every other page a panel shows the user's top 3 quiet deals; it can be
made small but not closed, and moved between bottom left and bottom right by a button. Who may see
or change an Activity follows its Account or Opportunity, only through the central permission check.
Out of scope: Activities on Leads or Contacts, times, calendar, reminders by email, attachments,
assigning a follow-up to another person, a list page of all Activities, a team view of My Day,
dragging the panel." (Full list of decisions A1 to D21 given by the developer on 2026-12-24; they
are under Clarifications.)

*Note (2027-01-01, developer): two points of this input have changed. The panel can be dragged (E2), and an
Activity cannot be edited (E1). See "Session 2027-01-01".*

## Clarifications

### Session 2026-12-24

All points below are final decisions of the developer (2026-12-24).

**A. Activity**

- A1: An Activity belongs to exactly one Account or exactly one Opportunity, never both and never
  none. This link cannot be changed later. If an Opportunity moves to another Account, its
  Activities go with it (FR-001, FR-002).
- A2: Fields: type (Call, Visit, Email, Note; Call already chosen), date, text (required), next
  action and due date (both optional, but only both together) (FR-003 to FR-006).
- A3: The date is today by default, may be in the past and may not be in the future. The due date
  may not be before the Activity's date; it may be in the past. "Today" is Japan time. Both are
  dates without a time, with the year limits of the 003 expected close date where they make sense
  (FR-004, FR-006).
- A4: The owner of an Activity is the user who logged it. It is shown as "Logged by" and cannot be
  changed (FR-007).
- A5: Activities can also be logged on closed (Won or Lost) Opportunities (FR-001).
- A6: Activities are logged on the page of the Account or Opportunity, without going to another
  page. Each of the two pages gets an Activities section: newest Activity date first, then newest
  logged first. The section loads by itself; if it fails, only the section shows the message
  (FR-008, FR-009).
- A7: The Account's page also shows the Activities of its Opportunities that the user may see, each
  with a link to its Opportunity (FR-010).
- A8: Anyone who may edit the Account or Opportunity of an Activity may edit and delete the
  Activity. Delete asks first; the 5-second undo does not apply to Activities (FR-014, FR-015).
  *(2027-01-01, developer, E1:)* editing an Activity is not built; deleting stays.
- A9: When an Account or Opportunity is deleted, its Activities are deleted with it, also those
  written by other users. An Account with Opportunities still cannot be deleted. The delete question
  of both pages gets the sentence "Its Activities will be deleted too." without a number, always, so
  Delete does not wait for the Activities section. The 5-second undo of the Account and Opportunity
  stays as it is: undone means the Activities are also still there (FR-012, FR-013).

**B. Follow-ups**

- B10: A follow-up is an Activity with a next action and a due date that is not done. "Done" marks
  it as done, "Not done" takes that back. Both are on the Activity in the record's page and on My
  Day. On My Day a row marked as done stays visible, with "Not done", until the page is loaded again
  (FR-016, FR-017, FR-022).
- B11: A follow-up belongs to the owner of its Account or Opportunity, not to the person who logged
  it. If the record gets a new owner, its open follow-ups move to the new owner's My Day. When a
  user logs a next action on a record of another owner, the form says in whose My Day it will appear
  (FR-018, FR-019).
- B12: Done and Not done need the same right as editing the Activity (FR-016).

**C. My Day**

- C13: My Day replaces the welcome page of 001 FR-019 and still greets the user by name. It has
  three lists, only for records the user owns, for every user, also managers later: follow-ups due
  (due today or earlier, earliest due date first, late ones marked); overdue deals (the rule of 003
  FR-012, earliest expected close date first); quiet deals (longest quiet first). A deal can be in
  two lists. Each list has its own text when it is empty. Each entry links to its record (FR-020 to
  FR-025).
- C14: Quiet = an open Opportunity with no change and no Activity for 14 days. The last contact is
  the later of (a) the day in Japan time of the Opportunity's last saved change and (b) the newest
  date of an Activity on this Opportunity. It is quiet when the last contact was 14 or more days
  before today. The date of the Activity counts, not the day it was logged. These do not wake it: an
  Activity on its Account, marking a follow-up as Done or Not done, a move to the same stage (003
  saves nothing). Logging an Activity does not change "Last changed" of the Opportunity. If the
  newest Activity is deleted, or its date changes, the deal can become quiet again (FR-026 to
  FR-028).
- C15: Leads are not part of My Day (FR-025).

**D. Quiet panel** (required, not cut; its own late build phase)

- D16: On every page after login except Home, a panel shows the user's top 3 quiet deals (same rule
  and order as My Day), each with a link and the number of quiet days. It can be made small but not
  closed. With no quiet deals, or if loading fails, nothing is shown (FR-029, FR-030).
- D17: On tablet and PC the panel floats at the bottom of the page area, at the right by default. It
  can be moved between bottom right and bottom left of the page area (never over the sidebar or the
  header) with one button that works with mouse and keyboard. No dragging. Small or open, and left
  or right, are remembered in this browser, like the hidden menu of 003; if the browser refuses
  storage, it still works for this visit (FR-031, FR-032, FR-036).
  *(2027-01-01, developer, E2, E3:)* "No dragging" is no longer valid. On tablet and PC the panel can also be
  dragged anywhere in the page area, and its place is remembered. The button stays.
- D18: On a phone the panel does not float. It is part of the page at the top of the page content,
  starts small on every page and cannot be moved (FR-033).
- D19: The panel must never make anything unusable: pages have enough free space at the bottom to
  scroll their last button or field above the panel; an element that gets the keyboard focus is not
  hidden behind it; messages at the top, the undo bar, dialogs, the phone menu and the board's
  sticky message are never covered (FR-034).
  *(2027-01-01, developer, E3:)* this is fully valid in the two bottom corners. At a free place the panel may
  cover something, but never messages, the undo bar, dialogs, the phone menu or the board's sticky message.
- D20: After an Activity is logged, or a deal is changed, the panel is right at the latest when the
  next page opens (FR-035).
- D21: Moving the panel is its own last part, so it can be cut alone (User Story 9).
  *(2027-01-01, developer, E2:)* it is not cut. Moving and dragging are built.

**Cut order**, if time runs out: (1) moving the panel (User Story 9), (2) editing an Activity (User
Story 8; the user deletes it and logs it again). Logging, Done, My Day and the panel itself are not
cut. In the cut order of the whole project (PROJECT_CONTEXT.md, section 4) these are numbers 2 and
3, after "photo to fields" (008).

*Note (2027-01-01, developer): this cut order is decided. Moving the panel is built, with dragging (E2). Editing
an Activity is not built (E1).*

**After the review of the spec** (developer, 2026-12-24)

The six proposals of the first draft are accepted:

- P1: Logging an Activity needs the right to edit the record, as editing and deleting do. So a role
  that may only read logs nothing (FR-037, User Story 4 scenario 7).
- P2: The Activities section comes directly after the record's own details; on the Account's page
  above Contacts and Opportunities (FR-008). "Opportunities below Contacts" (003 FR-027) stays true.
- P3: An edited Activity that was done stays done, and its "Done" mark stays visible. Emptying next
  action and due date also removes "done" (FR-015, User Story 8 scenario 5).
- P4: Follow-ups on Won and Lost Opportunities stay on My Day until they are done (FR-017, FR-021,
  User Story 3 scenario 17).
- P5: Without a remembered choice the panel is open on tablet and PC (FR-032, User Story 7
  scenario 13).
- P6: The floating panel may be over a part of the page while the user scrolls; everything can be
  scrolled free of it (FR-034, User Story 7 scenario 14; dated note at 003 User Story 9 scenario 1).

New decisions:

- N1: An Activities section first shows its newest 5 Activities. With more, "Show all (12)", with the
  real number of Activities the user may see, shows all of them on the same page. Hidden Activities
  are never counted. If an Activity just logged or edited is not among the first 5, the section shows
  all. After "Show all" the focus is not lost (FR-046, User Story 1 scenarios 23 to 25).
- N2: A failed Done, Not done or Delete shows its message directly at that Activity, in the section
  and on My Day, and the focus stays on or returns to the button. The message is visible without
  scrolling and not behind the panel. For "The requested item was not found." the section shows the
  message at its top, loads again, and its heading gets the focus; on My Day the message is in the
  row, which stays without its buttons until My Day is loaded again (FR-047, User Story 2 scenarios 7
  and 8, User Story 6 scenarios 3 and 4).
- N3: The panel stays in place when the user goes from page to page: its last content stays visible
  until the new answer arrives. If the new load fails or there are no quiet deals, it goes away. After
  a logout or a login of another user nothing of the old content is ever shown. FR-035 stays true. On
  a phone it is still small whenever a page opens (FR-048, User Story 7 scenarios 15 to 17).
- N4: Only one Activity form is open at a time on a page. While it is open, "Log activity" and the
  other "Edit" buttons cannot be used; Done, Not done and Delete of other Activities still work. A new
  load of the section never closes or empties the open form (FR-049, User Story 1 scenario 26, User
  Story 8 scenarios 10 and 11).
- N5: The sentence "This follow-up will appear in <full name>'s My Day." always uses the owner of the
  Activity's own record: for an Activity of an Opportunity edited on the Account's page, the owner of
  the Opportunity, not of the Account (FR-019, User Story 8 scenario 9).

Also confirmed: text 4,000 and next action 255 characters; Activity date from the year 2000 to today,
due date up to the year 2100; at most 15 seconds in the browser check of SC-001; the data amounts of
SC-002; an owner change wakes a quiet deal; follow-ups of an inactive owner are on nobody's My Day;
editing an Activity is number 3 in the project's cut order.
*(2027-01-01, developer, E1: it is cut.)*

**Question of `/speckit-clarify`**

- Q: Should My Day show the Account's name next to each Opportunity in its three lists? → A: Yes, in all
  three lists of My Day ("Account not available" when the user may not see it); not in the panel, which
  shows only the name and the quiet days (FR-021, FR-023, FR-024, FR-029, FR-039, User Story 3
  scenarios 3, 6, 7 and 15).

### Session 2027-01-01

Decisions of the developer before part 2 (My Day and the quiet panel). Where an older sentence says something
else, these are valid. (The label **E** in tasks.md and quickstart.md is something else: the edit phase.)

- **E1**: **Editing an Activity is not built.** It is future work. This is User Story 8, FR-015, build phase 6 and
  endpoint 53; the number 53 stays unused. Every sentence about the edit form or an "Edit" button of an Activity
  has no effect now (for example P3, N4, N5, User Story 5 scenario 4, FR-011, FR-019, FR-046, FR-049). To correct
  a mistake, the user deletes the Activity and logs it again. "Edit" as the name of a right stays everywhere: Done
  and Not done need the right to edit the record.
- **E2**: **The panel floats, and on tablet and PC the user can drag it anywhere in the page area.** This replaces
  "no dragging" in the input text, D17, D21, User Story 9, FR-036 and the out-of-scope list, and changes FR-031 and
  FR-034. User Story 9 is no longer the first to be cut: it is built.
- **E3**: The details of dragging:
  - **Drag**: by the title line, with the mouse or a finger. A click on a button in the title line never starts a
    drag. A very small movement is not a drag. No library.
  - **Limits**: the panel always stays completely inside the page area, never over the header or the sidebar. This
    is also so after the window size changes, after the menu is shown or hidden, and when the panel is opened or its
    content changes. Its upper limit is always below the height of the header, also when the page is scrolled. The
    header and the sidebar are measured; there are no fixed numbers.
  - **Remembered**: the place is remembered in this browser as in FR-032, also after a logout. Only the place is
    saved, never the content. A missing, damaged or refused value means: bottom right.
  - **Button**: one button stays, for the keyboard. It moves the panel to the bottom corner on the other side: "Move
    to the left" when the middle of the panel is in the right half of the page area, otherwise "Move to the right".
    It also works from a free place. The focus stays on the button.
  - **Covering**: in the two bottom corners FR-034 is valid as before. At a free place the panel may cover something,
    also an element with the focus; the user moves it or makes it small.
  - **Layers**: in every place the undo bar, messages, dialogs, the open phone menu and the sticky message of the
    board are above the panel.
  - It can be small, never closed. On a phone it does not float, cannot be dragged and has no move button: it is at
    the top of the page and starts small (FR-033).
- **E4**: The panel shows only the user's three quietest deals, on every page except Home. Overdue deals and
  follow-ups are only on My Day.
- **E5**: The Japanese name of My Day is 今日のやること. It replaces the old word 今日の予定, also in the sentence "This
  follow-up will appear in {name}'s My Day.".
- **E6**: Under the title of My Day stands one line: "Only your own records are shown here.", because the chart
  below also counts other people's records for some roles.
- **E7**: My Day stands above the chart of 007. Both load by themselves: when one fails or is slow, the other still
  works.
- **E8**: Each follow-up of endpoint 51 has `allowed`, in the same form as an Activity today. "Done" and "Not done"
  are shown only when `allowed.edit` is true, so a CEO never sees them, also not on an own record.
- **E9** *(after the first look at the page)*: **The layout of My Day.**
  - Top: the title, with "Welcome, <full name>" at the right in the same row when there is room, otherwise below it.
    Under them the line of E6.
  - The three lists are three cards of the same height, side by side. Where three do not fit, and on a phone, they
    stand in one column; never two and one alone below.
  - The head of a card has the name of the list and its number. The number of follow-ups counts only the rows that are
    not done. No number while the lists load or after an error.
  - The rows are separated by a thin line. The chart stands below the cards, as wide as they are together.
- **E10** *(after three drafts)*: **The layout of the quiet panel.**
  - Tablet and PC: about 290 px wide, white, with a thin wine red border and the normal corner radius.
  - The title line is filled wine red with white text: "Quiet deals" at the left, the button or buttons at the right.
  - The buttons show only an icon: a chevron down for "Make small", a chevron up for "Open". The name is always there as
    `aria-label` and as tooltip (`title`), like the menu button in the header. This is a second exception to "icons
    always next to the text", decided by the developer.
  - Each deal is one row: the name as a link at the left (a long name wraps, it is never cut off), "30 days" at the right,
    never broken. A thin line between the rows, no card inside a card. Every text is at least 14 px.
  - Small: only the title line, about 210 px wide on tablet and PC. *(2027-01-01, phase 7: 220 px, because the grip,
    動きのない商談 on one line and two buttons need more than 210 px.)*
  - Phone: as wide as the page content, part of the page, at the top, starts small. The button is at least 44 x 44 px.
  - The sign for dragging (grip) and the move button come in phase 7 and are not shown before, because they would do
    nothing. The title line has room for both.

**The texts of part 2 in English and Japanese** (rules: `specs/015-japanese/contracts/texts.md`). They were compared
with `frontend/src/i18n/ja.json` on 2027-01-01: "record" is データ and "owner" is 所有者 there, so the words below fit.

| English | Japanese |
|---|---|
| My Day | 今日のやること |
| Only your own records are shown here. | 自分が所有するデータだけを表示しています。 |
| Follow-ups due | 期限が来た次のアクション |
| Overdue deals | 期限切れの商談 |
| Quiet deals | 動きのない商談 |
| {count} days | {count}日間 |
| No follow-ups due. | 期限が来た次のアクションはありません。 |
| No overdue deals. | 期限切れの商談はありません。 |
| No quiet deals. | 動きのない商談はありません。 |
| Make small | 小さくする |
| Open (the button of the panel) | 開く |
| Move to the left | 左に移動 |
| Move to the right | 右に移動 |
| This follow-up will appear in {name}'s My Day. | 次のアクションは、{name}の「今日のやること」に表示されます。 |

- **"Open" needs a context.** In `ja.json` the text "Open" exists already as 対応中 (the group of open Leads). So the
  button of the panel uses `tw("panel", "Open")`, with 開く in `contexts`, group `panel`. The entry 対応中 does not change.
- These exist already and are used again: "Late" = 期限超過, "Done" = 完了, "Not done" = 未完了, "Account not available" =
  会社を表示できません, "Welcome, {name}".
- "This is Tecnos CRM Cloud. Use the menu to get started." goes away in phase 4, also from `ja.json`.

## User Scenarios & Testing *(mandatory)*

The users are the same sales staff and administrators as in 001 to 004. In this feature, every
active logged-in user may do everything with Activities, because the central permission check still
allows everything. 005 Roles and access makes it stricter without changing these screens' rules.

*Note (2026-12-28, developer, 005): 005 now does this (`specs/005-roles-access/spec.md` FR-002,
FR-013). An Activity follows its Account or Opportunity (FR-015).*

**Words used throughout this spec**:

| Word | Meaning |
|---|---|
| record | the one Account or Opportunity an Activity belongs to |
| deal | an Opportunity |
| follow-up | an Activity with a next action and a due date that is not done |
| last contact | the later of the Opportunity's last saved change (its day in Japan) and the newest date of an Activity on it |
| quiet days | the number of days from the last contact to today |
| quiet | open, and 14 or more quiet days |

"Today" and every shown time use Japan time (JST), as in 003. Examples use Dec 25, 2026 as today.

### User Story 1 - Log an Activity on an Account or Opportunity (Priority: P1)

A salesperson comes back from a call or visit, opens the Account or Opportunity, and writes down
what happened in about 10 seconds. If something must be done next, they add the next action and its
due date. Everyone who may see the record sees what has happened with this customer, newest first.

**Why this priority**: Activities are the base of this feature. Without them there are no
follow-ups, and a deal could look quiet although someone spoke to the customer yesterday.

**Independent Test**: on an Account's page and on an open and a closed Opportunity's page, log an
Activity with only a text, one with every field and one with a past date; check the order, "Logged
by" and the Account's page; try each wrong input; make the section fail to load; delete an
Opportunity and an Account with Activities, also with Undo. On a record with 5 and on one with 12
Activities, check the first view and "Show all"; log one with an old date there.

**Acceptance Scenarios**:

1. **Given** an Account's or Opportunity's page, **When** the user chooses "Log activity" in its
   Activities section, **Then** a form opens inside the section on the same page, with type "Call"
   and today's date already filled in, and the focus is in the text field.
2. **Given** the open form, **When** the user writes a text and saves, **Then** the Activity is saved
   on this record, the form closes, and the Activity is shown in the section with its type, date,
   text and "Logged by" with the user's full name, without another page opening.
3. **Given** the open form, **When** the user chooses "Visit", yesterday's date, a text, the next
   action "Send the offer" and a due date, and saves, **Then** all values are saved and shown.
4. **Given** the open form, **When** the text is empty (or only spaces), **Then** nothing is saved
   and "Text is required." is shown next to it; **When** the type is not on the list (only possible
   with a direct request), **Then** "Choose a type from the list." is shown.
5. **Given** the open form, **When** the date is empty, **Then** "Date is required." is shown;
   **When** it is not a real date or its year is before 2000, **Then** "Enter a valid date.";
   **When** it is after today in Japan, **Then** "Date cannot be in the future."; each time nothing
   is saved.
6. **Given** the open form, **When** only the next action is given, **Then** nothing is saved and
   "Enter a due date for the next action." is shown next to the due date; **When** only the due date
   is given, **Then** "Enter the next action." is shown next to the next action.
7. **Given** the open form with both, **When** the due date is before the Activity's date, **Then**
   nothing is saved and "Due date cannot be before the date of the Activity." is shown; **When** the
   due date is the same day as the Activity's date, or later but before today, **Then** it is saved.
8. **Given** a Won or Lost Opportunity's page, **When** the user logs an Activity, **Then** it is
   saved as on an open one, and the Opportunity's stage and closed date do not change.
9. **Given** Activities dated Dec 20, Dec 24 (logged at 10:00) and Dec 24 (logged at 15:00), **When**
   the record's page is opened, **Then** the section shows Dec 24 (15:00), Dec 24 (10:00), Dec 20;
   an Activity logged today with the date Dec 10 comes after all three.
10. **Given** an Account with its own Activities and two Opportunities with Activities, **When** the
    user opens the Account's page, **Then** its section has all of them in one list in the order of
    scenario 9 (first the newest 5, scenario 23); each Activity of an Opportunity shows that
    Opportunity's name as a link; **When** the user logs an Activity there, **Then** it belongs to
    the Account itself.
11. **Given** an Opportunity's page, **When** the user looks at its section, **Then** it shows only
    the Activities of this Opportunity, not those of its Account or of other Opportunities.
12. **Given** an Opportunity with Activities, **When** a user moves it to another Account, **Then**
    its Activities are shown on the new Account's page and no longer on the old one's.
13. **Given** a record without Activities, **When** its page is opened, **Then** the section says "No
    Activities yet." and offers "Log activity".
14. **Given** an Account's or Opportunity's page, **When** its Activities section cannot be loaded,
    **Then** only the section shows the message; the rest of the page, including Delete and "Log
    activity", still works.
15. **Given** the open form with typed values, **When** saving is refused or fails (a field error, "You
    do not have permission to do this.", a lost connection or a server error), **Then** the message
    is shown, the form stays open and everything typed is kept; **When** the user cancels, **Then**
    nothing is saved and the form closes.
16. **Given** the open form on a record that someone else has just deleted, **When** the user saves,
    **Then** nothing is saved, "The requested item was not found." is shown, the form keeps what was
    typed, and a link to the Accounts list (Account) or the board (Opportunity) is offered.
17. **Given** an Opportunity with Activities of several users, **When** a user chooses "Delete" on
    its page, **Then** the question is "Delete <name>? Its Activities will be deleted too."; **When**
    they confirm and the 5 seconds pass, **Then** the Opportunity and all its Activities are deleted.
18. **Given** an Account without Opportunities, with Activities and two Contacts, **When** a user
    chooses "Delete", **Then** the question is "Delete <name>? 2 Contacts will be kept without an
    Account. Its Activities will be deleted too."; after the wait the Account and its Activities are
    deleted and the Contacts are kept.
19. **Given** the question of scenario 17 or 18, **When** the record has no Activities, or the
    Activities section is still loading or failed to load, **Then** the question has the same
    sentence without a number, and Delete does not wait for the Activities section.
20. **Given** the 5-second wait after such a delete, **When** the user chooses "Undo" or leaves the
    page, **Then** the record and all its Activities are still there.
21. **Given** an Account with an Opportunity, **When** a user tries to delete the Account, **Then** it
    is refused as in 003 FR-015 and 004 FR-039, and no Activity is deleted.
22. **Given** an Opportunity, **When** an Activity is logged on it, **Then** its "Last changed" does
    not change; the same is true for an Account.
23. **Given** a record with 12 Activities that the user may see, **When** its page is opened, **Then**
    the section shows the newest 5 and a button "Show all (12)"; **When** the user chooses it, **Then**
    all 12 are shown on the same page, the button is gone, and the focus is on the first Activity that
    was not shown before.
24. **Given** a record with 5 or fewer Activities, **When** its page is opened, **Then** all are shown
    without a "Show all" button.
25. **Given** a section that shows the newest 5 of 12 Activities, **When** the user logs one that is not
    among the newest 5 because of its date, **Then** the section shows all 13, so the new Activity is
    visible; **When** the new one is among the newest 5, **Then** the newest 5 and "Show all (13)" are
    shown.
26. **Given** the open "Log activity" form with typed values, **When** the user marks an Activity below
    as Done or deletes it, or the section loads again, **Then** the form stays open with everything
    typed; "Log activity" and every "Edit" cannot be used until the form is saved or cancelled.

---

### User Story 2 - Finish a follow-up (Priority: P1)

The salesperson has sent the offer they promised. They mark the follow-up as done, right where the
Activity is shown. If it was a mistake, they take it back.

**Why this priority**: without "Done", the list of follow-ups on My Day would only grow.

**Independent Test**: on a record's page, mark an Activity with a next action as Done and as Not
done; check that an Activity without a next action offers neither; log a next action on a record of
another owner and check the sentence in the form; do the same Done from two browsers; make Done fail
in the section and on My Day, also for an Activity deleted in another browser.

**Acceptance Scenarios**:

1. **Given** an Activity with a next action and due date on a record's page, **When** it is shown,
   **Then** it shows the next action, the due date and a "Done" button; **When** the user chooses
   "Done", **Then** it is saved as done, is marked "Done" and offers "Not done" instead, without a
   question.
2. **Given** an Activity marked as done, **When** the user chooses "Not done", **Then** it is a
   follow-up again and offers "Done".
3. **Given** an Activity without a next action, **When** it is shown, **Then** it offers neither
   "Done" nor "Not done"; **When** a request marks it anyway, **Then** it is refused with "This
   Activity has no next action." and nothing changes.
4. **Given** an Activity of an Opportunity shown on its Account's page, **When** the user chooses
   "Done" there, **Then** it is also done on the Opportunity's page and on My Day.
5. **Given** two users who see the same open follow-up, **When** both choose "Done", **Then** the
   second one gets no error and the follow-up is done; the same is true for "Not done".
6. **Given** a record owned by Ken Mori, **When** Aiko enters a next action in the form, **Then** the
   form says "This follow-up will appear in Ken Mori's My Day."; **When** the record is her own, or
   the next action is empty, **Then** nothing is said; **When** Ken is inactive, **Then** the name is
   shown as "Ken Mori (inactive)".
   *Note (2026-12-28, developer): the sentence is not shown before My Day exists (part 2 of 009); see the
   FR-019 note.*
7. **Given** an Activity that someone else has just deleted, **When** the user chooses "Done" or "Not
   done" in the section, **Then** "The requested item was not found." is shown at the top of the
   section, the section loads again and the focus goes to its heading; **When** they choose it on My
   Day, **Then** the message is shown in that row, the row stays without its buttons until My Day is
   loaded again, and the focus goes to the row. Nothing changes.
8. **Given** "Done" or "Not done" that fails for another reason (refused, lost connection or server
   error), in the section or on My Day, **When** it is answered, **Then** the message is shown directly
   at that Activity, visible without scrolling and not behind the panel, the Activity is shown as it
   was before, and the focus is on the button the user chose.

---

### User Story 3 - My Day (Priority: P1)

In the morning the salesperson logs in and sees at once what to do today: whom to follow up, which
deals should already have closed, and which deals nobody has touched for two weeks.

**Why this priority**: this is the daily value of the whole CRM for a salesperson; it turns stored
data into a list of things to do.

**Independent Test**: with records of two owners, follow-ups due yesterday, today and tomorrow,
overdue deals, and deals whose last contact was 13, 14 and 20 days ago, log in as each owner and
check the three lists, their order, marks, links and empty texts; mark a follow-up as done; change
the owner of a record; check that Leads never appear.

**Acceptance Scenarios**:

1. **Given** a logged-in user, **When** they log in or choose "Home", **Then** they see My Day with a
   greeting that includes their full name and the three lists "Follow-ups due", "Overdue deals" and
   "Quiet deals".
2. **Given** follow-ups on the user's records due Dec 20, Dec 25 (today) and Dec 26, **When** My Day
   opens, **Then** "Follow-ups due" shows the one of Dec 20, marked "Late", and then the one of Dec
   25 without a mark; the one of Dec 26 is not shown.
3. **Given** a follow-up in the list, **When** the user looks at it, **Then** it shows the next
   action, the due date and the name of its Account or Opportunity as a link to that record's page; for
   an Opportunity also the name of its Account.
4. **Given** a follow-up on My Day, **When** the user chooses "Done", **Then** the row stays visible,
   marked "Done", with "Not done"; **When** they choose "Not done", **Then** it is a follow-up again;
   **When** My Day is loaded again while it is done, **Then** the row is gone.
5. **Given** a follow-up that Aiko logged on Ken's Opportunity, **When** both open My Day, **Then** it
   is in Ken's list and not in Aiko's; **When** the Opportunity's owner changes to Yui, **Then** it is
   in Yui's list from her next load on and no longer in Ken's; done ones appear nowhere.
6. **Given** open Opportunities of the user with an expected close date of Dec 10, Dec 24 and Dec 25,
   and a Won one with Dec 1, **When** My Day opens, **Then** "Overdue deals" shows Dec 10 and then
   Dec 24, each with a link to the Opportunity, the name of its Account and its expected close date;
   the other two are not shown.
7. **Given** open Opportunities of the user whose last contact was on Dec 5, Dec 11 and Dec 12,
   **When** My Day opens, **Then** "Quiet deals" shows the first ("20 days") and then the second ("14
   days"), each with a link and the name of its Account; the third (13 days) is not shown.
8. **Given** an Opportunity last changed on Dec 1 with one Activity dated Dec 15, **When** My Day
   opens, **Then** it is not quiet; **Given** the same with the Activity logged today but dated Dec
   3, **Then** it is quiet with 22 days, because the date of the Activity counts.
9. **Given** a quiet deal, **When** its Account gets an Activity, a follow-up on the deal is marked as
   Done or Not done, or the deal is moved to the stage it already has, **Then** it is still quiet
   with the same number of days.
10. **Given** a quiet deal, **When** it is really changed (for example stage, amount or owner) or an
    Activity dated today is logged on it, **Then** it is no longer quiet; **When** it is marked as Won
    or Lost, **Then** it is no longer in any deal list.
11. **Given** an Opportunity changed at 00:30 on Dec 11 in Japan (still Dec 10 in UTC), **When** My
    Day opens on Dec 25, **Then** its last contact is Dec 11 (14 days).
12. **Given** a deal that is overdue and quiet, **When** My Day opens, **Then** it is in both lists.
13. **Given** a user with nothing in a list, **When** My Day opens, **Then** that list says "No
    follow-ups due.", "No overdue deals." or "No quiet deals."; the other lists are shown as normal.
14. **Given** records, deals and follow-ups of other owners, and Leads, **When** any user (also an
    administrator) opens My Day, **Then** none of them is shown.
15. **Given** an Opportunity of the user whose Account they may not see, **When** any of the three lists
    on My Day shows this Opportunity or its follow-up, **Then** it shows "Account not available" instead
    of the Account's name.
16. **Given** My Day, **When** its lists cannot be loaded, **Then** the greeting is shown with the
    message "Something went wrong, please try again." instead of the lists, and never an empty text.
17. **Given** a follow-up due today on the user's Won or Lost Opportunity, **When** My Day opens,
    **Then** it is in "Follow-ups due" until it is marked as done.
18. *(2027-01-01, E6)* **Given** any user, **When** My Day opens, **Then** the line "Only your own records are
    shown here." stands under its title.
19. *(2027-01-01, E7)* **Given** My Day with the chart of 007 below it, **When** the lists or the chart are slow or
    cannot be loaded, **Then** the other one is shown and works as normal.
20. *(2027-01-01, E8)* **Given** a user without the right to edit the record of a follow-up (for example a CEO, also
    on an own record), **When** My Day shows it, **Then** it has neither "Done" nor "Not done".

---

### User Story 4 - Permissions and hidden records (Priority: P1)

An Activity can hold sensitive facts about a customer. Who may see or change it is decided only by
the central permission check, and always follows the Account or Opportunity it belongs to.

**Why this priority**: required by the constitution (security by default), and it lets 005 restrict
access by changing one file.

**Independent Test**: with automated tests that make the central check refuse actions or hide
records, check every Activity action, both sections, My Day and the panel; check that a logged-out
visitor is refused.

**Acceptance Scenarios**:

1. **Given** a user who logs an Activity, **When** it is saved, **Then** its owner is that user,
   whatever the request asked for; **When** it is edited later by anyone, **Then** the owner and the
   record stay the same, whatever the request asked for.
2. **Given** a request to log an Activity with both an Account and an Opportunity, or with neither,
   **When** it is sent, **Then** it is refused in the standard error format and nothing is saved.
3. **Given** an Account or Opportunity the user may not see, **When** they ask for its Activities, log
   one on it, or edit, delete or mark one of its Activities, **Then** each request is answered with
   "The requested item was not found.", exactly as for a record or Activity that does not exist.
4. **Given** an Account the user may see, with one Opportunity they may not see, **When** they open
   the Account's page, **Then** the Activities of that Opportunity are not shown, "Show all" does not
   count them, and nothing says that some are missing.
5. **Given** an Opportunity the user may see on an Account they may not see, **When** they open the
   Opportunity's page, **Then** its Activities are shown; the Account is "Account not available".
6. **Given** a user who may see a record but whom the central permission check refuses the right to
   edit it, **When** they edit, delete or mark an Activity of it as Done or Not done, **Then** each is
   refused with "You do not have permission to do this." and nothing changes; the Activities are
   still shown. This is also so for an Activity the user logged.
7. **Given** a user without the right to edit the record, **When** they log an Activity on it,
   **Then** it is refused with "You do not have permission to do this." and nothing is saved.
8. **Given** a user who owns a record that the central permission check hides from them, **When** they
   open My Day or any page with the panel, **Then** the record and its follow-ups are not shown.
9. **Given** a user who may delete an Account or Opportunity, **When** they delete it, **Then** its
   Activities are deleted with it, whoever logged them, without a separate permission question.
10. **Given** a visitor who is not logged in, or a deactivated user, **When** they try My Day or any
    Activity request, **Then** they are refused exactly as in 001.

---

### User Story 5 - Every screen size and the keyboard (Priority: P1)

A salesperson logs a visit on the phone right after leaving the customer, and reads My Day on the
phone, a tablet or a PC.

**Why this priority**: Activities are often logged away from the desk; a form that only works on a PC
would not be used.

**Independent Test**: at 375, 768 and 1280 px open My Day, an Account's page and an Opportunity's page
with Activities, and the form; then do everything with the keyboard only.

**Acceptance Scenarios**:

1. **Given** a window 375, 768 or 1280 px wide, **When** the user opens My Day, an Activities section
   or its form, **Then** the page follows the rules of 003 FR-038: no sideways scrolling of the page
   as a whole, one column on a phone, text at least 14 px, form fields at least 16 px on a phone, in
   the company style.
2. **Given** an Activity with a long text without spaces, or with several lines, **When** it is shown
   at any of these widths, **Then** the text wraps inside its box and its line breaks are kept.
3. **Given** a keyboard-only user, **When** they log an Activity, answer its messages, mark it as Done
   or Not done, delete it, or use a link on My Day, **Then** everything can be done with the keyboard
   alone.
4. **Given** the form, **When** it is saved or cancelled, **Then** the focus goes to "Log activity"
   (for the edit form, to the "Edit" button of that Activity); **When** a field is refused, **Then**
   the focus goes to the first field with a problem; **When** "Done" or "Not done" is chosen,
   **Then** the focus stays on the button that takes its place.
   *Note (2026-12-28, developer): not when the focus is inside the open Activity form as the answer
   arrives; it then stays there (FR-047 note).*
5. **Given** a record's page during the 5-second wait of a delete (004 FR-038), **When** the user
   looks at the Activities section, **Then** its buttons and its form cannot be used until the wait
   and the delete have ended; after "Undo" they work again and a typed form is still filled in.
6. **Given** any page after login, **When** the user looks at the sidebar, **Then** its entries are
   the same as in 004; "Home" opens My Day and is marked as the current section there.

---

### User Story 6 - Delete an Activity (Priority: P2)

A salesperson logged a call on the wrong deal and removes it.

**Why this priority**: keeps the history right; it is not cut, because without editing (User Story
8) it is the only way to correct a mistake.

**Independent Test**: delete an own Activity and one of another user; cancel a delete; delete one
that was already deleted in another browser; delete the newest Activity of a deal and check My Day.

**Acceptance Scenarios**:

1. **Given** an Activity on a record's page, **When** the user chooses its "Delete", **Then** they are
   asked "Delete this Activity?"; **When** they confirm, **Then** it is deleted at once and for good,
   without the 5-second wait, it leaves the section, and the focus goes to the section's heading;
   **When** they cancel, **Then** nothing is deleted.
   *Note (2026-12-28, developer): when the focus is inside the open Activity form as the answer arrives,
   it stays there (FR-047 note).*
2. **Given** an Activity logged by another user on a record that the user may edit, **When** they
   delete it, **Then** it is deleted.
3. **Given** an Activity that someone else has just deleted, **When** the user confirms the delete,
   **Then** "The requested item was not found." is shown at the top of the section, the section loads
   again and the focus goes to its heading.
4. **Given** a delete that fails for another reason (refused, lost connection, server error), **When**
   it is answered, **Then** the message is shown directly at that Activity, visible without scrolling
   and not behind the panel, the Activity is still there, and the focus is on its "Delete" button.
5. **Given** a deal last changed on Dec 1 whose only Activity is dated Dec 20, **When** that Activity
   is deleted, **Then** the deal is quiet again with 24 days.
6. **Given** a follow-up on My Day, **When** its Activity is deleted, **Then** it is not on My Day when
   My Day is loaded again.

---

### User Story 7 - Quiet panel on every page (Priority: P2)

While the salesperson works on other pages, a small panel reminds them of their three quietest deals,
so these are not forgotten after My Day is closed.

**Why this priority**: required and not cut, but it needs the quiet rule of User Story 3 and touches
every page, so it gets its own late build phase.

**Independent Test**: as a user with four quiet deals and as one with none, open every page after
login at 375, 768 and 1280 px; check the content, small and open, the bottom right place, and that
the last button and field of each page can be used by mouse and by keyboard; block the browser's
storage; make the panel fail to load. Go from page to page and watch that the panel stays; log out and
log in as another user.

**Acceptance Scenarios**:

1. **Given** a user with four quiet deals of 30, 22, 18 and 15 days, **When** they open any page after
   login except Home, **Then** the panel "Quiet deals" shows the first three in this order, each with
   its name as a link and its number of quiet days ("30 days").
2. **Given** a user on Home, **When** My Day is shown, **Then** there is no panel.
3. **Given** a user with no quiet deals, or a panel that cannot be loaded, **When** they open a page,
   **Then** no panel, no empty box and no message is shown, and the page works as normal.
4. **Given** the open panel, **When** the user makes it small, **Then** only its title line with the
   button to open it again is shown; it offers no way to close it.
5. **Given** a tablet or PC, **When** a page opens, **Then** the panel floats at the bottom right of
   the page area, never over the sidebar or the header, with the sidebar shown or hidden.
   *Note (2027-01-01, developer, E2): bottom right is the first place. A place the user chose is kept (User
   Story 9).*
6. **Given** a tablet or PC on which the user made the panel small, **When** they open another page,
   refresh, or log out and in again in this browser, **Then** it is still small; the same is true for
   open. **When** the browser refuses storage, **Then** the choice still works for this visit.
7. **Given** a phone, **When** any page after login except Home opens, **Then** the panel is a part of
   the page at the top of the page content and is small, whatever was chosen before or on a tablet
   or PC; opening it there pushes the content down and covers nothing; going to another page does not
   push the content down again (scenario 15).
8. **Given** a tablet or PC with the panel open, **When** the user scrolls any page to its end,
   **Then** the last button, link or field is above the panel and can be used.
9. **Given** a tablet or PC with the panel open, **When** a keyboard-only user moves through any page
   with Tab, **Then** the element with the focus is never hidden behind the panel; the panel's own
   links and buttons can be reached and used in the same way.
   *Note (2027-01-01, developer, E3): scenarios 8 and 9 are valid in the two bottom corners. At a free place the
   panel may cover an element, also one with the focus. The free space at the end of the page follows the height of
   the panel in every place.*
10. **Given** the panel, **When** a message at the top of a page, the undo bar, a dialog, the open
    phone menu or the board's sticky message is shown, **Then** the panel does not cover it.
11. **Given** a quiet deal in the panel, **When** the user logs an Activity dated today on it or
    changes it, **Then** it is no longer in the panel at the latest when the next page opens and its new
    content has arrived (scenario 15).
12. **Given** a hidden Opportunity, or quiet deals of other owners, **When** any page opens, **Then**
    the panel neither shows nor counts them.
13. **Given** a tablet or PC and a browser without a remembered choice, **When** a page opens, **Then**
    the panel is open.
14. **Given** a tablet or PC with the panel open, **When** the user scrolls a long page, **Then** the
    panel may be over a part of the page, and every part can be scrolled free of it.
15. **Given** a page with the panel, **When** the user goes to another page, **Then** the panel stays in
    place with its last content until the new answer arrives, and then shows the new content; it does
    not disappear and come back; **When** the new load fails or there are no quiet deals, **Then** the
    panel goes away.
16. **Given** a phone, **When** the user goes to another page, **Then** the panel is small at once and
    its title line stays, so the content is not pushed down again.
17. **Given** a panel with deals of one user, **When** this user logs out, or another user logs in in
    this browser, **Then** nothing of the old content is ever shown, also not for a moment before the
    new content arrives.

---

### User Story 8 - Edit an Activity (Priority: P3; cut on 2027-01-01, not built)

*Note (2027-01-01, developer, E1): this story is **not built**. It is future work, and its text stays only for that.
None of its scenarios is a requirement of 009.*

A salesperson corrects a typing mistake or moves a due date.

**Why this priority**: useful, but if time runs out the user can delete the Activity and log it
again.

**Independent Test**: edit each field of an own Activity and of one logged by another user; empty the
next action and due date; edit in two browsers; change the date of a deal's newest Activity and check
My Day; edit an Activity of an Opportunity on its Account's page when the two have different owners.

**Acceptance Scenarios**:

1. **Given** an Activity on a record's page, **When** the user chooses its "Edit", **Then** a form
   with its type, date, text, next action and due date opens in its place on the same page; **When**
   they save, **Then** the new values are shown and the section is in the right order again, with all
   Activities shown if the edited one is no longer among the first 5; **When** they cancel, **Then**
   nothing changes.
2. **Given** the edit form, **When** a value breaks a rule of User Story 1 (scenarios 4 to 7), **Then**
   nothing is saved and the same message is shown.
3. **Given** the edit form, **When** the user looks at it, **Then** "Logged by" and the record cannot
   be changed there.
4. **Given** an Activity logged by another user on a record the user may edit, **When** they edit it,
   **Then** the change is saved and "Logged by" still shows the person who logged it.
5. **Given** an Activity with a next action marked as done, **When** its text or due date is edited,
   **Then** it stays done and its "Done" mark stays visible; **When** next action and due date are both
   emptied, **Then** it has no next action and is neither done nor a follow-up.
6. **Given** an edit form open in one browser, **When** someone else marks the follow-up as done and
   the form is then saved, **Then** the edit is saved and the follow-up stays done; of two edits of
   the same Activity, the last save wins.
7. **Given** an edit form whose Activity or record someone else has deleted, **When** the user saves,
   **Then** nothing is saved, "The requested item was not found." is shown and the form keeps what
   was typed.
8. **Given** a deal last changed on Dec 1 whose only Activity is dated Dec 20, **When** its date is
   changed to Dec 5, **Then** the deal is quiet again with 20 days.
9. **Given** the edit form of an Activity whose record has another owner, **When** there is a next
   action, **Then** the form shows the sentence of User Story 2, scenario 6, with the owner of the
   Activity's own record: for an Activity of Ken's Opportunity edited on the page of Yui's Account it
   names Ken, not Yui.
10. **Given** an open edit form, **When** the user looks at the section, **Then** "Log activity" and the
    other "Edit" buttons cannot be used; Done, Not done and Delete of the other Activities still work.
11. **Given** an open edit form with changed values, **When** the section loads again (for example after
    scenario 7 of User Story 2 on another Activity), **Then** the form stays open with everything typed,
    also when its Activity is no longer in the section.

---

### User Story 9 - Move the quiet panel (Priority: P4; built, with dragging)

*Note (2027-01-01, developer, E2, E3): this story is **built**, and the panel can also be dragged. "Can be cut alone"
below is no longer valid.*

The panel is in the way of something at the bottom right, so the user moves it to the left.

**Why this priority**: lowest. The panel already never makes anything unusable (User Story 7). It is
its own last build phase and can be cut alone; the panel then always stays at the bottom right.

**Independent Test**: move the panel to the left and back with the mouse and with the keyboard on a
tablet and a PC width; refresh and log in again; check a phone width.

**Acceptance Scenarios**:

1. **Given** a tablet or PC with the panel at the bottom right, **When** the user chooses its move
   button by mouse or keyboard, **Then** the panel is at the bottom left of the page area, not over
   the sidebar or the header, and the focus stays on the button; **When** they choose it again,
   **Then** it is back at the bottom right.
2. **Given** a panel moved to the left, **When** the user opens another page, refreshes, or logs out
   and in again in this browser, **Then** it is still at the left; **When** the browser refuses
   storage, **Then** it stays there for this visit.
3. **Given** the panel at the bottom left, **When** the checks of User Story 7, scenarios 8 to 10 are
   repeated, **Then** they still hold.
4. **Given** a phone, **When** the panel is shown, **Then** it has no move button.

*Added on 2027-01-01 (developer, E3), all on a tablet or PC except scenario 11:*

5. **Given** the panel, **When** the user drags its title line with the mouse or a finger and lets go, **Then** the
   panel stays at this place; **When** they press a button in the title line, or move only a very little, **Then**
   nothing is dragged and the button works.
6. **Given** a drag towards the header, the sidebar or the edge of the window, also on a scrolled page, **When** the
   panel reaches the limit, **Then** it stops there and is completely inside the page area.
7. **Given** the panel at any place, **When** the window gets smaller, the menu is shown or hidden, the panel is
   opened or its content changes, **Then** it is still completely inside the page area.
8. **Given** the panel at a free place, **When** the user opens another page, refreshes, or logs out and in again in
   this browser, **Then** it is at the same place; **When** the saved place is missing, damaged or cannot be read,
   **Then** the panel is at the bottom right.
9. **Given** the panel at a free place, **When** the user chooses the move button, **Then** the panel goes to the
   bottom corner on the other side and the focus stays on the button. The button says "Move to the left" when the
   middle of the panel is in the right half of the page area, otherwise "Move to the right".
10. **Given** the panel at any place, **When** the undo bar, a message, a dialog or the board's sticky message is
    shown at the same place, **Then** it is above the panel.
11. **Given** a phone, **When** the user drags the title line, **Then** the panel does not move.

---

### Edge Cases

- Text fields (text, next action) are trimmed of spaces at the start and end before they are checked
  and saved; a field empty after trimming counts as empty.
- Lengths: text 4,000 characters (as a description in 002 and 003), next action 255 (as a name).
  Longer is refused with "Text must be at most 4,000 characters." and "Next action must be at most
  255 characters."
- Date limits: the Activity's date is from Jan 1, 2000 to today; the due date is from the Activity's
  date to Dec 31, 2100. Outside the years 2000 to 2100, or not a real date: "Enter a valid date."
- "Today" changes at midnight in Japan, whatever the computer's own date is. A form opened before
  midnight keeps its date; it is then yesterday and is still accepted.
- Two Activities with the same date and the same logged time are shown by creation order, newest
  first, so the order never changes between two loads.
- Logging the same thing twice is allowed; there is no duplicate check. While a save, delete, Done or
  Not done runs, its buttons cannot be used, so a double click saves only once.
  *Note (2026-12-28, developer): a fast double tap on "Done" or "Not done" on a phone also changes only
  once. For 500 milliseconds after a successful answer, a click by mouse or touch on that button of the
  same Activity is ignored. The keyboard works as before, and the button is not disabled, so the focus
  stays.*
- Someone logs an Activity at the same moment as another user deletes the record: either the Activity
  is saved and then deleted with the record, or it is refused with "The requested item was not
  found."; never a server error, and never an Activity without a record.
- An Activity logged by someone else during the 5-second wait of a delete is deleted with the record.
- During the 5-second wait, choosing a link in the panel leaves the page, so nothing is deleted (004
  FR-037). *(2027-01-01, developer:)* this is also so for the link to the record that is already open:
  the wait ends, nothing is deleted, and the page stays (004 research §13 (f)).
- A page or section that loads again after a refused action (for example Mark as Won, 003 FR-019)
  keeps an open Activity form with what was typed, also when the new load fails. Leaving the page
  without saving loses it, as for every form.
- The owner of a record changes while a form is open: the sentence about My Day may show the old
  owner; the follow-up still goes to the owner the record has. Accepted.
- The owner of a record is inactive: its follow-ups, overdue deals and quiet deals are on nobody's
  screen until the record gets an active owner. The user who logged an Activity may be inactive too;
  their full name is still shown.
- A user who logs an Activity on their own Account gets its follow-up in their My Day; the owner of an
  Opportunity on that Account does not, unless they own the Account.
- A follow-up on a Won or Lost Opportunity stays on My Day until it is done.
- A section that shows all its Activities goes on showing all when it loads again; it starts with the
  newest 5 again when the page is opened again. When one is deleted while the newest 5 are shown, the
  next one takes the free place and the number in "Show all" is right; with 5 or fewer left the button
  is gone.
- Someone else has emptied the next action while a page still offers "Done": "This Activity has no next
  action." is shown at that Activity, like every other refusal; the new values are shown when the
  section or My Day is loaded again. Accepted.
- A message at an Activity or at the top of a section goes away at the user's next action there or when
  another page opens (as 003 FR-024).
- Saving an Opportunity's edit form without a change saves nothing, so it does not wake a quiet deal;
  a changed owner is a change and wakes it.
- A new Opportunity counts as changed on the day it was created, so it is quiet at the earliest 14
  days later.
- A follow-up marked as done by someone else while My Day is open: the row still offers "Done";
  choosing it gives no error and shows it as done.
- A record deleted while My Day or the panel still shows it: its link gives "The requested item was
  not found." and the not-found page of 003 or 002.
- The panel asks for its data only when a page opens. When the user changes pages quickly, only the
  answer for the newest page counts; an answer that belongs to an earlier login is never shown.
- For the moment until the new answer arrives, the panel may still show a deal that is no longer quiet
  (FR-048). Accepted.
- If the keyboard focus is in the panel when its content changes, when it becomes small on a phone, or
  when it goes away, the focus is not lost.
- From Home to another page, the panel follows the same rule: its last content of this login is shown
  until the new answer arrives. If the login has expired by then, the user is
  sent to the login page as for any other request (001 FR-004).
- The panel is also shown on the "Page not found" page inside the layout, and not on the login page.
- The panel appearing after the page never takes the keyboard focus.
- If the window is made wider or narrower than a phone, the panel follows the rules of the new width;
  the choices remembered for tablet and PC are not changed by a phone.
- *(2027-01-01, E3)* When the window gets smaller, the panel is moved inside for the eye only; the saved place does
  not change. In a large window it is at its old place again.
- *(2027-01-01, E3)* A drag that the browser breaks off ends at the last place of the panel.
- If the database cannot be reached, users see "Something went wrong, please try again." (as in 001).

## Requirements *(mandatory)*

### Functional Requirements

**Activities**

- **FR-001**: Users MUST be able to log an Activity on an Account and on an Opportunity, open or
  closed (Won or Lost). Every Activity MUST belong to exactly one Account or exactly one Opportunity;
  a request with both or with none MUST be refused and save nothing.
- **FR-002**: The record of an Activity MUST NOT be changeable by anyone. When an Opportunity is moved
  to another Account, its Activities MUST stay with the Opportunity.
- **FR-003**: The type MUST be one of Call, Visit, Email, Note (in this order), with Call already
  chosen: "Choose a type from the list." The text MUST be required ("Text is required.") and at most
  4,000 characters.
- **FR-004**: The date MUST be a date without a time, required ("Date is required."), today in Japan by
  default. It MUST be a real date from the year 2000 on ("Enter a valid date.") and MUST NOT be after
  today in Japan ("Date cannot be in the future.").
- **FR-005**: The next action (at most 255 characters) and the due date MUST be optional, but only both
  together: "Enter a due date for the next action." or "Enter the next action."
- **FR-006**: The due date MUST be a real date without a time, at the latest in the year 2100 ("Enter a
  valid date."), and MUST NOT be before the Activity's date ("Due date cannot be before the date of
  the Activity."). It MAY be before today. No due date is filled in by the app. *(2027-01-01, 008:)*
  exception: the button "Fill in with AI" of 008 (D15). The user presses it and checks the result; without it the
  form still opens with an empty due date.
- **FR-007**: The owner of an Activity MUST be the user who logged it, ignoring any owner sent. It MUST
  be shown as "Logged by" with the full name and MUST NOT be changeable by anyone.

**Activities section**

- **FR-008**: The Account's page and the Opportunity's page MUST each have an Activities section with
  "Log activity", which opens the form in the section without another page opening. The section MUST
  come directly after the record's own details, on the Account's page above Contacts and
  Opportunities. The focus MUST go to the text field. After saving, the Activity MUST be shown in the
  section at its right place (FR-046).
  *Note (2026-12-24, developer, plan review Q3): when the Activity was saved but the section cannot be
  loaded again afterwards, the form closes and the section says "The Activity was saved, but the list
  could not be loaded. Please open this page again."*
  *Note (2026-12-28, developer, 005): "Log activity" is shown only when the user may edit the record
  (`specs/005-roles-access/spec.md` FR-026).*
- **FR-009**: The section MUST show the Activities by Activity date, newest first, then by the time
  they were logged, newest first, each with type, date, text, "Logged by" and, when given, next
  action, due date and whether it is done. It MUST load by itself: while it loads or after it failed,
  the rest of the page MUST work and only the section MUST show the message. Without Activities it
  MUST say "No Activities yet."
- **FR-010**: The section of an Account's page MUST show the Activities of the Account and of its
  Opportunities that the user may see, in one list; an Activity of an Opportunity MUST show that
  Opportunity's name as a link and MUST offer the same actions as on the Opportunity's page. The
  section of an Opportunity's page MUST show only its own Activities.
- **FR-011**: After a refused or failed save the form MUST stay open and keep everything typed. When
  the record was deleted in the meantime, "The requested item was not found." MUST be shown with a
  link to the Accounts list or the board. A reload of the rest of the page MUST NOT empty an open
  form.
  *Note (2026-12-24, developer, analyze review Q1): when a save fails and no field is wrong (403, 404,
  409, lost connection, 500 or above), the message is shown inside the form, directly above "Save" and
  "Cancel", and is announced to screen readers; for a deleted record the link is part of the message. The
  focus goes back to "Save" when it can be used again. With field errors the focus goes to the first wrong
  field, as before (User Story 5 scenario 4). While the section is disabled (FR-013), the focus is not
  moved. The same is true for the edit form (FR-015).*
  *Note (2026-12-28, developer): while the form saves, none of its fields can be changed, so no text typed
  during the save is lost. After a failed save the focus goes as described above; after a successful save it
  is on "Log activity".*

**Deleting the record**

- **FR-012**: When an Account or Opportunity is deleted, all its Activities MUST be deleted with it,
  whoever logged them. The right to delete the record is enough. An Account with Opportunities MUST
  still be refused (003 FR-015), and then no Activity MUST be deleted.
- **FR-013**: The delete question of the Account's page and of the Opportunity's page MUST end with the
  sentence "Its Activities will be deleted too.", always and without a number, after the sentence
  about Contacts when there is one. Delete MUST NOT wait for the Activities section. The 5-second undo
  (004 FR-037 to FR-039) MUST NOT change: after "Undo", or after leaving the page during the wait, the
  record and its Activities MUST still be there. During the wait the section's buttons and form MUST
  be disabled.

**Editing and deleting an Activity**

- **FR-014**: Users who may edit the record of an Activity MUST be able to delete the Activity, also one
  logged by another user, after the question "Delete this Activity?". It MUST be deleted at once and
  for good; the 5-second undo MUST NOT apply.
- **FR-015** *(User Story 8, can be cut)*: Users who may edit the record of an Activity MUST be able to
  edit its type, date, text, next action and due date in the section, with the rules of FR-003 to
  FR-006. Of two edits, the last save wins. An edit MUST NOT change whether the follow-up is done, and
  its "Done" mark MUST stay visible; only emptying next action and due date MUST also remove "done".
  *Note (2027-01-01, developer, E1): **not built**. This is no requirement of 009 any more; it is future work.*

**Follow-ups**

- **FR-016**: An Activity with a next action MUST offer "Done" while it is not done and "Not done" while
  it is done, on the record's page and on My Day, without a question. Both MUST need the same right as
  editing the Activity. Marking it as what it already is MUST change nothing and give no error. An
  Activity without a next action MUST offer neither, and a request MUST be refused with "This Activity
  has no next action."
  *Note (2026-12-28, developer, 005): "Done", "Not done" and "Delete" are shown only when the user
  may edit the record (`specs/005-roles-access/spec.md` FR-026).*
- **FR-017**: A follow-up is an Activity with a next action and a due date that is not done. An Activity
  marked as done MUST NOT be on My Day when My Day is loaded. A follow-up on a Won or Lost Opportunity
  MUST stay a follow-up until it is done.
- **FR-018**: A follow-up MUST belong to the present owner of its Account or Opportunity, not to the
  user who logged it. When the record gets a new owner, its follow-ups MUST be on the new owner's My
  Day and no longer on the old owner's.
- **FR-019**: When a next action is entered on a record owned by another user, the form MUST say "This
  follow-up will appear in <full name>'s My Day.", with "(inactive)" after the name of an inactive
  owner. The name MUST always be the owner of the Activity's own record: for an Activity of an
  Opportunity edited on the Account's page, the owner of the Opportunity, not of the Account.
  *Note (2026-12-28, developer): 009 is merged in two parts, and My Day comes only in part 2. Until then the
  sentence is not shown, because it would not be true. Next action, due date, Done and Not done do not
  change. The sentence is shown from the moment My Day exists (task T035).*

**My Day**

- **FR-020**: Home MUST be My Day: a greeting with the user's full name and the lists "Follow-ups due",
  "Overdue deals" and "Quiet deals", for every user, each limited to records that the user owns and
  may see. This replaces the welcome page of 001 FR-019.
  *Note (2027-01-01, developer, E6, E7): under the title MUST stand the line "Only your own records are shown
  here.". My Day MUST stand above the chart of 007, and each of the two MUST work when the other is slow or fails.*
- **FR-021**: "Follow-ups due" MUST show the follow-ups with a due date of today or earlier, earliest
  due date first, also those on Won and Lost Opportunities, each with next action, due date, its record
  as a link (for an Opportunity also the name of its Account), "Late" when the due date is before
  today, and "Done".
  *Note (2027-01-01, developer, E8): "Done" and "Not done" MUST be shown only when the user may edit the record
  (`allowed.edit` of the follow-up). A CEO never sees them.*
  *Note (2027-01-01, developer): "Late" is not shown on a row that is done; it comes back with "Not done".*
- **FR-022**: On My Day a row marked as done MUST stay visible with "Not done" until My Day is loaded
  again.
- **FR-023**: "Overdue deals" MUST show the Opportunities that are overdue by 003 FR-012, earliest
  expected close date first, each with its name as a link, the name of its Account and its expected
  close date.
- **FR-024**: "Quiet deals" MUST show the quiet Opportunities, most quiet days first, each with its name
  as a link, the name of its Account and its number of quiet days ("14 days").
- **FR-025**: A deal MAY be in two lists. Equal places MUST be ordered by name and then by creation. An
  empty list MUST show its own text ("No follow-ups due.", "No overdue deals.", "No quiet deals.").
  When the lists cannot be loaded, the greeting and the message MUST be shown, and no empty text.
  Leads MUST NOT be part of My Day.

**Quiet deals**

- **FR-026**: The last contact of an Opportunity MUST be the later of (a) the day in Japan of its last
  saved change and (b) the newest date of an Activity on this Opportunity. It MUST count as quiet when
  it is open and its last contact was 14 or more days before today in Japan. The date of an Activity
  MUST count, not the day it was logged.
- **FR-027**: These MUST NOT change the last contact: an Activity on the Opportunity's Account, Done or
  Not done, a save or move that changes nothing. Logging, editing, marking or deleting an Activity
  MUST NOT change "Last changed" of the Account or Opportunity.
- **FR-028**: When the newest Activity is deleted or gets an earlier date, the last contact MUST be
  worked out again, so the deal can become quiet again. The rule of FR-026 MUST exist once and be used
  by My Day and the panel.

**Quiet panel** *(own late build phase; not cut)*

- **FR-029**: On every page after login except Home, the panel "Quiet deals" MUST show the first
  three quiet deals of the user, with the rule and order of My Day, each with its name as a link and
  its number of quiet days, without the Account. With no quiet deals, or when loading fails, nothing
  MUST be shown (between pages: FR-048).
- **FR-030**: The user MUST be able to make the panel small and open it again, by mouse and keyboard.
  There MUST be no way to close it.
- **FR-031**: On tablet and PC the panel MUST float at the bottom right of the page area, never over the
  sidebar or the header.
  *Note (2027-01-01, developer, E2): bottom right is the place without a remembered choice. The user can move and
  drag the panel (FR-036). "Never over the sidebar or the header" MUST hold in every place.*
- **FR-032**: On tablet and PC, small or open MUST be remembered in this browser, as the hidden menu
  in 003 FR-035. Without a remembered choice the panel MUST be open. When the browser refuses
  storage, the choice MUST work for this visit.
- **FR-033**: On a phone the panel MUST NOT float: it MUST be part of the page at the top of the page
  content, MUST be small whenever a page opens, and MUST neither use nor change the remembered
  choices.
- **FR-034**: The panel MUST never make anything unusable. On tablet and PC it MAY be over a part of
  the page while the user scrolls, but every page MUST have enough free space at its end to scroll
  its last button, link or field above the panel; an element that gets the keyboard focus MUST NOT be
  hidden behind it; messages at the top, a message at an Activity (FR-047), the undo bar, dialogs,
  the open phone menu and the board's sticky message MUST NOT be covered; it MUST NOT take the focus
  when it appears.
  *Note (2027-01-01, developer, E3): in the two bottom corners this is valid as before. At a free place the panel
  MAY cover something, also an element with the focus. In **every** place messages, the undo bar, dialogs, the open
  phone menu and the board's sticky message MUST be above the panel, and the free space at the end of the page MUST
  follow the height of the panel.*
- **FR-035**: After an Activity is logged or a deal is changed, the panel MUST be right at the latest
  when the next page opens: every page that opens MUST load the panel again, and the panel MUST be right
  as soon as this answer arrives (until then: FR-048).
- **FR-036** *(User Story 9, own last build phase, cut first)*: On tablet and PC one button MUST move
  the panel between the bottom right and the bottom left of the page area, by mouse and keyboard. The
  place MUST be remembered as in FR-032. There MUST be no dragging. FR-031 and FR-034 MUST hold in
  both places.
  *Note (2027-01-01, developer, E2, E3): this is **built, not cut**, and "There MUST be no dragging" is no longer
  valid. On tablet and PC the user MUST also be able to drag the panel by its title line, with mouse or finger,
  anywhere in the page area. The rules are in E3: what starts a drag, the limits, the remembered place, the button
  from a free place, covering and layers. On a phone there MUST be no dragging and no move button.*

**Permissions**

- **FR-037**: An Activity MUST be visible to a user exactly when its Account or Opportunity is visible to
  them. Logging an Activity on a record, and editing, deleting or marking one of its Activities, MUST
  each need the right to edit that record. These two rules MUST exist only in the central permission
  check, so that 005 changes only that place. In this feature the check keeps
  its 001 behaviour.
  *Note (2026-12-28, developer, 005): from 005 on, the role decides about the record, and the
  Activity follows it (`specs/005-roles-access/spec.md` FR-015).*
- **FR-038**: Every read, log, edit, delete, Done and Not done of an Activity, both sections, every list
  of My Day and the panel MUST go through the central permission check before anything is shown or
  changed. A refusal MUST return "You do not have permission to do this." and change nothing.
- **FR-039**: No list, count (also the number in "Show all"), message or error MUST reveal a hidden
  record or its Activities. A hidden or deleted Activity, Account or Opportunity MUST be answered
  with "The requested item was not found." Where My Day shows the Account of an Opportunity and the
  user may not see that Account, it MUST say "Account not available" (003 FR-014).
- **FR-040**: Every change of an existing Activity (edit, delete, Done, Not done) MUST be checked against
  the Activity as it is at the moment of saving (locked, fresh read, as in 003 and 004). Logging on a
  record deleted at the same moment MUST be answered with "The requested item was not found.", never
  with a server error.
  *Note (2026-12-24, developer, plan review Q2): when the database stops a request because another one
  changed the same records at the same moment (a deadlock or a lock wait timeout), nothing is saved and
  the message is "Someone else changed these records at the same moment. Please try again." This is so
  for logging, editing, deleting, Done and Not done, and also for deleting an Account or an Opportunity,
  because their Activities are deleted with them.*
- **FR-041**: Every page and request of this feature MUST require a logged-in active user, with the
  refusals of 001.
- **FR-042**: Automated tests MUST cover refused and hidden records for every Activity action, both
  sections, the three lists of My Day and the panel, including an Account with a visible and a hidden
  Opportunity and a visible Opportunity on a hidden Account.

**Layout, wording, later features**

- **FR-043**: My Day, the sections, the forms and the panel MUST work at 375, 768 and 1280 px with the
  rules of 003 FR-038, and with the keyboard alone, in the company style.
- **FR-044**: All errors MUST use the standard error format of 001, with field problems next to their
  fields. Wrong input MUST never give a server error. All names and wording MUST be the app's own; no
  Salesforce names, logos or design. No new library is added.
  *Note (2026-12-28, developer): a text with half of a character pair (for example only the first half of an
  emoji; only a direct request can send it) is refused next to its field with "This text contains a
  character that cannot be saved.", in every text field of 002 to 004 and 009, also email. Whole emojis and
  Japanese text are saved as before. For 001 see `specs/001-foundation/spec.md`, Edge Cases.*
- **FR-045**: For later features: 008 MUST be able to read the Activities of a record, newest first,
  through the central permission check; 010 MUST be able to set old Activity dates and old "last
  changed" times directly in its demo data. Neither needs a new screen here.

**Added after the review of the spec (2026-12-24)**

- **FR-046**: An Activities section MUST first show only the newest 5 Activities (order of FR-009). With
  more than 5, a button "Show all (N)", where N is the number of Activities in this section that the
  user may see, MUST show all of them on the same page. After "Show all" the focus MUST go to the first
  Activity that was not shown before. When an Activity just logged or edited is not among the first 5,
  the section MUST show all.
- **FR-047**: When Done, Not done or Delete of an Activity fails (refused, lost connection, server
  error), the message MUST be shown directly at that Activity, in the section and on My Day, visible
  without scrolling and not hidden behind the panel; the Activity MUST be shown as before, and the
  focus MUST stay on or return to the button. When the answer is "The requested item was not found.":
  - in the section, the message MUST be shown at the top of the section, the section MUST load again,
    and the focus MUST go to its heading, for Done, Not done and Delete alike;
  - on My Day, the message MUST be shown in that row, the row MUST stay without its buttons until My
    Day is loaded again, and the focus MUST go to the row.

  *Note (2026-12-28, developer): when an answer of Done, Not done or Delete (a success or a failure)
  arrives while the focus is inside the open Activity form, the focus stays there and the page does not
  scroll. The message is still shown at its place. In every other case the rules above stay as they are.*
- **FR-048**: When the user goes from page to page, the panel MUST stay in place with its last content
  until the new answer arrives; it MUST NOT disappear and come back, and on a phone it MUST NOT push
  the page down again on every page. When the new load fails or there are no quiet deals, the panel
  MUST go away. After a logout or a login of another user, nothing of the old content MUST ever be
  shown. FR-033 and FR-035 MUST still hold.
- **FR-049**: Only one Activity form MUST be open at a time on a page. While the "Log activity" form or an
  edit form is open, "Log activity" and the other "Edit" buttons MUST NOT be usable; Done, Not done and
  Delete of the other Activities MUST still work. A new load of the section MUST NOT close or empty the
  open form.

### Key Entities

- **Activity**: one call, visit, email or note. Type (fixed list), date (no time), text (required), next
  action and due date (both or none), done or not done (only with a next action), owner (the user who
  logged it, never changed), when it was logged and last changed, and its record: exactly one Account
  or exactly one Opportunity, never changed. Deleted with its record.
- **Activity type**: fixed list Call, Visit, Email, Note. Not edited by users.
- **Follow-up**: not stored separately; an Activity with a next action and a due date that is not done.
  It belongs to the owner of the record.
- **Last contact, quiet days**: not stored; worked out from the Opportunity's last change and the dates of
  its Activities.
- **Account** (002) and **Opportunity** (003): have zero or more Activities. Their own data and "Last
  changed" are not changed by an Activity.
- **User** (001): the owner of an Activity ("Logged by"), and the owner of the records on their My Day.
- **Permission check** (001): the one place that decides who may see and change an Activity, by looking at
  its record.
- **Panel choice**: small or open, and left or right, remembered per browser (not per user), used on
  tablet and PC only.
  *(2027-01-01, E3:)* "left or right" is now the place: bottom right, bottom left or a free place.

## Success Criteria *(mandatory)*

### Measurable Outcomes

*Note (2027-01-01, developer): part 2 is checked by hand in a short way, with the five checks of
[quickstart.md](./quickstart.md). The full rounds over all pages and widths that SC-009, SC-010, SC-013 and SC-014
describe are not made for part 2.*

- **SC-001**: A user can log an Activity with the default type and date in about 10 seconds (at most 15
  in the browser check). **Measured from** the moment the Account's or Opportunity's page is shown
  with its Activities section loaded and the user first moves the mouse or presses a key, **to** the
  moment the new Activity is visible in the section. The text is "Called about the offer" (22
  characters), typed by hand; no next action.
- **SC-002**: With 500 Accounts, 1,000 Opportunities and 5,000 Activities, for a user who owns 300 open
  Opportunities, of which 100 are overdue and 100 quiet, and 100 follow-ups due, My Day shows its
  three lists in under 2 seconds and the panel shows its new content in under 2 seconds after a page
  opens.
- **SC-003**: With the same data, the Activities section of an Account with 10 Opportunities and 200
  Activities shows its newest 5 and "Show all (200)" in under 2 seconds after the page opens, and all
  200 in under 2 seconds after "Show all" is chosen.
- **SC-004**: In 100% of tested cases, the three lists show exactly the right records in the right order,
  including last contacts of 13, 14 and 15 days ago, due dates of yesterday, today and tomorrow, and
  times just before and after midnight in Japan.
- **SC-005**: In 100% of tested cases the first three entries of "Quiet deals" on My Day and the panel's
  entries are the same.
- **SC-006**: 100% of Activity actions, sections, My Day lists and the panel consult the central
  permission check: with refused and hidden records in automated tests, every action is refused, every
  list leaves hidden records out, and no answer shows a difference between a hidden and a missing one.
- **SC-007**: 100% of the pages and requests of this feature are refused to visitors who are not logged
  in.
- **SC-008**: After deleting an Account or Opportunity in the tests, none of its Activities is left, and
  in 100% of the manual checks "Undo" or leaving the page keeps the record and its Activities.
- **SC-009**: At 375, 768 and 1280 px, My Day, both sections and their forms, and every page after login
  with the panel open can be used without sideways scrolling, and the last button, link or field of
  every page can be used; checked by hand against the full list of pages.
- **SC-010**: With the keyboard only, a user can log an Activity, mark it as Done and Not done, delete it,
  open each entry of My Day, and use the panel, and the element with the focus is always visible.
- **SC-011**: All tests from 001 to 004 still pass (with the checks of the Home page and of the delete
  questions of Accounts and Opportunities updated).
- **SC-012**: A first-time user, given only their login details, can log a call with a next action on an
  existing Opportunity of their own, find it on My Day when it is due, and mark it as done, without
  help.
- **SC-013**: In 100% of manual checks, a failed Done, Not done or Delete shows its message where FR-047
  says, visible without scrolling, and the focus is not lost, in the section and on My Day.
- **SC-014**: In 100% of manual checks, the panel does not disappear and come back when the user goes from
  page to page, and after a logout and a login of another user it never shows a deal of the first user.

## Assumptions

- **Browser checks of quiet deals need test records with an older "last changed" time**, because new deals
  are only a few days old and the app itself never sets an old one. The records are prepared directly
  in the test data; the plan says how. Automated tests set the time and the test clock.
- The sidebar entry keeps the name "Home"; the page has the title "My Day" with the greeting "Welcome,
  <full name>". The line "Use the menu to get started." of the old welcome page goes away.
- A late follow-up is marked "Late"; "Overdue" is used only for deals, as in 003.
- My Day shows all its entries on one page, without paging; the data is small enough. A section shows
  the newest 5 first and all with "Show all"; there is no button to show fewer again.
- My Day and the panel are not updated live; they show other users' changes when they are loaded again.
- The app does not record who marked a follow-up as done, or when.
- *(2026-12-28, developer.)* Activities are logged by hand by the user; the app logs nothing automatically.
  This is so until 014 (Log stage changes automatically, `specs/014-stage-log`), which gets its own spec.
- The number of quiet days is shown as "14 days"; it is always 14 or more.
- The delete question for an Activity is the same kind of question as for the records.
- The remembered panel choices are shared by everyone who logs in on that browser, as the hidden menu of
  003. Only the choices are stored there, never deals or names.
- 005 will use the right of the record for an Activity, never "own records" by the user who logged it.
- Only English wording is needed; the app is used in a web browser on a phone, a tablet or a PC.
  *Note (2026-12-30, 015): English and Japanese since 015; see `specs/015-japanese/spec.md`.*
- Out of scope: Activities on Leads or Contacts, times, a calendar, reminders by email, attachments,
  assigning a follow-up to another person, a list page of all Activities, a team view of My Day,
  dragging the panel, search or filters for Activities, roles (005), the AI assistant (008), demo data
  (010), and any Salesforce names or design.
  *Note (2027-01-01, developer): dragging the panel is no longer out of scope, it is built (E2). Editing an Activity
  is now out of scope (E1).*
  *Note (2026-12-28, developer): the list page of all Activities stays out of scope of 009. It becomes its own
  feature, 013 Activities page (`specs/013-activities-page`): a read-only list in the menu, newest first, with
  a link to each record.*
- Changes to earlier features, with dated notes written now: 001 FR-019 (Home); 002 User Story 5, FR-004
  and the "activity history" line of its Assumptions; 003 User Story 4, FR-004 and FR-015, and User
  Story 9, scenario 1 (the panel over a part of the page); 004 User Story 8, scenario 1 (the question's
  text). *(Added 2026-12-24, analyze:)* 003 FR-038 (plain lists on a phone) and 004 Clarifications (the
  message after a deadlock).
- Dependencies: 001 Foundation (login, users, layout, central permission check, error format), 002
  Accounts and Contacts (Account's page), 003 Opportunities (overdue rule, "today" in Japan, locked
  fresh read, hidden menu, phone and tablet rules), 004 Leads (delete with 5-second undo) and the
  company style.
- *(2026-12-30)* **013 Activities page is built** (`specs/013-activities-page`). The card of an Activity is now shared:
  `frontend/src/components/ActivityCard.jsx` is used by the Activities section of this feature and by the new page. For the
  user the section did not change (013 FR-020).
