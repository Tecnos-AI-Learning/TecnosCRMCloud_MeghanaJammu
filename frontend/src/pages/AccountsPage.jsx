// The Accounts list (/accounts; US1-4, US4, FR-005, FR-013): the Accounts the user may see,
// sorted by name by the server, each name linking to the Account's page. The search box
// sends the trimmed text as ?q=; an empty search shows the full list. "New Account" only when the
// server says that the user may create one (005 FR-026).

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import { AccountsIcon, NewIcon } from '../components/Icons.jsx'
import SearchBox from '../components/SearchBox.jsx'

export default function AccountsPage() {
  const { user } = useAuth()
  const [accounts, setAccounts] = useState(null)
  const [error, setError] = useState(null)
  const [query, setQuery] = useState('')

  useEffect(() => {
    let cancelled = false
    setAccounts(null)
    setError(null)
    const path = query ? `/accounts?q=${encodeURIComponent(query)}` : '/accounts'
    api
      .get(path)
      .then((list) => {
        if (!cancelled) setAccounts(list)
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
        <h1>Accounts</h1>
        {user?.allowed?.create?.account && (
          <Link to="/accounts/new" className="btn btn-primary">
            <NewIcon />
            New Account
          </Link>
        )}
      </div>

      <SearchBox label="Search Accounts by name" value={query} onSearch={setQuery} />

      {error && <p className="alert alert-error">{error}</p>}
      {!error && accounts === null && <p className="muted">Loading…</p>}

      {accounts && accounts.length === 0 && !query && (
        <p className="muted empty-list">
          <AccountsIcon size={24} />
          No Accounts yet.
        </p>
      )}
      {accounts && accounts.length === 0 && query && (
        <p className="muted">
          No records match your search.{' '}
          <button type="button" className="link-button" onClick={() => setQuery('')}>
            Clear search
          </button>
        </p>
      )}

      {/* Table box and data-label: on a phone each row is a card (003 research.md §16 (d)). */}
      {accounts && accounts.length > 0 && (
        <div className="table-box">
          <table className="data-table">
            <thead>
              <tr>
                <th>Account name</th>
                <th>Industry</th>
                <th>Phone</th>
                <th>City</th>
                <th>Owner</th>
              </tr>
            </thead>
            <tbody>
              {accounts.map((a) => (
                <tr key={a.id}>
                  <td data-label="Account name" className="cell-text">
                    <Link to={`/accounts/${a.id}`}>{a.name}</Link>
                  </td>
                  <td data-label="Industry" className="cell-text">
                    {a.industry}
                  </td>
                  <td data-label="Phone" className="cell-text">
                    {a.phone}
                  </td>
                  <td data-label="City" className="cell-text">
                    {a.city}
                  </td>
                  <td data-label="Owner" className="cell-text">
                    {a.owner.full_name}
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
