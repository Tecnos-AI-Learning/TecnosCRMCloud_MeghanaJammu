// The Activities section of an Account's and an Opportunity's page (009 US1, US5, US6, FR-008..
// FR-014, FR-046, FR-047, FR-049; research.md §8). Without Done and Not done (phase 3).
// - kind: 'account' or 'opportunity', with recordId. The page gives it key={record id} and
//   nothing else in the key, so a new load of the page never throws an open form away.
// - It loads by itself (GET /api/activities): the page, also its Delete, never waits for it, and
//   a failure is shown only here. The server sends every Activity the user may see, newest
//   first; the section shows the first 5 and "Show all (N)".
// - Loading. Two counters decide what happens with an answer:
//   - loadNumber: an answer of an older load is ignored.
//   - changeCount: the successful saves and deletes. Each load remembers it at its start. If it
//     is different when the answer comes, the answer may be older than the change: it is
//     ignored and the section loads again. It ends, because only the user's next change starts
//     one more.
//   What a save wants from the next load (savedIds) is kept in the section, not in one load, so
//   it is not lost with an ignored answer: show all when the saved Activity is not among the
//   first 5, or say that it was saved but the list could not be loaded.
//   A load never moves the focus, never closes the form and never removes a message of an action.
//   An answer that comes after the page was left changes nothing (mounted).
// - The open form: its typed values are here (`form`), not in the list. One form at a time.
// - Delete: "Delete this Activity?", then at once and for good. 404: the message at the top of
//   the section, the focus on its heading, and a new load. Any other failure: the message at
//   that Activity, the focus on its "Delete".
// - Messages of an action go away at the next action in the section (startAction).
// - disabled (delayedDelete.active of the page: the five-second wait and the running delete of
//   the record): nothing here can be used (inert, and the buttons and fields are disabled), and
//   the section never moves the focus, so a late answer cannot take it away from "Undo".
// - Focus: every focus move goes through pendingFocus and is made after the render, when the
//   button is enabled and the message is there. (The form's own rules are in ActivityForm.)

import { useEffect, useId, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { DEFAULT_ACTIVITY_TYPE } from '../activityTypes.js'
import { api } from '../api.js'
import { formatDate, todayInJapan } from '../dates.js'
import ActivityForm, { formFailure } from './ActivityForm.jsx'

// How many Activities are shown at first (FR-046).
const FIRST_COUNT = 5

const SAVED_BUT_NOT_LOADED =
  'The Activity was saved, but the list could not be loaded. Please open this page again.'

// The link in the form's message when the record was deleted meanwhile (FR-011).
const NOT_FOUND_LINKS = {
  account: { to: '/accounts', label: 'Go to Accounts' },
  opportunity: { to: '/opportunities', label: 'Go to Opportunities' },
}

function newForm() {
  return {
    type: DEFAULT_ACTIVITY_TYPE,
    activity_date: todayInJapan(),
    text: '',
    next_action: '',
    due_date: '',
  }
}

export default function ActivitiesSection({ kind, recordId, disabled }) {
  // The list
  const [activities, setActivities] = useState(null) // null until a load has worked
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState(null) // of the last load, if it failed
  const [showAll, setShowAll] = useState(false)
  // Messages of an action
  const [savedNotLoaded, setSavedNotLoaded] = useState(false)
  const [topMessage, setTopMessage] = useState(null)
  const [rowErrors, setRowErrors] = useState({}) // Activity id -> message
  // The form
  const [form, setForm] = useState(null) // the typed values; null = closed
  const [failure, setFailure] = useState(null) // of the last save, see formFailure
  const [saving, setSaving] = useState(false)

  const [deletingIds, setDeletingIds] = useState([])
  const [pendingFocus, setPendingFocus] = useState(null) // { on: 'log' | 'heading' | 'activity' | 'delete', id? }

  const mounted = useRef(false)
  const loadNumber = useRef(0)
  const changeCount = useRef(0)
  const savedIds = useRef([]) // saved, and no load has shown them yet
  // Set at once, before the next render: a second click cannot send a second request.
  const savingRef = useRef(false)
  const deletingRef = useRef(new Set())

  const sectionRef = useRef(null)
  const headingRef = useRef(null)
  const logButtonRef = useRef(null)
  const sectionId = useId()

  // ---- Loading ----------------------------------------------------------------------------

  async function load() {
    const number = ++loadNumber.current
    const changesAtStart = changeCount.current
    setLoading(true)
    let answer = null
    let error = null
    try {
      answer = await api.get(`/activities?${kind}_id=${recordId}`)
    } catch (err) {
      error = err
    }
    if (!mounted.current || number !== loadNumber.current) return // left, or a newer load runs
    if (changesAtStart !== changeCount.current) {
      load() // a save or delete was answered meanwhile: this answer may be older than it
      return
    }

    const saved = savedIds.current
    savedIds.current = []
    setLoading(false)
    if (error) {
      // The old list stays, if there is one.
      setLoadError(error.message)
      setSavedNotLoaded(saved.length > 0)
      return
    }
    setLoadError(null)
    setSavedNotLoaded(false)
    setActivities(answer.activities)
    if (answer.activities.slice(FIRST_COUNT).some((a) => saved.includes(a.id))) setShowAll(true)
  }

  useEffect(() => {
    mounted.current = true
    load()
    return () => {
      mounted.current = false
    }
    // Runs once: a different record gives a new section (key).
  }, [])

  // ---- Focus ------------------------------------------------------------------------------

  useEffect(() => {
    if (!pendingFocus) return
    setPendingFocus(null)
    if (disabled) return // dropped, not kept for later: the focus is on "Undo"
    const row = sectionRef.current?.querySelector(`[data-activity-id="${pendingFocus.id}"]`)
    if (pendingFocus.on === 'log') {
      logButtonRef.current?.focus()
    } else if (pendingFocus.on === 'activity' && row) {
      row.focus()
    } else if (pendingFocus.on === 'delete' && row) {
      // The message and the button are one block: scroll to both, so the message is seen.
      const foot = row.querySelector('.activity__foot')
      foot.querySelector('button').focus({ preventScroll: true })
      foot.scrollIntoView({ block: 'nearest' })
    } else {
      headingRef.current?.focus()
    }
  }, [pendingFocus])

  // ---- What is shown ----------------------------------------------------------------------

  const list = activities ?? []
  // An Activity with a message is always shown, also when a load moved it out of the first 5.
  const expanded = showAll || list.slice(FIRST_COUNT).some((a) => rowErrors[a.id])
  const shown = expanded ? list : list.slice(0, FIRST_COUNT)

  // The messages at the top. A message of an Activity that is no longer in the list is here too.
  const lostRowErrors = Object.entries(rowErrors)
    .filter(([id]) => !list.some((a) => String(a.id) === id))
    .map(([, message]) => message)
  const loadMessage = savedNotLoaded ? SAVED_BUT_NOT_LOADED : loading ? null : loadError
  const messages = [...new Set([topMessage, ...lostRowErrors, loadMessage].filter(Boolean))]

  // ---- Actions ----------------------------------------------------------------------------

  // A new action in the section clears the messages of the last one.
  function startAction() {
    setTopMessage(null)
    setSavedNotLoaded(false)
    setRowErrors({})
    if (expanded) setShowAll(true) // what is shown stays shown
  }

  function openForm() {
    if (disabled || form) return
    startAction()
    setFailure(null)
    setForm(newForm())
  }

  function closeForm() {
    setForm(null)
    setFailure(null)
    setPendingFocus({ on: 'log' })
  }

  function cancelForm() {
    if (disabled || savingRef.current) return
    startAction()
    closeForm()
  }

  async function save(dateErrors) {
    if (disabled || savingRef.current) return
    startAction()
    if (dateErrors) {
      setFailure({ fields: dateErrors, message: null, notFound: false })
      return
    }
    setFailure(null)
    savingRef.current = true
    setSaving(true)
    let saved
    try {
      saved = await api.post('/activities', { [`${kind}_id`]: recordId, ...form })
    } catch (err) {
      savingRef.current = false
      if (!mounted.current) return
      setSaving(false)
      setFailure(formFailure(err)) // the form stays open with everything typed
      return
    }
    savingRef.current = false
    if (!mounted.current) return
    changeCount.current += 1
    savedIds.current.push(saved.id)
    setSaving(false)
    closeForm()
    load()
  }

  function showAllActivities() {
    if (disabled) return
    startAction()
    setShowAll(true)
    setPendingFocus({ on: 'activity', id: list[FIRST_COUNT].id }) // the first new one (US1-23)
  }

  async function deleteActivity(id) {
    if (disabled || deletingRef.current.has(id)) return
    startAction()
    if (!window.confirm('Delete this Activity?')) return // Cancel: nothing
    deletingRef.current.add(id)
    setDeletingIds([...deletingRef.current])
    let error = null
    try {
      await api.del(`/activities/${id}`)
    } catch (err) {
      error = err
    }
    deletingRef.current.delete(id)
    if (!mounted.current) return
    setDeletingIds([...deletingRef.current])
    if (!error) {
      changeCount.current += 1
      setActivities((current) => current && current.filter((a) => a.id !== id))
      setPendingFocus({ on: 'heading' })
    } else if (error.status === 404) {
      // Deleted by someone else. The new load does not remove this message.
      setTopMessage(error.message)
      setPendingFocus({ on: 'heading' })
      load()
    } else {
      setRowErrors((current) => ({ ...current, [id]: error.message }))
      setPendingFocus({ on: 'delete', id })
    }
  }

  // ---- Section ----------------------------------------------------------------------------

  return (
    <div className="related-section activities-section" ref={sectionRef} inert={disabled}>
      <div className="page-header">
        <h2 ref={headingRef} tabIndex={-1} className="activities-section__heading">
          Activities
        </h2>
        <button type="button" className="btn btn-primary" ref={logButtonRef} onClick={openForm}
          disabled={disabled || form !== null}>
          Log activity
        </button>
      </div>

      {messages.length > 0 && (
        <div className="alert alert-error" role="alert">
          {messages.map((text) => (
            <p key={text} className="alert-line">
              {text}
            </p>
          ))}
        </div>
      )}

      {form && (
        <ActivityForm
          values={form}
          onChange={(name, value) => setForm((current) => ({ ...current, [name]: value }))}
          onSave={save}
          onCancel={cancelForm}
          saving={saving}
          failure={failure}
          disabled={disabled}
          notFoundLink={NOT_FOUND_LINKS[kind]}
        />
      )}

      {list.length === 0 && loading && <p className="muted">Loading…</p>}
      {list.length === 0 && !loading && !loadError && <p className="muted">No Activities yet.</p>}

      {shown.length > 0 && (
        <ul className="activity-list">
          {shown.map((activity) => (
            <ActivityItem
              key={activity.id}
              activity={activity}
              headId={`${sectionId}-${activity.id}`}
              // Only on the Account's page: an Activity of one of its Opportunities (FR-010).
              fromAccountId={
                kind === 'account' && activity.record.type === 'opportunity' ? recordId : null
              }
              error={rowErrors[activity.id]}
              deleteDisabled={disabled || deletingIds.includes(activity.id)}
              onDelete={() => deleteActivity(activity.id)}
            />
          ))}
        </ul>
      )}

      {shown.length < list.length && (
        <button type="button" className="btn" onClick={showAllActivities} disabled={disabled}>
          Show all ({list.length})
        </button>
      )}
    </div>
  )
}

// One Activity. tabIndex -1: "Show all" puts the focus on the first new one.
function ActivityItem({ activity, headId, fromAccountId, error, deleteDisabled, onDelete }) {
  return (
    <li className="activity" data-activity-id={activity.id} tabIndex={-1}>
      <p className="activity__head" id={headId}>
        <strong>{activity.type}</strong>{' '}
        <span className="cell-nowrap">{formatDate(activity.activity_date)}</span>
      </p>
      {fromAccountId !== null && (
        <p className="activity__line">
          Opportunity:{' '}
          <Link to={`/opportunities/${activity.record.id}`} state={{ fromAccountId }}>
            {activity.record.name}
          </Link>
        </p>
      )}
      <p className="activity__text">{activity.text}</p>
      {activity.next_action && (
        <p className="activity__line">
          <strong>Next action:</strong> {activity.next_action}{' '}
          <span className="cell-nowrap">(due {formatDate(activity.due_date)})</span>
        </p>
      )}
      <p className="activity__line muted">Logged by {activity.logged_by.full_name}</p>

      {/* The message is directly above its button (FR-047). */}
      <div className="activity__foot">
        {error && (
          <p className="alert alert-error activity-message" role="alert">
            {error}
          </p>
        )}
        <button type="button" className="btn btn-danger activity__button" onClick={onDelete}
          disabled={deleteDisabled} aria-describedby={headId}>
          Delete
        </button>
      </div>
    </li>
  )
}
