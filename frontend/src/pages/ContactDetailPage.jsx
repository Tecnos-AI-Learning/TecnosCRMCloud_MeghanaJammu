// A Contact's page (/contacts/:id; FR-007, US5): every field, the Account (a link to its
// page), the owner's full name and when it was created and last changed, in Japan time.
// When opened from an Account's Contacts section, the router state { fromAccountId } makes
// the back link, and the page shown after "Delete", that Account's page.
// A failed Delete (004 US4-3, FR-025, research.md §11): 404 (deleted by someone else) shows
// the not-found page with the link to the Contacts list; every other failure (refused, lost
// connection, server error) shows the message at the top of the page, above the name
// (role="alert"), and puts the focus on the page heading. The message goes away when Delete is
// chosen again or another page opens.
// Delete (004 phase 6, T069: 004 US8-1..US8-3, US8-5, US8-6, FR-037, FR-038, FR-040): the
// question is "Delete <name>?"; after it is confirmed, the delete waits 5 seconds with
// "Deleting <name>… Undo" (useDelayedDelete, UndoBar) and only then is sent. During the wait and
// until the answer is handled, Edit and Delete cannot be used; the back link and the Account link
// stay usable (leaving the page deletes nothing). A failure after the wait goes to
// handleDeleteFailure (the rules above). Leaving after the delete was sent does not move the user
// to another page.

import { useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api.js'
import { DeleteIcon, EditIcon } from '../components/Icons.jsx'
import RecordNotFound from '../components/RecordNotFound.jsx'
import UndoBar from '../components/UndoBar.jsx'
import { contactFullName } from '../contactName.js'
import { formatDateTime } from '../dates.js'
import { useDelayedDelete } from '../useDelayedDelete.js'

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
  const [deleteError, setDeleteError] = useState(null)
  const headingRef = useRef(null)
  // The wait and the running delete: Edit and Delete cannot be used meanwhile.
  const delayedDelete = useDelayedDelete({ headingRef })
  const locked = delayedDelete.active

  // A failed delete (004 FR-025).
  function handleDeleteFailure(err) {
    if (err.status === 404) {
      setNotFound(true) // deleted by someone else in the meantime (US5-5, 004 FR-025)
      return
    }
    // e.g. 403 from the central permission check, a lost connection or a server error:
    // the message at the top, the focus on the heading.
    setDeleteError(err.message)
    headingRef.current?.focus()
  }

  function handleDelete() {
    setDeleteError(null) // a new action clears the last message
    const name = contactFullName(contact)
    if (!window.confirm(`Delete ${name}?`)) return // US5-2, 004 FR-040; Cancel: nothing
    const contactId = contact.id // the Contact whose question was confirmed
    delayedDelete.start({
      name,
      // Sent by the timer after the wait (004 US8-1). stillHere(): the page is still shown.
      send: async (stillHere) => {
        try {
          await api.del(`/contacts/${contactId}`)
          // Back to the Account's page when opened from its Contacts section (US5-1).
          if (stillHere()) navigate(fromAccountId ? `/accounts/${fromAccountId}` : '/contacts')
        } catch (err) {
          if (stillHere()) handleDeleteFailure(err) // 004 US8-6
        }
      },
    })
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
          <Link
            to={`/contacts/${contact.id}/edit`}
            className="btn btn-primary"
            aria-disabled={locked || undefined}
            onClick={(event) => {
              if (locked) event.preventDefault()
            }}
          >
            <EditIcon />
            Edit
          </Link>
          <button
            type="button"
            className="btn btn-danger"
            ref={delayedDelete.deleteButtonRef}
            onClick={handleDelete}
            disabled={locked}
          >
            <DeleteIcon />
            Delete
          </button>
        </div>
      </div>

      {delayedDelete.phase === 'waiting' && (
        <UndoBar
          name={delayedDelete.name}
          onUndo={delayedDelete.undo}
          buttonRef={delayedDelete.undoButtonRef}
        />
      )}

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
