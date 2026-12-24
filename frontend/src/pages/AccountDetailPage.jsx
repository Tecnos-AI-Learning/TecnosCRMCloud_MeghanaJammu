// An Account's page (/accounts/:id; US1-6, US3, US5, FR-002, FR-004, FR-011): every field,
// the owner's full name and when it was created and last changed, in Japan time, then its
// Contacts section and (003 US5, FR-027) its Opportunities section. "Delete" asks first,
// saying how many Contacts (of those the user may see, research.md §5) will be kept without
// an Account.
// A failed Delete (004 US4-3, FR-025, research.md §11): 404 (deleted by someone else) shows
// the not-found page with the link to the Accounts list; every other failure (refused, e.g.
// 409 account_has_opportunities or 403; lost connection; server error) shows the message at
// the top of the page, above the name (role="alert"), and puts the focus on the page heading.
// The message goes away when Delete is chosen again or another page opens.

import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api.js'
import RecordNotFound from '../components/RecordNotFound.jsx'
import { contactFullName } from '../contactName.js'
import { formatDate, formatDateTime } from '../dates.js'
import { formatYen } from '../money.js'

// A record id is a positive whole number: /accounts/abc is not an Account.
const ID_PATTERN = /^[1-9][0-9]*$/

export default function AccountDetailPage() {
  const { id } = useParams()
  if (!ID_PATTERN.test(id)) return <RecordNotFound backTo="/accounts" backLabel="Accounts" />
  // key: a different id gives a fresh page.
  return <AccountDetail key={id} id={id} />
}

// The confirmation text, e.g. "Delete Kobe Steel Works? 2 Contacts will be kept without an
// Account." With no Contacts only the question is asked. contactCount is null when the
// Contacts section could not be loaded: then the question gives no number.
function deleteQuestion(name, contactCount) {
  if (contactCount === null) return `Delete ${name}? Its Contacts will be kept without an Account.`
  if (contactCount === 0) return `Delete ${name}?`
  const contacts = contactCount === 1 ? '1 Contact' : `${contactCount} Contacts`
  return `Delete ${name}? ${contacts} will be kept without an Account.`
}

function AccountDetail({ id }) {
  const navigate = useNavigate()
  const [account, setAccount] = useState(null)
  const [error, setError] = useState(null)
  const [notFound, setNotFound] = useState(false)
  // Number of Contacts in the Contacts section; null until that section has loaded, and
  // still null if it failed to load.
  const [contactCount, setContactCount] = useState(null)
  // True once the Contacts section has either loaded or failed: Delete waits for that.
  const [contactsDone, setContactsDone] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState(null)
  const headingRef = useRef(null)

  async function handleDelete() {
    setDeleteError(null) // a new action clears the last message
    if (!window.confirm(deleteQuestion(account.name, contactCount))) return // US5-2
    setDeleting(true)
    try {
      await api.del(`/accounts/${account.id}`)
      navigate('/accounts')
    } catch (err) {
      if (err.status === 404) {
        setNotFound(true) // deleted by someone else in the meantime (004 FR-025)
        return
      }
      // e.g. 409 account_has_opportunities, 403 from the central permission check, a lost
      // connection or a server error: the message at the top, the focus on the heading.
      setDeleteError(err.message)
      setDeleting(false)
      headingRef.current?.focus()
    }
  }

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

      {deleteError && (
        <div className="alert alert-error top-message" role="alert">
          {deleteError}
        </div>
      )}

      <div className="page-header">
        <h1 ref={headingRef} tabIndex={-1}>
          {account.name}
        </h1>
        <div className="header-actions">
          <Link to={`/accounts/${account.id}/edit`} className="btn btn-primary">
            Edit
          </Link>
          <button
            type="button"
            className="btn btn-danger"
            onClick={handleDelete}
            // The count in the question needs the Contacts section first; if that section
            // failed, Delete still works and the question gives no number.
            disabled={!contactsDone || deleting}
          >
            Delete
          </button>
        </div>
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

      <AccountContacts
        accountId={account.id}
        onLoaded={(list) => {
          setContactCount(list.length)
          setContactsDone(true)
        }}
        onFailed={() => setContactsDone(true)}
      />

      {/* Loads by itself: if it fails, only this section shows the message; the rest of the
          page, including Delete, still works (003 research.md §14 (a)). */}
      <AccountOpportunities accountId={account.id} />
    </section>
  )
}

// The Account's Contacts section (US3-1, US3-2, FR-011): the Contacts linked to this Account
// that the user may see. A name opens the Contact's page with { fromAccountId } in the router
// state, so its back link returns here. "New Contact" opens the form with this Account chosen.
// onLoaded(list) passes the loaded list up to the page (for the count in the delete question),
// so the list is loaded only once. onFailed() tells the page the section could not be loaded.
function AccountContacts({ accountId, onLoaded, onFailed }) {
  const [contacts, setContacts] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    let cancelled = false
    api
      .get(`/contacts?account_id=${accountId}`)
      .then((list) => {
        if (cancelled) return
        setContacts(list)
        onLoaded?.(list)
      })
      .catch((err) => {
        if (cancelled) return
        setError(err.message)
        onFailed?.()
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

      {/* Table box and data-label: on a phone each row is a card (003 research.md §16 (d)). */}
      {contacts && contacts.length > 0 && (
        <div className="table-box">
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
                  <td data-label="Name" className="cell-text">
                    <Link to={`/contacts/${c.id}`} state={{ fromAccountId: accountId }}>
                      {contactFullName(c)}
                    </Link>
                  </td>
                  <td data-label="Job title" className="cell-text">
                    {c.job_title}
                  </td>
                  <td data-label="Email" className="cell-text">
                    {c.email}
                  </td>
                  <td data-label="Phone" className="cell-text">
                    {c.phone}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

// The Account's Opportunities section (003 US5-1, US5-2, FR-012, FR-027, FR-038): the
// Opportunities of this Account that the user may see, open and closed, in the server's order
// (open first, each by expected close date). Its own request, its own "Loading…" and its own
// message: Delete does not wait for it (research.md §14 (a)). The table looks like the
// Opportunities list (table box, data-label, cell-text, cell-nowrap), so on a phone each row is
// a card. A name opens the Opportunity's page with { fromAccountId } in the router state, so its
// back link and Delete return here. "New Opportunity" opens the form with this Account chosen.
function AccountOpportunities({ accountId }) {
  const [opportunities, setOpportunities] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    let cancelled = false
    api
      .get(`/opportunities?account_id=${accountId}`)
      .then((list) => {
        if (!cancelled) setOpportunities(list)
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
        <h2>Opportunities</h2>
        <Link to={`/opportunities/new?accountId=${accountId}`} className="btn btn-primary">
          New Opportunity
        </Link>
      </div>

      {error && <p className="alert alert-error">{error}</p>}
      {!error && opportunities === null && <p className="muted">Loading…</p>}
      {opportunities && opportunities.length === 0 && (
        <p className="muted">No Opportunities yet.</p>
      )}

      {opportunities && opportunities.length > 0 && (
        <div className="table-box">
          <table className="data-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Stage</th>
                <th>Amount</th>
                <th>Expected close date</th>
                <th>Owner</th>
              </tr>
            </thead>
            <tbody>
              {opportunities.map((o) => (
                <tr key={o.id}>
                  <td data-label="Name" className="cell-text">
                    <Link to={`/opportunities/${o.id}`} state={{ fromAccountId: accountId }}>
                      {o.name}
                    </Link>
                  </td>
                  <td data-label="Stage" className="cell-nowrap">
                    {o.stage}
                  </td>
                  <td data-label="Amount" className="cell-nowrap">
                    {formatYen(o.amount)}
                  </td>
                  <td data-label="Expected close date">
                    <span className="cell-nowrap">{formatDate(o.expected_close_date)}</span>
                    {o.is_overdue && <span className="overdue-mark">Overdue</span>}
                  </td>
                  <td data-label="Owner" className="cell-text">
                    {o.owner.full_name}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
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
