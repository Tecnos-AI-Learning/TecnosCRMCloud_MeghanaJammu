// A Contact's page (/contacts/:id; FR-007, US5): every field, the Account (a link to its
// page, or "Account not available" without a link when account_hidden is true, 005 US2-7), the
// owner's full name and when it was created and last changed, in Japan time.
// When opened from an Account's Contacts section, the router state { fromAccountId } makes
// the back link, and the page shown after "Delete", that Account's page.
// Rights (005 FR-026): Edit and Delete by contact.allowed from the server. Without the right the
// button is not there.
// A failed Delete (004 US4-3, FR-025, research.md §11): 404 (deleted by someone else) shows
// the not-found page with the link to the Contacts list; every other failure (refused, lost
// connection, server error) shows the message at the top of the page, above the name
// (role="alert"), and puts the focus on the page heading. The message goes away when Delete is
// chosen again or another page opens. After a 403 (not after another failure) the Contact is also
// fetched again (005 US5-8): the old page and the message stay, the buttons are locked until the
// answer; 404 -> the not-found page, another failure of that fetch -> its message is added.
// Delete (004 phase 6, T069: 004 US8-1..US8-3, US8-5, US8-6, FR-037, FR-038, FR-040): the
// question is "Delete <name>?"; after it is confirmed, the delete waits 5 seconds with
// "Deleting <name>… Undo" (useDelayedDelete, UndoBar) and only then is sent. During the wait and
// until the answer is handled, Edit and Delete cannot be used; the back link and the Account link
// stay usable (leaving the page deletes nothing). A failure after the wait goes to
// handleDeleteFailure (the rules above). Leaving after the delete was sent does not move the user
// to another page. 015: the bar builds the name when it is shown, so its order follows a switch.

import { useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api.js'
import { DeleteIcon, EditIcon } from '../components/Icons.jsx'
import RecordNotFound from '../components/RecordNotFound.jsx'
import UndoBar from '../components/UndoBar.jsx'
import { useLanguage } from '../i18n/language.jsx'
import { mark } from '../i18n/translate.js'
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
  const { t, tm, personName, formatDateTime } = useLanguage()
  const fromAccountId = location.state?.fromAccountId
  const back = fromAccountId
    ? { to: `/accounts/${fromAccountId}`, label: mark('← Back to the Account') }
    : { to: '/contacts', label: mark('← Back to Contacts') }

  const navigate = useNavigate()
  const [contact, setContact] = useState(null)
  const [error, setError] = useState(null)
  const [notFound, setNotFound] = useState(false)
  const [messages, setMessages] = useState([]) // the top message area
  const mounted = useRef(true)
  const headingRef = useRef(null)
  // The wait and the running delete: Edit and Delete cannot be used meanwhile.
  const delayedDelete = useDelayedDelete({ headingRef })
  const locked = delayedDelete.active

  // A failed delete (004 FR-025).
  async function handleDeleteFailure(err) {
    if (err.status === 404) {
      setNotFound(true) // deleted by someone else in the meantime (US5-5, 004 FR-025)
      return
    }
    // Every other failure, e.g. a lost connection or a server error: the message at the top, the
    // focus on the heading.
    setMessages([err.message])
    if (err.status === 403) {
      // The rights changed while the page was open: the old page stays visible while the Contact
      // is fetched again, so a button without its right goes away (005 US5-8).
      try {
        const fresh = await api.get(`/contacts/${id}`)
        if (mounted.current) setContact(fresh)
      } catch (fetchErr) {
        if (!mounted.current) return
        if (fetchErr.status === 404) {
          setNotFound(true)
          return
        }
        // The old page and the refusal message stay; the fetch's message is added.
        setMessages((current) => [...current, fetchErr.message])
      }
      if (!mounted.current) return // the page was left meanwhile
    }
    headingRef.current?.focus()
  }

  function handleDelete() {
    setMessages([]) // a new action clears the last message
    // US5-2, 004 FR-040; Cancel: nothing
    if (!window.confirm(t('Delete {name}?', { name: personName(contact) }))) return
    const contactId = contact.id // the Contact whose question was confirmed
    delayedDelete.start({
      name: null, // not kept: the bar builds it with personName when it is shown (015 research.md §4)
      // Sent by the timer after the wait (004 US8-1). stillHere(): the page is still shown.
      send: async (stillHere) => {
        try {
          await api.del(`/contacts/${contactId}`)
          // Back to the Account's page when opened from its Contacts section (US5-1).
          if (stillHere()) navigate(fromAccountId ? `/accounts/${fromAccountId}` : '/contacts')
        } catch (err) {
          // Awaited: the buttons stay locked until the record is here again (005 US5-8).
          if (stillHere()) await handleDeleteFailure(err) // 004 US8-6
        }
      },
    })
  }

  useEffect(() => {
    mounted.current = true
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
      mounted.current = false
    }
  }, [id])

  if (notFound) return <RecordNotFound backTo="/contacts" backLabel="Contacts" />

  if (!contact) {
    return (
      <section>
        <p>
          <Link to={back.to}>{t(back.label)}</Link>
        </p>
        {error ? <p className="alert alert-error">{tm(error)}</p> : <p className="muted">{t('Loading…')}</p>}
      </section>
    )
  }

  // The rights from the server (005 FR-026). Without the right the button is not there.
  const canEdit = contact.allowed?.edit
  const canDelete = contact.allowed?.delete

  return (
    <section>
      <p>
        <Link to={back.to}>{t(back.label)}</Link>
      </p>

      {messages.length > 0 && (
        <div className="alert alert-error top-message" role="alert">
          {messages.map((message, i) => (
            <p key={i} className="alert-line">
              {tm(message)}
            </p>
          ))}
        </div>
      )}

      <div className="page-header">
        <h1 ref={headingRef} tabIndex={-1}>
          {personName(contact)}
        </h1>
        {(canEdit || canDelete) && (
          <div className="header-actions">
            {canEdit && (
              <Link
                to={`/contacts/${contact.id}/edit`}
                className="btn btn-primary"
                aria-disabled={locked || undefined}
                onClick={(event) => {
                  if (locked) event.preventDefault()
                }}
              >
                <EditIcon />
                {t('Edit')}
              </Link>
            )}
            {canDelete && (
              <button
                type="button"
                className="btn btn-danger"
                ref={delayedDelete.deleteButtonRef}
                onClick={handleDelete}
                disabled={locked}
              >
                <DeleteIcon />
                {t('Delete')}
              </button>
            )}
          </div>
        )}
      </div>

      {delayedDelete.phase === 'waiting' && (
        <UndoBar
          name={personName(contact)}
          onUndo={delayedDelete.undo}
          buttonRef={delayedDelete.undoButtonRef}
        />
      )}

      <div className="card">
        <dl className="detail-grid">
          <Detail label={t('First name')} value={contact.first_name} />
          <Detail label={t('Last name')} value={contact.last_name} />
          <Detail
            label={t('Account')}
            value={
              contact.account ? (
                <Link to={`/accounts/${contact.account.id}`}>{contact.account.name}</Link>
              ) : (
                contact.account_hidden && t('Account not available')
              )
            }
          />
          <Detail label={t('Job title')} value={contact.job_title} />
          <Detail
            label={t('Email')}
            value={contact.email && <a href={`mailto:${contact.email}`}>{contact.email}</a>}
          />
          <Detail label={t('Phone')} value={contact.phone} />
          <Detail label={t('Owner')} value={contact.owner.full_name} />
          <Detail label={t('Created')} value={formatDateTime(contact.created_at)} />
          <Detail label={t('Last changed')} value={formatDateTime(contact.updated_at)} />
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
