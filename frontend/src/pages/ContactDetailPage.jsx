// A Contact's page (/contacts/:id; FR-007): every field, the Account (a link to its page),
// the owner's full name and when it was created and last changed, in Japan time.
// When opened from an Account's Contacts section, the router state { fromAccountId } makes
// the back link go to that Account. Delete comes in phase 4.

import { useEffect, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import { api } from '../api.js'
import RecordNotFound from '../components/RecordNotFound.jsx'
import { contactFullName } from '../contactName.js'
import { formatDateTime } from '../dates.js'

// A record id is a positive whole number: /contacts/abc is not a Contact.
const ID_PATTERN = /^[1-9][0-9]*$/

export default function ContactDetailPage() {
  const { id } = useParams()
  if (!ID_PATTERN.test(id)) return <RecordNotFound backTo="/contacts" backLabel="Contacts" />
  // key: a different id gives a fresh page.
  return <ContactDetail key={id} id={id} />
}

function ContactDetail({ id }) {
  const location = useLocation()
  const fromAccountId = location.state?.fromAccountId
  const back = fromAccountId
    ? { to: `/accounts/${fromAccountId}`, label: '← Back to the Account' }
    : { to: '/contacts', label: '← Back to Contacts' }

  const [contact, setContact] = useState(null)
  const [error, setError] = useState(null)
  const [notFound, setNotFound] = useState(false)

  useEffect(() => {
    let cancelled = false
    api
      .get(`/contacts/${id}`)
      .then((c) => {
        if (!cancelled) setContact(c)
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

  if (notFound) return <RecordNotFound backTo="/contacts" backLabel="Contacts" />

  if (!contact) {
    return (
      <section>
        <p>
          <Link to={back.to}>{back.label}</Link>
        </p>
        {error ? <p className="alert alert-error">{error}</p> : <p className="muted">Loading…</p>}
      </section>
    )
  }

  return (
    <section>
      <p>
        <Link to={back.to}>{back.label}</Link>
      </p>
      <div className="page-header">
        <h1>{contactFullName(contact)}</h1>
        <Link to={`/contacts/${contact.id}/edit`} className="btn btn-primary">
          Edit
        </Link>
      </div>

      <div className="card">
        <dl className="detail-grid">
          <Detail label="First name" value={contact.first_name} />
          <Detail label="Last name" value={contact.last_name} />
          <Detail
            label="Account"
            value={
              contact.account && (
                <Link to={`/accounts/${contact.account.id}`}>{contact.account.name}</Link>
              )
            }
          />
          <Detail label="Job title" value={contact.job_title} />
          <Detail
            label="Email"
            value={contact.email && <a href={`mailto:${contact.email}`}>{contact.email}</a>}
          />
          <Detail label="Phone" value={contact.phone} />
          <Detail label="Owner" value={contact.owner.full_name} />
          <Detail label="Created" value={formatDateTime(contact.created_at)} />
          <Detail label="Last changed" value={formatDateTime(contact.updated_at)} />
        </dl>
      </div>
    </section>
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
