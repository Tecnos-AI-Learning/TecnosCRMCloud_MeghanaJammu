// The Opportunities list (/opportunities/list; 003 US1-12, US1-13, FR-005, FR-006, FR-012,
// FR-014, FR-038): the Opportunities the user may see, open ones first, then closed, each by
// expected close date, name and id (sorted by the server). The search box sends the trimmed
// text as ?q= (part of the name); an empty search shows the full list.
// The table sits in a table box and every cell has a data-label, so on a phone each row is
// shown as a card (styles.css). An Account the user may not see is "Account not available",
// with no link. A link goes back to the board (/opportunities; US2-16, FR-005). "New Opportunity"
// only when the server says that the user may create one (005 FR-026).

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import { NewIcon, OpportunitiesIcon } from '../components/Icons.jsx'
import SearchBox from '../components/SearchBox.jsx'
import { formatDate } from '../dates.js'
import { formatYen } from '../money.js'

export default function OpportunitiesPage() {
  const { user } = useAuth()
  const [opportunities, setOpportunities] = useState(null)
  const [error, setError] = useState(null)
  const [query, setQuery] = useState('')

  useEffect(() => {
    let cancelled = false
    setOpportunities(null)
    setError(null)
    const path = query ? `/opportunities?q=${encodeURIComponent(query)}` : '/opportunities'
    api
      .get(path)
      .then((list) => {
        if (!cancelled) setOpportunities(list)
      })
      .catch((err) => {
        // e.g. 403 from the central permission check. 401s are handled by api.js.
        if (!cancelled) setError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [query])

  return (
    <section>
      <div className="page-header">
        <h1>Opportunities</h1>
        {user?.allowed?.create?.opportunity && (
          <Link to="/opportunities/new" className="btn btn-primary">
            <NewIcon />
            New Opportunity
          </Link>
        )}
      </div>

      <p>
        <Link to="/opportunities">Show as board</Link>
      </p>

      <SearchBox label="Search Opportunities by name" value={query} onSearch={setQuery} />

      {error && <p className="alert alert-error">{error}</p>}
      {!error && opportunities === null && <p className="muted">Loading…</p>}

      {opportunities && opportunities.length === 0 && !query && (
        <p className="muted empty-list">
          <OpportunitiesIcon size={24} />
          No Opportunities yet.
        </p>
      )}
      {opportunities && opportunities.length === 0 && query && (
        <p className="muted">
          No records match your search.{' '}
          <button type="button" className="link-button" onClick={() => setQuery('')}>
            Clear search
          </button>
        </p>
      )}

      {opportunities && opportunities.length > 0 && (
        <div className="table-box">
          <table className="data-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Account</th>
                <th>Stage</th>
                <th>Amount</th>
                <th>Expected close date</th>
                <th>Owner</th>
              </tr>
            </thead>
            <tbody>
              {opportunities.map((o) => (
                <tr key={o.id}>
                  <td data-label="Name" className="cell-text">
                    <Link to={`/opportunities/${o.id}`}>{o.name}</Link>
                  </td>
                  <td data-label="Account" className="cell-text">
                    {o.account ? (
                      <Link to={`/accounts/${o.account.id}`}>{o.account.name}</Link>
                    ) : (
                      <span className="muted">Account not available</span>
                    )}
                  </td>
                  <td data-label="Stage" className="cell-nowrap">
                    {o.stage}
                  </td>
                  <td data-label="Amount" className="cell-nowrap">
                    {formatYen(o.amount)}
                  </td>
                  <td data-label="Expected close date">
                    <span className="cell-nowrap">{formatDate(o.expected_close_date)}</span>
                    {o.is_overdue && <span className="overdue-mark">Overdue</span>}
                  </td>
                  <td data-label="Owner" className="cell-text">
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
