// The Users page (US5-1): every user, active and inactive, sorted by full name by the server.
// There is no delete option anywhere (FR-011).

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { NewIcon } from '../components/Icons.jsx'
import { statusLabel, userTypeLabel } from '../userLabels.js'

export default function UsersPage() {
  const [users, setUsers] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    let cancelled = false
    api
      .get('/users')
      .then((list) => {
        if (!cancelled) setUsers(list)
      })
      .catch((err) => {
        // e.g. 403 after being changed to Standard User. 401s are handled by api.js.
        if (!cancelled) setError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [])

  return (
    <section>
      <div className="page-header">
        <h1>Users</h1>
        <Link to="/users/new" className="btn btn-primary">
          <NewIcon />
          New user
        </Link>
      </div>

      {error && <p className="alert alert-error">{error}</p>}
      {!error && users === null && <p className="muted">Loading…</p>}

      {/* Table box and data-label: on a phone each row is a card (003 research.md §16 (d)).
          Type, Status and Edit never break in the middle ("Administrator"). */}
      {users && (
        <div className="table-box">
          <table className="data-table">
            <thead>
              <tr>
                <th>Full name</th>
                <th>Email</th>
                <th>Type</th>
                <th>Status</th>
                <th>
                  <span className="visually-hidden">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} className={u.is_active ? undefined : 'row-inactive'}>
                  <td data-label="Full name" className="cell-text">
                    {u.full_name}
                  </td>
                  <td data-label="Email" className="cell-text">
                    {u.email}
                  </td>
                  <td data-label="Type" className="cell-nowrap">
                    {userTypeLabel(u.user_type)}
                  </td>
                  <td data-label="Status" className="cell-nowrap">
                    <span className={u.is_active ? 'badge badge-active' : 'badge badge-inactive'}>
                      {statusLabel(u.is_active)}
                    </span>
                  </td>
                  <td data-label="Actions" className="cell-nowrap">
                    <Link to={`/users/${u.id}`}>Edit</Link>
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
