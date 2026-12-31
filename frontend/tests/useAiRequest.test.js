// Tests of failureOf in src/useAiRequest.js with Node's own test runner: `npm test` (008 T022).
// The rules: specs/008-ai-assistant/contracts/functions.md, section F. Every expected result is written by hand.
// The hook itself needs a browser; it is checked there.

import assert from 'node:assert/strict'
import { describe, test } from 'node:test'
import { ApiError } from '../src/api.js'
import { failureOf } from '../src/useAiRequest.js'

const AI_FAILED = { message: 'The AI could not answer. Please try again.', tryAgain: true }

const apiError = (status, message = 'A message of the server.', fields = {}) =>
  new ApiError({ status, code: 'some_code', message, fields })

describe('the message of the server, without "Try again"', () => {
  const cases = [
    [403, 'You do not have permission to do this.'],
    [404, 'The requested item was not found.'],
    [429, 'You can use the AI 20 times per hour. Please try again later.'],
  ]
  for (const [status, message] of cases) {
    test(`${status}`, () => {
      assert.deepEqual(failureOf(apiError(status, message)), { message, tryAgain: false })
    })
  }
})

test('422 with the field "note" goes to the note', () => {
  const error = apiError(422, 'Please check the marked fields.', { note: 'Rough note is required.' })
  assert.deepEqual(failureOf(error), { note: 'Rough note is required.' })
})

test('401 shows nothing: api.js goes to the login page', () => {
  assert.equal(failureOf(apiError(401)), null)
})

describe('everything else is the one message, with "Try again"', () => {
  // 0 = no connection. 503 also has this message from the server. 422 without `note`: a wrong record or language.
  for (const status of [0, 400, 409, 422, 500, 502, 503, 504]) {
    test(`an ApiError with ${status}`, () => {
      assert.deepEqual(failureOf(apiError(status)), AI_FAILED)
    })
  }

  test('422 with other fields', () => {
    const error = apiError(422, 'Please check the marked fields.', { language: 'Choose English or Japanese.' })
    assert.deepEqual(failureOf(error), AI_FAILED)
  })

  // Errors from reading the body: api.js does that outside its try, so they have no status.
  test('an AbortError: the request was stopped', () => {
    assert.deepEqual(failureOf(new DOMException('The user aborted a request.', 'AbortError')), AI_FAILED)
  })
  test('a TypeError: the connection was lost', () => {
    assert.deepEqual(failureOf(new TypeError('network error')), AI_FAILED)
  })
  test('an error that only looks like one of the server', () => {
    const error = Object.assign(new Error('Technical text'), { status: 404 })
    assert.deepEqual(failureOf(error), AI_FAILED)
  })

  test('a successful answer without content: there is no error', () => {
    assert.deepEqual(failureOf(null), AI_FAILED)
  })
})
