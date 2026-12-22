// An Account's page (/accounts/:id; US1-6, FR-002): every field, the owner's full name and
// when it was created and last changed, in Japan time. The Contacts section and Delete come
// in later phases.

import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api.js'
import RecordNotFound from '../components/RecordNotFound.jsx'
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
