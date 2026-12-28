// The Users page (US5-1): every user, active and inactive, sorted by full name by the server.
// There is no delete option anywhere (FR-011).
// 005 (FR-009, FR-029): role and manager. "No manager" only for a role that needs one, and the
// server says which roles these are (GET /users/form-choices); for every other role the manager
// stays empty.

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { NewIcon } from '../components/Icons.jsx'
import { statusLabel } from '../userLabels.js'

export default function UsersPage() {
  const [users, setUsers] = useState(null)
  const [rolesWithManager, setRolesWithManager] = useState(new Set())
  const [error, setError] = useState(null)

  useEffect(() => {
    let cancelled = false
    Promise.all([api.get('/users'), api.get('/users/form-choices')])
      .then(([list, choices]) => {
        if (cancelled) return
        setRolesWithManager(new Set(choices.roles.filter((r) => r.needs_manager).map((r) => r.name)))
        setUsers(list)
      })
      .catch((err) => {
        // e.g. 403 after losing the right to manage users. 401s are handled by api.js.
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
        <div className="header-actions">
          <Link to="/users/access-overview" className="btn">
            Who can do what
          </Link>
          <Link to="/users/new" className="btn btn-primary">
            <NewIcon />
            New user
          </Link>
        </div>
      </div>

      {error && <p className="alert alert-error">{error}</p>}
      {!error && users === null && <p className="muted">Loading…</p>}

      {/* Table box and data-label: on a phone each row is a card (003 research.md §16 (d)).
          Role, Status and Edit never break in the middle ("Administrator"). */}
      {users && (
        <div className="table-box">
          <table className="data-table">
            <thead>
              <tr>
                <th>Full name</th>
                <th>Email</th>
                <th>Role</th>
                <th>Manager</th>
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
                  <td data-label="Role" className="cell-nowrap">
                    {u.role}
                  </td>
                  <td data-label="Manager" className="cell-text">
                    {u.manager?.full_name ??
                      (rolesWithManager.has(u.role) ? <span className="muted">No manager</span> : null)}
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
