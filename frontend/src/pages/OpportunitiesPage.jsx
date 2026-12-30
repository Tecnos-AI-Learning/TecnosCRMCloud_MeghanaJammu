// The Opportunities list (/opportunities/list; 003 US1-12, US1-13, FR-005, FR-006, FR-012,
// FR-014, FR-038): the Opportunities the user may see, open ones first, then closed, each by
// expected close date, name and id (sorted by the server). The search box sends the trimmed
// text as ?q= (part of the name); an empty search shows the full list.
// The table sits in a table box and every cell has a data-label, so on a phone each row is
// shown as a card (styles.css). An Account the user may not see is "Account not available",
// with no link. A link goes back to the board (/opportunities; US2-16, FR-005). "New Opportunity"
// only when the server says that the user may create one (005 FR-026).
// 011 (specs/011-opportunity-filters): filters, stage and "Sort by" below the search box.
// - All in the browser, on the records of the last answer: a change sends no request. They work together with the
//   search, which the server answers, and stay chosen after a search and a switch of the language.
// - The first load waits for the Opportunities and the stages. When only the stages fail, the list is shown, the
//   stage has just "All stages", and the message is at that field; the next search asks for them again (D20).
// - The controls appear with the first answer and then stay, also during a search, after an error and on an empty
//   list (D17). Their choices for owner and Account keep the last answer until the next one is there.
// - The answer remembers its search (`query`). While it is not the one of the search now, there is only "Loading…":
//   otherwise an empty answer would be shown for a moment as "No Opportunities yet." after "Clear search" (2026-12-31).
// - Above the table: the number of its rows, or the message for no match, in one role="status", so a screen reader is
//   told once when it changes. It never says that others are hidden. "Clear filters" is outside it.
// - The page has no rule for a role: the choices and the number come only from what the server sent.
// - After Back, Forward and a refresh the page opens with the search, filters, order and open or closed "Filters" it was
//   left with, and loads the records fresh (D10; useOpening in OpportunityFilters.jsx). The first good answer checks
//   them in the step in which the controls appear: a kept owner, Account or stage that is not there goes back to "All",
//   so no name of a hidden record is ever shown (D11). Before it there is only "Loading…".
// - OpportunitiesPage is only the outer part: a jump to another entry of this page mounts OpportunityList again.

import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import { NewIcon, OpportunitiesIcon } from '../components/Icons.jsx'
import OpportunityCount from '../components/OpportunityCount.jsx'
import OpportunityFilters, {
  ClearFiltersButton,
  useOpening,
  useOpportunityFilters,
} from '../components/OpportunityFilters.jsx'
import SearchBox from '../components/SearchBox.jsx'
import { useLanguage } from '../i18n/language.jsx'
import { formatYen } from '../money.js'
import { loadStages } from '../opportunityChoices.js'
import { filterAndSort } from '../opportunityFilters.js'

// The names of the stages, or none with the message why.
async function loadStageNames() {
  try {
    return { stages: (await loadStages()).map((stage) => stage.name), stagesError: null }
  } catch (err) {
    return { stages: [], stagesError: err.message }
  }
}

export default function OpportunitiesPage() {
  const opening = useOpening('list')
  return <OpportunityList key={opening.number} opening={opening} />
}

function OpportunityList({ opening }) {
  const { user } = useAuth()
  const { t, tm, tw, formatDate } = useLanguage()
  const [answer, setAnswer] = useState(null) // the last one: { query, records, stages, stagesError }
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [query, setQuery] = useState(opening.values.query)
  const controls = useOpportunityFilters(opening, { query })
  const { filters, sort } = controls

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError(null)
    const path = query ? `/opportunities?q=${encodeURIComponent(query)}` : '/opportunities'
    Promise.all([api.get(path), loadStageNames()])
      .then(([records, stageNames]) => {
        if (cancelled) return
        setAnswer({ query, records, ...stageNames })
        controls.checkFirstAnswer(records, stageNames.stages)
        setLoading(false)
      })
      .catch((err) => {
        // e.g. 403 from the central permission check. 401s are handled by api.js.
        if (cancelled) return
        setError(err.message)
        setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [query])

  // All that the server found for this search. `loading` alone comes one render too late: the effect sets it after the
  // render with the new search.
  const isReady = !loading && !error && answer.query === query
  const opportunities = isReady ? answer.records : null
  const shown = useMemo(
    () => (opportunities ? filterAndSort(opportunities, filters, sort) : []),
    [opportunities, filters, sort],
  )
  const noMatch = opportunities !== null && opportunities.length > 0 && shown.length === 0

  return (
    <section>
      <div className="page-header">
        <h1>{t('Opportunities')}</h1>
        {user?.allowed?.create?.opportunity && (
          <Link to="/opportunities/new" className="btn btn-primary">
            <NewIcon />
            {t('New Opportunity')}
          </Link>
        )}
      </div>

      <p>
        <Link to="/opportunities">{t('Show as board')}</Link>
      </p>

      <SearchBox label={t('Search Opportunities by name')} value={query} onSearch={setQuery} />

      {answer && (
        <OpportunityFilters controls={controls} records={answer.records} stages={answer.stages}
          stagesError={answer.stagesError} />
      )}

      {error && <p className="alert alert-error">{tm(error)}</p>}
      {!error && opportunities === null && <p className="muted">{t('Loading…')}</p>}

      {opportunities && opportunities.length === 0 && !query && (
        <p className="muted empty-list">
          <OpportunitiesIcon size={24} />
          {t('No Opportunities yet.')}
        </p>
      )}
      {opportunities && opportunities.length === 0 && query && (
        <p className="muted">
          {t('No records match your search.')}{' '}
          <button type="button" className="link-button" onClick={() => setQuery('')}>
            {t('Clear search')}
          </button>
        </p>
      )}

      {/* There from the first answer on, so opening the page is no change for a screen reader. */}
      {answer && (
        <div className="opportunity-result">
          <div role="status" className="opportunity-result__text muted">
            {shown.length > 0 && <OpportunityCount count={shown.length} />}
            {noMatch && t('No Opportunities match the filters.')}
          </div>
          {noMatch && <ClearFiltersButton controls={controls} className="link-button" />}
        </div>
      )}

      {shown.length > 0 && (
        <div className="table-box">
          <table className="data-table">
            <thead>
              <tr>
                <th>{tw('opportunity', 'Name')}</th>
                <th>{t('Account')}</th>
                <th>{t('Stage')}</th>
                <th>{t('Amount')}</th>
                <th>{t('Expected close date')}</th>
                <th>{t('Owner')}</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((o) => (
                <tr key={o.id} data-card-id={o.id}>
                  <td data-label={tw('opportunity', 'Name')} className="cell-text">
                    <Link to={`/opportunities/${o.id}`}>{o.name}</Link>
                  </td>
                  <td data-label={t('Account')} className="cell-text">
                    {o.account ? (
                      <Link to={`/accounts/${o.account.id}`}>{o.account.name}</Link>
                    ) : (
                      <span className="muted">{t('Account not available')}</span>
                    )}
                  </td>
                  <td data-label={t('Stage')} className="cell-nowrap">
                    {tw('opportunity_stages', o.stage)}
                  </td>
                  <td data-label={t('Amount')} className="cell-nowrap">
                    {formatYen(o.amount)}
                  </td>
                  <td data-label={t('Expected close date')}>
                    <span className="cell-nowrap">{formatDate(o.expected_close_date)}</span>
                    {o.is_overdue && <span className="overdue-mark">{t('Overdue')}</span>}
                  </td>
                  <td data-label={t('Owner')} className="cell-text">
                    {o.owner.full_name}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
