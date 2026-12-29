// The login page (US1; FR-001, FR-006). There is no sign-up option.
// 015: the language switch is on the card, at every width. The messages are kept in English and
// translated where they are shown, so they follow a switch (015 US4-5).

import { useEffect, useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { getToken, takeLoginMessage } from '../api.js'
import { useAuth } from '../auth.jsx'
import FieldError from '../components/FieldError.jsx'
import LanguageSwitch from '../components/LanguageSwitch.jsx'
import Logo from '../components/Logo.jsx'
import { useLanguage } from '../i18n/language.jsx'

export default function LoginPage() {
  const { login } = useAuth()
  const { t, tm } = useLanguage()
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
        <div className="login-top">
          <Logo size={48} />
          <LanguageSwitch />
        </div>
        <h1>Tecnos CRM Cloud</h1>
        <p className="muted">{t('Log in to continue.')}</p>

        {notice && <p className="alert alert-error">{tm(notice)}</p>}
        {error && <p className="alert alert-error">{tm(error)}</p>}

        <form onSubmit={handleSubmit} noValidate>
          <div className="form-field">
            <label htmlFor="email">{t('Email')}</label>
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
            <label htmlFor="password">{t('Password')}</label>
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
              {submitting ? t('Logging in…') : t('Log in')}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
