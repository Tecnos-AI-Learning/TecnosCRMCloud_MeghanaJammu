// One request to the AI at a time (008 FR-027 to FR-029, FR-031; research.md §2, §12, §16, §17; contracts/functions.md,
// section F). Used by the visit summary and by the rough note, each with its own: they do not know each other.
//
// - start(send, onAnswer): sends, unless a request is running. send(signal) makes the request. onAnswer(answer) is
//   called only when the answer still counts, in the same step in which `working` ends.
// - drop(): the running request does not count any more, and nothing is shown for it. A message that is already there
//   stays. For a delete, "Cancel" and "Save"; leaving the page does the same.
// - reset(): drop(), and the message goes away too. For a form that opens: it starts without an old message.
// - failure: what the screen shows after a failure, see failureOf; null = nothing. The next start clears it.
// - After 30 seconds the request is stopped too, but then with the message.
//
// Every request has a number, and only the newest one may change anything. Every end (answer, failure, drop, the 30
// seconds, leaving) goes through end(): it raises the number FIRST and then stops the request, so the error of its own
// stop belongs to an old request. It also clears the timer, so a late timer never shows a message in a new request.
//
// React StrictMode (development) runs the effect twice on mount: its cleanup only ends a request, it does not mark
// the hook as stopped, so the first press works there too.

import { useEffect, useRef, useState } from 'react'
import { ApiError } from './api.js'
import { mark } from './i18n/translate.js'

// From the click. The server gives up after 28 seconds, so normally its answer comes first (research.md §2).
const SECONDS = 30

const AI_FAILED = mark('The AI could not answer. Please try again.')
// Their message says what is wrong, and a second try would not help.
const SERVER_MESSAGES = new Set([403, 404, 429])

// What the screen shows: { message, tryAgain }, { note } for a message at the note, or null for nothing.
// `error` is null when a successful answer had no content. An error that is no ApiError comes from reading the body:
// api.js does that outside its `try`, for example when the connection is lost there.
export function failureOf(error) {
  if (error instanceof ApiError) {
    if (error.status === 401) return null // api.js goes to the login page
    if (SERVER_MESSAGES.has(error.status)) return { message: error.message, tryAgain: false }
    if (error.status === 422 && error.fields.note) return { note: error.fields.note }
  }
  return { message: AI_FAILED, tryAgain: true }
}

export function useAiRequest() {
  const [working, setWorking] = useState(false)
  const [failure, setFailure] = useState(null)
  const newest = useRef(0) // the number of the newest request
  // { controller, timer } of the running request. Set at once, before the next render: a second click sends nothing.
  const running = useRef(null)

  function end() {
    newest.current += 1
    const request = running.current
    if (!request) return
    running.current = null
    clearTimeout(request.timer)
    setWorking(false)
    request.controller.abort() // does nothing when the answer is already here
  }

  useEffect(() => end, []) // another page, another record or logging out

  async function start(send, onAnswer) {
    if (running.current) return
    const number = ++newest.current
    const controller = new AbortController()
    const timer = setTimeout(() => {
      end()
      setFailure(failureOf(null))
    }, SECONDS * 1000)
    running.current = { controller, timer }
    setFailure(null)
    setWorking(true)
    let answer = null
    let error = null
    try {
      answer = await send(controller.signal)
    } catch (err) {
      error = err
    }
    if (number !== newest.current) return // dropped, too late or left
    end()
    if (answer) onAnswer(answer)
    else setFailure(failureOf(error))
  }

  function reset() {
    end()
    setFailure(null)
  }

  return { working, failure, start, drop: end, reset }
}

// A press can move the buttons: a message comes or goes above them. The second click of a double click then lands on
// something else, for example on a label, which would move the focus into its field. After ignoreSecondClick() it does
// nothing at all, until the next single press. The keyboard (detail 0) always works.
function stopSecond(event) {
  if (event.detail > 1) {
    event.preventDefault()
    event.stopPropagation()
  } else if (event.type === 'mousedown') {
    document.removeEventListener('mousedown', stopSecond, true)
    document.removeEventListener('click', stopSecond, true)
  }
}

export function ignoreSecondClick() {
  // The same function each time, so it is never there twice.
  document.addEventListener('mousedown', stopSecond, true)
  document.addEventListener('click', stopSecond, true)
}
