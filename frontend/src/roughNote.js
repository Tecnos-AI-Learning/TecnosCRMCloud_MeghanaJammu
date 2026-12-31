// What an answer of the AI changes in the "Log activity" form (008 FR-022, FR-025, FR-026; D18, D26, D27;
// research.md §15). Without React, so Node can test it. The rules and their steps:
// specs/008-ai-assistant/contracts/functions.md, section A.
//
// - form: the five values as the user sees them now, all text. lastPut: what the APP put into each field last (the
//   start value, or a value of the AI). answer: a text or null for each; the server has checked each one alone.
// - What the user typed always stays. It is called only when an answer arrives, never while the user types.

const FIELDS = ['type', 'activity_date', 'text', 'next_action', 'due_date']

// Typed or chosen by the user: not empty, and not what the app put there. Only spaces count as empty, because saving
// takes them away.
export function isTyped(value, lastPutValue) {
  return value.trim() !== '' && value !== lastPutValue
}

// The dates are "YYYY-MM-DD", so they can be compared as texts.
export function applyAnswer(form, lastPut, answer) {
  const newForm = { ...form }
  const newLastPut = { ...lastPut }
  const typed = (name) => isTyped(form[name], lastPut[name])
  const has = (name) => Boolean(answer[name])
  function put(name, value) {
    newForm[name] = value
    newLastPut[name] = value
  }

  // 1. and 2.
  for (const name of ['type', 'text', 'next_action']) {
    if (has(name) && !typed(name)) put(name, answer[name])
  }
  const nextActionTaken = has('next_action') && !typed('next_action')

  // 3. A typed due date is stronger than the date of the AI.
  const dateTaken =
    has('activity_date') &&
    !typed('activity_date') &&
    !(typed('due_date') && form.due_date < answer.activity_date)
  if (dateTaken) put('activity_date', answer.activity_date)

  // 4. A due date of the AI stands only next to the next action of the same answer (D27).
  if (!typed('due_date') && nextActionTaken) {
    const fits = has('due_date') && answer.due_date >= newForm.activity_date
    put('due_date', fits ? answer.due_date : '')
  } else if (dateTaken && form.due_date !== '' && form.due_date < answer.activity_date) {
    // 5. The due date stays and is before the new date: the date goes back to what it was.
    newForm.activity_date = form.activity_date
    newLastPut.activity_date = lastPut.activity_date
  }

  return {
    form: newForm,
    lastPut: newLastPut,
    changed: FIELDS.some((name) => newForm[name] !== form[name]),
  }
}
