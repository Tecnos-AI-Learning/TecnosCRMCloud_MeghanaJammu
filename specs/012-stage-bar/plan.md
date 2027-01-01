# Implementation Plan: Stage Bar

**Branch**: `012-stage-bar` | **Date**: 2027-01-02 | **Spec**: [spec.md](./spec.md)

## Summary

- **One shared component**, `StageBar.jsx`, for both pages, and one file without React, `stageBar.js`, for its logic (research §1).
- **The pages keep all actions.** The bar only says which stage was clicked, and on which element. Saving uses the existing functions (§2).
- **No server change**: the code confirms that a Lead edit with only `opened_stage` and `stage` changes the stage alone.

Reasons and rejected choices: [research.md](./research.md). There is no `data-model.md` and no `contracts/`, because no data and no endpoint changes.

## Technical Context

- **Language**: JavaScript with Vite 8 and React 19; Python 3.13 only for one new test. **No new package**, no migration, no new setting.
- **Testing**: one new `npm test` file, one new pytest, `texts:check`, `texts:prove`; the 5 browser checks in [quickstart.md](./quickstart.md).
- **Platform**: as 015 (localhost, Chrome and Edge, 375 / 768 / 1280 px).
- **Limits**: frontend only; no old test is changed or deleted; no measuring series.
- **Size**: 1 component, 1 logic file, 2 pages, 1 dialog, 5 new texts, 2 new icons.

## Constitution Check

*GATE: checked before the research and again after the design.*

| Principle | How this plan complies | Result |
|---|---|---|
| I. Always working, in slices | The app works after each phase. Merged once, after Converged. | Pass |
| II. Spec first | Spec clarified (D1 to D15). No code before tasks.md is reviewed. | Pass |
| III. Security by default | No new endpoint or right. The bar reads `allowed`; the server checks again. | Pass |
| IV. Keep it simple | No package; the pages' existing functions are used. | Pass |
| V. Tested against the spec | Every scenario has a test or a check ("Coverage"). | Pass |
| VI. Original product | Our own form, colours and words (D1). | Pass |
| Technical constraints | One command per line; no new setting. | Pass |
| Workflow | `/speckit-clarify` done. **`/speckit-checklist` is not used**, because this is a small feature. `/speckit-analyze` is run. | Pass |

**After the design**: still Pass.

## Files that change

(n) = phase.

```text
frontend/
├── src/stageBar.js                      # new: the logic (1)
├── src/components/StageBar.jsx          # new: dots (1), phone form (3)
├── src/components/Icons.jsx             # check mark and ✕ (1)
├── src/pages/OpportunityDetailPage.jsx  # the bar; header comment (1)
├── src/pages/LeadDetailPage.jsx         # the bar; header comment (2)
├── src/components/LeadReopenDialog.jsx  # initialStage, as in ReopenDialog (2)
├── src/styles.css                       # (1), (3)
├── src/i18n/ja.json                     # the 5 approved texts (1), (3)
├── scripts/texts.mjs                    # exceptions for words that only the code reads (1), (3); (2) only if texts:check asks
└── tests/stageBar.test.js               # new (1)

backend/tests/test_lead_stages.py        # one new test; the old ones stay (2)
specs/015-japanese/word-list.md          # written by npm run texts:list (1), (3)
```

## Design

### `stageBar.js`

- Brings both server lists to one form, `{ stage, isOpen }`: the Opportunity list has `is_closed`, the Lead list has `is_open`.
- Gives for a record: the steps, each finished, current or empty; the end mark, coloured or empty; what can be clicked; the next stage; the step
  number; and the stages for "Other stages".
- The end mark is the last stage of the list, the last step is the one before it. Both server lists have this order.
- "What can be clicked" depends on the state and the rights, as in the table of the spec. "Locked" is separate: it disables, it never removes.

### `StageBar.jsx`

| It gets | Meaning |
|---|---|
| `kind` | "lead" or "opportunity": the group of the Japanese stage names |
| `stages`, `stage` | the list from the server, the stored English stage |
| `canEdit`, `canConvert`, `locked` | the rights and the lock of the page |
| `savedStage` | the English stage for the screen reader sentence, or `null` |
| `convertTo`, `onConvert` | only on the Lead page: the address of the Convert page; called when the link is followed |
| `onChoose(stage, element)` | the click, with the element that was really clicked |

- **PC and tablet**: a group named "Stage" with an ordered list of the steps, and the end mark beside the list, because it is not a step.
- **What can be clicked** is a button; while the page is locked it is disabled. Everything else is text.
- **Converted** is a link with the rule of the Convert link at the top: `aria-disabled` and no navigation while locked.
- **Screen reader**: `aria-current="step"` on the current step (`"true"` on a coloured end mark); "{stage}, finished" at a finished one.
- **Phone** (`useIsPhone`): name, "Step … of …", segments, "Move to …", "Other stages". The list works like `MoveToMenu`: inside the page, closed with
  Escape (focus on its button). It also closes when the record's stage changes, and stays open behind a question.

### The pages

- The stage list is loaded in its own effect, next to the record. If it fails, there is no bar and no message.
- `chooseStage(stage, element)` chooses the action:

| Record | Clicked | Action |
|---|---|---|
| open | open stage | `startAction`, busy, request, `showSaved` or `handleFailure` |
| open | Won | the existing `handleWon` |
| open | Lost / Not a fit | `openDialog` |
| closed | open stage | `openDialog` for Reopen, with this stage |

- The request is `POST /opportunities/{id}/move` with `stage`, or `PATCH /leads/{id}` with only `opened_stage` and `stage`.
- `LeadDetailPage.jsx` has no `showSaved` yet: the same lines stand inside `handleDialogClose`. They move into a function with this name.
- `dialog` keeps the name, the clicked element and the chosen stage. The buttons at the top give their own element and no stage, so the two button
  refs go away. After Cancel, the page focuses its heading when that element is gone (§3).
- `savedStage` is set after a saved move and emptied in `startAction`. The sentence's element is always in the bar (§5).

### Layout

With the menu open, the page area at 768 px is only about 470 px wide (768 − 220 menu − 64 padding − scroll bar); without the menu about 690 px. Five
names and the end mark must fit there too. So the steps are as wide as their names need and share the rest, names stay on one line at 14 px, and
the bar is not in a card, whose padding would cost 48 px (§6).

**Frame (D15)**: from 1024 px the row stands in a thin border in `--color-border` with `--radius` and a padding of about 12 px. From 768 to 1023 px it
has no frame, because of the width. Only existing variables.

## Phases

| # | Phase | Contains | Ends with |
|---|---|---|---|
| 1 | **Opportunity bar**, PC and tablet (US1) | logic and its tests, component, icons, styles, page, 2 texts | `npm test`, `texts:check`, `texts:prove`, build; the developer's short look |
| 2 | **Lead bar**, PC and tablet (US2) | page, `LeadReopenDialog`, the new pytest | the new pytest and its file, `texts:check`, build |
| 3 | **Phone form** on both pages (US3) | button, list, segments, 3 texts | `npm test`, `texts:check`, `texts:prove`, build; the one Edge run |
| 4 | **Last phase** | the developer's 5 checks, both reviews, one fix step, the full suite once, documents, `/speckit-converge` | Converged, ready to merge |

Between phases 1 and 3 a phone shows no bar; the page works there as today.

Documents of the last phase: the dated notes in 004 (stage table, FR-005, FR-009) and 003 (FR-003, FR-018, FR-019), `PROJECT_CONTEXT.md`,
`PROJECT_HISTORY.md`, `README.md` (the line of 012).

## Tests

- **`tests/stageBar.test.js`**: each row of the table in the spec; what can be clicked with edit, without convert, with no right, and locked; the
  next stage, the step number and "Other stages".
- **`test_lead_stages.py`**, one new test: `opened_stage` and `stage` alone change the stage and no other field, except "Last changed".
- **One headless Edge run** at the end of phase 3, at most 10 minutes: both pages at 375, 768 (menu open) and 1280 px in both languages, nothing
  scrolls to the side; Cancel puts the focus back; a double tap on "Move to Negotiation" and on "Move to Qualified" moves one stage and opens nothing.
- During the build only the files named here. The full suite runs once, before the merge.

### Coverage

N = `stageBar.test.js`, P = pytest (old or new), E = the Edge run, B = browser check in quickstart.

| Spec item | Automatic | Manual |
|---|---|---|
| US1-1, 1-8, 1-9 | N | B1, B3 |
| US1-2 to 1-7 | P (server) | B1 |
| US1-10 | P (server) | B4 |
| US2-1 to 2-4 | N, P (server) | B2 |
| US2-5, 2-6 | N, P (server) | B3; 2-6 uses the same code as B4 |
| US3-1 to 3-6 | N | B5 |
| US3-7 (double tap) | E | B5 |
| Widths, both languages (FR-004, FR-020) | E | B5 |
| Keyboard (SC-004) | - | B5 |
| Old behaviour (SC-006) | full suite | - |

## What each change also affects

| Change | Also touches |
|---|---|
| **Cancel focuses the clicked element** | The buttons at the top use the same way, so their Cancel is checked too. `ActionDialog` and the board do not change for this. *(2027-01-02, code review:)* `ActionDialog` got the 500 ms pause of its confirm button, also for the board (§4). |
| **`LeadReopenDialog` with `initialStage`** | Used only on the Lead page. Without the value it is as today. |
| **`showSaved` on the Lead page** | Not a fit and Reopen from the top use it too: same lines, same result. |
| **`startAction` empties `savedStage`** | Every action of the page calls it, so an old sentence never stays. |
| **Stage list on the two pages** | One more request at the first opening; then the kept answer, which the forms and dialogs share. |
| **A move from the page** | 007: the chart changes with the probability. 009: the deal is no longer quiet; the quiet panel follows at the next page change (accepted). 008: a summary on the page stays. |
| **New texts** | 015: `ja.json`, `word-list.md`. The stage names exist. No new fixed list. |

## Largest risks

1. **A double tap moves a deal two stages** → `event.detail` and the 500 ms rule of 009, for everything that can be clicked in the bar (§4); checked in the Edge run.
2. **The names do not fit at 768 px with the menu open** → widths by content, no card, the frame only from 1024 px; checked in the Edge run.
3. **The focus is lost after Cancel** → the clicked element is kept, otherwise the heading (§3); checked in B2 and the Edge run.

**Complexity Tracking**: no exceptions.
