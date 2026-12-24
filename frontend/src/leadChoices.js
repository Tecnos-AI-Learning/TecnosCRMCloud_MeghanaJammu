// The fixed Lead lists (004 research.md §2): stages (with is_open), sources and Not a fit
// reasons, in the spec's order. They live only in the backend and come in one answer
// (GET /api/choices/lead-lists, endpoint 45), loaded once and its request kept.
// A failed load is NOT remembered, as in opportunityChoices.js: the kept request is dropped, so
// the next use asks again (otherwise one lost connection would leave the choices empty until the
// page is refreshed).

import { api } from './api.js'

let kept = null // the kept request (a promise), or null

// { stages: [{ name, is_open }, ...], sources: [...], not_a_fit_reasons: [...] }
export function loadLeadLists() {
  if (kept === null) {
    const request = api.get('/choices/lead-lists').catch((err) => {
      if (kept === request) kept = null
      throw err
    })
    kept = request
  }
  return kept
}

// The open stages only, in the spec's order (the Reopen question): ["New", ...].
export async function loadOpenLeadStages() {
  return (await loadLeadLists()).stages.filter((stage) => stage.is_open).map((s) => s.name)
}

// The Not a fit reasons in the spec's order (the Not a fit question): ["No need", ...].
export async function loadNotAFitReasons() {
  return (await loadLeadLists()).not_a_fit_reasons
}
