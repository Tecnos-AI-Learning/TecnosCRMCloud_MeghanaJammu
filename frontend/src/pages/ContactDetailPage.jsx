// A Contact's page (/contacts/:id; FR-007, US5): every field, the Account (a link to its
// page), the owner's full name and when it was created and last changed, in Japan time.
// When opened from an Account's Contacts section, the router state { fromAccountId } makes
// the back link, and the page shown after "Delete", that Account's page.
// A failed Delete (004 US4-3, FR-025, research.md §11): 404 (deleted by someone else) shows
// the not-found page with the link to the Contacts list; every other failure (refused, lost
// connection, server error) shows the message at the top of the page, above the name
// (role="alert"), and puts the focus on the page heading. The message goes away when Delete is
// chosen again or another page opens.

import { useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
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

  const navigate = useNavigate()
  const [contact, setContact] = useState(null)
  const [error, setError] = useState(null)
  const [notFound, setNotFound] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState(null)
  const headingRef = useRef(null)

  async function handleDelete() {
    setDeleteError(null) // a new action clears the last message
    if (!window.confirm(`Delete ${contactFullName(contact)}? This cannot be undone.`)) return // US5-2
    setDeleting(true)
    try {
      await api.del(`/contacts/${contact.id}`)
      // Back to the Account's page when opened from its Contacts section (US5-1).
      navigate(fromAccountId ? `/accounts/${fromAccountId}` : '/contacts')
    } catch (err) {
      if (err.status === 404) {
        setNotFound(true) // deleted by someone else in the meantime (US5-5, 004 FR-025)
        return
      }
      // e.g. 403 from the central permission check, a lost connection or a server error:
      // the message at the top, the focus on the heading.
      setDeleteError(err.message)
      setDeleting(false)
      headingRef.current?.focus()
    }
  }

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

      {deleteError && (
        <div className="alert alert-error top-message" role="alert">
          {deleteError}
        </div>
      )}

      <div className="page-header">
        <h1 ref={headingRef} tabIndex={-1}>
          {contactFullName(contact)}
        </h1>
        <div className="header-actions">
          <Link to={`/contacts/${contact.id}/edit`} className="btn btn-primary">
            Edit
          </Link>
          <button
            type="button"
            className="btn btn-danger"
            onClick={handleDelete}
            disabled={deleting}
          >
            Delete
          </button>
        </div>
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
