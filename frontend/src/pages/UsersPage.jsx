// The Users page (US5-1): every user, active and inactive, sorted by full name by the server.
// There is no delete option anywhere (FR-011).
// 005 (FR-009, FR-029): role and manager. "No manager" only for a role that needs one, and the
// server says which roles these are (GET /users/form-choices); for every other role the manager
// stays empty.

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { NewIcon } from '../components/Icons.jsx'
import { useLanguage } from '../i18n/language.jsx'
import { statusLabel } from '../userLabels.js'

export default function UsersPage() {
  const { t, tm, tw } = useLanguage()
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
        <h1>{t('Users')}</h1>
        <div className="header-actions">
          <Link to="/users/access-overview" className="btn">
            {t('Who can do what')}
          </Link>
          <Link to="/users/new" className="btn btn-primary">
            <NewIcon />
            {t('New user')}
          </Link>
        </div>
      </div>

      {error && <p className="alert alert-error">{tm(error)}</p>}
      {!error && users === null && <p className="muted">{t('Loading…')}</p>}

      {/* Table box and data-label: on a phone each row is a card (003 research.md §16 (d)).
          Role, Status and Edit never break in the middle ("Administrator"). */}
      {users && (
        <div className="table-box">
          <table className="data-table">
            <thead>
              <tr>
                <th>{t('Full name')}</th>
                <th>{t('Email')}</th>
                <th>{t('Role')}</th>
                <th>{t('Manager')}</th>
                <th>{t('Status')}</th>
                <th>
                  <span className="visually-hidden">{t('Actions')}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} className={u.is_active ? undefined : 'row-inactive'}>
                  <td data-label={t('Full name')} className="cell-text">
                    {u.full_name}
                  </td>
                  <td data-label={t('Email')} className="cell-text">
                    {u.email}
                  </td>
                  <td data-label={t('Role')} className="cell-nowrap">
                    {tw('roles', u.role)}
                  </td>
                  <td data-label={t('Manager')} className="cell-text">
                    {u.manager?.full_name ??
                      (rolesWithManager.has(u.role) ? <span className="muted">{t('No manager')}</span> : null)}
                  </td>
                  <td data-label={t('Status')} className="cell-nowrap">
                    <span className={u.is_active ? 'badge badge-active' : 'badge badge-inactive'}>
                      {t(statusLabel(u.is_active))}
                    </span>
                  </td>
                  <td data-label={t('Actions')} className="cell-nowrap">
                    <Link to={`/users/${u.id}`}>{t('Edit')}</Link>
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
