// An Account's page (/accounts/:id; US1-6, US3, FR-002, FR-011): every field, the owner's
// full name and when it was created and last changed, in Japan time, then its Contacts
// section. Delete comes in phase 4.

import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api.js'
import RecordNotFound from '../components/RecordNotFound.jsx'
import { contactFullName } from '../contactName.js'
import { formatDateTime } from '../dates.js'

// A record id is a positive whole number: /accounts/abc is not an Account.
const ID_PATTERN = /^[1-9][0-9]*$/

export default function AccountDetailPage() {
  const { id } = useParams()
  if (!ID_PATTERN.test(id)) return <RecordNotFound backTo="/accounts" backLabel="Accounts" />
  // key: a different id gives a fresh page.
  return <AccountDetail key={id} id={id} />
}

function AccountDetail({ id }) {
  const [account, setAccount] = useState(null)
  const [error, setError] = useState(null)
  const [notFound, setNotFound] = useState(false)

  useEffect(() => {
    let cancelled = false
    api
      .get(`/accounts/${id}`)
      .then((a) => {
        if (!cancelled) setAccount(a)
      })
      .catch((err) => {
        if (cancelled) return
        if (err.status === 404) setNotFound(true)
        else setError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [id])

  if (notFound) return <RecordNotFound backTo="/accounts" backLabel="Accounts" />

  if (!account) {
    return (
      <section>
        <p>
          <Link to="/accounts">← Back to Accounts</Link>
        </p>
        {error ? <p className="alert alert-error">{error}</p> : <p className="muted">Loading…</p>}
      </section>
    )
  }

  return (
    <section>
      <p>
        <Link to="/accounts">← Back to Accounts</Link>
      </p>
      <div className="page-header">
        <h1>{account.name}</h1>
        <Link to={`/accounts/${account.id}/edit`} className="btn btn-primary">
          Edit
        </Link>
      </div>

      <div className="card">
        <dl className="detail-grid">
          <Detail label="Industry" value={account.industry} />
          <Detail label="Phone" value={account.phone} />
          <Detail
            label="Website"
            value={
              account.website && (
                // Only http/https addresses can be stored (research.md §8).
                <a href={account.website} target="_blank" rel="noopener noreferrer">
                  {account.website}
                </a>
              )
            }
          />
          <Detail label="Street" value={account.street} />
          <Detail label="City" value={account.city} />
          <Detail label="Prefecture/State" value={account.prefecture_state} />
          <Detail label="Postal code" value={account.postal_code} />
          <Detail label="Country" value={account.country} />
          <Detail
            label="Description"
            value={account.description && <span className="pre-wrap">{account.description}</span>}
          />
          <Detail label="Owner" value={account.owner.full_name} />
          <Detail label="Created" value={formatDateTime(account.created_at)} />
          <Detail label="Last changed" value={formatDateTime(account.updated_at)} />
        </dl>
      </div>

      <AccountContacts accountId={account.id} />
    </section>
  )
}

// The Account's Contacts section (US3-1, US3-2, FR-011): the Contacts linked to this Account
// that the user may see. A name opens the Contact's page with { fromAccountId } in the router
// state, so its back link returns here. "New Contact" opens the form with this Account chosen.
function AccountContacts({ accountId }) {
  const [contacts, setContacts] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    let cancelled = false
    api
      .get(`/contacts?account_id=${accountId}`)
      .then((list) => {
        if (!cancelled) setContacts(list)
      })
      .catch((err) => {
        if (!cancelled) setError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [accountId])

  return (
    <div className="related-section">
      <div className="page-header">
        <h2>Contacts</h2>
        <Link to={`/contacts/new?accountId=${accountId}`} className="btn btn-primary">
          New Contact
        </Link>
      </div>

      {error && <p className="alert alert-error">{error}</p>}
      {!error && contacts === null && <p className="muted">Loading…</p>}
      {contacts && contacts.length === 0 && <p className="muted">No Contacts yet.</p>}

      {contacts && contacts.length > 0 && (
        <table className="data-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Job title</th>
              <th>Email</th>
              <th>Phone</th>
            </tr>
          </thead>
          <tbody>
            {contacts.map((c) => (
              <tr key={c.id}>
                <td>
                  <Link to={`/contacts/${c.id}`} state={{ fromAccountId: accountId }}>
                    {contactFullName(c)}
                  </Link>
                </td>
                <td>{c.job_title}</td>
                <td>{c.email}</td>
                <td>{c.phone}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}

function Detail({ label, value }) {
  return (
    <>
      <dt>{label}</dt>
      <dd>{value || <span className="muted">—</span>}</dd>
    </>
  )
}
