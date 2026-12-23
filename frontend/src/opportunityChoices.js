// The stages and lost reasons (003 research.md §3). The lists live only in the backend; each is
// loaded once (GET /api/choices/stages, GET /api/choices/lost-reasons) and its request kept.
// A failed load is NOT remembered: the kept request is dropped, so the next use asks again
// (otherwise one lost connection would leave the choices empty until the page is refreshed).

import { api } from './api.js'

const loads = new Map() // path -> the kept request (a promise)

function loadOnce(path) {
  if (!loads.has(path)) {
    const request = api.get(path).catch((err) => {
      if (loads.get(path) === request) loads.delete(path)
      throw err
    })
    loads.set(path, request)
  }
  return loads.get(path)
}

// Every stage in order: [{ name, probability, is_closed }, ...].
export function loadStages() {
  return loadOnce('/choices/stages')
}

// The open stages only (the choices of the form's stage drop-down).
export async function loadOpenStages() {
  return (await loadStages()).filter((stage) => !stage.is_closed)
}

// The lost reasons in the spec's order: ["Price", ...].
export function loadLostReasons() {
  return loadOnce('/choices/lost-reasons')
}

// The probability of a stage, from a list given by loadStages(); null if unknown.
export function probabilityOf(stages, name) {
  return stages.find((stage) => stage.name === name)?.probability ?? null
}
