// The header on every page after login (FR-017): app name, the user's full name, Log out.

import { useNavigate } from 'react-router-dom'
import { useAuth } from '../auth.jsx'

export default function Header() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  function handleLogout() {
    logout()
    // replace: the Back button then cannot return to an app page (US1-7).
    navigate('/login', { replace: true })
  }

  return (
    <header className="app-header">
      <span className="app-header__name">Tecnos CRM Cloud</span>
      <span className="app-header__user">{user?.full_name}</span>
      <button type="button" className="btn" onClick={handleLogout}>
        Log out
      </button>
    </header>
  )
}
