// The Activities section of an Account's and an Opportunity's page (009 US1, US2, US5, US6,
// FR-008..FR-014, FR-016, FR-019, FR-046, FR-047, FR-049; research.md §8).
// - kind: 'account' or 'opportunity', with recordId. The page gives it key={record id} and
//   nothing else in the key, so a new load of the page never throws an open form away.
// - owner: the record's owner as the page knows it, { id, full_name }. Used for the My Day
//   sentence of the form only until a load has worked; then the owner of that answer, which also
//   says is_active.
// - Rights (005 FR-026), only from the server; without the right the button is not there:
//   - canLog: allowed.log_activity of the PAGE's record, for "Log activity". Not from the answer of
//     this section, because the form must also open when the section could not load (US1-14). If it
//     goes away while the form is open, the form and the typed text stay; the server decides.
//   - activity.allowed: `edit` for Done and Not done, `delete` for Delete, each Activity for itself:
//     on an Account's page an Activity of an Opportunity follows its own Opportunity.
// - It loads by itself (GET /api/activities): the page, also its Delete, never waits for it, and
//   a failure is shown only here. The server sends every Activity the user may see, newest
//   first; the section shows the first 5 and "Show all (N)".
// - Loading. Two counters decide what happens with an answer:
//   - loadNumber: an answer of an older load is ignored.
//   - changeCount: the successful saves, deletes, Done and Not done. Each load remembers it at
//     its start. If it is different when the answer comes, the answer may be older than the
//     change: it is ignored and the section loads again. It ends, because only the user's next
//     change starts one more.
//   What a save wants from the next load (savedIds) is kept in the section, not in one load, so
//   it is not lost with an ignored answer: show all when the saved Activity is not among the
//   first 5, or say that it was saved but the list could not be loaded.
//   A load never moves the focus, never closes the form and never removes a message of an action.
//   An answer that comes after the page was left changes nothing (mounted).
// - The open form: its typed values are here (`form`), not in the list. One form at a time.
// - Delete: "Delete this Activity?", then at once and for good. 404: the message at the top of
//   the section, the focus on its heading, and a new load. Any other failure: the message at
//   that Activity, the focus on its "Delete".
// - Done / Not done: one button per Activity with a next action. The answer replaces the Activity
//   in the list, and the focus is on the button with its new name. Failures as for Delete.
//   The second click of a double click is ignored (event.detail), so it never chooses the
//   button's new name (research.md §8 (i)). Phones may count every tap as 1, so for a moment after
//   a successful answer a click by mouse or touch on this button is ignored too (§8 (o)).
// - While a Done, Not done or Delete of one Activity runs, none of its buttons can be used.
// - Messages of an action go away at the next action in the section (startAction).
// - disabled (delayedDelete.active of the page: the five-second wait and the running delete of
//   the record): nothing here can be used (inert, and the buttons and fields are disabled), and
//   the section never moves the focus, so a late answer cannot take it away from "Undo".
// - Focus: every focus move goes through pendingFocus and is made after the render, when the
//   button is enabled and the message is there. (The form's own rules are in ActivityForm.)
//   When the answer of a Done, Not done or Delete comes while the focus is inside the open form,
//   the focus stays there and nothing scrolls (research.md §8 (h)).
// - The rough note (008 US4), only when user.ai is there. Its values are here next to `form`, never in it, so "Save"
//   sends the same as without it:
//   - All of them start new when the form opens. An answer is applied to the values of the moment it arrives (formRef,
//     lastPut), not to those of the click: what the user typed meanwhile stays (roughNote.js).
//   - "Save", "Cancel" and `disabled` drop a running request, so a late answer changes nothing.

import { useEffect, useId, useRef, useState } from 'react'
import { DEFAULT_ACTIVITY_TYPE } from '../activityTypes.js'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import { todayInJapan } from '../dates.js'
import { useLanguage } from '../i18n/language.jsx'
import { mark } from '../i18n/translate.js'
import { applyAnswer } from '../roughNote.js'
import { useAiRequest } from '../useAiRequest.js'
import ActivityCard from './ActivityCard.jsx'
import ActivityForm, { formFailure } from './ActivityForm.jsx'
import { ActivitiesIcon, DeleteIcon, NewIcon } from './Icons.jsx'

// THE ONE SWITCH for "This follow-up will appear in <full name>'s My Day." (FR-019, research.md
// §8 (n)). My Day comes in part 2 of 009; until then the sentence would not be true. Task T035
// (My Day) sets this to true.
const MY_DAY_EXISTS = false

// After a successful Done or Not done, a click by mouse or touch on the same button is ignored for
// this many milliseconds: the second tap of a fast double tap on a phone (research.md §8 (o)).
const MARK_PAUSE_MS = 500

// How many Activities are shown at first (FR-046).
const FIRST_COUNT = 5

const SAVED_BUT_NOT_LOADED = mark(
  'The Activity was saved, but the list could not be loaded. Please open this page again.',
)

// What an answer of the AI did with the form (008 FR-026).
const FILLED_IN = mark('The form was filled in.')
const NOT_CHANGED = mark(
  'The AI did not change the form. Please check it and fill in what is missing.',
)

// The focus moves that an answer of Done, Not done or Delete asks for.
const AFTER_AN_ANSWER = ['heading', 'mark', 'delete']

// The link in the form's message when the record was deleted meanwhile (FR-011).
const NOT_FOUND_LINKS = {
  account: { to: '/accounts', label: mark('Go to Accounts') },
  opportunity: { to: '/opportunities', label: mark('Go to Opportunities') },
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

export default function ActivitiesSection({ kind, recordId, owner, canLog, disabled }) {
  const { user } = useAuth()
  const { t, tm } = useLanguage()
  // The list
  const [activities, setActivities] = useState(null) // null until a load has worked
  const [loadedOwner, setLoadedOwner] = useState(null) // the record's owner, with is_active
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
  // The rough note. Its failure, also a wrong note, is in noteRequest.
  const noteRequest = useAiRequest()
  const [note, setNote] = useState('')
  const [noteResult, setNoteResult] = useState(null) // FILLED_IN, NOT_CHANGED or null
  const [aiChanged, setAiChanged] = useState(false) // an answer has changed this form (D30)

  const [runningIds, setRunningIds] = useState([]) // Activities with a running Done, Not done or Delete
  // { on: 'log' | 'heading' | 'activity' | 'mark' | 'delete', id?, saved? }
  const [pendingFocus, setPendingFocus] = useState(null)

  const mounted = useRef(false)
  const loadNumber = useRef(0)
  const changeCount = useRef(0)
  const savedIds = useRef([]) // saved, and no load has shown them yet
  // Set at once, before the next render: a second click cannot send a second request.
  const savingRef = useRef(false)
  const formRef = useRef(null) // the same as `form`, but set at once
  const lastPut = useRef(null) // what the app put into each field last: the start values, then those of the AI
  const runningRef = useRef(new Set())
  // Activity id -> performance.now() of its last successful Done or Not done.
  const markedAt = useRef(new Map())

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
      load() // a save, delete, Done or Not done was answered meanwhile: this may be older than it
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
    setLoadedOwner(answer.record.owner)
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

  // ---- The rough note ---------------------------------------------------------------------

  // The record is being deleted.
  useEffect(() => {
    if (disabled) noteRequest.drop()
  }, [disabled])

  // Every change of the form goes through here.
  function changeForm(values) {
    formRef.current = values
    setForm(values)
  }

  function fillIn() {
    if (disabled || savingRef.current) return
    setNoteResult(null)
    noteRequest.start(
      (signal) => api.post('/ai/rough-note', { [`${kind}_id`]: recordId, note }, { signal }),
      (answer) => {
        const result = applyAnswer(formRef.current, lastPut.current, answer)
        lastPut.current = result.lastPut
        changeForm(result.form)
        setNoteResult(result.changed ? FILLED_IN : NOT_CHANGED)
        if (result.changed) setAiChanged(true) // and stays true until the form is closed
      },
    )
  }

  // ---- Focus ------------------------------------------------------------------------------

  useEffect(() => {
    if (!pendingFocus) return
    setPendingFocus(null)
    if (disabled) return // dropped, not kept for later: the focus is on "Undo"
    const { on, id, saved } = pendingFocus
    // The user is typing: the focus stays in the form, and nothing scrolls.
    const formElement = sectionRef.current?.querySelector('form')
    if (AFTER_AN_ANSWER.includes(on) && formElement?.contains(document.activeElement)) return

    const row = sectionRef.current?.querySelector(`[data-activity-id="${id}"]`)
    if (on === 'log') {
      // Without the right to log there is no button any more (005 FR-026): the heading.
      const target = logButtonRef.current ?? headingRef.current
      target?.focus()
    } else if (on === 'activity' && row) {
      row.focus()
    } else if ((on === 'mark' || on === 'delete') && row) {
      // The message and the buttons are one block: scroll to both, so the message is seen. A
      // load may have taken the button away (no next action or no right any more): then the
      // Activity itself.
      const button = row.querySelector(`[data-button="${on}"]`) ?? row
      button.focus({ preventScroll: true })
      const foot = row.querySelector('.activity__foot') ?? row
      foot.scrollIntoView({ block: 'nearest' })
    } else if (!saved || document.activeElement === document.body) {
      // Also a saved Done whose Activity is not shown any more, but only if the focus is lost.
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

  // In whose My Day a follow-up logged here will appear; null for the user's own record (FR-019),
  // and always null until My Day exists.
  const recordOwner = loadedOwner ?? owner
  const myDayOwner =
    !MY_DAY_EXISTS || recordOwner.id === user?.id
      ? null
      : recordOwner.is_active === false
        ? t('{name} (inactive)', { name: recordOwner.full_name })
        : recordOwner.full_name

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
    noteRequest.reset()
    setNote('')
    setNoteResult(null)
    setAiChanged(false)
    const values = newForm()
    lastPut.current = values
    changeForm(values)
  }

  function closeForm() {
    changeForm(null)
    setFailure(null)
    setPendingFocus({ on: 'log' })
  }

  function cancelForm() {
    if (disabled || savingRef.current) return
    noteRequest.drop()
    startAction()
    closeForm()
  }

  async function save(dateErrors) {
    if (disabled || savingRef.current) return
    noteRequest.drop() // also for a half-typed date: "Save" was pressed, so no late answer changes the form
    startAction()
    if (dateErrors) {
      setFailure({ fields: dateErrors, messages: [], notFound: false })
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

  // One Done, Not done or Delete of an Activity: only one at a time for each Activity.
  // - send(): the request. onSuccess(answer): the change of the list and the focus.
  // - button: 'mark' or 'delete', the button that was chosen; it gets the focus after a failure.
  async function runOnActivity(id, button, send, onSuccess) {
    runningRef.current.add(id)
    setRunningIds([...runningRef.current])
    let answer = null
    let error = null
    try {
      answer = await send()
    } catch (err) {
      error = err
    }
    runningRef.current.delete(id)
    if (!mounted.current) return
    setRunningIds([...runningRef.current])
    if (!error) {
      changeCount.current += 1
      onSuccess(answer)
    } else if (error.status === 404) {
      // Deleted by someone else. The new load does not remove this message.
      setTopMessage(error.message)
      setPendingFocus({ on: 'heading' })
      load()
    } else {
      setRowErrors((current) => ({ ...current, [id]: error.message }))
      setPendingFocus({ on: button, id })
    }
  }

  // A click on "Done" or "Not done". event.detail: 0 = the keyboard, always works; 1 = a click or a
  // tap; 2 or more = the next click of a double click. performance.now() does not depend on the
  // PC's date. The button is not disabled during the pause, so the focus stays on it.
  function clickMark(event, activity) {
    if (event.detail > 1) return
    const lastMarkedAt = markedAt.current.get(activity.id)
    const inPause =
      lastMarkedAt !== undefined && performance.now() - lastMarkedAt < MARK_PAUSE_MS
    if (event.detail === 1 && inPause) return
    markActivity(activity.id, !activity.is_done)
  }

  function markActivity(id, isDone) {
    if (disabled || runningRef.current.has(id)) return
    startAction()
    runOnActivity(
      id,
      'mark',
      () => api.post(`/activities/${id}/${isDone ? 'done' : 'not-done'}`),
      (saved) => {
        markedAt.current.set(id, performance.now())
        // An Activity that is no longer in the list is not put back.
        setActivities((current) => current && current.map((a) => (a.id === id ? saved : a)))
        setPendingFocus({ on: 'mark', id, saved: true })
      },
    )
  }

  function deleteActivity(id) {
    if (disabled || runningRef.current.has(id)) return
    startAction()
    if (!window.confirm(t('Delete this Activity?'))) return // Cancel: nothing
    runOnActivity(
      id,
      'delete',
      () => api.del(`/activities/${id}`),
      () => {
        setActivities((current) => current && current.filter((a) => a.id !== id))
        setPendingFocus({ on: 'heading' })
      },
    )
  }

  // ---- Section ----------------------------------------------------------------------------

  return (
    <div className="related-section activities-section" ref={sectionRef} inert={disabled}>
      <div className="page-header">
        <h2 ref={headingRef} tabIndex={-1} className="activities-section__heading">
          <ActivitiesIcon size={20} />
          {t('Activities')}
        </h2>
        {canLog && (
          <button type="button" className="btn btn-primary" ref={logButtonRef} onClick={openForm}
            disabled={disabled || form !== null}>
            <NewIcon />
            {t('Log activity')}
          </button>
        )}
      </div>

      {messages.length > 0 && (
        <div className="alert alert-error" role="alert">
          {messages.map((message) => (
            <p key={message} className="alert-line">
              {tm(message)}
            </p>
          ))}
        </div>
      )}

      {form && (
        <ActivityForm
          values={form}
          onChange={(name, value) => changeForm({ ...formRef.current, [name]: value })}
          onSave={save}
          onCancel={cancelForm}
          saving={saving}
          failure={failure}
          disabled={disabled}
          myDayOwner={myDayOwner}
          notFoundLink={NOT_FOUND_LINKS[kind]}
          roughNote={
            user?.ai
              ? {
                  note,
                  onNoteChange: setNote,
                  working: noteRequest.working,
                  failure: noteRequest.failure,
                  result: noteResult,
                  madeByAi: aiChanged,
                  onStart: fillIn,
                }
              : null
          }
        />
      )}

      {list.length === 0 && loading && <p className="muted">{t('Loading…')}</p>}
      {list.length === 0 && !loading && !loadError && (
        <p className="muted empty-list">
          <ActivitiesIcon size={24} />
          {t('No Activities yet.')}
        </p>
      )}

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
              buttonsDisabled={disabled || runningIds.includes(activity.id)}
              onMark={(event) => clickMark(event, activity)}
              onDelete={() => deleteActivity(activity.id)}
            />
          ))}
        </ul>
      )}

      {shown.length < list.length && (
        <button type="button" className="btn" onClick={showAllActivities} disabled={disabled}>
          {t('Show all ({count})', { count: list.length })}
        </button>
      )}
    </div>
  )
}

// One Activity: the card (ActivityCard.jsx) with the section's message and buttons.
// data-button: how the section finds the button that gets the focus.
function ActivityItem({
  activity,
  headId,
  fromAccountId,
  error,
  buttonsDisabled,
  onMark,
  onDelete,
}) {
  const { t, tm } = useLanguage()
  const canMark = activity.next_action && activity.allowed?.edit
  const canDelete = activity.allowed?.delete
  return (
    <ActivityCard
      activity={activity}
      headId={headId}
      showRecord={fromAccountId !== null}
      fromAccountId={fromAccountId}
    >
      {/* The message is directly above the buttons (FR-047), and also there without any button. */}
      {(error || canMark || canDelete) && (
        <div className="activity__foot">
          {error && (
            <p className="alert alert-error activity-message" role="alert">
              {tm(error)}
            </p>
          )}
          {(canMark || canDelete) && (
            <div className="activity__buttons">
              {canMark && (
                <button
                  type="button"
                  className="btn activity__button activity__mark-button"
                  data-button="mark"
                  onClick={onMark}
                  disabled={buttonsDisabled}
                  aria-describedby={headId}
                >
                  {activity.is_done ? t('Not done') : t('Done')}
                </button>
              )}
              {canDelete && (
                <button type="button" className="btn btn-danger activity__button" data-button="delete"
                  onClick={onDelete} disabled={buttonsDisabled} aria-describedby={headId}>
                  <DeleteIcon />
                  {t('Delete')}
                </button>
              )}
            </div>
          )}
        </div>
      )}
    </ActivityCard>
  )
}
