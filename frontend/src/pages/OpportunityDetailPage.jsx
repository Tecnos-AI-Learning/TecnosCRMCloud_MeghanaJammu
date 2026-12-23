// An Opportunity's page (/opportunities/:id; 003 US1-11, US4-1, US4-2, FR-002, FR-004, FR-024):
// every field, the Account (a link, or "Account not available" without a link when the user
// may not see it), the probability of its stage, "Overdue" when overdue, the owner's full name
// and when it was created and last changed, in Japan time.
// - The message area at the top (role="alert", above the name) shows a refused action, e.g. a
//   delete refused with 403; it is cleared when the next action starts.
// - Delete asks "Delete <name>?" and then goes to /opportunities, or back to the Account's
//   page when the router state has { fromAccountId } (set by the Account's section, T072).
//   A delete answered 404 (already deleted by someone else) shows only the not-found page.
// - The "board" links go to /opportunities, which opens the list until the board exists
//   (phase 4).
// Mark as Won / Lost and Reopen come in phase 3.

import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api.js'
import RecordNotFound from '../components/RecordNotFound.jsx'
import { formatDate, formatDateTime } from '../dates.js'
import { formatYen } from '../money.js'

// A record id is a positive whole number: /opportunities/abc is not an Opportunity.
const ID_PATTERN = /^[1-9][0-9]*$/

function NotFound() {
  return <RecordNotFound backTo="/opportunities" backLabel="Opportunities" />
}

export default function OpportunityDetailPage() {
  const { id } = useParams()
  if (!ID_PATTERN.test(id)) return <NotFound />
  // key: a different id gives a fresh page.
  return <OpportunityDetail key={id} id={id} />
}

function OpportunityDetail({ id }) {
  const location = useLocation()
  const fromAccountId = location.state?.fromAccountId
  const back = fromAccountId
    ? { to: `/accounts/${fromAccountId}`, label: '← Back to the Account' }
    : { to: '/opportunities', label: '← Back to Opportunities' }

  const navigate = useNavigate()
  const [opportunity, setOpportunity] = useState(null)
  const [loadError, setLoadError] = useState(null)
  const [notFound, setNotFound] = useState(false)
  const [message, setMessage] = useState(null) // the top message area
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    let cancelled = false
    api
      .get(`/opportunities/${id}`)
      .then((o) => {
        if (!cancelled) setOpportunity(o)
      })
      .catch((err) => {
        if (cancelled) return
        if (err.status === 404) setNotFound(true)
        else setLoadError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [id])

  async function handleDelete() {
    setMessage(null) // a new action clears the last message
    if (!window.confirm(`Delete ${opportunity.name}?`)) return // FR-004
    setBusy(true)
    try {
      await api.del(`/opportunities/${opportunity.id}`)
      navigate(fromAccountId ? `/accounts/${fromAccountId}` : '/opportunities')
    } catch (err) {
      if (err.status === 404) {
        setNotFound(true) // deleted by someone else in the meantime (US4-7)
      } else {
        setMessage(err.message) // e.g. 403 from the central permission check
        setBusy(false)
      }
    }
  }

  if (notFound) return <NotFound />

  if (!opportunity) {
    return (
      <section>
        <p>
          <Link to={back.to}>{back.label}</Link>
        </p>
        {loadError ? (
          <p className="alert alert-error">{loadError}</p>
        ) : (
          <p className="muted">Loading…</p>
        )}
      </section>
    )
  }

  const o = opportunity
  return (
    <section>
      <p>
        <Link to={back.to}>{back.label}</Link>
      </p>

      {message && (
        <p className="alert alert-error top-message" role="alert">
          {message}
        </p>
      )}

      <div className="page-header">
        <h1>{o.name}</h1>
        <div className="header-actions">
          <Link
            to={`/opportunities/${o.id}/edit`}
            className="btn btn-primary"
            onClick={() => setMessage(null)}
          >
            Edit
          </Link>
          <button type="button" className="btn btn-danger" onClick={handleDelete} disabled={busy}>
            Delete
          </button>
        </div>
      </div>

      <div className="card">
        <dl className="detail-grid">
          <Detail
            label="Account"
            value={
              o.account ? (
                <Link to={`/accounts/${o.account.id}`}>{o.account.name}</Link>
              ) : (
                'Account not available'
              )
            }
          />
          <Detail label="Stage" value={o.stage} />
          <Detail label="Probability" value={`${o.probability}%`} />
          <Detail label="Amount" value={o.amount === null ? null : formatYen(o.amount)} />
          <Detail
            label="Expected close date"
            value={
              <>
                {formatDate(o.expected_close_date)}
                {o.is_overdue && <span className="overdue-mark">Overdue</span>}
              </>
            }
          />
          <Detail label="Closed date" value={formatDate(o.closed_date)} />
          {o.stage === 'Lost' && (
            <>
              <Detail label="Lost reason" value={o.lost_reason} />
              <Detail
                label="Note"
                value={o.lost_note && <span className="pre-wrap">{o.lost_note}</span>}
              />
            </>
          )}
          <Detail
            label="Description"
            value={o.description && <span className="pre-wrap">{o.description}</span>}
          />
          <Detail label="Owner" value={o.owner.full_name} />
          <Detail label="Created" value={formatDateTime(o.created_at)} />
          <Detail label="Last changed" value={formatDateTime(o.updated_at)} />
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
