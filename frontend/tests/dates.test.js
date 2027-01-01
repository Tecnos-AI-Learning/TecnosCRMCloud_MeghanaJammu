// Tests of formatMonth in src/dates.js with Node's own test runner: `npm test` (007 T017, FR-008, US2-8).
// Every expected result is written by hand.

import assert from 'node:assert/strict'
import { test } from 'node:test'
import { formatMonth } from '../src/dates.js'

const CASES = [
  // The change of the year
  ['2026-12', 'Dec 2026', '2026年12月'],
  ['2027-01', 'Jan 2027', '2027年1月'],
  ['2027-06', 'Jun 2027', '2027年6月'],
]

for (const [month, english, japanese] of CASES) {
  test(month, () => {
    assert.equal(formatMonth(month, 'en'), english)
    assert.equal(formatMonth(month), english)
    assert.equal(formatMonth(month, 'ja'), japanese)
  })
}

test('a missing or unreadable value is empty', () => {
  for (const value of [null, undefined, '', 'x', '2027-01-15']) {
    assert.equal(formatMonth(value, 'en'), '')
    assert.equal(formatMonth(value, 'ja'), '')
  }
})
