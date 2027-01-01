# Feature Specification: Stage Bar

**Feature Branch**: `012-stage-bar`

**Created**: 2027-01-02

**Status**: Draft

**Input**: User description: "Stage bar: a clickable bar on the Lead page and the Opportunity page that shows the stage and changes
it." (Decisions D1 to D10 given by the developer.)

**Why**: the user sees at one look how far a Lead or a deal is, and moves it on with one click, without opening the edit form.

## Clarifications

### Session 2027-01-02

Decisions of the developer, made before this spec was written:

- **D1**: Our own design in the company look (wine red). No look or wording of another product.
- **D2**: Steps of an Opportunity: New, Discovery, Proposal, Negotiation, Won (5). Steps of a Lead: New, Contacted, Qualified,
  Converted (4). Lost and Not a fit are not steps, but a mark at the end of the bar (the "end mark").
- **D3**: PC and tablet: an own row directly under the name and its buttons, above the AI part and the details. Dots joined by a
  line, the stage name under each dot, a check mark on finished stages, the current stage clearly marked. No extra "next" button.
- **D4**: Phone: the name of the current stage, "Step 3 of 5", small segments, a button "Move to <next stage>" and a list "Other
  stages" for the rest, including the end mark.
- **D5**: A click on another open stage saves at once, without a question, forward and backward, also over several stages, as on the
  board.
- **D6**: Won, Lost, Not a fit and Reopen use the existing actions with their existing questions. "Converted" opens the existing
  Convert page.
- **D7**: The buttons at the top (Edit, Mark as Won, Mark as Lost, Mark as Not a fit, Reopen, Convert, Delete) stay as they are. The
  stage also stays in the details.
- **D8**: Who may not edit the record sees the bar but cannot click anything. "Converted" needs the right to convert. There is no new
  right.
- **D9**: During the 5-second wait of a delete, and while another action runs, the bar is locked like the other buttons.
- **D10**: English and Japanese are built together. Stage names use the existing translations.

Answers of the developer in `/speckit-clarify`:

- **D11** (FR-016): After a click that saves at once, a screen reader also hears the new stage, in one sentence that is not visible on
  the screen.
- **D12** (FR-019): On a phone "Other stages" is closed at first, and a button opens it, like "Move to…" on the board.
- **D13** (FR-005): The coloured end mark for Lost and Not a fit is dark grey with the sign ✕. Not wine red, not burnt orange.
- **D14**: The five Japanese texts in "New texts" are approved as they are.

Decision of the developer in the plan review (2027-01-02):

- **D15** (FR-004): From 1024 px the row of dots stands in a thin grey frame with rounded corners. From 768 to 1023 px it has no frame, because the
  names need the width.

## User Scenarios & Testing *(mandatory)*

**Example for all stories.** All names are invented. Ken is a Sales Rep, Sato is the CEO (may see everything, may edit nothing).

| Record of Ken | Kind | Stage |
|---|---|---|
| Warehouse system | Opportunity, ¥1,200,000 | Proposal |
| Delivery app | Opportunity, no amount | Negotiation |
| Aiko Tanaka | Lead | Contacted |

**What the bar shows and what can be clicked**, for a user with the right to edit:

| State of the record | Finished (check mark) | Current | End mark | Can be clicked |
|---|---|---|---|---|
| Opportunity, open | all steps before the current one | its stage | empty | every other step, and Lost |
| Opportunity, Won | all five | Won | empty | the four open stages (Reopen) |
| Opportunity, Lost | none, all dots are empty | the end mark | Lost, coloured | the four open stages (Reopen) |
| Lead, open | all steps before the current one | its stage | empty | every other step, and Not a fit |
| Lead, Not a fit | none, all dots are empty | the end mark | Not a fit, coloured | the three open stages (Reopen) |
| Lead, Converted | all four | Converted | empty | nothing |

### User Story 1 - Opportunity bar (Priority: P1)

Ken opens a deal and sees at once how far it is. After a good call he clicks the next stage, and it is saved.

**Why this priority**: deals change their stage most often, and today this needs the board or the edit form.

**Independent Test**: on a PC, move one Opportunity through all stages with the bar only, then reopen it.

**Acceptance Scenarios**:

1. **Given** "Warehouse system" in Proposal, **When** Ken opens its page, **Then** the bar is under the name and its buttons, New and
   Discovery have a check mark, Proposal is marked as current, Negotiation and Won are empty, and Lost is the empty end mark.
2. **Given** the same page, **When** he clicks Negotiation, **Then** it is saved without a question, and the bar, the stage and the
   probability in the details show it. Nothing else of the Opportunity changes, except "Last changed".
3. **Given** an open Opportunity, **When** he clicks a stage further back or several stages ahead, **Then** it is saved in the same way.
4. **Given** an open Opportunity with an amount, **When** he clicks Won, **Then** he gets the existing question; **When** he confirms,
   **Then** all five steps are finished and the end mark is empty; **When** he cancels, **Then** nothing changes.
5. **Given** "Delivery app" without an amount, **When** he clicks Won and confirms, **Then** the existing message "Enter an amount before
   marking this Opportunity as Won." is at the top, and the bar still shows Negotiation.
6. **Given** an open Opportunity, **When** he clicks Lost, **Then** the existing question for the lost reason opens; **When** he confirms,
   **Then** all dots are empty and only Lost is coloured.
7. **Given** a Won or Lost Opportunity, **When** he clicks Proposal, **Then** the existing Reopen question opens with Proposal already
   chosen and its warning; **When** he confirms, **Then** the bar shows Proposal as current.
8. **Given** a Won Opportunity, **When** he looks at Lost, **Then** it cannot be clicked; the same for Won on a Lost one.
9. **Given** Sato opens an Opportunity, **When** he looks at the bar, **Then** he sees the same stages, and nothing in it can be clicked.
10. **Given** someone else has just marked the Opportunity as Lost, **When** Ken clicks Negotiation on his old page, **Then** the existing
    message is at the top, nothing is saved, and after the new load the bar shows Lost.

---

### User Story 2 - Lead bar (Priority: P1)

Ken sees how far a Lead is and moves it on without the edit form. From the last step he comes to the Convert page.

**Why this priority**: until now the open stage of a Lead can be changed only in the edit form, so here the bar saves the most work.

**Independent Test**: on a PC, move one Lead to Qualified with the bar, mark it as Not a fit, reopen it and open the Convert page.

**Acceptance Scenarios**:

1. **Given** the Lead "Aiko Tanaka" in Contacted, **When** Ken clicks Qualified, **Then** it is saved without a question, and nothing else
   of the Lead changes, except "Last changed"; **When** he clicks New, **Then** it goes back in the same way.
2. **Given** an open Lead, **When** he clicks Converted, **Then** the existing Convert page opens and nothing is saved yet; **When** he
   cancels there, **Then** the Lead has its old stage.
3. **Given** an open Lead, **When** he clicks Not a fit, **Then** the existing question for the reason opens; **When** he confirms,
   **Then** all dots are empty and only Not a fit is coloured.
4. **Given** a Not a fit Lead, **When** he clicks Contacted, **Then** the existing Reopen question opens with Contacted already chosen and
   its warning; Converted cannot be clicked. **When** he opens Reopen with the button at the top, **Then** no stage is chosen, as today.
5. **Given** a converted Lead, **When** he opens its page, **Then** all four steps are finished and nothing can be clicked.
6. **Given** someone else has just converted the Lead, **When** he clicks Qualified on his old page, **Then** the existing message is at the
   top, nothing is saved, and after the new load the bar shows Converted.

---

### User Story 3 - The bar on a phone (Priority: P2)

On a phone five names do not fit in one row. Ken sees the current stage in words and has one large button for the next step.

**Why this priority**: the rules are the same as in the other stories; only the form is different.

**Independent Test**: at 375 px, do the steps of User Stories 1 and 2 with the button and the list.

**Acceptance Scenarios**:

1. **Given** "Warehouse system" in Proposal on a phone, **When** Ken opens its page, **Then** he sees "Proposal", "Step 3 of 5", five small
   segments with three filled, the button "Move to Negotiation" and "Other stages".
2. **Given** the same page, **When** he presses "Move to Negotiation", **Then** it is saved at once, and the button says "Move to Won".
   **When** he presses this one, **Then** the existing question for Won comes first.
3. **Given** the same page in Proposal, **When** he opens "Other stages", **Then** it has New, Discovery, Won and Lost, and each does the same
   as a click in the bar on a PC.
4. **Given** a Lost Opportunity or a Not a fit Lead, **When** he opens its page, **Then** he sees the name of the end mark, no "Step … of …",
   only empty segments and no "Move to" button; "Other stages" has the open stages, which open the Reopen question.
5. **Given** a Won Opportunity, **When** he opens its page, **Then** he sees "Won", "Step 5 of 5" and no "Move to" button; "Other stages"
   has the four open stages.
6. **Given** a converted Lead, or a user who may not edit, **When** the page is opened, **Then** there is no button and no list, only the
   stage, the step (if there is one) and the segments.
7. **Given** "Move to Negotiation", **When** he taps it twice quickly, **Then** the deal moves only one stage.

### Edge Cases

- **A click on the current stage**: nothing happens; it is not a button.
- **Two users move the same open record**: the later move wins, as on the board and in the edit form.
- **Lost connection or server error** on a click that saves at once: the message is at the top, and the bar shows the old stage. In a
  question, the question stays open, as today.
- **The record was deleted by someone else**: the existing not-found page.
- **Click on a stage during the wait of a delete**: not possible, the bar is locked (D9). After "Undo" it works again.
- **The list of stages cannot be loaded**: the rest of the page works as today, with the stage in the details, but without the bar.
- **The window changes between PC and phone size while a question is open**: the question stays open with everything typed. If the clicked
  element is then gone, Cancel puts the focus on the page heading.
- **Language switch**: the bar follows at once; nothing is saved or loaded again.

## Requirements *(mandatory)*

### Functional Requirements

**What the bar shows**

- **FR-001**: The pages of an Opportunity and of a Lead MUST show the bar for everyone who may see the record, with the steps and the end
  mark of D2, in this order.
- **FR-002**: The bar MUST always show the state by the table in "What the bar shows and what can be clicked".
- **FR-003**: On a Lost or Not a fit record the app MUST NOT show or guess an earlier stage, because it is not stored.
- **FR-004**: On PC and tablet (from 768 px) the bar MUST be as in D3 and D15: an own row directly under the name, its buttons and, during a delete,
  the line with "Undo"; above the AI part (Opportunity) and the details. All stage names MUST fit at 768 and 1280 px in both languages,
  without scrolling to the side, also when the page area is only about 975 px wide.
- **FR-005**: Finished, current, empty and end mark MUST be different in form or text, never only in colour. The colours MUST follow the
  company style: wine red for the progress; burnt orange MUST NOT be used. The coloured end mark is dark grey with the sign ✕ (D13).

**What a click does**

- **FR-006**: Only what the last column of the table names MUST be clickable, and only for a user with the right. Lost on a Won Opportunity,
  Won on a Lost one, and everything on a converted Lead MUST NOT be clickable.
- **FR-007**: On an open record, a click on another open stage MUST save this stage at once, without a question, in both directions and over
  several stages. It MUST change only the stage and what follows from it (the probability, "Last changed").
- **FR-008**: Won, Lost and Not a fit on an open record MUST start the existing actions with their existing questions, rules and messages
  (003 FR-016, FR-017; 004 FR-008). Converted on an open Lead MUST open the existing Convert page (004 FR-011).
- **FR-009**: On a Won, Lost or Not a fit record, a click on an open stage MUST open the existing Reopen question with this stage already
  chosen and its warning shown. The user can still choose another stage there. Nothing MUST be saved before they confirm.
- **FR-010**: The button Reopen at the top MUST open the question without a chosen stage, as today. All buttons at the top and the stage in
  the details MUST stay as they are (D7).
- **FR-011**: One double click or double tap MUST NOT change the stage twice. *(2027-01-02, developer, after the code review:)* so the bar MUST ignore a
  click or tap for half a second after every change of the record's stage, also after a question; and the confirm button of the questions for Lost, Not a
  fit and Reopen, also on the board, MUST ignore a click or tap in the first half second after the question opened. The keyboard always works.

**Rights and locking**

- **FR-012**: The bar MUST use the existing rights of the record: the right to edit for everything, and for Converted the right to convert.
  Without the right, a stage MUST be shown as text, not as a button. The server MUST check again, as today.
- **FR-013**: The bar MUST be locked during the 5-second wait of a delete and while any action of the page runs, including the new load after
  a refusal. While an action of the bar runs, the buttons at the top MUST be locked too.

**Messages, focus and screen reader**

- **FR-014**: A click in the bar MUST clear the last message of the page. A refusal or failure MUST be shown in the existing message area at
  the top, and the page MUST load the record again in the same cases as today. The bar MUST then show the true stage, and it MUST NOT show
  a new stage before it is saved.
- **FR-015**: After a success, a refusal or a failure the focus MUST follow the existing rule of the two pages (the page heading). Cancel in a
  question MUST put the focus back on the element that was clicked; on a phone the list MUST therefore stay open behind the question.
- **FR-016**: Each clickable stage MUST be a real button that works with the keyboard; for Converted it may be a link, because it opens a page.
  A screen reader MUST hear that this is the stage, which one is current and which are finished. After a click that saves at once, it MUST also
  hear the new stage, in one sentence that is not visible on the screen (D11).

**Phone**

- **FR-017**: On a phone (up to 767 px) the bar MUST have the form of D4 instead of the row of dots, with the same rules for clicks, rights and
  locking. "Step … of …" MUST count the steps of D2 and MUST NOT be shown for Lost and Not a fit. The segments up to and including the
  current step MUST be filled; for Lost and Not a fit all are empty.
- **FR-018**: "Move to <next stage>" MUST be shown only on an open record, for a user who may use that step. For the last step it MUST do
  the same as a click on Won or Converted (FR-008).
- **FR-019**: "Other stages" MUST have everything else that can be clicked, in the order of D2 with the end mark last, and MUST NOT repeat the
  stage of the "Move to" button. It is closed at first and opens with a button; Escape closes it (D12). If nothing is left for it, it MUST
  NOT be shown.
- **FR-020**: At 375 px everything MUST be readable and usable without scrolling to the side, in both languages.

**Languages**

- **FR-021**: All texts MUST be there in English and Japanese, by the rules of 015 (`contracts/texts.md`). Stored values stay English.

### New texts

Existing texts are used as they are: all stage names, "Stage" = フェーズ (the name of the bar for a screen reader), and all questions, warnings and
messages.

| English | Japanese | Where | State |
|---|---|---|---|
| Step {step} of {count} | ステップ {step}／{count} | Phone | Approved |
| Move to {stage} | 「{stage}」に変更 | Button on the phone | Approved |
| Other stages | その他のフェーズ | List on the phone | Approved |
| {stage}, finished | {stage}、通過済み | Only for a screen reader, at a finished stage | Approved |
| Stage changed to {stage}. | フェーズを「{stage}」に変更しました。 | Only for a screen reader, after a saved click (D11) | Approved |

The longest Japanese names are ヒアリング (Opportunity) and 連絡済み / 変換済み (Lead).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can change the open stage of a Lead or an Opportunity from its page with one click, in under 5 seconds.
- **SC-002**: A user can say within 3 seconds after the page is open which stage the record has and how many steps are left.
- **SC-003**: For every row of the table "What the bar shows and what can be clicked", the bar shows and offers exactly that; for a user who may
  not edit, it offers nothing.
- **SC-004**: Every change of stage in the bar can be made with the keyboard alone.
- **SC-005**: All names can be read at 375, 768 and 1280 px in both languages, without scrolling to the side.
- **SC-006**: Everything from before still works: all older tests pass unchanged.

## Tests and checks

- **Frontend (`npm test`)**, a few tests for the logic of the bar: finished, current and end mark for each state of the table; what can be
  clicked for each state and right (edit, convert, none, locked); the next stage and the step number.
- **pytest**: one new rule, that a Lead edit with only the opened stage and the new stage changes the stage and no other field. The existing test
  checks only the stage. Moving an Opportunity already has this test.
- **Old tests**: none becomes less strict and none is deleted. If one must change: stop and ask the developer.
- **Browser check of the developer**, 5 steps:
  1. PC, Opportunity: one stage forward, two back, then Won without an amount (message), then Lost, then reopen with a click on Proposal.
     A second one with an amount: Won and Cancel (nothing changes); Won and confirm (all five finished, Lost cannot be clicked); Proposal
     and confirm.
  2. PC, Lead: Qualified; Not a fit and Cancel (the focus is back on Not a fit); Not a fit; Reopen at the top: no stage is chosen, and after
     Cancel the focus is back on this button; reopen with a click on Contacted; Converted opens the Convert page.
  3. As the CEO: an open Opportunity and a converted Lead; nothing in the bar can be clicked. The same converted Lead as Ken,
     its owner: nothing in the bar can be clicked. As Ken, press Delete on a Lead (a Sales Rep
     may not delete an Opportunity): the bar is locked until "Undo".
  4. Two browsers: mark the deal as Lost in one and click Negotiation in the other: message at the top, and the bar shows Lost.
  5. Japanese at 375, 768 and 1280 px: all names fit. On the phone size use "Move to …" and "Other stages", once only with the keyboard. Tap
     "Move to Negotiation" twice quickly: the deal moves only one stage.
- One full suite before the merge. No measuring series and no rare timing cases.

## Assumptions

- No server change is needed. The Opportunity can already be moved, marked as Won or Lost and reopened, and a Lead edit accepts a stage alone.
  If the plan finds otherwise: stop and tell the developer.
- Only the Reopen question of the Lead needs a small addition: it cannot start with a chosen stage today. The one of the Opportunity can.
- In today's roles, whoever may edit a Lead may also convert it. The own rule for Converted (D8) matters only if this changes later.
- Double tap (FR-011): on a phone "Move to Negotiation" becomes "Move to Won" at the same place, and the local server answers in a few
  milliseconds. So locking the bar only while the request runs is not enough. The bar ignores the second click of a double click, and for
  half a second after the stage changed it ignores every other click or tap (research §4). This holds for everything that can be clicked in the
  bar, also the link "Converted": a fast double tap on "Move to Qualified" never opens the Convert page, and one on "Move to Negotiation"
  never opens the question for Won. The keyboard always works. No timer and no special test for rare timing.
- Accepted *(2027-01-02, developer, code review)*: after a tap in "Other stages" the list closes, and the second tap of a double tap can hit
  something below the bar. The stage changes only once.
- The order of the stages comes from the same place as today; the bar adds no list that an administrator could change.
- Accepted: the quiet panel loads only on a page change, so after a click in the bar it can still name a deal that is no longer quiet.
- `/speckit-checklist` is optional, because this is a small feature; `plan.md` records the choice.

**Out of scope**: a log of stage changes (014), the time spent in a stage, the bar on lists, the board, My Day or the edit forms, changing the
stages themselves, undo of a stage change (click the old stage again).

**Connected effects**

- **003**: the Opportunity's page gets a second way to move between open stages; until now this was the board and the edit form. The rules of
  Won, Lost and Reopen do not change. The board does not change.
- **004**: the open stage of a Lead can be changed outside the edit form, and its Reopen question can start with a chosen stage. The Convert page
  does not change.
- **005**: no new right and no change of the table "Who can do what". The bar follows 005 FR-026: without the right there is no button.
- **007**: no change of its rules. A move changes the expected revenue of a deal "By stage", and a reopen from the bar sets the Forecast
  back to "By stage", as the button does.
- **008**: nothing changes. A summary that is already on the page stays there and can still describe the old stage, as after "Mark as Won" today.
- **009**: My Day and the quiet panel do not change. A move in the bar is a real change, so the deal is no longer quiet (009 FR-026).
- **015**: five new texts, no new fixed list.

**Dated notes in older specs** (written in the build, not now)

- **004** `spec.md`: at the stage table ("chosen in the edit form" for New, Contacted and Qualified), at FR-005 (the bar also changes the open
  stage) and at FR-009 (reopening can start from a stage of the bar).
- **003** `spec.md`: it does not say that only the edit form changes the stage, but its page names only Won, Lost and Reopen. So a note at FR-003
  (the bar also changes the open stage), FR-018 (reopening can start from a stage of the bar) and FR-019 (the rule for a board move to an open
  stage also holds for the bar).

**Dependencies**: 003 and 004 (stages and actions), 005 (rights), 015 (both languages).
