# Research: Opportunity Filters and Sorting (011)

"Measured" = tried on 2026-12-30 with Node 26.15 and headless Edge 159 on a small throwaway page. The trials are deleted.
The exact rules of the functions are in [contracts/filters.md](./contracts/filters.md).

## 0. Where to filter

**Decision**: in the browser, on both pages. No change in `backend/app`, no endpoint, no migration, no package.

**Reason**: both pages already load every record they show (`GET /opportunities`, `GET /opportunities/board`), and each record has
all values that are needed: `owner`, `account`, `stage`, `amount`, `expected_close_date`, `is_overdue`, `is_closed`. Hidden records
never reach the browser, so no filter, choice or number can show them.

**Rejected**: filters as parameters of the server. Every change would be a request, the choices for owner and Account would need
their own endpoints, and the rights would have to be checked again in new code.

**Files**:

| File | Contains |
|---|---|
| `src/opportunityFilters.js` | only pure functions, no React: read an amount and a date, match, sort, count, board columns, choices, check of kept values |
| `src/components/OpportunityCount.jsx` | "1 Opportunity" / "{count} Opportunities", one small component for the number, so it needs no exception in `texts.mjs` |
| `src/components/OpportunityFilters.jsx` | the controls, and next to them the hook `useOpportunityFilters` (filters, sort order, open or closed, keeping them; §3). As in `auth.jsx`: one file with a hook and its component |

The controls keep what is **typed**. The page gets only the filters that **apply**. So a key pressed in a field renders only the
controls, not 1,000 cards (§10), and the page never knows a wrong limit. When all values are equal, the hook keeps the **old** object of the
filters: going through an amount field with Tab is no change, so nothing is calculated again and the notice of the board stays (§7).

## 1. Tests: Node's own test runner

**Decision**: `"test": "node --test"` in `frontend/package.json`, with the files in **`frontend/tests/`**:
`opportunityFilters.test.js` and `amount-cases.json` (§2).

- **Measured**: `node --test` without a pattern finds `tests/*.test.js` and can import a file of `src` that imports
  `i18n/translate.js`. With a pattern that finds nothing it says "tests 0" and still counts as **passed**. So the script has no
  pattern, and quickstart says to look at the number of tests.
- **Not in the build**: Vite takes only what `index.html` imports. Nothing in `src` imports from `tests`.
- **`texts:check`** reads only `frontend/src`. **Measured**: it passes with a test file that has an English text.
- **`test_texts.py`** reads only `backend/app` and `ja.json`, so it does not see the tests.

**What gets which test**: everything that is a calculation gets a Node test: filters, limits, order, numbers, totals, choices, kept
values, the decision about the notice. Everything with a press, focus, screen reader, width, history or drag gets a written browser
check. The constitution (V) names only pytest and browser checks, so a scenario with a
Node test gets a browser check too. The table is in [quickstart.md](./quickstart.md), section 7.

**Rejected**: Vitest or Testing Library (a new package); cases inside `texts:prove` (another subject); the tests in `src` (then
`texts:check` reads them).

## 2. Reading an amount

**Decision**: `readAmount(text)` does the steps of `amount()` in `fields.py` in the same order: NFKC, trim, empty → no limit, digits or
correct groups of three, commas and leading zeros away, more than 12 digits → the message for the maximum. It decides on the text,
before it becomes a number. The messages are the two English texts of the server, with `mark(...)`; both are already in `server`
of `ja.json`.

**Keeping both the same**: one list of cases, `frontend/tests/amount-cases.json`: `[text, result]`, where the result is a number, `null`
or one of the two messages. Two tests read it:

- `frontend/tests/opportunityFilters.test.js` → `readAmount`
- **new** `backend/tests/test_amount_cases.py` → `fields.amount`

If someone changes one side, one of the two tests fails. `test_opportunity_fields.py` does not change. A backend test that reads a file
of the frontend already exists (`test_texts.py` and `ja.json`).

**Measured**: for every character of Unicode alone, before, after and between digits (4.4 million texts), both give the same, except for
16 characters: five control characters and U+0085 (only Python trims them), U+FEFF (only JavaScript trims it), and ten special digits
that Python 3.13 does not know yet. Nobody types them, and only a filter is concerned, so this is accepted.

A total is at most 1,000 × 999,999,999,999, about 1/9 of what a number in JavaScript holds exactly.

**Rejected**: asking the server (a request for each amount); a test in Python that starts Node (the backend tests would need Node).

## 3. Keeping the values for Back, Forward and refresh (D10)

**Decision**: in the **state of the history entry**, under an own key, written directly with
`window.history.replaceState({ ...window.history.state, opportunityFilters: values }, '')`. Not through React Router.

| | History entry | sessionStorage |
|---|---|---|
| Belongs to | exactly this entry | the tab; we would need a key for each entry |
| An address that is typed | a new entry without values: defaults | the first entry always has the key "default", so the old values would come back |
| Refresh, Back from another site | **measured**: the values are there | there |
| Old values | gone with the entry | stay until the tab is closed; we would have to clean up |
| Order of two visits of the same page | right by itself | needs the key of React Router |

How each case works:

- **A filter changes**: `replaceState` tells React Router nothing. `location.key` stays the same, so there is no `GET /api/me`
  (`RequireLogin.jsx`) and the phone menu does not react (`Layout.jsx`). The state of React Router (`usr`, `key`, `idx`) is copied, so
  its Back and Forward work as before.
- **Which entry**: React Router may render a little later than the browser changes the entry. So reading and writing happen only when the
  key in `window.history.state` (or "default") is the `location.key` of the page. This way a page never writes into the entry of another.
- **When**: a layout effect writes after every change of the values and after every change of `location.key`.
- **The menu entry of the page that is already open**: React Router 7.18.8 then does **not** add an entry, it **replaces** the entry, with
  a new key and without our values (read in its code). The page stays, and the effect on `location.key` writes the values again.
  So they are there after a record was opened and Back was pressed.
- **From one entry of a page directly to another entry of the same page** (hold down Back and jump over a record): React Router shows the same
  component, so React keeps the page open. So whenever `location.key` changes while the page is open, the new entry is read first:
  - it **has** values of this page and this user → the page **starts again** from that entry: its values, its search or view, fresh records, and
    the first answer goes through `dropUnknown`, as after every Back;
  - it has **no** such values (the menu entry above) → the page stays and writes its own.
  - How: the page is a small outer component that gives the inner one a `key`. It reads the entry while rendering and changes the `key` only in the
    first case. React then removes the old page and mounts a new one in the same step, so the layout effect of the old page never writes into the new
    entry.
  - *(2026-12-30, built)* The outer component uses `useOpening(page)` in `OpportunityFilters.jsx`. The `key` is a number that goes up by one, not the key of
    the entry, so a new start always gets a new one.
  - *(2026-12-30, measured)* At Back and Forward React renders at once, inside the event of the browser. After a click on a link it renders a little
    later. In both cases the old page can still change when the browser is on the new entry, so the comparison of the keys is needed (C6 proves it with
    a changed copy).
  - A **running request or move** of the old page is ignored with the code that exists for leaving a page: the list sets `cancelled`, the board
    sets `mounted.current = false` and clears `dropTimer`, so no old answer, reload, notice or focus reaches the new page. The server still saves
    a move that was already sent, exactly as when the page is left during a move today.
- **Between list and board**: two entries, each with its own values and the name of its page.
- **"pageshow" in `auth.jsx`**: it loads the page again; that is a refresh, and the entry keeps its values.
- **A typed address**: the kept values are removed **once, when the browser loads the document**, and only from the entry that is shown at this
  moment. **Measured** why this is needed: the address of the page that is already open, opened again, keeps the state of the entry.
  - Where: code of the module `OpportunityFilters.jsx` itself, outside every component. `App.jsx` imports all pages directly, so it runs before
    React renders. It removes only our key, and only when the `performance` entry says `navigate` (not `reload` or `back_forward`).
  - **Not at the first display of the list**: the browser says `navigate` for the whole life of the document (**measured**: also after a new
    entry and a Back inside the page). A user who typed the address of Home, went to the list, opened a record and came Back would lose the
    values.
  - If Edge itself makes a refresh out of this (Enter in the address bar on the same address), the page cannot see a difference, and the
    values stay as after F5 (D18; check C2).
  - Only with `npm run dev`: saving this file runs its code again. The next change of a filter writes the values again. Accepted.
- **Reading has no side effect**: the values are read while rendering, in the first value of the state. `StrictMode` (`main.jsx`) calls such
  functions twice, and with `npm run dev` also the effects. So reading only reads: it removes nothing and marks nothing as "used". Writing the
  same values twice changes nothing. The built page does not do anything twice, so check C6 also runs once with `npm run dev`.
- **Another user**: the values have the id of the user who was logged in when the page opened. Another id → defaults, and the entry is
  written with the new user. The page writes the id from its opening, never the current one, so values cannot change hands.
- **What is kept**: ids, numbers, dates and codes; no name of an owner or an Account. The search of the list is the only typed text; D10 asks
  for it. Wrong limits are not kept, because the page does not know them (§0).
- **Checked before use** (`readSaved`): every value by itself. A broken one gives its default, never a crash. Reading and writing are inside
  `try`: when the browser refuses, nothing is remembered.
- **Accepted** (2026-12-31, developer):
  - `isWellFormed` (the check of the kept search) is missing in browsers from before about 2023. There the list could fail when it opens with a kept search.
  - The ids and the search text of a user stay in the history entries of the tab after a log out. They are never shown or sent for another user (the
    user id above), and the token is deleted at log out.

**A chosen owner or Account after Back** (FR-007): the values come back with the id only. The controls appear with the first answer
(below), in the same step in which `dropUnknown` puts a choice that is not in this answer back to "All". So there is no moment with a
name or an empty choice. While the page loads, only "Loading…" is there. After that, the name of a choice is held in
the memory of the page (D11).

**When the controls appear**: with the first answer, as "All" / "My Opportunities" today. From then on they stay, also during a search, an error or
with no Opportunity at all. The choices for owner and Account stay those of the last answer until the next one is there (D17).

**The first load of the list** waits for both requests, the Opportunities and the stages, because `dropUnknown` needs both in the same step. A **failed**
request for the stages counts as an answer without stages, so it does not hold up the list (§8). When the Opportunities fail, there is only the
message, as today; the next answer that comes is then the first one. The board needs no request for the stages.

**Rejected**: `navigate(..., { replace: true, state })`: it makes a new `location.key`, so each filter would load `/api/me` and close the
phone menu. The address: excluded by D10. A variable in the memory: gone after a refresh.

## 4. An amount applies by pressing somewhere (D15)

**The problem**: pressing the mouse takes the focus from the field **before** the click. When the filter applies at this moment, the
cards move under the pointer. **Measured** with a card that disappears above the pressed one: `mouseup` is on another card, the click
goes to the box around both. So never another card reacts, but the pressed card does not react either.

**Decision**: the field is "left" only when the press is finished.

1. `mousedown` on something that reacts to a click (link, button, checkbox with its label, card) → the leaving of the field waits.
   On anything else, such as a list of choices or an empty place, it is not delayed.
2. `click`, caught at the document before all others: first the typed amount applies (`flushSync`, so the entry in the history also
   has it before a link opens another page). Then only one question: is the pressed element **still in the page** (`isConnected`)?
   - yes → the click goes on. It belongs to its element already, also when the card has moved. **Measured**: the link opens;
   - no → `preventDefault` and `stopPropagation`: nothing opens, nothing moves. **Measured** why this is needed:
     the browser opens the link of a removed card otherwise.
   - **"Clear filters" is the exception**: a press on it clears directly, without applying the typed amount first. Otherwise the amount would
     filter for a moment, or its message would move the button. The focus goes to "Filters" also then.
   - **A click directly on a checkbox is the other exception** *(2026-12-30, found in A8)*: the amount applies directly **after** the click (point 4,
     `pointerup` or `mouseup`), not before it. The browser changes the box before the `click` event. A render at this moment puts the old value
     back, so React sees no change and the box stays as it was. A click on the text next to the box needs no exception.
3. `dragstart` → here the amount cannot apply first, because no card may move in the page during a drag. So the record of the pressed card is
   compared with `matches()` and the typed amount: a card that does not match is not dragged (`preventDefault`) and the amount applies. A card
   that matches is dragged, and the amount applies at `drop` or `dragend`.
   - *(2026-12-30, found in phase 2)* At `drop` and `dragend` the amount applies **after** the board has handled the event (a listener of the
     document that is not `capture`), and before `requestMove`, which starts with `setTimeout`. Applied before it, the amount can remove the card
     under the pointer; React gives no event to an element that is gone, so the column gets no `drop` and the move is lost.
4. **The press ends in another way** → the amount applies too. It must never wait forever, so the first of these events ends the waiting:
   - `pointerup` or `mouseup`, each with `setTimeout(…, 0)`: a `click` belongs to the same step of the browser and so always comes first;
   - `blur` of the window, but not during a drag;
   - `drop` or `dragend`;
   - the next `mousedown`, for a press whose end never reached the page.

**Measured** in headless Edge with a simulated mouse and finger, which events reach the page after `mousedown` on a button, a link or a card:

| The press ends | Events | The amount applies at |
|---|---|---|
| on the same button | `pointerup`, `mouseup`, `click` | `click` |
| on a **disabled** button | `pointerup`, **no `mouseup`**, `click` on the box around both | `click` |
| on an empty place, or outside the window | `pointerup`, `mouseup`, `click` on the box around or the document | `click` |
| with the right button | `pointerup`, `mouseup`, `contextmenu`, **no `click`** | after `pointerup` |
| the window loses the focus first | only `blur` of the window | `blur` |
| a drag of a card | `dragstart`, directly after it `pointercancel`, at the end `drop` (on a column) and `dragend` | `drop` or `dragend` |
| a drag whose card was removed meanwhile | **no `dragend`** | cannot happen: no load can run during a drag (below) |
| a tap with the finger | `pointerup` **before** `mousedown`, then `mouseup`, `click` | `click` |

So `mouseup` alone is not enough (disabled button), `pointerup` alone neither (finger), and `pointercancel` must **not** end the waiting (it comes at
the start of a drag). A press that **begins** on a disabled button
sends no `mousedown`, so nothing waits and the amount applies at once. After a `blur` of the window the release still gives a `click`, but the
amount applies already: when the cards have moved, this click goes to the box around them, so no other card reacts (check A8).

The same rule covers the message at a date (§5): its line would move the page too. It covers links outside the page, such as the
menu, because the listeners are on the document. They exist only while one of the two pages is open.

- **Rows of the list** and cards both have `data-card-id`, so at `dragstart` one function finds the pressed Opportunity.
- **Keyboard**: with Tab there is no `mousedown`, so the amount applies at once. The next field is always one of the controls, never a
  card, so the focus cannot be on something that disappears. Enter applies too, but not the Enter that ends a Japanese input
  (`isComposing`).
- **Touch**: the browser sends `mousedown`, `mouseup` and `click` directly after the finger is lifted, so 1 to 4 are the same. On a phone cards cannot
  be dragged.

**Cleaning up a drag** (`endDrag()` clears `dragRef` and `dropStage`): by `dragend` and `drop` as today, and new at every `mousedown`: the
browser sends none during a drag, so a `mousedown` proves that no drag is running. The next `dragstart` sets `dragRef` again, so the next drag
always works.

**Left out, because they are not needed**: a clean-up after a render without the dragged card, and a `pointermove` without a pressed button as a
safety net. Both were only for a card that is removed during its drag. That cannot happen: a card can be dragged only when no move and no view
loads (`canDragCard`), nobody can start a load with the mouse in a drag, and a typed amount applies only at the end of the drag.

**Rejected**: applying at `mousedown` or directly at the blur of the field (the press is lost); a fixed waiting time (too short or too long, depending
on the user; `setTimeout(…, 0)` does not wait, it only lets the `click` go first); a button "Apply" (FR-018).

## 5. Dates (D14)

**Decision**: `<input type="date">` as in the form.

- **Every change**: `readDate(value)`. Complete, existing, year 2000 to 2100 → it applies at once. Everything else → no limit and no message.
  **Measured**: during the typing of a year the browser gives 0005, 0052, 0520 and so on; also years with five digits are possible.
- **Leaving the field**: if `validity.badInput` is true (incomplete, Feb 30; **measured**: the value is then empty) or the value is wrong →
  "Enter a valid date." An empty field is right: **measured**, `badInput` is false.
- **The message goes away** at the change that makes the value right or empty, also inside the field. If the value then becomes wrong
  again, there is no message until the field is left again.
- *(2026-12-31, found in `/code-review`)* The message also goes away when the value has **another** mistake now, for example "Enter a valid date." when the
  date became valid but is before "from". Before, the old, wrong sentence stayed. The new message comes when a field is left. The rule is the pure function
  `keepMessages` (contracts/filters.md); D14 does not change.
- **"From" above "to"**: both are right by themselves, but neither applies, from the moment on when it is so. The message is at "to" and
  appears when one of the two fields is left. It goes away at the change that makes the pair right. The amounts have the
  same rule; they are read only when their field is left.
- **Typing never moves the focus**: no field is mounted again while typing.
- **"Filters" closed**: the fields stay in the page with `hidden`, so a half-typed date and its message are still there. "Clear filters"
  mounts the two date fields again (`key` with a counter), which also empties a half-typed date.
- *(2026-12-31, found in `/speckit-converge`, T045)* **"Clear" in the calendar of the browser** empties a half date, but the message "Enter a valid
  date." stays until the field is left. **Accepted** by the developer (D21).
  - **Measured** in headless Edge 159, list and board, both date fields: the page gets none of 151 listened events. `value` stays `""`, `badInput` goes
    from `true` to `false`. The developer saw the same in Chrome with a real mouse.
  - **Reason**: the browser tells the page nothing, so the page cannot react. Only the message is out of date; no wrong filter ever applies.
  - **Rejected**: a timer that reads the field again and again, and an own calendar. Both are too much for a message that is out of date only until the
    field is left.

**Rejected**: own text fields for dates (no calendar, another input than in the form).

## 6. The board: full and filtered

**Decision**: the state keeps the board **as the server sent it**. `filterBoard(board, filters, sort)` makes the shown board with `useMemo`.

| Reads the full board | Reads the shown board |
|---|---|
| `boardRef`, `findCard` at a drop | cards, number and total of each column |
| `requestMove`: the closed stages | the numbers of the stage buttons |
| the stages of "Move to…" | "No Opportunities" in a column |
| the view after a failed change | the message for no match: the full board has cards, the shown one has none |
| the decision about the notice (§7), the choices for owner and Account | the open "Move to…" list |

- **Focus after a reload**: the code does not change. It looks in the page: a card that is gone gives the heading of the target column, on
  a phone the heading of the shown stage. That is FR-016.
- **Numbers**: always calculated here, with one rule: the number of cards, and the sum with an empty amount as 0, as in
  `board_service.py`. One way with and without filters, so number and cards cannot differ. The Node test compares with columns as the server sends
  them; check B1 compares with a real answer.
- **All six columns stay**, also empty ones, so every stage remains a target for a drop.
- **Disabled**: while a move runs, until the end of its reload (`movingId !== null`), all controls are in a `<fieldset disabled>`, also
  "Clear filters" in the message for no match *(2026-12-30: this one button is outside the fieldset and gets `disabled` itself)*. During a change of the view they work, as "All" / "My Opportunities" today.
- **An open "Move to…" list** closes when its card is not shown any more, otherwise it would be open when the card comes back.

**Rejected**: only the filtered board in the state (a drop, the notice and "All" need the others); the numbers of the server without a
filter and own ones with a filter (two ways that can differ).

## 7. The notice after a move (D12, D13)

- **The decision**: in `reloadAfterMove`, only after a **saved** move and a successful reload, with the fresh answer:
  `movedCardIsHidden(fresh, cardId, filters)` = the card is in the answer and does not match. The filters come from a ref, because an
  amount can apply during the drop (§4). A refusal uses the same function to reload, but never gives a notice.
- **State**: `{ stage: 'Won' }` in English, from the saved answer. It is deleted at the start of the next move, at a change of the view and at a change
  or clearing of the filters. Not by the sort order, "Filters" open or closed, or the stage on a phone.
- **Place**: in the sticky message area, in the place of the red message; both together are not possible. Its own class
  `alert-notice` (grey, not the colour of an error) and no `role="alert"`.
- **`--board-message-space`**: the notice is inside `messageAreaRef`, so the `ResizeObserver` and `updateMessageSpace()`, which runs before
  the focus is set, already measure it. New: the rule for `scroll-margin-top` also gets `input` and `select`, so the area does not
  cover a filter that gets the focus.
- **Screen reader**: one `role="status"` with `aria-atomic`, inside the message area, with the visible notice (if any) and behind it, visually
  hidden, the number ("2 Opportunities") or the message for no match. Both change in one render, so they are read together, once. The hidden
  text takes no height. The focus goes to the heading as in 003; a `status` should wait until this is read (check B5 with Narrator, B9).
- **On the list** the line with the number, or the message for no match, is itself the `role="status"`; the button "Clear filters" is
  outside it. The region appears with the first answer, so opening the page is not a change. During a search the old number goes
  away, so the new one is told, also when it is the same (D19).
- *(2026-12-31, found in `/code-review`)* **The answer of the list remembers its search.** The effect that starts the request runs after the first render with
  the new search. In this one render the list showed the old answer: after a search without a result, "Clear search" gave "No Opportunities yet." for a
  moment. Now there is only "Loading…" as long as the search of the answer is not the search of the page and there is no error. The controls keep the last
  answer as before (D17), and there is no extra request.
  - **Measured** in headless Edge, 30 times search "zzz" and "Clear search", every change of the page read: before 30 times the wrong text, now never.
  - **Accepted** (2026-12-31, developer): the older lists (Accounts, Contacts, Leads) have the same short render. They do not change.

**Texts, rule by rule** ([015 contracts/texts.md](../015-japanese/contracts/texts.md)):

`t('Moved to {stage}. The Opportunity is not shown because it does not match the filters.', { stage: tw('opportunity_stages', notice.stage) })`

| Rule | Here |
|---|---|
| 1 whole sentences | one text with a place, never joined |
| 2 nothing typed goes through `t` | the stage is a word of a fixed list; the names of owners and Accounts are shown as they are, each with its exception in `texts.mjs` |
| 3 the state stays English | the state has `Won`; `tw` runs when it is shown, so a switch of the language changes the notice |
| 4 no effect depends on the language | none does |
| 8 `mark` for constants | the sort orders, both messages for "from" above "to", both for a wrong amount and the one for a wrong date |
| 10 a name in a message needs a change of `tm` | not needed: this is a text of the frontend, so `t` fills it. `tm` only shows messages without a place (`FieldError`) |

The same way already exists in `ReopenDialog.jsx`. The 20 new texts are in `texts` of `ja.json`; the stages are already in `lists`.

**Rejected**: two regions for number and notice (the order is not certain, one can be lost); the notice as an entry of `messages` (red, `alert`).

## 8. The stages of the stage filter

**Decision**: `loadStages()` in `opportunityChoices.js` (`GET /choices/stages`), which exists and keeps its answer. The list stays only in the
backend (003 research §3). It is asked for together with every load of the list; after the first time this costs nothing.

`loadStages()` gives objects. The page makes the list of **names** from it once (`stages.map((s) => s.name)`), as `ReopenDialog.jsx` does; the
controls and `dropUnknown` get only names.

**When it fails** (D20): the Opportunities are shown anyway. The stage has only "All stages", with "Something went wrong, please try again." at
the field. A stage that came back with Back goes to "All stages", so no filter applies that the user cannot see. The next search or
opening asks again, because a failed request is not kept.

**Rejected**: a list in the frontend (a second place); the stages of the loaded Opportunities (a stage without one would be missing, FR-001);
no list at all without the stages (a small error would take away the whole page).

## 9. Where the controls stand

**Decision**: one row, and the opened fields below it. On the list: below the search, above the number. On the board: below "All" / "My
Opportunities", above the message for no match and the stage buttons.

Order in the page = order of Tab: Sort by, Stage (list), Filters, Clear filters; then owner, Account, amount from, to, date from, to,
"Overdue only".

| Width | Room | Row | Opened fields |
|---|---|---|---|
| 1280 | about 1,000 px | one line | 4 columns, two rows |
| 768 | about 490 px | wraps to two lines | 2 columns; "from" and "to" stand next to each other |
| 375 | about 350 px | "Sort by" over the full width, the others below | 1 column (003 FR-038: forms on a phone) |

- `flex-wrap` and `grid` with `repeat(auto-fit, minmax(min(100%, 210px), 1fr))`: no own limits for widths. Lists of choices get `max-width: 100%`,
  so a long name of an Account never widens the page.
- **Japanese** is shorter than English in all texts except 絞り込みをクリア; buttons and labels already break only between words.
- **Room**: closed, the controls need one line at 1280 px (about 65 px) and two to three on a phone. The page scrolls downwards, so the board
  loses no height. The message area is only as high as its text: the longest notice has about three lines at 375 px.
- The controls are not sticky: on a phone they would cover the cards.
- **Three own rules**, all with new classes: the closed fields need `display: none` for `[hidden]`, because `display: grid` wins over `hidden`; the
  `fieldset` has no frame and `min-width: 0`; the checkbox is not 100% wide, as the inputs of a `.form-field` are.

**Rejected**: a panel over the page (needs focus handling and covers the results); a column at the side (no room at 768 px).

## 10. Speed (SC-005)

**Decision**: no special technique. One pass over 1,000 records and one stable sort take a few milliseconds; the display is the larger part, and the
pages already do it at every load.

- `useMemo` for the filtered records, so other changes do not calculate again.
- Typing does not render the results (§0).
- `Array.prototype.sort` is stable, so equal ones keep the order of the server. The browser never sorts by the name of an Opportunity.
- The Node test filters and sorts 1,000 records and allows 100 ms. Check D1 measures the whole change in the browser: VS Code opens the built page in
  headless Edge with 1,000 **invented** answers, on the list and on the board. So no 1,000 records are written into the database.

**If D1 takes over 1 second**: a memo for the card and the row. Not before, because it changes code of 003.

**Rejected**: showing only a part of the rows (the browser's own search and "exactly the shown cards" would suffer).
