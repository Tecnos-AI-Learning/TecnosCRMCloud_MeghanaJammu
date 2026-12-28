// The login page (US1; FR-001, FR-006). There is no sign-up option.

import { useEffect, useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { getToken, takeLoginMessage } from '../api.js'
import { useAuth } from '../auth.jsx'
import FieldError from '../components/FieldError.jsx'
import Logo from '../components/Logo.jsx'

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [notice, setNotice] = useState(null) // after expiry or a logout by an administrator
  const [error, setError] = useState(null)
  const [fields, setFields] = useState({})
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    // Read once; the message is removed from storage, so it shows only this time.
    const message = takeLoginMessage()
    if (message) setNotice(message)
  }, [])

  // Already logged in: go to Home (US1-9). Only when a token is stored (2026-12-23, research.md
  // §18 (c)): a user still in memory without a token would bounce between / and /login.
  if (getToken() && !submitting) return <Navigate to="/" replace />

  async function handleSubmit(event) {
    event.preventDefault()
    setSubmitting(true)
    setError(null)
    setFields({})
    setNotice(null)
    try {
      await login(email, password)
      navigate('/', { replace: true })
    } catch (err) {
      setError(err.message)
      setFields(err.fields ?? {})
      setSubmitting(false)
    }
  }

  return (
    <div className="center-page">
      <div className="card">
        <Logo size={48} />
        <h1>Tecnos CRM Cloud</h1>
        <p className="muted">Log in to continue.</p>

        {notice && <p className="alert alert-error">{notice}</p>}
        {error && <p className="alert alert-error">{error}</p>}

        <form onSubmit={handleSubmit} noValidate>
          <div className="form-field">
            <label htmlFor="email">Email</label>
            <input
              id="email"
              type="email"
              autoComplete="username"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              aria-invalid={Boolean(fields.email)}
              required
              autoFocus
            />
            <FieldError message={fields.email} />
          </div>
          <div className="form-field">
            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              aria-invalid={Boolean(fields.password)}
              required
            />
            <FieldError message={fields.password} />
          </div>
          <div className="form-actions">
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? 'Logging in…' : 'Log in'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
