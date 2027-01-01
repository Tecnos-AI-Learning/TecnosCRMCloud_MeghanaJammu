// The expected revenue by month on Home (007 FR-008, FR-011 to FR-018, FR-020; research.md §6 to §8).
// - The server works out everything (endpoint 60): the months, every total and both numbers. Nothing is added up here,
//   and the page never works out "today"; the month in the line "after ..." is the last month of the answer.
// - Loaded each time Home is opened. An answer that comes after leaving Home does nothing.
// - The bar itself is only for the eye (aria-hidden): every number is also there as text, with its month and part.
// - "Overdue" is shown only above ¥0, a line only above 0. When every total is ¥0, one text stands in the place of the
//   key and the bars; the lines follow their own rule.
// - "Try again" goes away when it is pressed, so the focus goes to the heading first.
// - Read only: no links (FR-018).

import { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'
import { useLanguage } from '../i18n/language.jsx'
import { formatYen } from '../money.js'

// The parts of a bar, in this order, as the answer names them.
const PARTS = ['won', 'commit', 'by_stage']

export default function ExpectedRevenue() {
  const { t, tw, formatMonth } = useLanguage()
  const [revenue, setRevenue] = useState(null) // the answer; null while loading and after a failure
  const [failed, setFailed] = useState(false)
  const [attempt, setAttempt] = useState(0) // "Try again" counts it up
  const headingRef = useRef(null)

  useEffect(() => {
    let cancelled = false
    setRevenue(null)
    setFailed(false)
    api
      .get('/expected-revenue')
      .then((answer) => {
        if (!cancelled) setRevenue(answer)
      })
      .catch(() => {
        // Always the one message of the spec. 401s are handled by api.js.
        if (!cancelled) setFailed(true)
      })
    return () => {
      cancelled = true
    }
  }, [attempt])

  function tryAgain() {
    headingRef.current?.focus()
    setAttempt((number) => number + 1)
  }

  function partName(part) {
    if (part === 'won') return tw('opportunity_stages', 'Won')
    return tw('forecasts', part === 'commit' ? 'Commit' : 'By stage')
  }

  // Overdue (without a month) stands before the months.
  const bars = revenue
    ? [revenue.overdue, ...revenue.months].filter((bar) => bar.month || bar.total > 0)
    : []
  const largest = Math.max(0, ...bars.map((bar) => bar.total))

  return (
    <section className="card expected-revenue" aria-labelledby="expected-revenue-heading">
      <h2 id="expected-revenue-heading" ref={headingRef} tabIndex={-1} className="expected-revenue__heading">
        {t('Expected revenue')}
      </h2>

      {failed && (
        <>
          <p className="alert alert-error" role="alert">
            {t('The expected revenue could not be loaded.')}
          </p>
          <button type="button" className="btn" onClick={tryAgain}>
            {t('Try again')}
          </button>
        </>
      )}
      {!failed && !revenue && <p className="muted">{t('Loading…')}</p>}

      {revenue && largest === 0 && <p className="muted">{t('There is no expected revenue to show yet.')}</p>}
      {largest > 0 && (
        <>
          <ul className="expected-revenue__key">
            {PARTS.map((part) => (
              <li key={part}>
                <span aria-hidden="true"
                  className={`expected-revenue__swatch expected-revenue__part expected-revenue__part--${part}`} />
                {partName(part)}
              </li>
            ))}
          </ul>
          <ul className="expected-revenue__bars">
            {bars.map((bar) => (
              <li key={bar.month ?? 0}>
                <p className="expected-revenue__head">
                  <span>
                    {bar.month ? formatMonth(bar.month) : <span className="overdue-mark">{t('Overdue')}</span>}
                  </span>{' '}
                  <span className="expected-revenue__total">{formatYen(bar.total)}</span>
                </p>
                <div className="expected-revenue__bar" aria-hidden="true">
                  {PARTS.filter((part) => bar[part] > 0).map((part) => (
                    <span key={part} className={`expected-revenue__part expected-revenue__part--${part}`}
                      style={{ width: `${(bar[part] / largest) * 100}%` }} />
                  ))}
                </div>
                {bar.total > 0 && (
                  <ul className="expected-revenue__amounts">
                    {PARTS.filter((part) => bar[part] > 0).map((part) => (
                      <li key={part}>
                        {partName(part)} {formatYen(bar[part])}
                      </li>
                    ))}
                  </ul>
                )}
              </li>
            ))}
          </ul>
        </>
      )}

      {revenue?.after_last_month > 0 && (
        <p className="expected-revenue__line">
          {t('Open Opportunities expected to close after {month}: {count}', {
            month: formatMonth(revenue.months.at(-1).month),
            count: revenue.after_last_month,
          })}
        </p>
      )}
      {revenue?.without_amount > 0 && (
        <p className="expected-revenue__line">
          {t('Open Opportunities without an amount: {count}', { count: revenue.without_amount })}
        </p>
      )}
    </section>
  )
}
