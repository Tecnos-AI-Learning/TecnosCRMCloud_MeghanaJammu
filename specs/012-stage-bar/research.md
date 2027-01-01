# Research: Stage Bar (012)

Only the real decisions.

## 1. One component and one logic file

- **Decision**: `StageBar.jsx` for both pages and both forms; `stageBar.js` without React for the rules.
- **Why**: the table of the spec is the heart of the feature, and `node --test` can test it only without React.
- **Rejected**: one bar for each page (the rules twice).

## 2. The pages save, the bar does not

- **Decision**: the bar calls `onChoose(stage, element)`. The page uses its existing functions.
- **Why**: messages, lock, new load and focus are solved there. A second way to save would have to repeat all of it.
- **Checked in the code**: `move` changes only the stage and refuses a closed deal (409). `update_lead` changes only the fields sent, compares only
  open or closed, and refuses a Lead that is now Not a fit or Converted (409).

## 3. Focus after Cancel

- **Decision**: the page keeps the clicked element and gives it to the dialog as `returnFocus`. In `handleDialogClose`, after a Cancel, the page
  focuses its heading when the element is no longer in the document.
- **Why**: `ActionDialog` already focuses `returnFocus`; on a removed element this does nothing. So for this the shared dialog and the board stay unchanged.

## 4. Double tap (FR-011)

- **Decision**: two rules, as for "Done" on Home and in the Activities (009 research §8 (i) and (o)): a click with `event.detail` above 1 is ignored, and
  for 500 ms after a saved click in the bar, a click with `detail` 1 is ignored too. The keyboard (`detail` 0) always works.
- **For everything that can be clicked in the bar** (plan review, 2027-01-02): the stages, the end mark, "Move to …", the entries of "Other stages" and
  the link "Converted", where an ignored click also does not navigate. So a fast double tap on "Move to Qualified" never opens the Convert page, and one
  on "Move to Negotiation" never opens the question for Won.
- **Why both**: 009 found that phones may count every tap as 1. Then `event.detail` alone does not see the second tap, and two taps on "Move to
  Discovery" would save Discovery and then Proposal.
- **After the code review** (2027-01-02, developer), two changes:
  - The 500 ms in the bar start whenever the stage of the record changes, not only after a saved click, and not on the first display. Otherwise the second
    tap on "Reopen" in the question could hit "Move to …" and move the record a second time.
  - In `ActionDialog` the confirm button ignores a click with `detail` 1 or more in the first 500 ms after the opening. Otherwise the second tap on a stage
    could confirm the Reopen question before the warning is read. Enter and Space (`detail` 0) always work. The board and the questions for Lost and
    Not a fit use the same dialog, so they get this pause too; that is wanted.
  - No automatic test: both need a browser. The developer checks them by hand.
- **No timer**: nothing runs or waits. The click only compares two times (`performance.now()`).
- **Rejected**: only `event.detail` (fails on such a phone); only the lock while the request runs (the local server is too fast).

## 5. The sentence for a screen reader (D11)

- **Decision**: one hidden `role="status"` element, always in the bar. The page keeps the English stage in `savedStage`; the bar builds the sentence.
- **Why**: a text is read only when its element was there before. With the English stage in the state, the sentence follows the language switch
  (015, rule 3).
- After a question there is no sentence: D11 is only for a click that saves at once.

## 6. The row of dots

- **Decision**: each step is as wide as its name needs and takes a share of the free space. It draws its own half line to the left and to the right of its
  dot, and the two halves of neighbours meet. The first has no left half, the last no right half. The end mark stands outside, after a clear gap.
- **Why**: the line never goes through a dot, also with names of different lengths, and the gap shows that the end mark is not a step.
- **Width**: at 768 px with the menu open about 470 px are free. Equal widths would give "Negotiation" too little room.
- **Frame** (D15, the developer chose it from drawings, 2027-01-02): from 1024 px a thin border in `--color-border` with `--radius` and a padding of about
  12 px. From 768 to 1023 px no frame, because of the width. At 1024 px with the menu open about 690 px stay free inside the frame, more than at 768 px.
  Only existing variables.
- **Colours**: wine red for finished and current, grey border for empty, `--color-text` (dark grey) for the coloured end mark. Finished has a check mark,
  current a ring and a bold name, the end mark the sign ✕, so the difference is never only a colour (FR-005).

## 7. The stage lists

- **Decision**: `loadStages()` and `loadLeadLists()`, in an own effect. A failure is silent: no bar.
- **Why**: the page must not wait for the bar, and the stage is also in the details. A failed load is not kept, so the next opening asks again.
