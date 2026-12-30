// The Activities page (/activities; 013): all Activities the user may see, newest first, only to read.
// - The server decides what is visible and in which order. The page has no rule for a role and no
//   button that changes data (FR-006, FR-009).
// - Each entry is the card of the record's page (ActivityCard.jsx), with a link to its Account or
//   Opportunity. The link gives no fromAccountId, so "← Back" there stays as it is (D12).
// - Filters: the buttons "All" / "Logged by me", the chosen one with aria-pressed="true", and the list
//   "Type". They work together, the server applies them, and they are kept only while the page is
//   open (D5). A change clears what is shown and loads the newest 50 again.
// - The text of an empty list follows the filters of the answer that is shown.
// - The total number above the cards comes with the first answer of a choice; "Show more" keeps it, so
//   it can differ from the number of cards after a change by others (D17, D18).
// - Every request, also of "Show more", gets a number; only the answer of the latest one is used. So
//   a change of a filter or leaving the page also ends a running "Show more".
// - "Show more" is there when the server sent `next`, the place in the list. It is sent back
//   unchanged; the page never reads or builds one. An entry already on the page is not added again
//   (D10). If it fails, the entries and the button stay, with the message directly above the button.
// - Focus after "Show more": the first new entry, or the last entry when nothing new came (D13), after
//   the render, and only when the focus is still on the button or nowhere (D16).
// - The state keeps the English texts and messages; no effect depends on the language (FR-018).

import { useEffect, useRef, useState } from 'react'
import { ACTIVITY_TYPES } from '../activityTypes.js'
import { api } from '../api.js'
import ActivityCard from '../components/ActivityCard.jsx'
import { ActivitiesIcon } from '../components/Icons.jsx'
import { useLanguage } from '../i18n/language.jsx'
import { mark } from '../i18n/translate.js'

const VIEWS = [
  { value: 'all', label: mark('All') },
  { value: 'mine', label: mark('Logged by me') },
]

// The address of the request. URLSearchParams encodes the values. What is not chosen is not sent,
// because an empty value is a wrong one for the server.
function recentPath(view, type, next = null) {
  const params = new URLSearchParams({ view })
  if (type) params.set('type', type)
  if (next) params.set('after', next)
  return `/activities/recent?${params}`
}

export default function ActivitiesPage() {
  const { t, tm, tw } = useLanguage()
  const [view, setView] = useState('all')
  const [type, setType] = useState('') // '' = all types
  // The answer that is shown: { activities, next, total, filtered }. null while loading and after a
  // failed load. total: of the first answer. filtered: it was asked for with a filter.
  const [shown, setShown] = useState(null)
  const [error, setError] = useState(null)
  const [moreError, setMoreError] = useState(null) // of the last "Show more", if it failed
  const [loadingMore, setLoadingMore] = useState(false)
  const lastRequest = useRef(0)
  // Set at once, before the next render: a double click cannot send a second request.
  const moreRunning = useRef(false)
  const focusId = useRef(null) // the entry that gets the focus after the next render of the list
  const listRef = useRef(null)
  const moreButtonRef = useRef(null)

  useEffect(() => {
    const requestNumber = ++lastRequest.current
    setShown(null)
    setError(null)
    setMoreError(null)
    setLoadingMore(false)
    moreRunning.current = false
    api
      .get(recentPath(view, type))
      .then((answer) => {
        if (requestNumber !== lastRequest.current) return // an older answer: ignored
        setShown({
          activities: answer.activities,
          next: answer.next,
          total: answer.total,
          filtered: view !== 'all' || type !== '',
        })
      })
      .catch((err) => {
        // e.g. 403 from the central permission check. 401s are handled by api.js.
        if (requestNumber === lastRequest.current) setError(err.message)
      })
  }, [view, type])

  // Leaving the page: any answer still on its way is ignored.
  useEffect(() => () => {
    lastRequest.current += 1
  }, [])

  // event.detail: 0 = the keyboard, always works; 1 = a click; 2 or more = the next click of a double
  // click, ignored also when the first request has already failed (as clickMark, 009 research.md §8 (i)).
  async function showMore(event) {
    if (event.detail > 1 || moreRunning.current) return
    moreRunning.current = true
    const requestNumber = ++lastRequest.current
    setMoreError(null)
    setLoadingMore(true)
    let answer = null
    let failure = null
    try {
      answer = await api.get(recentPath(view, type, shown.next))
    } catch (err) {
      failure = err
    }
    if (requestNumber !== lastRequest.current) return // another filter was chosen, or left
    moreRunning.current = false
    setLoadingMore(false)
    if (failure) {
      setMoreError(failure.message)
      return
    }
    const known = new Set(shown.activities.map((a) => a.id))
    const added = answer.activities.filter((a) => !known.has(a.id))
    const activities = [...shown.activities, ...added]
    focusId.current = (added[0] ?? activities.at(-1)).id
    setShown({ ...shown, activities, next: answer.next }) // total stays: this answer has none
  }

  useEffect(() => {
    const id = focusId.current
    focusId.current = null
    if (id === null) return
    // The button is gone when there are no more entries: then the focus is nowhere (the body).
    const focused = document.activeElement
    const free = !focused || focused === document.body || focused === moreButtonRef.current
    if (free) listRef.current?.querySelector(`[data-activity-id="${id}"]`)?.focus()
  }, [shown])

  return (
    <section className="activities-page">
      <div className="page-header">
        <h1>{t('Activities')}</h1>
      </div>

      <div className="board-toolbar">
        <div className="board-views" role="group" aria-label={t('Which Activities')}>
          {VIEWS.map((v) => (
            <button key={v.value} type="button" className="btn board-view-button"
              aria-pressed={view === v.value} onClick={() => setView(v.value)}>
              {t(v.label)}
            </button>
          ))}
        </div>
        <div className="form-field">
          <label htmlFor="activities-type">{t('Type')}</label>
          <select id="activities-type" value={type} onChange={(event) => setType(event.target.value)}>
            <option value="">{t('All types')}</option>
            {ACTIVITY_TYPES.map((choice) => (
              <option key={choice} value={choice}>
                {tw('activity_types', choice)}
              </option>
            ))}
          </select>
        </div>
      </div>

      {error && <p className="alert alert-error">{tm(error)}</p>}
      {!error && shown === null && <p className="muted">{t('Loading…')}</p>}

      {shown && shown.activities.length === 0 && shown.filtered && (
        <p className="muted">{t('No Activities match the filters.')}</p>
      )}
      {shown && shown.activities.length === 0 && !shown.filtered && (
        <>
          <p className="muted empty-list">
            <ActivitiesIcon size={24} />
            {t('No Activities yet.')}
          </p>
          <p className="muted">
            {t('Activities are logged on the page of an Account or an Opportunity.')}
          </p>
        </>
      )}

      {shown && shown.activities.length > 0 && (
        <>
          <p className="muted activities-page__total">{t('Total: {count}', { count: shown.total })}</p>
          <ul className="activity-list" ref={listRef}>
            {shown.activities.map((activity) => (
              <ActivityCard key={activity.id} activity={activity} showRecord />
            ))}
          </ul>
        </>
      )}

      {shown?.next && (
        <>
          {moreError && (
            <p className="alert alert-error" role="alert">
              {tm(moreError)}
            </p>
          )}
          {/* aria-disabled, not disabled: a disabled button would lose the focus. */}
          <button type="button" className="btn" ref={moreButtonRef} onClick={showMore}
            aria-disabled={loadingMore || undefined}>
            {t('Show more')}
          </button>
        </>
      )}
    </section>
  )
}
