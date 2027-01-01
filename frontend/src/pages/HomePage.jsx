// Home is My Day (009 US3, FR-020 to FR-025, FR-047; research.md §9): the user's own follow-ups due, overdue deals and
// quiet deals, and below them the expected revenue (007), which loads by itself and never waits for the lists.
// - The server works out everything (endpoint 51): the lists, their order, "Late" and the days.
// - Loading, with the two counters of ActivitiesSection.jsx (research.md §8 "A load never overwrites a newer change"):
//   - loadNumber: an answer of an older load is ignored.
//   - changeCount: the successful Done and Not done. If one was answered while a load ran, the answer of the load may
//     be older: it is ignored and the lists are loaded again.
//   The lists load on every opening, also with "Home" on Home (location.key). The page itself stays, so the chart is
//   not loaded again. The old lists stay until the answer comes. An empty text is shown only when no load runs.
// - Done / Not done: one button, only with allowed.edit (E8). The rules for one request at a time, the double click
//   and the fast double tap are those of ActivitiesSection.jsx (research.md §8 (i), (o)). The answer is a whole
//   Activity; the row takes only is_done and allowed from it, so the names of its record and Account stay.
// - A row that is gone when its answer comes: a Not done loads the lists again, once; a Done or a failure shows nothing.
// - A failure is shown in the row. After a 404 the row has no buttons until My Day is opened again.
// - Messages are kept in English and translated where they are shown.
// - The layout (E9) is in styles.css, "My Day": three cards side by side, or one column. Only own classes, so the
//   Activities section and the Activities page do not change with it.
// - Focus: on the button with its new name, after a 404 on the row. Only when the focus would be lost, because its row
//   is gone, it goes to the title. Every move is made after the render (pendingFocus).

import { useEffect, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import ExpectedRevenue from '../components/ExpectedRevenue.jsx'
import { useLanguage } from '../i18n/language.jsx'

// As in ActivitiesSection.jsx: a tap so soon after a successful answer is the second tap of a double tap.
const MARK_PAUSE_MS = 500

export default function HomePage() {
  const { user } = useAuth()
  const { t, tm } = useLanguage()
  const location = useLocation()

  const [day, setDay] = useState(null) // the last answer; null until a load has worked and after a failed one
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState(null)
  const [rowErrors, setRowErrors] = useState({}) // Activity id -> { message, gone }; gone = it was a 404
  const [runningIds, setRunningIds] = useState([]) // Activities with a running Done or Not done
  const [pendingFocus, setPendingFocus] = useState(null) // { on: 'mark' | 'row' | 'lost', id? }

  const mounted = useRef(false)
  const loadNumber = useRef(0)
  const changeCount = useRef(0)
  const dayRef = useRef(null) // the same as `day`, but set at once
  const runningRef = useRef(new Set()) // set at once: a second click cannot send a second request
  const markedAt = useRef(new Map()) // Activity id -> performance.now() of its last successful Done or Not done
  const titleRef = useRef(null)
  const listsRef = useRef(null)

  // ---- Loading ----------------------------------------------------------------------------

  function changeDay(next) {
    dayRef.current = next
    setDay(next)
  }

  async function load() {
    const number = ++loadNumber.current
    const changesAtStart = changeCount.current
    setLoading(true)
    setLoadError(null)
    let answer = null
    let error = null
    try {
      answer = await api.get('/my-day')
    } catch (err) {
      error = err
    }
    if (!mounted.current || number !== loadNumber.current) return // left, or a newer load runs
    if (changesAtStart !== changeCount.current) {
      load() // a Done or Not done was answered meanwhile: this may be older than it
      return
    }
    if (listsRef.current?.contains(document.activeElement)) {
      setPendingFocus((current) => current ?? { on: 'lost' }) // the row with the focus may go away
    }
    setLoading(false)
    setLoadError(error ? error.message : null)
    changeDay(answer)
  }

  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [])

  // Every opening, also "Home" on Home: the messages of the last one go away.
  useEffect(() => {
    setRowErrors({})
    load()
  }, [location.key])

  // ---- Focus ------------------------------------------------------------------------------

  useEffect(() => {
    if (!pendingFocus) return
    setPendingFocus(null)
    const { on, id } = pendingFocus
    const row = listsRef.current?.querySelector(`[data-follow-up-id="${id}"]`)
    if (on !== 'lost' && row) {
      // The message and the button are one block: scroll to both, so the message is seen. A load may have taken the
      // button away (no right any more): then the row itself.
      const button = on === 'mark' ? row.querySelector('[data-button="mark"]') : null
      const target = button ?? row
      target.focus({ preventScroll: true })
      row.querySelector('.my-day__foot').scrollIntoView({ block: 'nearest' })
    } else if (document.activeElement === document.body) {
      titleRef.current?.focus()
    }
  }, [pendingFocus])

  // ---- Done and Not done ------------------------------------------------------------------

  // event.detail: 0 = the keyboard, always works; 1 = a click or a tap; 2 or more = a double click.
  function clickMark(event, followUp) {
    if (event.detail > 1) return
    const lastMarkedAt = markedAt.current.get(followUp.id)
    const inPause = lastMarkedAt !== undefined && performance.now() - lastMarkedAt < MARK_PAUSE_MS
    if (event.detail === 1 && inPause) return
    markFollowUp(followUp.id, !followUp.is_done)
  }

  async function markFollowUp(id, isDone) {
    if (runningRef.current.has(id)) return
    // A new action clears the messages of the last one; a row that is gone on the server keeps its own.
    setRowErrors((current) => Object.fromEntries(Object.entries(current).filter(([, error]) => error.gone)))
    runningRef.current.add(id)
    setRunningIds([...runningRef.current])
    let saved = null
    let error = null
    try {
      saved = await api.post(`/activities/${id}/${isDone ? 'done' : 'not-done'}`)
    } catch (err) {
      error = err
    }
    runningRef.current.delete(id)
    if (!mounted.current) return
    setRunningIds([...runningRef.current])

    const isShown = Boolean(dayRef.current?.follow_ups.some((row) => row.id === id))
    if (error) {
      const gone = error.status === 404
      if (isShown) setRowErrors((current) => ({ ...current, [id]: { message: error.message, gone } }))
      setPendingFocus({ on: gone ? 'row' : 'mark', id })
      return
    }
    changeCount.current += 1
    markedAt.current.set(id, performance.now())
    if (isShown) {
      const { is_done, allowed } = saved
      changeDay({
        ...dayRef.current,
        follow_ups: dayRef.current.follow_ups.map((row) => (row.id === id ? { ...row, is_done, allowed } : row)),
      })
    } else if (!isDone) {
      load() // open again, but the list was read before: it must come back
    }
    setPendingFocus({ on: 'mark', id })
  }

  // ---- Page -------------------------------------------------------------------------------

  return (
    <section className="my-day">
      <div className="page-header my-day__top">
        <h1 ref={titleRef} tabIndex={-1}>
          {t('My Day')}
        </h1>
        <p className="my-day__welcome">{t('Welcome, {name}', { name: user?.full_name ?? '' })}</p>
      </div>
      <p className="muted my-day__own">{t('Only your own records are shown here.')}</p>

      {loadError && (
        <p className="alert alert-error" role="alert">
          {tm(loadError)}
        </p>
      )}
      {!day && loading && <p className="muted">{t('Loading…')}</p>}

      {day && (
        <div className="my-day__lists" ref={listsRef}>
          <DayList id="follow-ups-heading" heading={t('Follow-ups due')} emptyText={t('No follow-ups due.')}
            loading={loading} count={day.follow_ups.filter((followUp) => !followUp.is_done).length}>
            {day.follow_ups.map((followUp) => (
              <FollowUpRow
                key={followUp.id}
                followUp={followUp}
                error={rowErrors[followUp.id]}
                running={runningIds.includes(followUp.id)}
                onMark={(event) => clickMark(event, followUp)}
              />
            ))}
          </DayList>
          <DayList id="overdue-deals-heading" heading={t('Overdue deals')} emptyText={t('No overdue deals.')}
            loading={loading} count={day.overdue_deals.length}>
            {day.overdue_deals.map((deal) => (
              <DealRow key={deal.id} deal={deal} />
            ))}
          </DayList>
          <DayList id="quiet-deals-heading" heading={t('Quiet deals')} emptyText={t('No quiet deals.')}
            loading={loading} count={day.quiet_deals.length}>
            {day.quiet_deals.map((deal) => (
              <DealRow key={deal.id} deal={deal} />
            ))}
          </DayList>
        </div>
      )}

      <ExpectedRevenue />
    </section>
  )
}

// One of the three cards; children: its rows. The number stands inside the heading, so a screen reader reads both
// together; there is none while a load runs.
function DayList({ id, heading, count, emptyText, loading, children }) {
  const { t } = useLanguage()
  return (
    <section className="my-day__card" aria-labelledby={id}>
      <h2 id={id} className="my-day__heading">
        <span>{heading}</span> {!loading && <span className="my-day__count">{count}</span>}
      </h2>
      {children.length > 0 ? (
        <ul className="my-day__rows">{children}</ul>
      ) : (
        <p className="muted my-day__empty">{loading ? t('Loading…') : emptyText}</p>
      )}
    </section>
  )
}

// The Account of an Opportunity; null = the user may not see it (FR-039).
function AccountLine({ account }) {
  const { t } = useLanguage()
  return (
    <p className="my-day__line">
      {t('Account:')} {account ? account.name : <span className="muted">{t('Account not available')}</span>}
    </p>
  )
}

// The foot holds the message (full width), the record and the button at the right.
function FollowUpRow({ followUp, error, running, onMark }) {
  const { t, tm, formatDate } = useLanguage()
  const { record } = followUp
  const isAccount = record.type === 'account'
  const headId = `follow-up-${followUp.id}`
  const canMark = followUp.allowed?.edit && !error?.gone
  return (
    <li className="my-day__row" data-follow-up-id={followUp.id} tabIndex={-1}>
      <p className="my-day__name" id={headId}>
        <strong>{followUp.next_action}</strong>{' '}
        {followUp.is_late && !followUp.is_done && <span className="overdue-mark">{t('Late')}</span>}
        {followUp.is_done && <span className="done-mark">{t('Done')}</span>}{' '}
        <span className="my-day__due">{t('(due {date})', { date: formatDate(followUp.due_date) })}</span>
      </p>
      <div className="my-day__foot">
        {error && (
          <p className="alert alert-error my-day__message" role="alert">
            {tm(error.message)}
          </p>
        )}
        <div className="my-day__text">
          <p className="my-day__line">
            {isAccount ? t('Account:') : t('Opportunity:')}{' '}
            <Link to={isAccount ? `/accounts/${record.id}` : `/opportunities/${record.id}`}>{followUp.record.name}</Link>
          </p>
          {!isAccount && <AccountLine account={followUp.account} />}
        </div>
        {canMark && (
          <button type="button" className="btn my-day__mark-button" data-button="mark"
            onClick={onMark} disabled={running} aria-describedby={headId}>
            {followUp.is_done ? t('Not done') : t('Done')}
          </button>
        )}
      </div>
    </li>
  )
}

// An overdue deal has its expected close date, a quiet deal its number of days, at the right.
function DealRow({ deal }) {
  const { t, formatDate } = useLanguage()
  return (
    <li className="my-day__row my-day__deal">
      <div className="my-day__text">
        <p className="my-day__name">
          <Link to={`/opportunities/${deal.id}`}>{deal.name}</Link>
        </p>
        <AccountLine account={deal.account} />
        {deal.expected_close_date && (
          <p className="my-day__line">
            {t('Expected close date: ')}
            <span className="cell-nowrap">{formatDate(deal.expected_close_date)}</span>
          </p>
        )}
      </div>
      {!deal.expected_close_date && <p className="my-day__days">{t('{count} days', { count: deal.quiet_days })}</p>}
    </li>
  )
}
