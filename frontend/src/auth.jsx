// AuthContext: the stored token and the current user (research.md §3, §4).
// Logout happens in the browser only: the token is deleted.
// An answer of GET /api/me is used only if the stored token is still the one the request was
// sent with (2026-12-23, research.md §18 (c)): a late answer from before a logout (or from
// an older login) never puts a user back.
// A login in another tab loads this tab again (2026-12-28, research.md §18 (g)). So does a page that the
// browser shows again from its memory (2026-12-29, research.md §18 (i) C).

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api, clearToken, getToken, setToken, TOKEN_KEY } from './api.js'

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

  // All tabs share one stored token. When someone logs in in another tab, load this tab again,
  // so it shows the user who is logged in now and not the page of the old one.
  // - The browser sends "storage" only to the OTHER tabs, so a login here never reloads here.
  // - Only a different token that is not empty counts. A removed token (log out in another tab)
  //   does nothing: the next request goes to the login page.
  // - No loop: a reload never writes a token (setToken is called only by login below).
  useEffect(() => {
    function handleStorage(event) {
      if (event.key !== TOKEN_KEY) return
      if (!event.newValue || event.newValue === event.oldValue) return
      window.location.reload()
    }
    window.addEventListener('storage', handleStorage)
    return () => window.removeEventListener('storage', handleStorage)
  }, [])

  // With Back or Forward the browser can show a page again from its memory. That page got no "storage"
  // event while it was away, so it could still show the user of an older login: load it again.
  // No loop: a page that was really loaded gets "pageshow" with persisted false.
  useEffect(() => {
    function handlePageShow(event) {
      if (event.persisted) window.location.reload()
    }
    window.addEventListener('pageshow', handlePageShow)
    return () => window.removeEventListener('pageshow', handlePageShow)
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
