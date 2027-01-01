// Five seconds to undo a delete (004 User Story 8, FR-037, FR-038; research.md §13), shared by
// the pages of Leads, Accounts, Contacts and Opportunities. Frontend only: the server's delete is
// unchanged, and nothing about the wait is stored anywhere.
//
// - start({ name, send }): called after the delete question was confirmed. The wait starts; the
//   page shows UndoBar ("Deleting <name>…" and "Undo") and the focus goes to "Undo". `send` is
//   made by the page for the record whose question was confirmed, so the delete always uses that
//   record.
// - After 5 seconds the timer sends the delete: the timer is the only sender, and a wait sends at
//   most once. Before "Undo" is removed the focus moves to the page heading (research §13 (a));
//   the page's buttons stay disabled until the answer has been handled.
// - undo(): stops the wait. Nothing is sent, the bar goes away, the buttons work again and the
//   focus goes to "Delete" once it is enabled again. "Undo" at the last moment: either the wait is
//   stopped and nothing is sent, or the delete has already started and the bar is going away;
//   never both, because both run on the same wait object and the first one wins.
// - Leaving the page ends the wait and nothing is sent: unmount (another page, logging out) and
//   the browser's `pagehide` (address bar, another site, refresh, closing the tab). After
//   `pagehide` the bar is gone and the buttons work again, also when the browser shows the page
//   again with Back (back / forward cache).
// - A navigation that stays on the same record (its link in the quiet panel of 009) does not unmount
//   the page, but it ends the wait too: a new location.key (research §13 (f)). Nothing is sent, the
//   bar goes away and the buttons work again. The focus stays on the link; only when it was on
//   "Undo", it goes to "Delete". A delete that was already sent is not touched.
// - `send(stillHere)` gets a function that says whether the page is still shown. A delete that
//   was already sent is not stopped by leaving, but its answer must not move the user to another
//   page (research §13 (b)): the page checks stillHere() before it navigates or shows anything.
// - The login is remembered when the wait starts (research §13 (e), FR-037, security review S2).
//   Directly before the delete would be sent, the stored token is read again. If it is different
//   (logged out, or another user logged in from a second tab), nothing is sent and the page is
//   loaded again, so it shows the view of the user who is logged in now, or the login page. The
//   buttons stay disabled ('sending') until the page has loaded again.
//
// phase: 'idle' (no wait), 'waiting' (the 5 seconds, the bar is shown) or 'sending' (the delete
// was sent; the bar is gone, the buttons stay disabled until the answer has been handled).
//
// React StrictMode (development) runs effects twice on mount: the mount effect sets `mounted`
// again each time and its cleanup only clears a wait, so the second run starts clean. The wait
// itself lives in a ref, not in an effect, so it is never started twice.

import { useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { getToken } from './api.js'

export const UNDO_SECONDS = 5

export function useDelayedDelete({ headingRef }) {
  const location = useLocation()
  const [phase, setPhase] = useState('idle')
  const [name, setName] = useState('')
  // The current wait: { timer, onPageHide, done, token }. `done` is set once, by the timer or by
  // undo / leaving. The pagehide listener is kept on the wait, so the same function is removed
  // again. `token` is the login stored when the wait started.
  const waitRef = useRef(null)
  const mounted = useRef(false)
  const undoButtonRef = useRef(null)
  const deleteButtonRef = useRef(null)
  // Set by undo and pagehide, and by a navigation to the same record while the focus was on "Undo":
  // after the next render, the focus goes back to "Delete".
  const focusDeleteNext = useRef(false)

  // Ends the current wait without sending. Returns true when there was one to end.
  function endWait() {
    const wait = waitRef.current
    if (!wait || wait.done) return false
    wait.done = true
    clearTimeout(wait.timer)
    window.removeEventListener('pagehide', wait.onPageHide)
    waitRef.current = null
    return true
  }

  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
      endWait() // another page or logging out: nothing is sent
    }
  }, [])

  // A navigation that stays on this record. Without a wait (the first render, or the delete was
  // already sent) endWait() returns false and nothing changes.
  useEffect(() => {
    if (!endWait()) return
    // "Undo" is about to be removed: only then the focus would be lost.
    focusDeleteNext.current = document.activeElement === undoButtonRef.current
    setPhase('idle')
  }, [location.key])

  // The wait started: the focus goes to "Undo". "Undo" was enabled again: the focus goes to
  // "Delete" (after the render, so the button is no longer disabled).
  useEffect(() => {
    if (phase === 'waiting') {
      undoButtonRef.current?.focus()
    } else if (phase === 'idle' && focusDeleteNext.current) {
      focusDeleteNext.current = false
      deleteButtonRef.current?.focus()
    }
  }, [phase])

  function start({ name: recordName, send }) {
    if (waitRef.current || phase !== 'idle') return // one wait (or delete) at a time
    const wait = { timer: null, onPageHide: null, done: false, token: getToken() }
    // Leaving through the address bar or another site, refreshing or closing the tab. The page
    // may be kept by the browser and shown again with Back: nothing must be sent then.
    wait.onPageHide = () => {
      if (!endWait()) return
      focusDeleteNext.current = true
      setPhase('idle')
    }
    wait.timer = setTimeout(() => fire(wait, send), UNDO_SECONDS * 1000)
    waitRef.current = wait
    window.addEventListener('pagehide', wait.onPageHide)
    setName(recordName)
    setPhase('waiting')
  }

  async function fire(wait, send) {
    // Only the timer of the current wait sends, and only once.
    if (wait.done || waitRef.current !== wait || !mounted.current) return
    wait.done = true
    window.removeEventListener('pagehide', wait.onPageHide)
    waitRef.current = null
    // "Undo" is about to be removed: move the focus first, so it is never lost.
    headingRef.current?.focus()
    setPhase('sending')
    // The login changed during the wait: send nothing and load the page again. The phase stays
    // 'sending', so the buttons stay disabled until the page has loaded again.
    if (getToken() !== wait.token) {
      window.location.reload()
      return
    }
    try {
      await send(() => mounted.current)
    } finally {
      if (mounted.current) setPhase('idle')
    }
  }

  function undo() {
    if (!endWait()) return // the delete has already started: the bar is going away
    focusDeleteNext.current = true
    setPhase('idle')
  }

  return {
    phase,
    name,
    // True during the wait and while the delete runs: the page's action buttons are disabled.
    active: phase !== 'idle',
    start,
    undo,
    undoButtonRef,
    deleteButtonRef,
  }
}
