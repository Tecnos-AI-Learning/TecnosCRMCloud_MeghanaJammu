// The Contacts list (/contacts; US2-4, FR-010): the Contacts the user may see, sorted by last
// name, first name by the server. The full name links to the Contact's page, the Account
// name to the Account's page.

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { contactFullName } from '../contactName.js'

export default function ContactsPage() {
  const [contacts, setContacts] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    let cancelled = false
    api
      .get('/contacts')
      .then((list) => {
        if (!cancelled) setContacts(list)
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
        <h1>Contacts</h1>
        <Link to="/contacts/new" className="btn btn-primary">
          New Contact
        </Link>
      </div>

      {error && <p className="alert alert-error">{error}</p>}
      {!error && contacts === null && <p className="muted">Loading…</p>}

      {contacts && contacts.length === 0 && (
        <p className="muted">No Contacts yet. Use "New Contact" to add the first one.</p>
      )}

      {contacts && contacts.length > 0 && (
        <table className="data-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Account</th>
              <th>Job title</th>
              <th>Email</th>
              <th>Phone</th>
              <th>Owner</th>
            </tr>
          </thead>
          <tbody>
            {contacts.map((c) => (
              <tr key={c.id}>
                <td>
                  <Link to={`/contacts/${c.id}`}>{contactFullName(c)}</Link>
                </td>
                <td>{c.account && <Link to={`/accounts/${c.account.id}`}>{c.account.name}</Link>}</td>
                <td>{c.job_title}</td>
                <td>{c.email}</td>
                <td>{c.phone}</td>
                <td>{c.owner.full_name}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
