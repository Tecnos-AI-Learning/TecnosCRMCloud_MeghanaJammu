# Feature Specification: Activities Page

**Feature Branch**: `013-activities-page`

**Created**: 2026-12-30

**Status**: Draft

**Input**: User description: "Activities page: one read-only page in the menu that shows all Activities the user may
see, newest first, each with a link to its Account or Opportunity." (Decisions D1 to D8 given by the developer on
2026-12-30.)

**Why**: until now a user sees Activities only on the page of one Account or one Opportunity. This page answers "What
happened lately with my customers?" in one place.

## Clarifications

### Session 2026-12-30

Decisions of the developer, made before this spec was written:

- **D1**: One entry shows the same as on the record's page: the type with its icon, the date, the text, the next action
  with its due date (if given), the mark "Done" (if done) and "Logged by". New is one line with a link to the record:
  "Account: <name>" or "Opportunity: <name>".
- **D2**: An entry of an Opportunity does not show the Account's name. A user may see an Opportunity without seeing its
  Account (005), so the name could reveal a hidden Account.
- **D3**: A long text (up to 4,000 characters) shows at most 3 lines, then "…". Line breaks are kept. The full text is
  on the record's page.
- **D4**: The page shows the newest 50. "Show more" adds the next 50 below, and it is there only when there are more. No
  total number is shown. *(2026-12-30, changed by D17: a total number is shown. The rest of D4 stays.)*
- **D5**: Two filters work together: the buttons "All" / "Logged by me", and a list for the type: "All types", Call,
  Visit, Email, Note. The server filters, so 50 and "Show more" are right for the filtered list. A change of a filter
  starts again with the newest 50. The page opens with "All" and "All types"; the choice is not remembered after
  leaving the page (as in the Leads list).
- **D6**: The page is read-only: no button to log, edit, delete, or mark as Done or Not done. That stays on the record's
  page.
- **D7**: The menu has "Activities" after Opportunities and before Users, for all four roles, with the address
  `/activities` and the Activities icon that already exists.
- **D8**: The same cards as on the record's page are used at every width; there is no table.

Decisions of the developer in `/speckit-clarify`:

- **D9**: The page and its request need a logged-in active user, with the refusals of 001. A wrong value sent directly (an
  unknown type or filter, or a wrong place in the list) is refused in the standard error format, never with a server error.
- **D10**: Also when the date of an Activity can be changed (009 part 2), "Show more" never shows an entry twice: one that is
  already on the page is not added again. One that moved up to a newer date appears when the page is loaded again.
  *Note (2027-01-01, developer): editing an Activity is not built (009 E1), so no date changes today. The rule stays.*
- **D11**: To read the full text of an older entry, the user opens the record and chooses "Show all" there. Accepted.
- **D12**: The "← Back" link of a record's page stays as it is. The browser's Back button opens the Activities page again
  with "All", "All types" and the newest 50. Accepted.
- **D13**: When "Show more" finds nothing, the button goes away and the focus goes to the last entry of the list.
- **D14**: SC-005 is confirmed. The four proposed Japanese texts are confirmed too.

Decisions of the developer in the review of the plan:

- **D15**: "A wrong place" in D9 and FR-021 means a wrong form or an impossible value (a date or time that does not exist, an id
  that cannot be one). A changed place in the correct form is accepted: it only starts somewhere else in the user's own visible
  list.
- **D16**: When the user has moved to another field while "Show more" was running, the focus stays there (FR-017).

### After the browser check B2 (2026-12-30)

Decisions of the developer:

- **D17**: Above the cards the page shows how many Activities match the chosen filters: "Total: {count}" / 「全{count}件」. It
  counts only Activities the user may see, over the whole list and not only the entries already shown. With an empty list there
  is no number, only the message as before. This replaces "No total number is shown" in D4.
- **D18**: The number is counted when the list loads or a filter changes. "Show more" does not change it. When others log, delete
  or hide Activities in between, it can differ from the number of cards until the page is loaded again, because the page is not
  updated live. Accepted.

### After the merge (2026-12-30)

Decision of the developer:

- **D19** (2026-12-30): On the Activities page the cards stand in a grid: at most 3 next to each other, fewer where there is no
  room, and 1 on a phone (the phone layout of the app, up to 767 px). Newest first, read from left to right and then the next
  row. The cards of one row are equally high. The Activities section on the page of an Account or Opportunity stays in one
  column, because its cards have buttons and a form. D8 stays true: the same cards, no table.

## User Scenarios & Testing *(mandatory)*

*In all scenarios, Ken and Yui are Sales Reps in the team of the Sales Manager Mori; Sato is a Sales Rep of another team.*

*The names in [quickstart.md](./quickstart.md) are other people: there Sato is the CEO and Mari the Sales Manager.*

### User Story 1 - See what happened lately (Priority: P1)

A user opens "Activities" in the menu and reads the newest Activities of all records they may see. One click opens the
Account or Opportunity of an entry.

**Why this priority**: this is the page itself. Without the filters and "Show more" it is already useful.

**Independent Test**: log Activities on Accounts and Opportunities of different owners, open the page with each of the four
roles, compare the entries with the records that role may see, and follow the links.

**Acceptance Scenarios**:

1. **Given** a logged-in user of any of the four roles, **When** they look at the menu, **Then** "Activities" with its icon
   is between Opportunities and Users (for a user without "Users": directly after Opportunities), and it opens
   `/activities`, where it is marked as the current entry.
2. **Given** Activities on several visible Accounts and Opportunities, **When** the user opens the page, **Then** they are
   in one list by Activity date, newest first; with the same date, the one logged later is first.
3. **Given** an Activity with a next action that is done, **When** it is shown, **Then** the card has the type with its icon,
   the date, the text, the next action with its due date, "Done" and "Logged by <full name>". **Given** one without a next
   action, **Then** the card has no line for it.
4. **Given** an Activity of an Account and one of an Opportunity, **When** they are shown, **Then** they have the line
   "Account: <name>" or "Opportunity: <name>", and the name is a link that opens that record.
5. **Given** Ken sees an Opportunity whose Account is hidden from him, **When** its Activity is shown, **Then** nothing on the
   page or in the server's answer names that Account or says that it is hidden.
6. **Given** a text of 10 lines, **When** it is shown, **Then** the first 3 lines with their line breaks are there, ending with
   "…". **Given** a text that fits in 3 lines, **Then** it is complete, without "…".
7. **Given** Activities on records of Ken, Yui and Sato, **When** the page is opened, **Then** Ken sees only those on his own
   records, Mori those on the records of Ken and Yui and on Mori's own, and the CEO and the Administrator see all of them.
8. **Given** Mori logged an Activity on Ken's Account and is now inactive, **When** Ken opens the page, **Then** the entry says
   "Logged by" with Mori's full name.
9. **Given** any role and any entry, **When** the user looks at the page, **Then** there is no button to log, edit, delete, or
   mark as Done or Not done.
10. **Given** no Activity that the user may see, also when hidden ones exist, **When** they open the page, **Then** it says "No
    Activities yet." and "Activities are logged on the page of an Account or an Opportunity."
11. **Given** the page cannot be loaded (for example no connection, or a refusal by the permission check), **When** the user
    opens it, **Then** the message is shown, and neither entries nor a message for an empty list.
12. **Given** an open page, **When** the record of an entry is deleted or hidden and the user then chooses its link, **Then** the
    record's page says "The requested item was not found.", as today.

---

### User Story 2 - Filter the list (Priority: P2)

A user wants to see only what they logged themselves, or only one type, for example all visits.

**Why this priority**: it makes a long list useful, but the page works without it.

**Independent Test**: with Activities of all four types, logged by two users, try all combinations of the two filters and
compare the entries; repeat after an owner change and as the CEO.

**Acceptance Scenarios**:

1. **Given** the user opens the page, also after they left it with other filters, **When** it is shown, **Then** "All" and "All
   types" are chosen.
2. **Given** Activities logged by several users, **When** the user chooses "Logged by me", **Then** only visible Activities that
   they logged are shown.
3. **Given** "Logged by me" is chosen, **When** the user chooses "Visit", **Then** only visits that they logged are shown, and
   "Logged by me" stays chosen.
4. **Given** more than 50 entries are shown after "Show more", **When** the user changes a filter, **Then** the list starts again
   with the newest 50 of the new choice.
5. **Given** Ken logged an Activity on his Account, **When** the Account gets Sato as its new owner and Ken loads the page
   again, **Then** the Activity is gone, also with "Logged by me".
6. **Given** the CEO, who cannot log, **When** they open the page, **Then** the same buttons and the same list of types are there;
   "Logged by me" normally shows no entries.
7. **Given** a filter other than "All" and "All types" without a match, **When** the list is shown, **Then** it says "No
   Activities match the filters." and nothing about hidden ones.
8. **Given** the user changes the filters several times quickly, **When** the answers come in any order, **Then** only the answer
   for the latest choice is shown.
9. **Given** a screen reader, **When** the user moves through the filters, **Then** it says which button and which type are
   chosen.

---

### User Story 3 - Show more (Priority: P2)

A user looks further back than the newest 50 Activities.

**Why this priority**: older entries can also be found on the record's page, but this list must not end without a way on.

**Independent Test**: with 120 visible Activities, choose "Show more" twice; repeat with a filter, with hidden Activities at
the end, with changes by a second user in between, and without a connection.

**Acceptance Scenarios**:

1. **Given** 120 visible Activities, **When** the page opens, **Then** the newest 50 and "Show more" are shown, with "Total: 120"
   above the cards; **When** the user chooses "Show more" twice, **Then** 100 and then 120 are shown, in the right order, "Total:
   120" has not changed, and "Show more" is gone.
2. **Given** exactly 50 visible Activities, **When** the page opens, **Then** there is no "Show more".
3. **Given** 50 visible Activities and more that are hidden from the user, **When** the page opens, **Then** there is no "Show
   more".
4. **Given** 60 visits among 200 visible Activities and the filter "Visit", **When** the user chooses "Show more", **Then** the
   remaining 10 visits are added and "Show more" is gone.
5. **Given** 50 entries are shown, **When** another user logs new Activities or deletes some, and the user then chooses "Show
   more", **Then** no entry is there twice, and every Activity that was visible to the user the whole time is there at its
   right place. New ones that belong above appear only when the page is loaded again.
6. **Given** the last entry shown was deleted or hidden in the meantime, **When** the user chooses "Show more", **Then** the next
   entries are added as in scenario 5.
7. **Given** "Show more" fails, **When** the message is shown, **Then** all entries and "Show more" are still there; **When** the
   user chooses it again and it works, **Then** the message is gone and the next entries are added.
8. **Given** "Show more" is running, **When** the user changes a filter, **Then** its answer is not added to the new list.
9. **Given** the keyboard, **When** "Show more" has added entries, **Then** the focus is on the first new one.

---

### Edge Cases

- Several Activities with the same date and the same time of logging: the higher id is first, and "Show more" neither
  repeats nor leaves out one of them, also when they are on both sides of the 50th entry.
- "Show more" is chosen, but all older Activities were deleted or hidden in the meantime: nothing is added and "Show more"
  goes away, without a message about the missing ones. The focus goes to the last entry of the list (D13).
- Activities are logged, deleted or hidden by others while the page is open: the total number stays, also after "Show more", so
  it can differ from the number of cards until the page is loaded again (D18).
- An empty list, also when only hidden Activities exist or match: only the message, no "Total: 0" (D17).
- A request sent directly with an unknown type, an unknown filter or a wrong place in the list is refused in the standard
  error format, not with a server error (FR-021).
- The date of an Activity is changed (009 part 2) between two steps of "Show more": an entry already on the page is not
  added again; one that moved up to a newer date appears when the page is loaded again (FR-014).
- A double click on "Show more" adds the next 50 once.
- A very long name or a long text without spaces wraps inside the card.
- An Activity is deleted, changed or marked as Done elsewhere while the page is open: the page still shows the old state
  until it is loaded again.
- The user becomes inactive or is logged out while the page is open: as on every other page (001).
- The language is switched while entries from "Show more", the total number or a message are shown: they stay and only the
  app's own texts change.

## Requirements *(mandatory)*

### Functional Requirements

**Page and entries**

- **FR-001**: The menu MUST have "Activities" with the existing Activities icon after Opportunities and before Users, for all
  four roles, at the address `/activities` (D7).
- **FR-002**: The page MUST show the Activities in one list, in the order of 009 FR-009: Activity date, then the time it was
  logged, then id, each newest first.
- **FR-003**: Each entry MUST show the type with its icon, the date, the text, "Logged by" with the full name and, when given,
  the next action with its due date and "Done", as on the record's page, and one line "Account: <name>" or "Opportunity:
  <name>" with the name as a link to that record (D1). The name in "Logged by" MUST be shown to everyone who sees the
  Activity, also of an inactive user (005 FR-019).
- **FR-004**: An entry of an Opportunity MUST NOT show or send anything about its Account (D2).
- **FR-005**: A text MUST be shown with its line breaks and at most 3 lines high; a longer one MUST end with "…" (D3).
- **FR-006**: The page MUST NOT offer any action that changes data (D6).

**Permissions**

- **FR-007**: An Activity MUST be on the page exactly when the user may see its Account or Opportunity (009 FR-037, 005
  FR-013 to FR-016), decided only by the central permission check. Who logged it MUST NOT matter for this.
- **FR-008**: No entry, message, filter, total number or "Show more" MUST give a hint about hidden records or their Activities
  (009 FR-039). When only hidden Activities are left, there MUST NOT be a "Show more". Hidden Activities MUST NOT be counted in
  the total number (D17).
- **FR-009**: The page MUST be the same for every role; the screen MUST NOT have a role rule (005 FR-027).

**Filters**

- **FR-010**: The page MUST have the buttons "All" / "Logged by me" and a list with "All types", Call, Visit, Email, Note, which
  work together. It MUST open with "All" and "All types", and the choice MUST NOT be remembered after leaving the page (D5).
- **FR-011**: "Logged by me" MUST show only Activities that the user logged and may still see.
- **FR-012**: The filters MUST be applied to all visible Activities, not only to the entries already shown. A change MUST start
  again with the newest 50 and with the total number of the new choice (FR-013), and only the answer for the latest choice MUST
  be shown.

**Show more**

- **FR-013**: The page MUST show the newest 50 entries of the chosen filters. "Show more" MUST add the next 50 (or the rest)
  below, and MUST be there only when more visible ones exist (D4). Above the cards the page MUST show how many visible
  Activities match the chosen filters, over the whole list: "Total: {count}". With an empty list there MUST NOT be a number
  (D17).
- **FR-014**: When Activities are logged, deleted or hidden between two steps, no entry MUST be shown twice, and none MUST be
  left out that was visible to the user the whole time. This also applies when the date of an Activity is changed (009 part
  2): an entry already on the page MUST NOT be added again. The only exception to "none left out": one that moved up to a
  newer date appears when the page is loaded again, like a new one (D10). The page is not updated live. The total number MUST be
  counted when the list loads or a filter changes, and "Show more" MUST NOT change it, so it can differ from the number of cards
  until the page is loaded again (D18).

**Messages**

- **FR-015**: An empty list MUST say with "All" and "All types": "No Activities yet." and "Activities are logged on the page of
  an Account or an Opportunity."; with any other choice: "No Activities match the filters."
- **FR-016**: When the list cannot be loaded, the message MUST be shown. When "Show more" fails, the entries MUST also stay and
  the user MUST be able to try again.

**Use, language, screen sizes**

- **FR-017**: After "Show more" the focus MUST go to the first new entry, as after "Show all" (009 FR-046). When
  nothing more is found, "Show more" MUST go away and the focus MUST go to the last entry of the list (D13). When the user has
  moved to another field while "Show more" was running, the focus MUST stay there (D16). A screen reader MUST be told which
  filters are chosen.
- **FR-018**: All texts MUST exist in English and Japanese (table "New texts", rules in
  [015 contracts/texts.md](../015-japanese/contracts/texts.md)). A switch of the language MUST NOT load again and MUST keep
  the filters, the entries and a message.
- **FR-019**: The page MUST use the cards of the record's page at every width, without a table (D8), and MUST follow 003 FR-038
  at 375, 768 and 1280 px, without scrolling sideways. *(2026-12-30: the cards stand in a grid, at most 3 next to each other:
  D19.)*

**Existing features**

- **FR-020**: The Activities section and its list on the page of an Account or Opportunity (009) MUST NOT change for the user.
  No existing test MUST be deleted or made less strict.

**Login and wrong input**

- **FR-021**: The page and its request MUST require a logged-in active user, with the refusals of 001 (009 FR-041). An unknown
  type, an unknown filter or a wrong place in the list MUST be refused in the standard error format and MUST never give a
  server error (009 FR-044) (D9).

### New texts

Only texts that do not exist in the app yet. All others are used as they are, for example Activities = 活動履歴, All = すべて,
Type = 種類, "No Activities yet." and "Logged by {name}".

| English | Japanese | Where | State |
|---|---|---|---|
| Logged by me | 自分の記録 | Button of the filter | Decided |
| Show more | さらに表示 | Button below the list | Decided |
| All types | すべての種類 | First choice in the list of types | Decided |
| Which Activities | 表示する活動 | Name of the two buttons for a screen reader | Decided |
| Activities are logged on the page of an Account or an Opportunity. | 活動は、会社または商談のページで記録します。 | Hint when there are no Activities | Decided |
| No Activities match the filters. | 条件に一致する活動はありません。 | Message when the filters have no match | Decided |
| Total: {count} | 全{count}件 | Above the cards, only when there are entries | Decided |

### Key Entities

- **Activity** (exists, 009): read only here. It has a type, a date, a text, an optional next action with a due date, a mark
  "Done", the user who logged it, and exactly one Account or Opportunity. This feature adds no field and no new entity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In 100% of the tests with each of the four roles, the page shows exactly the Activities whose Account or
  Opportunity that role may see, with every combination of filters.
- **SC-002**: In 100% of the tests with hidden Activities, neither the entries, the total number, the messages nor "Show more"
  differ from the same page without those Activities.
- **SC-003**: In 100% of the tests where Activities are logged or deleted between two steps of "Show more", there is no double
  and no missing entry (FR-014).
- **SC-004**: From any page, a user reaches the Account or Opportunity of one of the newest Activities with 2 clicks (on a phone
  3, with the menu).
- **SC-005**: With 2,000 visible Activities, the first 50 with the total number, the next 50 and a new filter are each shown in
  under 2 seconds.
- **SC-006**: In the browser check at 375, 768 and 1280 px, in English and in Japanese, the page never scrolls sideways and no
  text is in the wrong language.
- **SC-007**: All tests from before this feature still pass.

## Assumptions

- "All" and "All types" together count as "no filter"; this decides which message an empty list shows. A user without any
  visible Activity who chooses a filter reads "No Activities match the filters."
- Today the date of an Activity never changes after it is logged. 009 part 2 makes this possible; FR-014 already covers it
  (D10).
  *Note (2027-01-01, developer): 009 part 2 does not make this possible; editing an Activity is not built (009 E1).*
- To read the full text of an older entry, the user opens the record and chooses "Show all" there (D11).
- The "← Back" link of a record's page stays as it is. The browser's Back button opens the Activities page again with "All",
  "All types" and the newest 50 (D12).

**Connected effects**

- **010** (demo data): at least one demo user needs more than 50 visible Activities, to show "Show more".
- **014** (automatic entries): its spec decides whether they appear on this page and in the list of types.
- **009 part 2**: My Day is separate and does not use this page. A changed date is covered by FR-014, so 009 part 2 has
  nothing to decide here.
- No new field and no new table. The plan checks whether the list needs an index; expected: no migration.

**Out of scope**: search in the text; filters by date, owner or record; logging or changing on this page; export; live
updates; Activities on Leads or Contacts; My Day (009 part 2); automatic entries (014).

**Dependencies**: 001 (login, menu, layout), 003 (screen sizes), 005 (roles, the one permission check), 009 part 1
(Activities) and 015 (both languages).
