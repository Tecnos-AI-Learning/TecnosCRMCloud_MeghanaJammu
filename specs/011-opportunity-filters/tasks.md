---

description: "Task list for 011 Opportunity Filters and Sorting"
---

# Tasks: Opportunity Filters and Sorting

**Input**: `specs/011-opportunity-filters/`: [spec.md](./spec.md), [plan.md](./plan.md), [research.md](./research.md),
[data-model.md](./data-model.md), [contracts/filters.md](./contracts/filters.md), [quickstart.md](./quickstart.md)

**Tests**: required (constitution V), written before the code they test.

**Organization**: the phases of plan.md. The stories share one file of functions and one component, so each task names its story. "§" = a section of
research.md. A1 to A12, B1 to B9, C1 to C8, D1 to D5 = checks of quickstart.md. EC = Edge Cases of the spec.

**Format**: `- [ ] ID [P?] [Story] Description`. **[P]** = the files do not overlap with other open tasks. **(VS Code)** = extra checks in the built
page in headless Edge with invented answers. **(developer)** = done by the developer, not by the chat; the rounds in the browser are the written manual
browser checks of constitution V. Tasks for the whole feature have no story label.

## Rules

- **One phase = one VS Code chat.** At the start: read `CLAUDE.md`, `PROJECT_CONTEXT.md`, the constitution, `REVIEW.md`, the 011 documents and
  `specs/015-japanese/contracts/texts.md`. Check `git branch --show-current` = `011-opportunity-filters`. Never read `backend/.env`. Search only with the
  Grep, Glob and Read tools.
- **A commit is never a task.** No commit, push or merge without the developer.
- **No old test is changed, deleted or made less strict.** If one must change, the task **stops and asks the developer**. The same when `backend/app`, a file under
  "Not changed" in plan.md, a new package or a migration seems needed.
- **Never two pytest runs at the same time**: they share one test database. The full suite runs once, in phase 4.
- **Red once**: new tests run before their code. Which were red, which were green and why goes into "Results".
- **New texts**: a task with new texts runs `npm run texts:check` once before it adds them to `texts` in `frontend/src/i18n/ja.json` (red; the texts it names go into
  "Results") and once after (green). New technical words get an exception with a reason in `frontend/scripts/texts.mjs`. Every other task in `frontend/src` ends with
  `texts:check` green.
- The trial pages and scripts of the (VS Code) checks are not kept in the project. Numbers of checks go into "Results".
- PowerShell 5.1: one command per line.

---

## Phase 1: Functions, controls and the list (US1, US3)

**Goal**: the list has the stage, all filters, the four orders and the number. Without US1-13 to US1-15 and US1-17 (phase 3).

**Independent test**: `npm test`, then A1 to A12. The board works as before.

### Tests

- [x] T001 `frontend/package.json`: the script `"test": "node --test"`, without a pattern, because a pattern that finds nothing also passes. No package. Also touches: nothing; `build` does not run it (SC-007; §1)
- [x] T002 [P] [US3] New `frontend/tests/amount-cases.json` with all cases of contracts/filters.md, and new `backend/tests/test_amount_cases.py`, which reads it and calls `fields.amount`. It tests **code that exists, so it is green from the start**. Prove once that it can fail: change one expected number and one expected message in the JSON, run it, note the red cases, put them back. Also touches: `test_opportunity_fields.py` and `fields.py` do not change (FR-013; US3-1, US3-3; §2)
- [x] T003 [P] [US1] New `frontend/tests/opportunityFilters.test.js`, part 1. It imports the file as a whole (`import * as filters`), so each missing function gives its own red test. Expected results are written by hand:
  - `readAmount` with the shared cases; `readDate` (empty, incomplete, 0002, 1999, 2000, 2100, 2101, 52026, Feb 30, Feb 29 in both kinds of year); `readLimits` (one side, equal, "from" above "to", one wrong and one right) (FR-013; US3-1 to US3-3, US3-8);
  - `matches`: each filter alone, several together, none; a limit itself; no amount; ¥0; `account: null`; two owners and two Accounts with the same name (FR-002 to FR-005; US1-2 to US1-5, US1-11);
  - `filterAndSort`: the four orders on open and closed records with equal and empty amounts; the input list does not change (FR-009, FR-010; US1-6, US1-7);
  - `countActive` 0 to 5, `isFiltered` with the stage alone (FR-006, FR-008); `choicesOf`: sorted (`localeCompare` with `'ja'`, then id), each once, the chosen one that is not loaded, no "Account not available" (FR-005, FR-007; US1-16);
  - 1,000 records in under 100 ms (SC-005)
- [x] T004 New `frontend/src/opportunityFilters.js` with only its head comment, no function. Then run once and write into "Results" which tests were red:

  ```powershell
  cd frontend
  npm test
  cd ..\backend
  uv run pytest tests/test_amount_cases.py
  ```

  Expected: `npm test` red in every test of T003 and **not** "tests 0"; `test_amount_cases.py` green

### Code

- [x] T005 [US3] `frontend/src/opportunityFilters.js`: `readAmount`, `readDate`, `readLimits`, with `mark(...)` for the messages. Kinds and defaults: data-model.md §1 `amountFrom`, `amountTo`, `dateFrom`, `dateTo`. **2 new texts**: both messages for "from" above "to". Also touches: the two amount messages and "Enter a valid date." are already in `ja.json` and are not added again (FR-003, FR-013, FR-020; US3-1 to US3-3, US3-8; §2, §5)
- [x] T006 [US1] Same file: `matches`, `filterAndSort`, `countActive`, `isFiltered`, `choicesOf`. data-model.md §1 `stage`, `owner`, `account`, `overdue`; data-model.md §2 `sort`. Dates are compared as text, `is_overdue` comes from the server, no date of the device; the browser never sorts by the name of an Opportunity. Then `npm test` is green (FR-002 to FR-010; US1-2 to US1-8, US1-10, US1-11, US1-16; §10)
- [x] T007 [P] [US3] `frontend/src/components/FieldError.jsx`: an optional `id` for `aria-describedby`. Also touches: **every form of the app** uses it; without `id` its HTML stays exactly the same (FR-019; US3-5)
- [x] T008 [US1] New `frontend/src/components/OpportunityFilters.jsx`, the hook `useOpportunityFilters` and the controls that are chosen: "Sort by", the stage (only when the page gives stages: a list of stage **names**, which the page makes once from `loadStages()`, as `ReopenDialog.jsx` does), "Filters" with its number and `aria-expanded`, "Clear filters", which clears directly, with the focus on "Filters", owner, Account, "Overdue only". The names of the chosen owner and Account stay in the memory of the page. data-model.md §2 `open`. A place for the message of the stage. **12 new texts**: "Filters", "Filters ({count})", "Clear filters", "All stages", "All owners", "All Accounts", "Overdue only", "Sort by" and the four orders. Also touches: names of owners and Accounts are typed, so each gets its exception in `texts.mjs` (FR-001, FR-005 to FR-009, FR-018 to FR-020, D11, D20; US1-2, US1-3, US1-10, US1-11, US1-16, US3-4; §0, §9)
- [x] T009 [US3] Same file, amounts and dates: what is typed stays in the controls, the page gets only what applies (data-model.md §3). A date applies when it is complete; its message comes when the field is left and goes when the value is right. An amount applies when its field is left or with Enter, not with the Enter of a Japanese input. **The hook keeps the old `filters` object when all values are equal**: going through an amount field with Tab changes nothing. "From" above "to": neither applies, message at "to". "Filters" closed = `hidden`, the fields stay in the page. "Clear filters" also empties wrong and half values. `aria-describedby` with T007, and `aria-invalid={Boolean(message)}` as in the other forms. **4 new texts**: the names of the four fields (FR-003, FR-008, FR-013, FR-018, FR-019, D7, D14; US1-4, US1-5, US3-1 to US3-3, US3-5, US3-6, US3-8, EC "Filters is closed", EC "date not complete"; §5)
- [x] T010 [US3] Same file, the finished press, exactly as research §4: the leaving of a field waits after a `mousedown` on something that reacts to a click; at `click` the amount applies first (`flushSync`), and the click goes on only when the pressed element is still in the page (`isConnected`). A press on "Clear filters" clears directly and does not apply the typed amount first; the focus goes to "Filters" also then. **Every other end applies too**: `pointerup` or `mouseup` with `setTimeout(…, 0)`, `blur` of the window (not during a drag), `drop` or `dragend`, and the next `mousedown`. `pointercancel` does not end it. No `pointermove` safety net: no load can run during a drag (§4). Also touches: **every click on the page, also in the menu and the header**, while one of the two pages is open; without something typed the listeners do nothing, and they go away with the page (FR-015, FR-018, D15; US3-9, EC "leaves an amount field by a link", EC "releases it outside the window")
- [x] T011 [US1] `frontend/src/pages/OpportunitiesPage.jsx`: the controls below the search, from the first answer on, also during a search, an error or an empty list; every load asks for the Opportunities and, with `loadStages()`, for the stages, and waits for both; a failed request for the stages does not hold up the list. The choices for owner and Account **keep the last answer** during a search, until the next one is there. `filterAndSort` in `useMemo`; the number above the table (new `frontend/src/components/OpportunityCount.jsx`, one small shared component, so it needs no exception in `texts.mjs`) and the message for no match in one `role="status"`, with "Clear filters" outside it; `data-card-id` on the rows. An empty search and "No Opportunities yet." stay as today. No rule for a role. The head comment of the page is updated. **1 new text**: "No Opportunities match the filters." Also touches: `OpportunityBoardPage.jsx` does **not** change here (its own number: T019); `loadStages()` is shared with the form and the dialogs and does not change; `SearchBox.jsx` does not change (FR-001, FR-002, FR-006, FR-010 to FR-012, FR-014, FR-019, FR-022, D6, D8, D17, D19, D20; US1-1 to US1-12, US1-16, EC "search finds nothing", EC "stages cannot be loaded"; §3, §7, §8)
- [x] T012 [US3] `frontend/src/styles.css`: only new classes for the controls: the row wraps, the fields in a grid, one column at 375 px, a long name never widens the page. Three own rules: (1) the closed fields get `display: none` for `[hidden]`, because `display: grid` wins over `hidden`; (2) the `fieldset` has no frame and `min-width: 0`; (3) the checkbox is not 100% wide. Also touches: no rule of `.search-box`, `.table-box`, `.form-fields` or the Activities page changes (FR-021, FR-023; US3-7, SC-006; §9)

### Proof

- [x] T013 The texts of phase 1 as a whole: the 19 new texts in `ja.json` are exactly those of the table "New texts" (without "Moved to …"), every new exception has a reason, no effect depends on the language. Then all commands, results into "Results" (FR-020, SC-007):

  ```powershell
  cd frontend
  npm test
  npm run texts:check
  npm run texts:prove
  npm run texts:list
  npm run build
  cd ..\backend
  uv run pytest tests/test_amount_cases.py
  uv run pytest tests/test_texts.py
  ```

  `npm test` never says "tests 0". `git status` shows no change in `backend/app`, `AccountDetailPage.jsx`, `ActivitiesPage.jsx`, `opportunityChoices.js` and the board
- [x] T014 (VS Code) A6 to A11. A11 compares the Opportunities section of an Account and the Activities page with a build of `main` (made outside the project folder, no other branch is checked out here). What fails is fixed, and T013 runs again (FR-001 to FR-013, FR-018 to FR-023; US1-1 to US1-12, US1-16, US3-1 to US3-9; SC-001, SC-002, SC-003, SC-006)
- [x] T015 **(developer)** Read the 19 new texts in `specs/015-japanese/word-list.md`, before the round in the browser. Other lines of the word list may only move to another place (FR-020) (2026-12-30) all correct
- [x] T016 **(developer)** The data of quickstart section 2 (once, about 5 minutes; before the script for Rin: the empty list of US1-9), then A1 to A5 and A12, in Japanese, about 14 minutes. What they find is fixed one point at a time (US1-1 to US1-12, US1-16, US3-1 to US3-4, US3-6 to US3-9; SC-004, SC-006) (2026-12-30) all correct

**Stop 1**: report and stop. The list is complete, except for the way back; the board is as before.

---

## Phase 2: The board and the notice (US2, US3)

**Goal**: the board has the filters and orders, its numbers follow them, and a card that disappears after a move is explained. Without US2-10 (phase 3).

**Independent test**: `npm test`, then B1 to B9.

### Tests

- [x] T017 [US2] `frontend/tests/opportunityFilters.test.js`, part 2: `filterBoard` (numbers and totals written by hand, `null` counts as 0, all six columns stay, each column sorted by itself, without a filter equal to columns as the server sends them, the input does not change) and `movedCardIsHidden` (card hidden, card shown, card not in the answer). Run `npm test` once: only the new tests are red; note them (FR-010, FR-011, FR-017, D4, D13; US2-2 to US2-4, US2-6, US2-7, US2-13)

### Code

- [x] T018 [US2] `frontend/src/opportunityFilters.js`: `filterBoard`, `movedCardIsHidden`. Then `npm test` is green (FR-010, FR-011, FR-017; US2-2 to US2-4, US2-13; §6, §7)
- [x] T019 [US2] `frontend/src/pages/OpportunityBoardPage.jsx`, the shown board: the state keeps the full board, `filterBoard` in `useMemo` gives the shown one; which code reads which one: the table in §6. The controls without a stage below "All" / "My Opportunities"; `OpportunityCount.jsx` (T011) instead of the page's own `countLabel`, if it is used here too; the message for no match above the columns only when the full board has cards; numbers of the phone buttons; the controls and "Clear filters" in a `fieldset` that is disabled while a move runs; an open "Move to…" list closes when its card is not shown. Update the head comment. Also touches: 003 FR-020 to FR-026: `requestMove`, the drop and "Move to…" keep reading the **full** board, the focus rules do not change (FR-001, FR-002, FR-011, FR-012, FR-014 to FR-016; US2-1 to US2-5, US2-7 to US2-9, US2-11, EC "Won and Lost of the last 30 days"; §6)
- [x] T020 [US2] Same page and `frontend/src/components/OpportunityFilters.jsx`, the drag: at `dragstart` the record is compared with `matches()` and the typed amount, without applying it first, because no card may move during a drag. A card that does not match is not dragged and the amount applies; one that matches is dragged, and the amount applies at `drop` or `dragend`. `endDrag()` also at every `mousedown`. No clean-up after a render without the dragged card: no load can run during a drag (§4). Also touches: the drop still starts `requestMove` with `setTimeout`, so the filters are read from a ref (FR-015, FR-018, D15; US3-9, US3-10; §4)
- [x] T021 [US2] Same page, the notice: data-model.md §5 `stage`; only in `reloadAfterMove` after a **saved** move with a good reload; gone at the next move, another view, a changed or cleared filter (a new `filters` object, T009; so not by going through an amount field with Tab); not by the order, "Filters" or the stage on a phone. In the message area, neutral, without `role="alert"`. One `role="status"` with the notice and, visually hidden, the number of all columns or the message for no match. **1 new text**: "Moved to {stage}. …", the stage with `tw`. Also touches: 003 §13 (a): the height of the area is measured before the focus is set; the red message keeps its place and `role="alert"` (FR-016, FR-017, FR-019, FR-020, D12, D13; US2-6, US2-12, US2-13, US3-5, EC "cannot be loaded again after a move"; §7)
- [x] T022 [US3] `frontend/src/styles.css`: `alert-notice` (grey), the controls on the board (only new classes; the three own rules of T012 count here too: closed fields, `fieldset`, checkbox), `scroll-margin-top` also for `input` and `select` of the board. Also touches: `.alert` is shared by the whole app and does not change (FR-017, FR-021; US3-7; §7, §9)

### Proof

- [x] T023 The commands of T013 again, results into "Results". `texts:list` adds 1 new text; other lines of the word list may only move. No change in `backend/app`, `MoveToMenu.jsx`, `LostDialog.jsx`, `ReopenDialog.jsx` (FR-015, FR-020, SC-007)
- [x] T024 (VS Code) B6 to B9, and A8 once more, because T020 changes the shared file. What fails is fixed, and T023 runs again (FR-011 to FR-021; US2-1 to US2-9, US2-11 to US2-13, US3-4 to US3-7, US3-9, US3-10; SC-002, SC-006)
- [x] T025 **(developer)** Read the new line "Moved to {stage}. …" in `specs/015-japanese/word-list.md`, before the round in the browser (FR-020) (2026-12-30) all correct
- [x] T026 **(developer)** B1 to B5, in Japanese, about 13 minutes, with a real drag by mouse, Narrator, a blocked request and the empty board as Sato (US2-1 to US2-9, US2-11 to US2-13, US3-5, US3-9, US3-10) (2026-12-30) all correct

**Stop 2**: report and stop. Both pages work; after Back they still open with the defaults.

---

## Phase 3: Back, Forward and refresh (US1, US2)

**Goal**: the values of both pages are there again after Back, Forward and a refresh, and never for another user.

**Independent test**: `npm test`, then C1 to C8.

### Tests

- [x] T027 [US1] `frontend/tests/opportunityFilters.test.js`, part 3: `toSaved` and `readSaved` (there and back for both pages; no name in the kept values; another user; another page; each value broken; `null`, a text, a number; "from" above "to") and `dropUnknown` (an owner, Account or stage that is gone; the name comes from the record; the stages are a list of names, `[]` when they failed). Run `npm test` once: only the new tests are red; note them (FR-001, FR-007, FR-014, D10, D11, D20; US1-13 to US1-15, US1-17, US2-10)

### Code

- [x] T028 [US1] `frontend/src/opportunityFilters.js`: `toSaved`, `readSaved`, `dropUnknown`. data-model.md §4 `user`, `page`, `sort`, `open`, `stage`, `owner`, `account`, `amountFrom`, `amountTo`, `dateFrom`, `dateTo`, `overdue`, `query`, `view`. Then `npm test` is green (FR-007, FR-014; US1-13 to US1-15, US1-17, US2-10; §3)
- [x] T029 [US1] `frontend/src/components/OpportunityFilters.jsx`, the history entry, exactly as research §3 (FR-014, FR-022, D10, D18; US1-13 to US1-15, US2-10, EC "goes from the list to the board"):
  - reading while rendering, **without any side effect**, because `StrictMode` calls initial functions twice;
  - writing in a layout effect after every change of a value or of `location.key`, only when the key of the entry is the one of the page, with the user id from the opening; inside `try`;
  - a typed address: **once, when the module is loaded, before React renders**, remove our key from the entry shown at this moment, only when the browser says `navigate`. Never at the first display of a page;
  - **a jump to another entry of the same page** (`location.key` changes while the page is open): the entry has values of this page and this user → the page starts again from it, with a new `key` for the inner page; it has none (the menu entry of the open page) → the page stays and writes its values. A running request or move of the old page is ignored as when a page is left (`cancelled`, `mounted`, `dropTimer`). Both pages use it in T030 and T031;
  - also touches: the values of React Router in the entry are copied; `RequireLogin.jsx`, `Layout.jsx`, `auth.jsx` and `main.jsx` do not change and do not react (no `/me`)
- [x] T030 [US1] `frontend/src/pages/OpportunitiesPage.jsx`: the kept search is used for the first request; with the first answer `dropUnknown` runs in the same step in which the controls appear; before it only "Loading…", without a name; a kept stage goes to "All stages" when the stages failed; `dropUnknown` gets the stage **names** of T008. Also touches: the search box shows the kept search by its `value` (FR-001, FR-007, FR-014, D11, D17, D20; US1-13, US1-14, US1-17, EC "names only when the fresh ones are loaded"; §3, §8)
- [x] T031 [US2] `frontend/src/pages/OpportunityBoardPage.jsx`: the kept view is used for the first request (`view` and `viewRef`), `dropUnknown` with the first answer, the stage on a phone starts with New. Also touches: a failed change of the view puts the view back, so the entry is written again; 003 FR-025 gets its note in T041 (FR-007, FR-014, D10, D11; US2-10; §3)

### Proof

- [x] T032 The commands of T013 again, results into "Results". No new text; new technical words only as exceptions with a reason. `texts:list` adds no text; lines of the word list may only move (FR-020, SC-007)
- [x] T033 (VS Code) C6 to C8 on the built page, C6 also once with `npm run dev`, because only there `StrictMode` does things twice. What fails is fixed, and T032 runs again (FR-007, FR-014, FR-022; US1-1, US1-13 to US1-15, US1-17, US2-1, US2-10, US3-9; SC-003)
- [x] T034 **(developer)** C1 to C5, in Japanese, about 10 minutes. In C2 write down what Edge does with the same address (D18) (US1-1, US1-13 to US1-15, US1-17, US2-10). (2026-12-30) all correct. C2: the same address opened again with Enter in Edge: the filters stayed, as after a refresh (D18)

**Stop 3**: report and stop.

---

## Phase 4: Final phase

**Goal**: fast, reviewed, proved, documented, Converged and merged.

- [x] T035 (VS Code) D1, the speed with 1,000 invented answers on the list and on the board; times into "Results". Before the reviews, because a time over 1 second needs a memo for the card and the row (§10) in `frontend/src/pages/OpportunityBoardPage.jsx` and `frontend/src/pages/OpportunitiesPage.jsx` (SC-005) (2026-12-31) all under 1 second
- [x] T036 [P] (2026-12-31: 3 small findings) `/code-review high`, in its own chat, **report only**. Areas: the finished press and every other end of it; the full and the shown board; the drag and its clean-up; the notice; the history entry, `StrictMode` and the typed address; the first load with a failed request; the tests: what could pass by mistake
- [x] T037 [P] (2026-12-31: no findings) `/security-review`, in its own chat, **report only**. Areas: names or numbers that hint at hidden records (choices, messages, notice, after Back); the kept values of another user; broken kept values; no rule for a role in the screen
- [x] T038 (2026-12-31: all 3 fixed) Sort the findings with the developer, then **one** fix step: a test first where one is possible, the spec first if a rule changes. The checks of a changed screen are repeated
- [x] T039 (2026-12-31) Everything once more, after the fixes: the full suite **once, in the background**, with no other pytest beside it; then the commands of T013 without pytest. Numbers into "Results". `git diff --stat main -- backend` shows only the new `backend/tests/test_amount_cases.py` (FR-023, SC-007)

  ```powershell
  cd backend
  uv run pytest
  ```

- [x] T040 **(developer)** D2 to D4, about 10 minutes, then the clean-up of quickstart section 6: first the command that shows, then the one that deletes (FR-015, FR-023; US2-8, US3-9, US3-10) (2026-12-31) all correct, in Chrome; the rounds before were in Edge. The test data is deleted
- [x] T041 `specs/003-opportunities/spec.md`: the dated note that 011 is built, one line at each: US1-12, US1-13, US2-3, US2-4, US2-15, US9-4, US9-5, FR-005, FR-006, FR-020, FR-021, FR-024, FR-025, FR-038. Nothing else in it changes
- [x] T042 Documents: `PROJECT_CONTEXT.md` (the 011 row, at most 600 characters; build order: 011 done, 007 now; "Finished features"; section 4, "010 Demo data": one line that the demo needs the records named in `specs/011-opportunity-filters/spec.md`, "Connected effects"), `PROJECT_HISTORY.md` (a few lines at the end, with the date), `README.md` (011 done, 007 next). *(2026-12-31: 008 comes next, not 007; decided by the developer on 2026-12-30)*
- [x] T043 `/speckit-converge`. New tasks are done and it runs again until it says Converged; then "Converged" goes into the 011 row of `PROJECT_CONTEXT.md` (2026-12-31: the first run found T045, the second says Converged: 23 FR, 7 SC, 40 scenarios, 17 edge cases, D1 to D21, the plan and the 6 principles of the constitution checked, no findings; `npm test` 165 passed, `texts:check` OK)
- [x] T044 **(developer)** The pull request and the merge into `main`. 007 starts only after it. *(2026-12-31: 008 comes next, not 007)* (2026-12-31) pull request #9, merge commit 9f6e2ee

---

## Dependencies

- The phases run in their order: 1, 2, 3, 4. Phase 3 can be left out without breaking phases 1 and 2.
- **Phase 1**: T001 to T003 before T004, T004 before T005. Then T005, T006, T008, T009, T010, T011, T012, T013, T014 in this order; T007 before T009. T013 before T015, T014 and T015 before T016.
- **Phase 2**: T017 to T024 in this order. T023 before T025, T024 and T025 before T026.
- **Phase 3**: T027 to T034 in this order.
- **Phase 4**: T035 before T036 and T037, both before T038, then T039 to T044 in this order.
- **Parallel** ([P]): T002 and T003 (other files). T007 beside T005 and T006. T036 and T037 may run at the same time, because they only read and run no tests.
- **Smallest useful result**: phase 1. It has the stage filter, the must-have of the training guide.

## Results

Filled in while building.

**Red before the change**

| Task | Red | Already green, and why |
|---|---|---|
| T002 (made wrong on purpose) | 2 of 51: the case `007` with a wrong number, the case `1.5` with a wrong message. Put back: 51 passed | All 51 before that: `fields.amount` exists already |
| T004 | `npm test`: 115 of 116 (the function is missing) | 1: "the shared list has cases" reads only the JSON. `test_amount_cases.py`: 51 passed, as in T002 |
| T005, T008, T009, T011 (texts) | `texts:check` named exactly the new texts: 2, 12, 4 and 1 = 19 | After adding them it was green each time. `npm test` after T005: 87 passed, 29 red (the functions of T006); after T006: 116 passed |
| T017 | `npm test`: 11 of 127, all of `filterBoard` (8) and `movedCardIsHidden` (3): the functions are missing | 116: the tests of phase 1, whose code exists. After T018: 127 passed |
| T021 (texts) | `texts:check` named exactly 1 new text, "Moved to {stage}. …" (and the word `"true"` of `aria-atomic`, now written as `{true}`, so no exception) | After adding the text it was green. T019 and T020 have no new text and were green |
| T038 (finding 1) | `npm test`: all 5 new tests of `keepMessages`, because the function was missing. With the old rule in the new function 2 of the 5 were red: "another error now" and "each field by itself" | 160: the tests of phases 1 to 3. With the old rule also the other 3 new ones, which that rule already did right. After the fix: 165 passed |
| T027 | `npm test`: 33 of 160, all of `toSaved` (4), `readSaved` (21), `isSavedFor` (1) and `dropUnknown` (7): the functions are missing | 127: the tests of phases 1 and 2, whose code exists. After T028: 160 passed |

**Other results**

| Task | Result |
|---|---|
| T013 | `npm test` 116 passed. `texts:check` OK: 68 files, 271 texts, 86 messages of the server. `texts:prove` OK: 790 proofs. `texts:list`: 19 new texts, equal to the table of the spec; only "1 Opportunity" and "{count} Opportunities" moved. Build OK. `test_amount_cases.py` 51 passed, `test_texts.py` 18 passed. No change in `backend/app`, `AccountDetailPage.jsx`, `ActivitiesPage.jsx`, `opportunityChoices.js` and the board |
| T014 | On the last build: A6 108, A7 77, A8 74 (mouse and touch), A9 117, A10 9 checks passed; A11 36 of 36 pictures equal to `main` in HTML and look (Account page and its Opportunities, Activities page, also the board and the form; 3 widths, 2 languages). **Found and fixed**: (1) A6: after a finished click, an amount left at that moment applied late; (2) A8: with a typed amount, a click on the box "Overdue only" did not change the box (research §4); (3) A9: an empty gap above "Filters" when the buttons stand in their own line (375 and 768 px). **Not explained**: one run of A6, with eight browsers at the same time, had 5 red checks after "Clear search". 7 later runs were green, and 1,980 of 1,980 clicks on this button worked under the same load |
| T023 | `npm test` 127 passed. `texts:check` OK: 68 files, 272 texts, 86 messages of the server. `texts:prove` OK: 792 proofs. `texts:list`: 1 new text; "1 Opportunity", "{count} Opportunities" and "No Opportunities match the filters." only moved. Build OK. `test_amount_cases.py` 51 passed, `test_texts.py` 18 passed. No change in `backend/app`, `MoveToMenu.jsx`, `LostDialog.jsx`, `ReopenDialog.jsx`, `opportunityChoices.js`; no new exception in `texts.mjs` |
| T024 | On the last build: B6 63, B7 66, B8 45, B9 75, A8 58 checks passed (A8 on the list and on the board, mouse and touch). The moves of 003 without a filter: 462 of 462 comparisons with the board before this phase are equal (24 cases: HTML, places, focus, messages, requests, questions). **Found while building and fixed**: the amount applied at `drop` before the board had handled the drop. When the drop was on a card that the amount removes, the move was lost. Proved with a changed copy: the move is not sent there (research §4). The other red checks were mistakes of the check scripts (window too low, a simulated tap that did not arrive, a waiting time that was too short) |
| T032 | `npm test` 160 passed. `texts:check` OK: 68 files, 272 texts, 86 messages of the server. `texts:prove` OK: 792 proofs. `texts:list`: no new text; the four orders of "Sort by" only moved. Build OK. `test_amount_cases.py` 51 passed, `test_texts.py` 18 passed. No change in `backend`, `RequireLogin.jsx`, `Layout.jsx`, `auth.jsx`, `main.jsx`, `SearchBox.jsx`, `MoveToMenu.jsx`, `LostDialog.jsx`, `ReopenDialog.jsx`, `opportunityChoices.js`. New exceptions in `texts.mjs`: only technical words, each with a reason |
| T033 | On the last build: C6 137 checks passed, with `npm run dev` also 137; C7 72, C8 14, A8 20, B7 11 passed. The four extra cases are in C6: (a) a date changed after Back, (b) "Clear filters" after Back, (c) a jump while the Lost question is open, while its request runs and with the Reopen question, (d) a broken stage on the board. **Proof that C6 can fail**, with changed copies in the memory of `npm run dev`: without the `key`, without the comparison of the keys, with empty amounts after Back, without the removal at a typed address and without `dropUnknown`, each one gave red checks. The comparison of the keys was not noticed at first; the missing case was added. A normal effect in place of the layout effect gave no red check: `flushSync` finishes both. **No mistake in the code found**; the red checks on the way were mistakes of the check scripts. **Not repeated**: A6, A7, A9 to A11, B6, B8, B9. Of A8: a release on a disabled button or outside the window, and touch on a name that does not match. Of B7: touch on "Move to…", a drag ended with Escape or outside the board, a cancelled question and the refusals. In headless Edge the same address again says `navigate`, so the defaults come; what Enter in a real address bar does is C2 |
| T035 (limit 1 s) | A new build in headless Edge at 1280 px, 1,000 invented Opportunities (all stages, equal and empty amounts; on the board every card with "Move to…"), nothing in a database. Each change 5 times, from the change until the second frame after it; middle / slowest in ms. **List**: closing date earliest first 71 / 91, latest first 72 / 87, amount highest first 76 / 97, lowest first 66 / 86; one owner (125 shown) 18 / 23; "Clear filters" 70 / 79; an amount with Enter (172 shown) 24 / 30. **Board**: 102 / 123, 109 / 115, 106 / 124, 97 / 103; 20 / 31; 93 / 99; 24 / 29. The slowest of all: 124 ms, so no memo is needed. In all 70 measurements the shown records and their order were the expected ones. Typing an amount changed no row and no card (5 times on each page) |
| T038 | **1.** A shown message stays only when it is still exactly the error of its field: `keepMessages` in `opportunityFilters.js`. A7 with the new line on the old build: 4 checks red (2 on the list, 2 on the board). **2.** The list shows only "Loading…" until the answer of the new search is there. On the old build 30 of 30 times "No Opportunities yet." after "Clear search" (12 checks red), on the new one never (43 passed), also with a failed request, a search after another search and a new search before the answer. No extra request. **3.** FR-005 "the other filters must not shorten the choices" is now in A6, on the list and on the board: it was right already. Accepted points: research §3 and §7 |
| T039 | Full suite once, after the fixes: **4704 passed** in 8:56 (4653 of 013 and the 51 of `test_amount_cases.py`). `npm test` 165 passed. `texts:check` OK: 68 files, 272 texts, 86 messages of the server. `texts:prove` OK: 792 proofs. `texts:list`: no change of the word list. Build OK. `git diff --stat main -- backend`: only `test_amount_cases.py`. On the last build in headless Edge: A6 40, A7 51 (the wrong dates on the list and the board), C6 short round on the list 13 (Back, Forward, refresh, a slow answer, "Clear search" after a refresh) and finding 2 43 checks passed. The red checks on the way were mistakes of the check scripts (order of day and month, a wrong invented answer, no "Clear filters" button when nothing applies) |
| T040 | D2 to D5 correct, done by the developer in Chrome (2026-12-31). The clean-up is done: the test data is deleted |
| T045 | Measured in headless Edge 159, list and board, both date fields: when "Clear" in the calendar of the browser empties a half date, the page gets none of 151 listened events. `value` stays `""`, `badInput` goes from `true` to `false`. The developer saw the same in Chrome with a real mouse. No wrong filter ever applies. Accepted (D21; research §5), no code changed |

## Coverage

| Requirement | Tasks; checks | Requirement | Tasks; checks |
|---|---|---|---|
| FR-001 | T008, T011, T019, T027, T030; A6, A10, B1, C8 | FR-013 | T002, T003, T005, T009, T045; A5, A7 |
| FR-002 | T003, T006, T011, T019; A4, A6, B6 | FR-014 | T011, T019, T027 to T031; A4, A12, B3, B6, C1 to C3, C6 |
| FR-003 | T003, T005, T006, T009; A3, A4, A6 | FR-015 | T010, T019, T020, T023; B4, B7, D4 |
| FR-004 | T003, T006; A3, A6 | FR-016 | T019, T021; B5, B8 |
| FR-005 | T003, T006, T008, T038; A4, A6, D5 | FR-017 | T017, T018, T021, T022; B5, B8 |
| FR-006 | T003, T006, T008, T011; A2, A3, A6 | FR-018 | T008 to T010, T020; A5, A7, A8, B7 |
| FR-007 | T003, T006, T008, T027, T028, T030, T031; A4, C4, C7 | FR-019 | T007 to T009, T011, T021; A9, A12, B5, B9 |
| FR-008 | T003, T006, T008, T009; A2, A7 | FR-020 | T005, T008, T009, T011, T013, T015, T021, T023, T025, T032; A9, A12, B9 |
| FR-009 | T003, T006, T008; A2, A6 | FR-021 | T012, T022; A9, A12, B9 |
| FR-010 | T003, T006, T011, T017, T018; A2, A6, B2 | FR-022 | T011, T029; A4, A9, C6, C7 |
| FR-011 | T011, T017 to T019; A1, A6, B2, B6 | FR-023 | T012, T013, T014, T039; A11, D3 |
| FR-012 | T011, T019; A3, A6, B3, B6 | | |

| Scenario | Tasks; checks | Scenario | Tasks; checks |
|---|---|---|---|
| US1-1 | T011, T029; A1, A6, C2, C6 | US2-4 | T017 to T019; B2, B6 |
| US1-2 | T003, T006, T008, T011; A2, A6 | US2-5 | T019; B3, B4, B6, B8 |
| US1-3 | T003, T006, T008, T011; A3, A6 | US2-6 | T017, T021; B5, B8 |
| US1-4 | T003, T006, T009, T011; A3, A6 | US2-7 | T017, T019; B4, B8 |
| US1-5 | T003, T006, T009, T011; A4, A6 | US2-8 | T019; B4, B7, D4 |
| US1-6, 1-7 | T003, T006, T011; A2, A6 | US2-9 | T019; B3 (the empty board, Sato), B6 |
| US1-8 | T006, T011; A4, A6 | US2-10 | T027 to T029, T031; C3, C6 |
| US1-9 | T011; A3, A6, section 2 (the empty list, Rin) | US2-11 | T019; B3, B6 |
| US1-10 | T006, T008, T011; A2, A6, A7 | US2-12 | T021; B5, B8 |
| US1-11 | T003, T006, T008, T011; A4, A6 | US2-13 | T017, T018, T021; B5, B8 |
| US1-12 | T011; A4, A6 | US3-1 | T002, T003, T005, T009; A5, A7 |
| US1-13 | T027 to T030; C1, C6 | US3-2 | T003, T005, T009; A5, A7 |
| US1-14 | T027 to T030; C1, C6 | US3-3 | T002, T003, T005, T009; A3, A7 |
| US1-15 | T027 to T029; C5, C7 | US3-4 | T008; A9, A12, B9 |
| US1-16 | T003, T006, T008, T011; A4, A6 | US3-5 | T007, T009, T021; A9, B5, B9 |
| US1-17 | T027, T028, T030; C4, C7 | US3-6 | T009, T013; A9, A12, B9 |
| US2-1 | T019; B1, B6, C6 | US3-7 | T012, T022; A9, A12, B9 |
| US2-2 | T017 to T019; B2, B6 | US3-8 | T003, T005, T009, T045; A5, A7 |
| US2-3 | T017 to T019; B2, B6 | US3-9 | T010, T020; A5, A8, B4, B7, C6 |
| | | US3-10 | T020; B4, B7 |

| Edge case (in the order of the spec) | Tasks; checks |
|---|---|
| A chosen owner or Account is no longer loaded | T003, T006, T008; A4, A6, B3 |
| After Back, names only with the fresh Opportunities | T030, T031; C7 |
| Two owners or Accounts with the same name | T003, T006; A6 |
| Filters that never match together | T011, T019; A6 |
| The board has only 30 days of Won and Lost | T019 (nothing to build: each page uses its own answer); B1 |
| Open past midnight | T006 (uses `is_overdue` of the last load, no date of the device); read in T036 |
| A search finds nothing while filters are active | T011; A6 |
| "Filters" is closed with a wrong limit in it | T009; A7 |
| A date that is wrong, an amount above the maximum | T002, T003, T005, T009; A5, A7 |
| The board cannot be loaded again after a move | T021; B5, B8 |
| From the list to the board and back | T029 to T031; C2, C6 |
| The menu entry of the page that is open | T029; C6 |
| Back or Forward directly to another entry of the same page | T029 to T031; C6 |
| An amount field is left by pressing on a link | T010, T029; A8, C6 |
| Released outside the window or on a disabled button, the window loses the focus | T010; A8, B7 |
| The same address opened again (D18) | T029; C2, C6 |
| The stages cannot be loaded (D20) | T008, T011, T027, T030; A10, C8 |

| Success criterion | Tasks; checks | Success criterion | Tasks; checks |
|---|---|---|---|
| SC-001 | T003, T014; A2 to A4, A6, B6 | SC-005 | T003, T035; D1 |
| SC-002 | T014, T017, T024; A6, B2, B6 | SC-006 | T012, T014, T022, T024; A9, A12, B9 |
| SC-003 | T014, T033; A4, A6, C4, C7 | SC-007 | T001, T013, T023, T032, T039 |
| SC-004 | T016; A2, A3 | | |

## Phase 5: Convergence

- [x] T045 `frontend/src/components/OpportunityFilters.jsx`, `LimitFields`: when a half date with "Enter a valid date." is emptied with "Clear" in the calendar of the browser by mouse, remove the message at once, not only when the field is left. This way sends no `change` to React and no `keyup`. Prove it first red, then green, in the browser, for both date fields per FR-013, D14 (partial) (2026-12-31: accepted by the developer, D21; no code changed)
