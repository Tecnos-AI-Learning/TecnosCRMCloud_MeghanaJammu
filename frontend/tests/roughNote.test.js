// Tests of src/roughNote.js with Node's own test runner: `npm test` (008 T044).
// The rules and the 20 cases: specs/008-ai-assistant/contracts/functions.md, section A. Every expected result is
// written by hand, never with the code that is tested.

import assert from 'node:assert/strict'
import { describe, test } from 'node:test'
import { applyAnswer, isTyped } from '../src/roughNote.js'

const START = { type: 'Call', activity_date: '2026-12-31', text: '', next_action: '', due_date: '' }
const AI = {
  type: 'Visit',
  activity_date: '2026-12-30',
  text: 'T',
  next_action: 'Call Tanaka',
  due_date: '2027-01-08',
}
const NOTHING = { type: null, activity_date: null, text: null, next_action: null, due_date: null }
// Other values for all five, for a second answer.
const NEW = {
  type: 'Email',
  activity_date: '2026-12-29',
  text: 'Second',
  next_action: 'Second action',
  due_date: '2027-01-09',
}

// Frozen inputs: a function that changes one of them throws here (a module is always in strict mode).
function apply(form, lastPut, answer) {
  return applyAnswer(Object.freeze({ ...form }), Object.freeze({ ...lastPut }), Object.freeze({ ...answer }))
}

// form and lastPut are the start values, with these changes.
const from = (typed, put = {}) => [{ ...START, ...put, ...typed }, { ...START, ...put }]

describe('isTyped', () => {
  for (const [value, lastPut, expected, name] of [
    ['', '', false, 'empty'],
    ['', 'T', false, 'made empty again'],
    ['  \n ', 'T', false, 'only spaces'],
    [' ', ' ', false, 'the same spaces'],
    ['T', 'T', false, 'the same as the last value of the app'],
    ['T', '', true, 'typed into an empty field'],
    ['T2', 'T', true, 'corrected'],
    ['T ', 'T', true, 'one more space'],
    ['Visit', 'Call', true, 'chosen'],
  ]) {
    test(name, () => assert.equal(isTyped(value, lastPut), expected))
  }
})

describe('applyAnswer', () => {
  // [name, form and lastPut, answer, what changes in the form, what changes in lastPut, changed]
  // "What changes" is compared with the given form and lastPut; every other field stays.
  const cases = [
    ['1: nothing typed', from({}), AI, AI, AI, true],
    [
      '2: the text typed',
      from({ text: 'mine' }),
      AI,
      { ...AI, text: 'mine' },
      { ...AI, text: '' },
      true,
    ],
    [
      '3: after 1 the text corrected',
      from({ text: 'T, corrected' }, AI),
      NEW,
      { ...NEW, text: 'T, corrected' },
      { ...NEW, text: 'T' },
      true,
    ],
    ['4: after 1 the text made empty', from({ text: '' }, AI), NEW, NEW, NEW, true],
    ['4: after 1 only spaces in the text', from({ text: ' \n ' }, AI), NEW, NEW, NEW, true],
    [
      '5: another next action typed, no due date',
      from({ next_action: 'Send the quote' }),
      AI,
      { type: 'Visit', activity_date: '2026-12-30', text: 'T', next_action: 'Send the quote', due_date: '' },
      { type: 'Visit', activity_date: '2026-12-30', text: 'T', next_action: '', due_date: '' },
      true,
    ],
    [
      '6: the same next action typed, no due date',
      from({ next_action: 'Call Tanaka' }),
      AI,
      { type: 'Visit', activity_date: '2026-12-30', text: 'T', next_action: 'Call Tanaka', due_date: '' },
      { type: 'Visit', activity_date: '2026-12-30', text: 'T', next_action: '', due_date: '' },
      true,
    ],
    [
      '7: after 1 the next action corrected',
      from({ next_action: 'Call Tanaka at 10' }, AI),
      NEW,
      { ...NEW, next_action: 'Call Tanaka at 10', due_date: '2027-01-08' },
      { ...NEW, next_action: 'Call Tanaka', due_date: '2027-01-08' },
      true,
    ],
    [
      '8: a due date typed that is before the date of the AI',
      from({ due_date: '2026-12-29' }),
      AI,
      { type: 'Visit', activity_date: '2026-12-31', text: 'T', next_action: 'Call Tanaka', due_date: '2026-12-29' },
      { type: 'Visit', activity_date: '2026-12-31', text: 'T', next_action: 'Call Tanaka', due_date: '' },
      true,
    ],
    [
      '9: the due date of the AI is before its own date',
      from({}),
      { ...AI, due_date: '2026-12-29' },
      { ...AI, due_date: '' },
      { ...AI, due_date: '' },
      true,
    ],
    [
      '10: a date typed that is after the due date of the AI',
      from({ activity_date: '2026-12-28' }),
      { ...AI, due_date: '2026-12-27' },
      { type: 'Visit', activity_date: '2026-12-28', text: 'T', next_action: 'Call Tanaka', due_date: '' },
      { type: 'Visit', activity_date: '2026-12-31', text: 'T', next_action: 'Call Tanaka', due_date: '' },
      true,
    ],
    [
      '11: a due date without a next action',
      from({}),
      { ...AI, next_action: null },
      { ...AI, next_action: '', due_date: '' },
      { ...AI, next_action: '', due_date: '' },
      true,
    ],
    [
      '12: a next action without a due date',
      from({}),
      { ...AI, due_date: null },
      { ...AI, due_date: '' },
      { ...AI, due_date: '' },
      true,
    ],
    ['13: only null', from({}), NOTHING, {}, {}, false],
    ['13: only null, after 1', from({}, AI), NOTHING, {}, {}, false],
    [
      '13: only values for typed fields',
      from({ type: 'Note', activity_date: '2026-12-01', text: 'mine', next_action: 'my action', due_date: '2027-02-01' }),
      AI,
      {},
      {},
      false,
    ],
    ['13: the same values as before', from({}, AI), AI, {}, {}, false],
    [
      '14: a new date after the due date that stays (step 5)',
      from({}, { activity_date: '2026-12-15', next_action: 'Call Tanaka', due_date: '2026-12-20' }),
      { ...NOTHING, activity_date: '2026-12-30' },
      {},
      {},
      false,
    ],
    [
      '15: the type chosen again as Call',
      from({ type: 'Call' }),
      { ...NOTHING, type: 'Visit' },
      { type: 'Visit' },
      { type: 'Visit' },
      true,
    ],
    ['16: after 1 only a new due date', from({}, AI), { ...NOTHING, due_date: '2027-01-20' }, {}, {}, false],
    [
      '17: after 1 a new next action without a due date',
      from({}, AI),
      { ...NOTHING, next_action: 'Send the quote' },
      { next_action: 'Send the quote', due_date: '' },
      { next_action: 'Send the quote', due_date: '' },
      true,
    ],
    [
      '18: after 1 a new next action with a due date before the date',
      from({}, AI),
      { ...NOTHING, next_action: 'Send the quote', activity_date: '2026-12-30', due_date: '2026-12-29' },
      { next_action: 'Send the quote', due_date: '' },
      { next_action: 'Send the quote', due_date: '' },
      true,
    ],
    [
      '19: after 1 another due date typed',
      from({ due_date: '2027-01-15' }, AI),
      { ...NOTHING, next_action: 'Send the quote' },
      { next_action: 'Send the quote' },
      { next_action: 'Send the quote' },
      true,
    ],
    [
      '20: after 1 the same next action again, without a due date',
      from({}, AI),
      { ...NOTHING, next_action: 'Call Tanaka' },
      { due_date: '' },
      { due_date: '' },
      true,
    ],

    // More than the 20 of the contract: the limits of its rules.
    [
      'a due date on the same day as the date is valid',
      from({}),
      { ...AI, due_date: '2026-12-30' },
      { ...AI, due_date: '2026-12-30' },
      { ...AI, due_date: '2026-12-30' },
      true,
    ],
    [
      'a typed due date on the same day as the date of the AI',
      from({ due_date: '2026-12-30' }),
      AI,
      { ...AI, due_date: '2026-12-30' },
      { ...AI, due_date: '' },
      true,
    ],
    [
      'the date of the AI is left out, and its due date is before the date that stays',
      from({ activity_date: '2026-12-30' }),
      { ...AI, activity_date: null, due_date: '2026-12-29' },
      { type: 'Visit', text: 'T', next_action: 'Call Tanaka', due_date: '' },
      { type: 'Visit', text: 'T', next_action: 'Call Tanaka', due_date: '' },
      true,
    ],
    [
      'step 5 also when the next action was corrected, and the other values are taken',
      from(
        { next_action: 'Call at 10' },
        { activity_date: '2026-12-15', next_action: 'Call Tanaka', due_date: '2026-12-20' },
      ),
      AI,
      { type: 'Visit', text: 'T' },
      { type: 'Visit', text: 'T' },
      true,
    ],
    [
      'the user made the date empty (or typed half of it): the date of the AI is taken',
      from({ activity_date: '' }),
      { ...NOTHING, activity_date: '2026-12-30' },
      { activity_date: '2026-12-30' },
      { activity_date: '2026-12-30' },
      true,
    ],
    [
      'an emptied due date that the user types again counts as typed',
      from({ due_date: '2027-01-08' }, { ...AI, due_date: '' }),
      { ...NOTHING, next_action: 'Send the quote', due_date: '2027-01-20' },
      { next_action: 'Send the quote' },
      { next_action: 'Send the quote' },
      true,
    ],
  ]

  for (const [name, [form, lastPut], answer, formChanges, lastPutChanges, changed] of cases) {
    test(name, () => {
      assert.deepEqual(apply(form, lastPut, answer), {
        form: { ...form, ...formChanges },
        lastPut: { ...lastPut, ...lastPutChanges },
        changed,
      })
    })
  }

  test('all 20 cases of the contract are here', () => {
    const numbers = new Set(cases.map(([name]) => Number.parseInt(name, 10)).filter(Boolean))
    assert.deepEqual([...numbers], Array.from({ length: 20 }, (_, i) => i + 1))
  })

  test('the result has new objects and only the five fields, also when nothing changed', () => {
    const [form, lastPut] = from({})
    const result = applyAnswer(form, lastPut, { ...NOTHING, other: 'value' })
    assert.notEqual(result.form, form)
    assert.deepEqual(Object.keys(result.form), Object.keys(START))
    assert.deepEqual(Object.keys(result.lastPut), Object.keys(START))
  })
})
