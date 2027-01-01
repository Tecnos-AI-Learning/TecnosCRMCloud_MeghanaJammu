// The rules of the stage bar (012 FR-001 to FR-003, FR-006, FR-012, FR-013, FR-017 to FR-019; research.md §1), for an
// Opportunity and for a Lead. Without React, so `npm test` checks them (tests/stageBar.test.js); StageBar.jsx shows them.
// - The stages come from the server, in order. The last one is the end mark (Lost, Not a fit), the one before it the
//   last step (Won, Converted).
// - On a Lost or Not a fit record no step is finished: an earlier stage is not stored, so none is guessed.
// - The state of the record and the rights decide what can be clicked. `locked` only disables it, it removes nothing.

// One form for both lists: the one of the Opportunities has `is_closed`, the one of the Leads `is_open`.
function inOneForm(stages) {
  return stages.map(({ name, is_open, is_closed }) => ({ stage: name, isOpen: is_open ?? !is_closed }))
}

// Every step and the end mark: { stage, finished, current, canClick, disabled, opensConvert }.
// - stepNumber: the current step, counted from 1; null on the end mark.
// - next: the step after the current one, when the user may use it on an open record; otherwise null.
// - others: everything else that can be clicked, the end mark last.
export function stageBar({ kind, stages, stage, canEdit, canConvert, locked }) {
  const list = inOneForm(stages)
  const endIndex = list.length - 1
  const lastStep = endIndex - 1
  const now = list.findIndex((item) => item.stage === stage)
  const isOpen = Boolean(list[now]?.isOpen)
  const isLead = kind === 'lead'
  const isConverted = isLead && now === lastStep

  function mayClick(item, index) {
    if (index === now || isConverted) return false // a converted Lead is read-only
    if (!isOpen) return Boolean(canEdit && item.isOpen) // Reopen
    return Boolean(isLead && index === lastStep ? canConvert : canEdit)
  }

  const items = list.map((item, index) => {
    const canClick = mayClick(item, index)
    return {
      stage: item.stage,
      finished: now !== endIndex && (index < now || (index === now && now === lastStep)),
      current: index === now,
      canClick,
      disabled: canClick && Boolean(locked),
      opensConvert: isLead && index === lastStep,
    }
  })

  const next = isOpen && items[now + 1].canClick ? items[now + 1] : null
  return {
    steps: items.slice(0, endIndex),
    endMark: items[endIndex],
    stepNumber: now === endIndex ? null : now + 1,
    next,
    others: items.filter((item) => item.canClick && item !== next),
  }
}
