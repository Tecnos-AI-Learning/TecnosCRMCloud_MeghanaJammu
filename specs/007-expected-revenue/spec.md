# Feature Specification: Expected Revenue

**Feature Branch**: `007-expected-revenue`

**Created**: 2027-01-01

**Status**: Draft

**Input**: User description: "Expected revenue: a Forecast field on the Opportunity and one chart on Home." (Decisions D1 to D16
given by the developer on 2027-01-01.)

**Why**: a manager needs to see early how much money will probably come in each month, while there is still time to act. The chart
shows it at one look, and each role sees another sum, because everyone sees only the money of the Opportunities they may see.

## Clarifications

### Session 2027-01-01

Decisions of the developer, made before this spec was written:

- **D1**: An Opportunity has the field **Forecast** with three choices. "By stage" (default) counts the amount x the probability of
  the stage, "Commit" counts 100% of the amount, "Not counted" counts 0. There is no "Best Case".
- **D2**: One chart on Home: expected revenue by month. No other chart, no dashboard.
- **D3**: Everyone sees only the money of the Opportunities they may see (the central permission check).
- **D4**: English and Japanese are built together.
- **D5**: Bars for this month and the next five. "This month" is counted in Japan time.
- **D6**: A bar has up to three parts: Won, Commit, By stage. Its total stands at the bar as a number.
- **D7**: An open deal counts in the month of its expected close date. A Won deal counts 100% of its amount in the month of its
  closed date, whatever its Forecast is. A Lost deal counts 0.
- **D8**: An open deal with an expected close date before today counts only in an own bar "Overdue", also when the date is in this
  month.
- **D9**: Open deals after the last month are not in the bars. One line says how many there are.
- **D10**: One line says how many open Opportunities have no amount. "Not counted" deals are in no bar and in neither line.
- **D11**: Reopening a closed deal sets Forecast back to "By stage". Marking as Won or Lost does not change the stored value.
- **D12**: Forecast is on the form (new and edit) and on the Opportunity's page. For a closed deal it is not shown and cannot be
  changed, because it has no effect.
- **D13**: A new Opportunity from "Convert" gets "By stage", and so do all existing Opportunities.
- **D14**: Whoever may edit the Opportunity may change its Forecast. There is no new right.
- **D15**: The AI summary (008) does not read the Forecast.
- **D16**: Forecast is not on the board cards, not in the lists, and has no filter. The totals of the board stay the full amount.

Answers of the developer in `/speckit-clarify`:

- **D17**: Three old test files may change, only as listed in "Tests and checks". No check gets weaker. Any other old test that would
  have to change: stop and ask.
- **D18**: An open deal after the last month that also has no amount is counted in both lines, so each line is true by itself.
- **D19**: The bar "Overdue" is not shown when it is ¥0. The six months are always shown.
- **D20**: The form has one short hint under the field Forecast, with the text in "New texts".
- **D21**: A valid Forecast sent for a closed deal by a direct request is ignored, and the rest is saved.

## User Scenarios & Testing *(mandatory)*

**Example for all stories.** Today is January 15, 2027, so the bars are January to June. All names are invented. Ken and Rin are
Sales Reps in the team of Mari (Sales Manager), Taro is in another team, Sato is the CEO.

| Deal | Owner | Stage | Amount | Date | Forecast | Counts |
|---|---|---|---|---|---|---|
| A | Ken | Proposal (50%) | ¥1,000,000 | expected Jan 29 | By stage | ¥500,000 in January, part By stage |
| B | Ken | Negotiation (75%) | ¥2,000,000 | expected Jan 20 | Commit | ¥2,000,000 in January, part Commit |
| C | Ken | Won | ¥800,000 | expected Mar 31, closed Jan 8 | By stage | ¥800,000 in January, part Won |
| D | Ken | Discovery (25%) | ¥600,000 | expected Jan 10 | By stage | ¥150,000 in Overdue |
| E | Ken | Proposal (50%) | ¥5,000,000 | expected Feb 10 | Not counted | nothing |
| F | Ken | New (10%) | ¥400,000 | expected Jul 1 | By stage | in the line "after June" |
| G | Ken | New (10%) | none | expected Mar 5 | By stage | in the line "without an amount" |
| H | Rin | Discovery (25%) | ¥1,000,000 | expected Feb 12 | Commit | ¥1,000,000 in February, part Commit |
| I | Taro | Proposal (50%) | ¥3,000,000 | expected Feb 20 | By stage | ¥1,500,000 in February, part By stage |

### User Story 1 - Choose how a deal counts (Priority: P1)

A Sales Rep knows more about a deal than its stage says. In the field Forecast they say that a deal is sure ("Commit") or that it
should not be counted ("Not counted"). If they do nothing, the stage decides.

**Why this priority**: the chart needs this value. Alone it is already useful, because the others can read it on the deal's page.

**Independent Test**: create and edit an Opportunity with each choice and read it on its page.

**Acceptance Scenarios**:

1. **Given** Ken opens "New Opportunity", **When** he looks at Forecast, **Then** "By stage" is chosen; **When** he chooses "Commit"
   and saves, **Then** the Opportunity's page shows Forecast "Commit".
2. **Given** an open Opportunity of Ken, **When** he changes only its Forecast and saves, **Then** the new choice is on its page and
   nothing else has changed.
3. **Given** a request without a Forecast, **When** an Opportunity is created, **Then** it gets "By stage"; **When** one is edited,
   **Then** its Forecast stays as it is.
4. **Given** a Forecast that is not one of the three choices, **When** it is sent, **Then** the save is refused with "Choose a Forecast
   from the list." and nothing changes.
5. **Given** an open deal with "Commit", **When** it is marked as Won or Lost, **Then** its page and its edit form no longer show
   Forecast; **When** it is reopened, **Then** Forecast is "By stage".
6. **Given** an edit form that was opened while the deal was open, **When** someone else marks it as Won and Ken then saves, **Then** he
   gets the existing message that the Opportunity is already closed, and nothing is saved.
7. **Given** a Lead, **When** it is converted with a new Opportunity, **Then** that Opportunity has "By stage".
8. **Given** an Opportunity that existed before this feature, **When** it is opened, **Then** its Forecast is "By stage".
9. **Given** Sato (CEO, may see but not edit), **When** he opens an open deal, **Then** he can read its Forecast; a direct request to
   change it is refused, as every edit of a CEO is today.
10. **Given** a closed deal of Ken, **When** a direct request sends "Commit" and a new name, **Then** the name is saved and the stored
    Forecast stays as it is; **When** the Forecast sent is not one of the three choices, **Then** the save is refused as in scenario 4.

---

### User Story 2 - See the expected revenue by month (Priority: P1)

On Home, under the welcome, the user sees one chart: a bar for each of the six months, and in front of them "Overdue" when there
is money in overdue deals.

**Why this priority**: this is the goal of the feature.

**Independent Test**: create the deals of the example for one user and compare each bar with the table.

**Acceptance Scenarios**:

1. **Given** Ken's deals A to G, **When** he opens Home, **Then** January shows ¥3,300,000 with the parts Won ¥800,000, Commit
   ¥2,000,000 and By stage ¥500,000; Overdue shows ¥150,000; February to June show ¥0.
2. **Given** the same deals, **When** he reads the lines at the chart, **Then** they say that 1 open Opportunity is expected to close
   after June 2027 and that 1 open Opportunity has no amount. Deal E is in no bar and in no line.
3. **Given** an open deal expected to close today, **When** Home is opened, **Then** it counts in this month, not in Overdue; one
   expected yesterday counts only in Overdue.
4. **Given** a deal expected on the last day of the sixth month and one on the day after, **When** Home is opened, **Then** the first is
   in the last bar and the second is only in the line.
5. **Given** a deal that was closed as Won last month, or a Lost deal, **When** Home is opened, **Then** it is in no bar and in no line.
6. **Given** a user without any expected revenue in the bars, **When** they open Home, **Then** they see "There is no expected revenue
   to show yet." instead of empty bars. A line with a number above 0 is still shown.
7. **Given** the chart cannot be loaded, **When** Home is opened, **Then** the welcome is there, with a message and "Try again" in the
   place of the chart; **When** the user presses it and it works, **Then** the chart appears.
8. **Given** the app is in Japanese, **When** Home is opened, **Then** all texts of the chart and the names of the months are Japanese.
9. **Given** a phone (375 px), **When** Home is opened, **Then** every bar, its parts and its numbers can be read without scrolling to
   the side.

---

### User Story 3 - Each role sees its own sum (Priority: P2)

The same chart shows every person the money of the deals they may see: a Sales Rep their own, a Sales Manager their own and their
team's, the CEO and the Administrator all.

**Why this priority**: nobody may learn from a sum what they may not see in a list. It is also the best point of the presentation.

**Independent Test**: log in with each role and compare February.

**Acceptance Scenarios**:

1. **Given** the deals of the example, **When** Ken, Mari, and Sato or the Administrator open Home, **Then** February shows ¥0 for Ken,
   ¥1,000,000 for Mari, and ¥2,500,000 for Sato and the Administrator.
2. **Given** Taro has a deal without an amount and one after June, **When** Ken opens Home, **Then** they are not counted in his two
   lines, and nothing says that there are Opportunities he may not see.
3. **Given** the owner of a deal is changed from Rin to Taro, **When** Mari opens Home again, **Then** the deal is no longer in her bars.

### Edge Cases

- **Amount ¥0**: it is an amount. The deal adds ¥0 and is not in the line "without an amount".
- **An overdue deal without an amount**: it is in no bar, only in the line "without an amount".
- **One open deal after the last month and without an amount**: it is counted in both lines (D18).
- **Month change**: at midnight in Japan time on the first day of a month, the next opening of Home starts with the new month. A
  page that stays open does not change by itself.
- **Around the new year**: the six months can be in two years, so each month is shown with its year.
- **Amount of a Won deal is corrected later**: the bar follows the new amount; the month stays the month of the closed date.
- **Very large amounts**: the full number is shown and does not run out of the card, also on a phone.

## Requirements *(mandatory)*

### Functional Requirements

**The field Forecast**

- **FR-001**: Every Opportunity MUST have a Forecast: "By stage", "Commit" or "Not counted", in this order. The default MUST be "By
  stage", also for all existing Opportunities, for a new one from "Convert" and when a new one is sent without it.
- **FR-002**: The form for a new Opportunity and the edit form of an open one MUST have the field, with a one-line hint that explains
  the three choices (D20). The page of an open Opportunity MUST show it.
- **FR-003**: An unknown or empty Forecast MUST be refused with "Choose a Forecast from the list.", for an open and for a closed
  Opportunity. An edit without a Forecast MUST leave it as it is, and the edit form MUST send it only when the user changed it, as with
  the stage.
- **FR-004**: For a closed Opportunity the page and the edit form MUST NOT show the Forecast, and it MUST NOT be changeable. A valid one
  sent in a direct request MUST be ignored, and the rest MUST be saved (D21). Marking as Won or Lost MUST keep the stored value;
  reopening MUST set it to "By stage".
- **FR-005**: Whoever may edit the Opportunity MUST be able to change its Forecast. There MUST be no new right.

**The calculation**

- **FR-006**: An Opportunity MUST count like this:

  | Opportunity | Counts | Part |
  |---|---|---|
  | Won | 100% of the amount, whatever its Forecast is | Won |
  | Lost | nothing | - |
  | Open, "Commit" | 100% of the amount | Commit |
  | Open, "By stage" | amount x probability of its stage now (003 FR-007) | By stage |
  | Open, "Not counted" | nothing | - |

- **FR-007**: The money of one deal MUST be rounded to whole yen before anything is added up; half a yen is rounded up (¥5 at 50% =
  ¥3). A part MUST be the sum of its rounded deals, and a bar's total the sum of its parts, so the numbers always add up.
- **FR-008**: The chart MUST have one bar for this month and each of the next five, in this order, also when a bar is ¥0. The bar
  "Overdue" MUST stand before them and MUST be shown only when it is above ¥0 (D19). "Today" and "this month" MUST be counted in Japan
  time.
- **FR-009**: An open deal MUST count in the month of its expected close date, except an overdue one (003 FR-012), which MUST count only
  in "Overdue". A Won deal MUST count in the month of its closed date; when that is before this month, it is in no bar.
- **FR-010**: The full amount MUST stay the number everywhere else: on the board, in the lists, in filters and in sorting.

**The two lines**

- **FR-011**: One line MUST say how many open Opportunities are expected to close after the last month, with or without an
  amount (D18).
- **FR-012**: One line MUST say how many open Opportunities have no amount, whatever their date is.
- **FR-013**: "Not counted", Won and Lost deals MUST be in neither line. A line with the number 0 MUST NOT be shown.

**The chart on Home**

- **FR-014**: Home MUST show the chart under the welcome (001 FR-019). It MUST be loaded each time Home is opened. While it loads and
  when it cannot be loaded, the welcome MUST stay; a failure MUST show a message and "Try again".
- **FR-015**: Every bar MUST show its name, its total and the amount of each part above ¥0 as readable text. The parts MUST NOT differ
  only by color, and there MUST be a key that explains them. A screen reader MUST be able to read every number with its month and part.
- **FR-016**: When all bars are ¥0, "There is no expected revenue to show yet." MUST stand in the place of the bars. The lines of FR-011
  and FR-012 follow their own rule.
- **FR-017**: The chart MUST be readable at 375, 768 and 1280 px without scrolling to the side. The colors MUST follow the company style:
  amber only for lines and marks; burnt orange only for errors, Delete and "Overdue", so not for the parts of a bar.
- **FR-018**: The chart is read only. Its bars and lines MUST NOT be links.

**Rights and languages**

- **FR-019**: Bars, totals and both lines MUST count only Opportunities the user may see (005 FR-014, FR-016), decided by the central
  permission check. Nothing MUST say that there are others. The chart MUST need a logged-in user.
- **FR-020**: All texts MUST be there in English and Japanese. The stored values MUST stay English and are a new fixed list. The names of
  the months MUST follow the language, also after a switch.
- **FR-021**: The AI assistant (008) MUST NOT read the Forecast, and the board cards and lists MUST NOT carry it.

### New texts

Existing texts are used as they are: "Overdue" = 期限切れ, "Won" = 受注 (the stage), "Try again" = 再試行. The developer reads the proposed
texts before the browser check.

| English | Japanese | Where | State |
|---|---|---|---|
| Forecast | 見込み区分 | Field on the form and the page | Decided (2027-01-01) |
| By stage | フェーズどおり | Choice, part of a bar | Decided (2027-01-01) |
| Commit | 確実 | Choice, part of a bar | Decided (2027-01-01) |
| Not counted | 対象外 | Choice | Decided (2027-01-01) |
| By stage: amount x probability. Commit: the full amount. Not counted: nothing. | フェーズどおり：金額×確度、確実：金額の全額、対象外：計上しません。 | Hint under the field (D20) | Decided (2027-01-01) |
| Choose a Forecast from the list. | 一覧から見込み区分を選択してください。 | Message at the field | Decided (2027-01-01) |
| Expected revenue | 売上見込み | Heading of the chart | Decided (2027-01-01) |
| Open Opportunities expected to close after {month}: {count} | {month}より後に完了予定の対応中の商談：{count}件 | Line (FR-011) | Decided (2027-01-01) |
| Open Opportunities without an amount: {count} | 金額が未入力の対応中の商談：{count}件 | Line (FR-012) | Decided (2027-01-01) |
| There is no expected revenue to show yet. | 表示できる売上見込みはまだありません。 | Instead of empty bars | Decided (2027-01-01) |
| The expected revenue could not be loaded. | 売上見込みを読み込めませんでした。 | Message with "Try again" | Decided (2027-01-01) |

A month is shown as "Jan 2027" and 2027年1月.

### Key Entities

- **Opportunity** (003): gets one new value, its Forecast. Nothing else about it changes.
- **Expected revenue**: is worked out each time and never stored. It has the bars (Overdue and six months), each with the parts Won,
  Commit and By stage and a total, and the two numbers of FR-011 and FR-012.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For the deals of the example, every bar, part and line has exactly the expected number, for each of the four roles.
- **SC-002**: In every bar the parts add up to the total exactly, to the yen.
- **SC-003**: A user can say from Home, without opening another page, how much money is expected this month and how much of it is
  already Won.
- **SC-004**: A user can set the Forecast of a deal in one form, in under 15 seconds.
- **SC-005**: With the demo data, the chart is there in under 2 seconds after Home is opened.
  *Note (2027-01-01, 010): met, checked by hand (010, TC-06).*
- **SC-006**: Everything from before still works: the older tests pass, with only the allowed changes ("Tests and checks").

## Tests and checks

- **pytest**: the calculation of FR-006 and FR-007; the borders (yesterday, today, first and last day of the months, the change of
  the year, Japan time); the two lines; the four roles; the field on create, edit, close, reopen and Convert.
- **Old tests** (D17), all in `backend/tests/`. Allowed are exactly these changes; any other one: stop and ask.
  - `test_opportunities.py`: "forecast" in `OUT_KEYS`.
  - `test_access_rules.py`: one line for the new endpoint in `PROTECTED_ENDPOINTS`.
  - `test_texts.py`: one line for the new fixed list in `LISTS`, and the number of words in `test_the_code_was_really_read` from 47 to
    50, because the list has three words.
- **Browser check of the developer**, about 5 steps:
  1. Create a deal with "Commit" for this month: its page shows Forecast, and Home shows the full amount in this month.
  2. Change it to "By stage", then to "Not counted": the bar follows.
  3. Mark it as Won: Forecast is gone from its page, and the bar shows the part Won. Reopen it: Forecast is "By stage".
  4. Log in as a Sales Rep and as the CEO: the sums are different.
  5. Switch to Japanese and look at Home at 375 px. Stop the backend, go to another page and back to Home with the menu (not F5:
     without the backend a refresh shows only the message of 001): welcome, message and "Try again". Start the backend and press it:
     the chart is there.
- No measuring series and no rare timing cases.

## Assumptions

- The app has only yen (003 FR-010), so all amounts can be added up.
- The expected close date is always there (003 FR-011), so every open deal has a month. A Won deal always has an amount and a closed
  date (003 FR-013, FR-016).
- The chart shows the state of now. There is no history and no comparison with a goal.
- Which user a deal belongs to is not shown in the chart.
- `/speckit-checklist` is optional, because this is a small feature; `plan.md` records the choice.

**Out of scope**: "Best Case"; other charts, a dashboard or reports; goals (quotas); choosing other months, a team or a person; a
filter or a column for Forecast; links from the chart; predictions with data science; other currencies.

**Connected effects**

- **003**: gets a dated note when 007 is built, because forecasting and charts are out of scope there; also at FR-001 and FR-003 (the
  new field) and FR-018 (reopening sets the Forecast back).
- **001**: FR-019 gets a dated note when 007 is built (Home also has the chart).
- **004**: Convert gives "By stage"; its page and rules do not change.
- **008**: its data for the AI and the tests of it stay unchanged (D15).
- **009 part 2**: My Day stands above the chart. Until then the switch for My Day stays off.
- **010** (demo data): it needs at least one deal with each Forecast choice, an open one without an amount, an overdue one, a Won one
  of this month and one after the last month.
- **011**: its filters, sorting and totals keep the full amount; the chart cannot open a filtered list.
- **014**: decides if a change of the Forecast is logged.
- **015**: the new fixed list is added to the table in its `contracts/texts.md`, which now names only two of the three choices.

**Dependencies**: 003 (stages, amount, dates), 005 (roles, the one permission check), 015 (both languages).

## Notes for the plan

Technical points found by the developer in the code. They are no requirements.

- The board test compares a card exactly, so the field goes only into the answer for one Opportunity (`OpportunityOut`), not into
  `OpportunitySummary`.
- The table needs migration 0008. The next free endpoint is 60. The chart is counted on the server and comes in one request.
- An edit form that is older than a close already gets 409; nothing new is needed.
- No new package: our own simple bars. Proposal: horizontal, because they also fit at 375 px.
- "Today" comes from `clock.today_jst`; the rights come from `permissions.require` and `permissions.visible_records`.
- `ai_data.py` and its tests, and `MY_DAY_EXISTS` (false), stay unchanged.
