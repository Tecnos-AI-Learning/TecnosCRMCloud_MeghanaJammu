// Pages behind a login (research.md §15; spec US1-8, FR-004, FR-014, FR-025).
// - No token: go to /login.
// - On every page change, ask the server for the current user (GET /api/me). An expired
//   or ended login gives a 401, which api.js turns into a trip to /login with the message.
//   The fresh user goes into AuthContext, so the header, sidebar and Users pages always use
//   the latest name and rights (user.allowed).

import { useEffect, useState } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { getToken } from '../api.js'
import { useAuth } from '../auth.jsx'
import { useLanguage } from '../i18n/language.jsx'

export default function RequireLogin({ children }) {
  const { user, loading, refreshUser } = useAuth()
  const { t, tm } = useLanguage()
  const location = useLocation()
  const hasToken = Boolean(getToken())
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!hasToken) return
    refreshUser()
      .then(() => setError(null))
      .catch((err) => {
        // 401s are handled in api.js; anything else (e.g. the server is down) is shown.
        if (err.status !== 401) setError(err.message)
      })
    // location.key changes on every navigation, even to the same address.
  }, [location.key, hasToken, refreshUser])

  if (!hasToken) return <Navigate to="/login" replace />
  if (!user) {
    if (error && !loading) return <p className="alert alert-error">{tm(error)}</p>
    return <p className="muted center-page">{t('Loading…')}</p>
  }
  return children
}
