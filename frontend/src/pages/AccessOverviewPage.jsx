// "Who can do what" (005 US7, FR-030, research.md §8): the rights of the four roles and the team
// tree, read-only. Everything comes from GET /users/access-overview, in the order of the page: the
// columns are its `roles`, and every word in the table is made by the server from the table of
// rights. The headings here are only labels; nothing is decided by a role name.

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'

export default function AccessOverviewPage() {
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
        <Link to="/users">← Back to Users</Link>
      </p>
      <h1>Who can do what</h1>

      {error && <p className="alert alert-error">{error}</p>}
      {!error && overview === null && <p className="muted">Loading…</p>}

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
  return (
    <>
      <h2 id="rights-heading">Rights of each role</h2>
      <div className="table-box">
        <table className="data-table rights-table" aria-labelledby="rights-heading">
          <thead>
            <tr>
              <th scope="col">Record and action</th>
              {roles.map((role) => (
                <th key={role} scope="col">
                  {role}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rights.map((row) => (
              <tr key={`${row.record} ${row.action}`}>
                <th scope="row">
                  {row.record}: {row.action}
                </th>
                {row.values.map((value, index) => (
                  <td key={roles[index]} data-label={roles[index]}>
                    {value}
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
  return (
    <div className="related-section team-tree">
      <h2>Teams</h2>
      {overview.teams.length > 0 && (
        <>
          <h3>Sales Managers and their Sales Reps</h3>
          <ul>
            {overview.teams.map(({ manager, sales_reps: salesReps }) => (
              <li key={manager.id}>
                {nameOf(manager)}
                {salesReps.length > 0 ? (
                  <People people={salesReps} />
                ) : (
                  <p className="muted">No Sales Reps yet.</p>
                )}
              </li>
            ))}
          </ul>
        </>
      )}
      <Group title="No manager" people={overview.no_manager} />
      <Group title="CEO" people={overview.ceos} />
      <Group title="Administrators" people={overview.administrators} />
    </div>
  )
}

// A group without anybody is not shown.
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
        <li key={person.id}>{nameOf(person)}</li>
      ))}
    </ul>
  )
}

const nameOf = (person) => person.full_name + (person.is_active ? '' : ' (inactive)')
