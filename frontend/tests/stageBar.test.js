// Tests of src/stageBar.js with Node's own test runner: `npm test` (012 T001; the table "What the bar shows and what
// can be clicked" in specs/012-stage-bar/spec.md, FR-001 to FR-003, FR-006, FR-012, FR-013, FR-017 to FR-019).
// Every expected result is written by hand.

import assert from 'node:assert/strict'
import { test } from 'node:test'
import { stageBar } from '../src/stageBar.js'

// The two lists as the server sends them (GET /api/choices/stages and /api/choices/lead-lists).
const OPPORTUNITY_STAGES = [
  { name: 'New', probability: 10, is_closed: false },
  { name: 'Discovery', probability: 25, is_closed: false },
  { name: 'Proposal', probability: 50, is_closed: false },
  { name: 'Negotiation', probability: 75, is_closed: false },
  { name: 'Won', probability: 100, is_closed: true },
  { name: 'Lost', probability: 0, is_closed: true },
]
const LEAD_STAGES = [
  { name: 'New', is_open: true },
  { name: 'Contacted', is_open: true },
  { name: 'Qualified', is_open: true },
  { name: 'Converted', is_open: false },
  { name: 'Not a fit', is_open: false },
]

const opportunity = (stage, rights = {}) =>
  stageBar({ kind: 'opportunity', stages: OPPORTUNITY_STAGES, stage, canEdit: true, locked: false, ...rights })
const lead = (stage, rights = {}) =>
  stageBar({ kind: 'lead', stages: LEAD_STAGES, stage, canEdit: true, canConvert: true, locked: false, ...rights })

// The bar in short form, to compare it with one row of the table.
const everything = (bar) => [...bar.steps, bar.endMark]
const names = (items) => items.map((item) => item.stage)
const row = (bar) => ({
  finished: names(bar.steps.filter((step) => step.finished)),
  current: names(everything(bar).filter((item) => item.current)),
  canClick: names(everything(bar).filter((item) => item.canClick)),
})

test('the steps and the end mark of both kinds, in order', () => {
  assert.deepEqual(names(opportunity('New').steps), ['New', 'Discovery', 'Proposal', 'Negotiation', 'Won'])
  assert.equal(opportunity('New').endMark.stage, 'Lost')
  assert.deepEqual(names(lead('New').steps), ['New', 'Contacted', 'Qualified', 'Converted'])
  assert.equal(lead('New').endMark.stage, 'Not a fit')
})

test('an open Opportunity', () => {
  assert.deepEqual(row(opportunity('Proposal')), {
    finished: ['New', 'Discovery'],
    current: ['Proposal'],
    canClick: ['New', 'Discovery', 'Negotiation', 'Won', 'Lost'],
  })
  assert.deepEqual(row(opportunity('New')), {
    finished: [],
    current: ['New'],
    canClick: ['Discovery', 'Proposal', 'Negotiation', 'Won', 'Lost'],
  })
})

test('a Won Opportunity: all five finished, Lost cannot be clicked', () => {
  assert.deepEqual(row(opportunity('Won')), {
    finished: ['New', 'Discovery', 'Proposal', 'Negotiation', 'Won'],
    current: ['Won'],
    canClick: ['New', 'Discovery', 'Proposal', 'Negotiation'],
  })
})

test('a Lost Opportunity: no step is finished, Won cannot be clicked', () => {
  assert.deepEqual(row(opportunity('Lost')), {
    finished: [],
    current: ['Lost'],
    canClick: ['New', 'Discovery', 'Proposal', 'Negotiation'],
  })
})

test('an open Lead', () => {
  assert.deepEqual(row(lead('Contacted')), {
    finished: ['New'],
    current: ['Contacted'],
    canClick: ['New', 'Qualified', 'Converted', 'Not a fit'],
  })
})

test('a Not a fit Lead: no step is finished, Converted cannot be clicked', () => {
  assert.deepEqual(row(lead('Not a fit')), {
    finished: [],
    current: ['Not a fit'],
    canClick: ['New', 'Contacted', 'Qualified'],
  })
})

test('a converted Lead: all four finished, nothing can be clicked', () => {
  assert.deepEqual(row(lead('Converted')), {
    finished: ['New', 'Contacted', 'Qualified', 'Converted'],
    current: ['Converted'],
    canClick: [],
  })
})

test('only Converted of a Lead opens the Convert page', () => {
  const opens = (bar) => names(everything(bar).filter((item) => item.opensConvert))
  assert.deepEqual(opens(lead('Contacted')), ['Converted'])
  assert.deepEqual(opens(opportunity('Proposal')), [])
})

test('without the right to edit nothing can be clicked, and the bar shows the same', () => {
  for (const stage of ['Proposal', 'Won', 'Lost']) {
    const shown = opportunity(stage, { canEdit: false })
    assert.deepEqual(row(shown), { ...row(opportunity(stage)), canClick: [] })
  }
  for (const stage of ['Contacted', 'Not a fit', 'Converted']) {
    const shown = lead(stage, { canEdit: false, canConvert: false })
    assert.deepEqual(row(shown), { ...row(lead(stage)), canClick: [] })
  }
})

test('Converted needs the right to convert, everything else the right to edit', () => {
  assert.deepEqual(row(lead('Qualified', { canConvert: false })).canClick, ['New', 'Contacted', 'Not a fit'])
  assert.deepEqual(row(lead('Qualified', { canEdit: false })).canClick, ['Converted'])
})

test('a right that is missing in the answer counts as no right', () => {
  assert.deepEqual(row(opportunity('Proposal', { canEdit: undefined })).canClick, [])
})

test('locked: what can be clicked is disabled, nothing is removed', () => {
  const disabled = (bar) => names(everything(bar).filter((item) => item.disabled))
  for (const [bar, stage] of [[opportunity, 'New'], [opportunity, 'Lost'], [lead, 'New'], [lead, 'Not a fit']]) {
    const usable = bar(stage)
    const locked = bar(stage, { locked: true })
    assert.deepEqual(row(locked), row(usable))
    assert.deepEqual(disabled(locked), row(usable).canClick)
    assert.deepEqual(disabled(usable), [])
    assert.equal(locked.next?.stage, usable.next?.stage)
    assert.deepEqual(names(locked.others), names(usable.others))
  }
})

test('the step number, also for the filled segments', () => {
  const step = (bar) => [bar.stepNumber, bar.steps.length]
  assert.deepEqual(step(opportunity('Proposal')), [3, 5])
  assert.deepEqual(step(opportunity('Won')), [5, 5])
  assert.deepEqual(step(opportunity('Lost')), [null, 5])
  assert.deepEqual(step(lead('New')), [1, 4])
  assert.deepEqual(step(lead('Converted')), [4, 4])
  assert.deepEqual(step(lead('Not a fit')), [null, 4])
})

test('the next stage and "Other stages" of an open record', () => {
  const phone = (bar) => [bar.next?.stage ?? null, names(bar.others)]
  assert.deepEqual(phone(opportunity('Proposal')), ['Negotiation', ['New', 'Discovery', 'Won', 'Lost']])
  assert.deepEqual(phone(opportunity('Negotiation')), ['Won', ['New', 'Discovery', 'Proposal', 'Lost']])
  assert.deepEqual(phone(lead('Contacted')), ['Qualified', ['New', 'Converted', 'Not a fit']])
  assert.deepEqual(phone(lead('Qualified')), ['Converted', ['New', 'Contacted', 'Not a fit']])
  assert.deepEqual(phone(lead('Qualified', { canConvert: false })), [null, ['New', 'Contacted', 'Not a fit']])
})

test('no next stage on a closed record; "Other stages" has the open stages', () => {
  const phone = (bar) => [bar.next, names(bar.others)]
  assert.deepEqual(phone(opportunity('Won')), [null, ['New', 'Discovery', 'Proposal', 'Negotiation']])
  assert.deepEqual(phone(opportunity('Lost')), [null, ['New', 'Discovery', 'Proposal', 'Negotiation']])
  assert.deepEqual(phone(lead('Not a fit')), [null, ['New', 'Contacted', 'Qualified']])
  assert.deepEqual(phone(lead('Converted')), [null, []])
  assert.deepEqual(phone(opportunity('Proposal', { canEdit: false })), [null, []])
})
