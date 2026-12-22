// The Accounts list (/accounts; US1-4, FR-005): the Accounts the user may see, sorted by
// name by the server, each name linking to the Account's page.

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'

export default function AccountsPage() {
  const [accounts, setAccounts] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    let cancelled = false
    api
      .get('/accounts')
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
  }, [])

  return (
    <section>
      <div className="page-header">
        <h1>Accounts</h1>
        <Link to="/accounts/new" className="btn btn-primary">
          New Account
        </Link>
      </div>

      {error && <p className="alert alert-error">{error}</p>}
      {!error && accounts === null && <p className="muted">Loading…</p>}

      {accounts && accounts.length === 0 && (
        <p className="muted">No Accounts yet. Use "New Account" to add the first one.</p>
      )}

      {accounts && accounts.length > 0 && (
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
                <td>
                  <Link to={`/accounts/${a.id}`}>{a.name}</Link>
                </td>
                <td>{a.industry}</td>
                <td>{a.phone}</td>
                <td>{a.city}</td>
                <td>{a.owner.full_name}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
