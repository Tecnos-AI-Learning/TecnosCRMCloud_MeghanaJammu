// "Who can do what" (005 US7, FR-030, research.md §8): the rights of the four roles and the team
// tree, read-only. Everything comes from GET /users/access-overview, in the order of the page: the
// columns are its `roles`, and every word in the table is made by the server from the table of
// rights. The headings here are only labels; nothing is decided by a role name.
// 015: the words of the server are translated with tw, from the lists "roles" and "rights_...".

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { useLanguage } from '../i18n/language.jsx'

export default function AccessOverviewPage() {
  const { t, tm } = useLanguage()
  const [overview, setOverview] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    let cancelled = false
    api
      .get('/users/access-overview')
      .then((answer) => {
        if (!cancelled) setOverview(answer)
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
      <p>
        <Link to="/users">{t('← Back to Users')}</Link>
      </p>
      <h1>{t('Who can do what')}</h1>

      {error && <p className="alert alert-error">{tm(error)}</p>}
      {!error && overview === null && <p className="muted">{t('Loading…')}</p>}

      {overview && (
        <>
          <RightsTable roles={overview.roles} rights={overview.rights} />
          <Teams overview={overview} />
        </>
      )}
    </section>
  )
}

// One row for each kind of record and action, one column for each role. On a phone each row is a
// card (003 research.md §16): its heading names the record and the action, the data-label the role.
function RightsTable({ roles, rights }) {
  const { t, tw } = useLanguage()
  return (
    <>
      <h2 id="rights-heading">{t('Rights of each role')}</h2>
      <div className="table-box">
        <table className="data-table rights-table" aria-labelledby="rights-heading">
          <thead>
            <tr>
              <th scope="col">{t('Record and action')}</th>
              {roles.map((role) => (
                <th key={role} scope="col">
                  {tw('roles', role)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rights.map((row) => (
              <tr key={`${row.record} ${row.action}`}>
                <th scope="row">
                  {t('{record}: {action}', {
                    record: tw('rights_records', row.record),
                    action: tw('rights_actions', row.action),
                  })}
                </th>
                {row.values.map((value, index) => (
                  <td key={roles[index]} data-label={tw('roles', roles[index])}>
                    {tw('rights_values', value)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}

function Teams({ overview }) {
  const { t, tw } = useLanguage()
  return (
    <div className="related-section team-tree">
      <h2>{t('Teams')}</h2>
      {overview.teams.length > 0 && (
        <>
          <h3>{t('Sales Managers and their Sales Reps')}</h3>
          <ul>
            {overview.teams.map(({ manager, sales_reps: salesReps }) => (
              <li key={manager.id}>
                <PersonName person={manager} />
                {salesReps.length > 0 ? (
                  <People people={salesReps} />
                ) : (
                  <p className="muted">{t('No Sales Reps yet.')}</p>
                )}
              </li>
            ))}
          </ul>
        </>
      )}
      <Group title={t('No manager')} people={overview.no_manager} />
      <Group title={tw('roles', 'CEO')} people={overview.ceos} />
      <Group title={t('Administrators')} people={overview.administrators} />
    </div>
  )
}

// A group without anybody is not shown. `title` is already translated.
function Group({ title, people }) {
  if (people.length === 0) return null
  return (
    <>
      <h3>{title}</h3>
      <People people={people} />
    </>
  )
}

function People({ people }) {
  return (
    <ul>
      {people.map((person) => (
        <li key={person.id}>
          <PersonName person={person} />
        </li>
      ))}
    </ul>
  )
}

// The name as typed; only "(inactive)" is translated.
function PersonName({ person }) {
  const { t } = useLanguage()
  return person.is_active ? person.full_name : t('{name} (inactive)', { name: person.full_name })
}
