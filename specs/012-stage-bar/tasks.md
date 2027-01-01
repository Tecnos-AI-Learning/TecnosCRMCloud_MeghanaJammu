---

description: "Task list for 012 Stage Bar"
---

# Tasks: Stage Bar

**Input**: `specs/012-stage-bar/`: [spec.md](./spec.md), [plan.md](./plan.md), [research.md](./research.md), [quickstart.md](./quickstart.md)

**Tests**: required (constitution V). The logic test is written before the code that it checks.

**Organization**: the 4 phases of plan.md, one for each user story and the last phase. "§" = a section of research.md. B1 to B5 = the browser checks in
quickstart section 2.

**Format**: `- [ ] ID [P?] [Story] Description`. **[P]** = the files do not overlap with other open tasks. **(developer)** = done by the developer, not by
the chat. Tasks for the whole feature have no story label.

## Rules

- **One phase = one chat.** At the start: read `CLAUDE.md`, `PROJECT_CONTEXT.md`, the constitution, the 012 documents and
  `specs/015-japanese/contracts/texts.md`. Check `git branch --show-current` = `012-stage-bar`.
- **Each build phase ends with a stop**: what was run, with the result, and a list of the changed files. The app works at the end of each phase.
- **Never read `backend/.env`.** Search only with the Grep, Glob and Read tools.
- **Commit, push and merge only when the developer says so.**
- **Tests during the build**: only the commands named in the tasks. The full suite runs once, in T023.
- **Old tests**: none becomes less strict and none is deleted. If one must change: stop and ask.
- **No** rare timing cases, measuring series or "broken copies".
- **The server does not change.** If a task seems to need it: stop and tell the developer.
- PowerShell 5.1: one command per line.

---

## Phase 1: Opportunity bar, PC and tablet (US1)

**Goal**: the page of an Opportunity shows the row of dots, and a click changes the stage.

**Independent test**: on a PC, move one Opportunity through all stages with the bar only, then reopen it.

- [X] T001 [US1] New `frontend/tests/stageBar.test.js`, before the code: each row of the spec's table for both kinds of record; what can be clicked with edit, without convert, with no right, and locked; the next stage, the step number and "Other stages" (FR-001 to FR-003, FR-006, FR-012, FR-013, FR-017 to FR-019; US1-1, US1-8, US1-9, US2-4, US2-5, US3-1 to US3-6; SC-003)
- [X] T002 [US1] New `frontend/src/stageBar.js`, without React, as in plan.md, "`stageBar.js`": both server lists in one form, steps, end mark, what can be clicked, next stage, step number, "Other stages". "Locked" disables and never removes. T001 is green after it (the same items as T001; §1)
- [X] T003 [P] [US1] `frontend/src/components/Icons.jsx`: the check mark and the ✕, made with `makeIcon` like the others, from the package that is already used (FR-005; D3, D13)
- [X] T004 [US1] New `frontend/src/components/StageBar.jsx` with the properties of plan.md: the group "Stage", the ordered list, the end mark beside it, real buttons or text, the link for Converted, `aria-current`, "{stage}, finished" and the hidden sentence. The two rules for a double tap hold for every button and for the link; the 500 ms start when `savedStage` is set. On a phone it shows nothing until T015 (FR-001, FR-002, FR-005, FR-006, FR-011 to FR-013, FR-016; US1-1, US1-8, US1-9; §1, §4, §5)
- [X] T005 [US1] `frontend/src/styles.css`: the row of dots with the half lines, widths by content, names on one line at 14 px. The thin frame from 1024 px, none from 768 to 1023 px. Wine red for the progress, dark grey for the coloured end mark, no burnt orange, only existing variables (FR-004, FR-005; D13, D15; SC-005; §6)
- [X] T006 [US1] `frontend/src/pages/OpportunityDetailPage.jsx`, showing the bar: `loadStages()` in its own effect (a failure is silent: no bar), then `StageBar` directly under the name, its buttons and `UndoBar`, above `VisitSummary`. It gets `allowed.edit` and `locked`; the buttons at the top and the stage in the details stay (FR-001, FR-004, FR-010, FR-012, FR-013; US1-1, US1-9; §7)
- [X] T007 [US1] Same file, the clicks: `chooseStage(stage, element)` with the four actions of plan.md; an open stage is saved with `POST /opportunities/{id}/move`, then `showSaved` or `handleFailure`; `savedStage` is set after a saved move and emptied in `startAction` (FR-007, FR-008, FR-013 to FR-016; US1-2 to US1-6, US1-10; §2, §5)
- [X] T008 [US1] Same file, the dialogs: `dialog` keeps the name, the clicked element and the chosen stage, also for the buttons at the top (their own element, no stage), so the two button refs go away. Reopen from the bar starts with the clicked stage. After Cancel the heading gets the focus if the element is gone. The header comment describes T006 to T008 (FR-009, FR-010, FR-015; US1-4, US1-6, US1-7; §3)
- [X] T009 [US1] The 2 approved texts "{stage}, finished" and "Stage changed to {stage}." in `frontend/src/i18n/ja.json`, exactly as in the spec; in `frontend/scripts/texts.mjs` only the exceptions that `texts:check` asks for, each with its reason; then `npm run texts:list` writes `specs/015-japanese/word-list.md` (FR-016, FR-021; D10, D11, D14)
- [X] T010 [US1] In `frontend`, one after the other: `npm test`, `npm run texts:check`, `npm run texts:prove`, `npm run build`. Numbers into "Results" (SC-003, FR-021)

**Checkpoint 1**: on a PC the bar of an Opportunity works in both languages; the Lead page and the phone are as before. **Stop and report.**
**(developer)** a short look at the bar on an Opportunity page on the PC, in both languages, before phase 2 starts. Changes of the look are made in the
same chat.

---

## Phase 2: Lead bar, PC and tablet (US2)

**Goal**: the Lead page has the same bar, with Not a fit as the end mark and Converted as a link.

**Independent test**: on a PC, move one Lead to Qualified with the bar, mark it as Not a fit, reopen it and open the Convert page.

- [X] T011 [P] [US2] `backend/tests/test_lead_stages.py`, one new test beside `test_open_stage_changes_also_backwards`: an edit with only `opened_stage` and `stage` changes the stage and no other field, except "Last changed". It must pass without a change of the server; if not, stop (FR-007; US2-1)
- [X] T012 [P] [US2] `frontend/src/components/LeadReopenDialog.jsx`: a starting value `initialStage`, as in `ReopenDialog.jsx`: the stage is chosen and the warning is shown at once. Without it the question is as today. Also its header comment (FR-009, FR-010; US2-4)
- [X] T013 [US2] `frontend/src/pages/LeadDetailPage.jsx`: first move the lines for a saved Lead out of `handleDialogClose` into `showSaved`, with the same result. Then the bar as in T006 to T008: `loadLeadLists()`, `PATCH /leads/{id}` with only `opened_stage` and `stage`, `chooseStage`, `dialog`, `savedStage`, the focus after Cancel. Converted opens the Convert page with the rule of the link at the top and needs `allowed.convert`. Also the header comment (FR-001, FR-002, FR-004, FR-006 to FR-010, FR-012 to FR-016; US2-1 to US2-6; §2, §3, §5, §7)
- [X] T014 [US2] In `backend`: `uv run pytest tests/test_lead_stages.py`. In `frontend`: `npm run texts:check`, `npm run build`. `frontend/scripts/texts.mjs` only if `texts:check` asks for an exception, with its reason. Numbers into "Results" (FR-007, FR-021)

**Checkpoint 2**: both pages have the bar on a PC; the phone is as before. **Stop and report.**

---

## Phase 3: The phone form on both pages (US3)

**Goal**: on a phone the stage in words, "Step … of …", the segments, one button for the next step and the list "Other stages".

**Independent test**: at 375 px, do the steps of User Stories 1 and 2 with the button and the list.

- [X] T015 [US3] `frontend/src/components/StageBar.jsx`, the phone form with `useIsPhone`: name, step, segments, "Move to …" and "Other stages". The list works like `MoveToMenu`: closed at first, Escape closes it with the focus on its button; it closes when the stage changes and stays open behind a question. Both rules for a double tap also hold for "Move to …", the entries of the list and the link to the Convert page (FR-006, FR-008, FR-009, FR-011 to FR-013, FR-015 to FR-019; US3-1 to US3-7; D4, D12; §4)
- [X] T016 [US3] `frontend/src/styles.css`: the phone form up to 767 px, segments in wine red or empty, a large button, long names wrap, nothing scrolls to the side at 375 px (FR-005, FR-017, FR-020; US3-1; SC-005)
- [X] T017 [US3] The 3 approved texts "Step {step} of {count}", "Move to {stage}" and "Other stages" in `frontend/src/i18n/ja.json`, exactly as in the spec; `frontend/scripts/texts.mjs` only if `texts:check` asks for it; `npm run texts:list` writes `specs/015-japanese/word-list.md` (FR-017 to FR-019, FR-021; D14)
- [X] T018 [US3] The commands of quickstart section 1, one after the other. Numbers into "Results" (SC-003, FR-021)
- [X] T019 [US3] **One** headless Edge run with the built page and invented answers, **at most 10 minutes**, only the points in plan.md, "Tests": the widths in both languages, the focus after Cancel (also with a button at the top), the double tap. Red twice or stuck: stop and tell the developer. Result into "Results" (FR-004, FR-011, FR-015, FR-020; US3-7; SC-005)

**Checkpoint 3**: both pages work on PC, tablet and phone in both languages. **Stop and report.**

---

## Phase 4: Last phase

**Goal**: checked, reviewed, proved, documented, Converged and merged.

- [X] T020 **(developer)** B1 to B5 in quickstart section 2. Result into "Results" (US1-1 to US1-10, US2-1 to US2-6, US3-1 to US3-7; FR-001 to FR-021; SC-001 to SC-005). Then the commit, when the developer says so: the reviews read the committed branch
- [X] T021 `/code-review high` and `/security-review`, **each in its own chat, report only**. Areas: what can be clicked for each state and right; the lock; the focus after Cancel; the double tap; a refusal and the new load; `showSaved` on the Lead page
- [X] T022 One fix step, only for the findings that the developer chose: the spec first if a rule changes, a test first where one is possible. Run only the tests of the touched files
- [X] T023 The full suite **once**, in the background, with a time limit of 30 minutes (10 to 17 are normal): `uv run pytest` in `backend`. After it, in `frontend`: `npm test`, `npm run texts:check`, `npm run texts:prove`, `npm run build`. `git diff --stat main -- backend/tests` shows only `test_lead_stages.py`, with only new lines. Numbers into "Results" (SC-006)
- [X] T024 Documents. Dated notes as in the spec, "Dated notes in older specs": `specs/003-opportunities/spec.md` (FR-003, FR-018, FR-019) and `specs/004-leads/spec.md` (the stage table, FR-005, FR-009). `PROJECT_CONTEXT.md`: the 012 row (at most 600 characters), the build order, and the open point "the dated note in the 004 spec". `PROJECT_HISTORY.md`: a few lines at the end, with the date. `README.md`: the line of 012 to "done" (the line of 009 part 2 is corrected earlier, in the first commit of 012)
- [X] T025 `/speckit-converge`. New tasks are done, and it runs again until it says Converged; then "Converged" goes into the 012 row of `PROJECT_CONTEXT.md`. After it, **(developer)** the pull request and the merge into `main`

**Checkpoint 4**: 012 is merged and the app works. **Stop and report.**

---

## Dependencies

- The phases run in their order, and the tasks of a phase run in the order of their numbers. US2 and US3 use the component of US1.
- T001 before T002. T010 and the developer's look (Checkpoint 1) before phase 2, T014 before phase 3, T019 before T020. The commit in T020 before T021. T023 after T022.
- **Parallel** ([P], writing only, never running tests): T003 beside T001 and T002; T011 beside T012. T021: the two chats may run at the same time,
  because they only read.
- **Smallest useful result**: US1 (phase 1). All is merged once, after Converged.

## Results

Filled in while building.

| Task | Result |
|---|---|
| T001, T002 | 2027-01-02: first red (`stageBar.js` did not exist), then green: 15 new tests |
| T010 | 2027-01-02: `npm test` 253 passed, 0 failed (238 before). `texts:check` OK: 78 files, 311 texts, 92 messages of the server. `texts:prove` OK: 874 proofs, 315 texts. `npm run build` OK. No pytest and no browser run in this phase |
| Checkpoint 1 | 2027-01-02: the developer's short look at the bar after phase 1: OK |
| T011 | 2027-01-02: the new test passed at once, without a change of the server |
| T014 | 2027-01-02: `uv run pytest tests/test_lead_stages.py` 151 passed, 0 failed (150 before). `npm test` 253 passed, 0 failed. `texts:check` OK: 78 files, 311 texts, 92 messages of the server; no new exception. `npm run build` OK. No browser run in this phase |
| T015 to T017 | 2027-01-02: built. No new exception in `texts.mjs`. Not in the plan: the arrow on "Other stages" is one more name in `Icons.jsx` (`OpenListIcon`, an icon that was already used) |
| T018 | 2027-01-02: `uv run pytest tests/test_lead_stages.py tests/test_texts.py` 169 passed, 0 failed. `npm test` 253 passed, 0 failed. `texts:check` OK: 78 files, 314 texts, 92 messages of the server (at first red with 5 places in `StageBar.jsx`; the code was changed, not the check). `texts:prove` OK: 880 proofs, 318 texts. `texts:list` wrote the 3 new texts. `npm run build` OK, also after the last change of the styles. `npm test`, `texts:prove` and the build ran at the same time |
| T019 | 2027-01-02: headless Edge, built page, invented answers, well under the 10 minutes, script included: 19 checks, all OK. **Widths**: both pages at 375 (list open), 768 (menu open) and 1280 px in both languages: nothing scrolls to the side, no name is cut off or covers another. **Cancel**: the focus is back on "Lost" in the phone list (still open), on the dot Proposal of a Lost Opportunity on the PC, and on "Mark as Not a fit" at the top. **Double tap** at 375 px, 120 ms apart, with details 1 and 2 and with 1 and 1: one request each; the second tap hit "Move to Won" and "Move to Converted", and no question and no Convert page opened. The script was started 4 times: twice it stopped because of a mistake in the script, once complete, and once complete again after a small change of the button padding |
| T020 | 2027-01-02: the developer's browser checks B1 to B5 with the demo data, in a shortened form: all OK. The widths and the Japanese names at 768 and 1280 px were not repeated by hand, because the Edge run (T019) checked them. B5 by hand: the double tap at 375 px and the list with the keyboard, on an Opportunity |
| T021 | 2027-01-02: `/security-review`: no findings. `/code-review high`: three findings, all about a double tap on a phone. The developer decided: fix 1 and 2, accept 3 (spec, Assumptions) |
| T022 | 2027-01-02: **Fix 1**, `ActionDialog.jsx`: a click or tap on the confirm button is ignored in the first 500 ms after the opening; the keyboard always works. **Fix 2**, `StageBar.jsx`: the 500 ms start at every change of the record's stage, not at the first display. **No automatic test** for both, because they need a browser. **Checked by hand** by the developer on 2027-01-02 with the demo data, as Ken, in the phone view at 375 px, on a Lead that is Not a fit, both OK: after "Other stages" and a quick double tap on New the question stayed open; after a quick double tap on Reopen in the question the Lead was in New, not in Contacted. Not checked by hand: the pause on the board and in the questions for Lost and Not a fit (the same dialog). The Edge run (T019) was before these fixes and was not repeated |
| T023 | 2027-01-02: `uv run pytest` 5824 passed, 0 failed, in 10:16 (5823 before 012). In `frontend`, after the fixes and before the full suite; no code changed after them: `npm test` 253 passed, 0 failed; `texts:check` OK: 78 files, 314 texts, 92 messages of the server; `texts:prove` OK: 880 proofs, 318 texts; `npm run build` OK. `git diff --stat main -- backend/tests`: only `test_lead_stages.py`, 12 new lines, none removed |
| T024 | 2027-01-02: dated notes in 003 (FR-003, FR-018, FR-019, and FR-024 for fix 1) and 004 (stage table, FR-005, FR-009); `PROJECT_CONTEXT.md`, `PROJECT_HISTORY.md`, `README.md` |
| T025 | 2027-01-02: `/speckit-converge`: Converged, no gaps. The code was read and compared with the documents; no test was run in this step. The pull request and the merge are done by the developer after it |

## Coverage

| Requirement | Tasks | Requirement | Tasks |
|---|---|---|---|
| FR-001 | T001, T002, T004, T006, T013, T020 | FR-012 | T001, T002, T004, T006, T013, T015, T020 |
| FR-002 | T001, T002, T004, T013, T020 | FR-013 | T001, T002, T004, T006, T007, T013, T015, T020 |
| FR-003 | T001, T002, T020 | FR-014 | T007, T013, T020 |
| FR-004 | T005, T006, T013, T019, T020 | FR-015 | T007, T008, T013, T015, T019, T020 |
| FR-005 | T003 to T005, T016, T020 | FR-016 | T004, T007, T009, T013, T015, T020 |
| FR-006 | T001, T002, T004, T013, T015, T020 | FR-017 | T001, T002, T015 to T017, T020 |
| FR-007 | T007, T011, T013, T014, T020 | FR-018 | T001, T002, T015, T017, T020 |
| FR-008 | T007, T013, T015, T020 | FR-019 | T001, T002, T015, T017, T020 |
| FR-009 | T008, T012, T013, T015, T020 | FR-020 | T016, T019, T020 |
| FR-010 | T006, T008, T012, T013, T020 | FR-021 | T009, T010, T014, T017, T018, T020 |
| FR-011 | T004, T015, T019, T020 | | |

| Scenario | Tasks | Scenario | Tasks |
|---|---|---|---|
| US1-1 | T001, T002, T004, T006, T020 | US2-3 | T013, T020 |
| US1-2, US1-3, US1-5 | T007, T020 | US2-4 | T001, T002, T012, T013, T020 |
| US1-4, US1-6 | T007, T008, T020 | US2-5 | T001, T002, T013, T020 |
| US1-7 | T008, T020 | US2-6 | T013; the same code as US1-10, checked in B4 (T020) |
| US1-8, US1-9 | T001, T002, T004, T006 (US1-9), T020 | US3-1 | T001, T002, T015, T016, T020 |
| US1-10 | T007, T020 | US3-2 to US3-6 | T001, T002, T015, T020 |
| US2-1 | T011, T013, T020 | US3-7 | T015, T019, T020 |
| US2-2 | T013, T020 | | |

| Success criterion | Tasks | Success criterion | Tasks |
|---|---|---|---|
| SC-001, SC-002, SC-004 | T020 | SC-005 | T005, T016, T019, T020 |
| SC-003 | T001, T002, T010, T018, T020 | SC-006 | T023 |
