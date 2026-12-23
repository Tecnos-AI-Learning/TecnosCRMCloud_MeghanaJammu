// AuthContext: the stored token and the current user (research.md §3, §4).
// Logout happens in the browser only: the token is deleted.
// An answer of GET /api/me is used only if the stored token is still the one the request was
// sent with (2026-12-23, research.md §18 (c)): a late answer from before a logout (or from
// an older login) never puts a user back.

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api, clearToken, getToken, setToken } from './api.js'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  // While a stored token is being checked with GET /api/me, pages wait.
  const [loading, setLoading] = useState(() => Boolean(getToken()))

  useEffect(() => {
    const sentToken = getToken()
    if (!sentToken) return undefined
    let cancelled = false
    const stillCurrent = () => !cancelled && getToken() === sentToken
    api
      .get('/me')
      .then((me) => {
        if (stillCurrent()) setUser(me)
      })
      .catch(() => {
        // A 401 is handled by api.js (token cleared, sent to /login).
        if (stillCurrent()) setUser(null)
      })
      .finally(() => {
        // Always end "Loading…", also when the answer was not used.
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  const login = useCallback(async (email, password) => {
    const data = await api.post('/auth/login', { email, password })
    setToken(data.access_token)
    setUser(data.user)
    return data.user
  }, [])

  const logout = useCallback(() => {
    clearToken()
    setUser(null)
  }, [])

  // Load the latest user from the server (used on every page change, T031). An answer that
  // arrives after a logout or a new login is not used (2026-12-23, research.md §18 (f) 4):
  // - the stored token changed while waiting (after an answer or an error) and a token is
  //   stored: ask again with the new token, so a second tab never stays on "Loading…";
  // - no token is stored any more: return null;
  // - the token did not change: use the answer, or throw the error as before.
  const refreshUser = useCallback(async () => {
    for (;;) {
      const sentToken = getToken()
      let me
      try {
        me = await api.get('/me')
      } catch (err) {
        if (getToken() === sentToken) throw err
        if (!getToken()) return null
        continue
      }
      if (getToken() === sentToken) {
        setUser(me)
        return me
      }
      if (!getToken()) return null
    }
  }, [])

  const value = useMemo(
    () => ({ user, loading, login, logout, refreshUser }),
    [user, loading, login, logout, refreshUser],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside <AuthProvider>.')
  return context
}
