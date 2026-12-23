// The header on every page after login (FR-017): the menu button, app name, the user's full
// name, Log out.
// The menu button (003 FR-034, US8-1, US8-3) is a real <button>, so Enter and Space work as a
// click. Its label and aria-expanded come from Layout: "Hide menu" while the menu is shown,
// "Show menu" while it is hidden. aria-controls points at the sidebar (id="app-sidebar"),
// which stays in the page also while hidden.
// At 375 px the header may use two rows; nothing in it is hidden or cut off (FR-038).

import { useNavigate } from 'react-router-dom'
import { useAuth } from '../auth.jsx'

export default function Header({ menuLabel, menuExpanded, onMenuButton, menuButtonRef }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  function handleLogout() {
    logout()
    // replace: the Back button then cannot return to an app page (US1-7).
    navigate('/login', { replace: true })
  }

  return (
    <header className="app-header">
      <button
        ref={menuButtonRef}
        type="button"
        className="btn app-header__menu-button"
        aria-expanded={menuExpanded}
        aria-controls="app-sidebar"
        onClick={onMenuButton}
      >
        {menuLabel}
      </button>
      <span className="app-header__name">Tecnos CRM Cloud</span>
      <span className="app-header__user">{user?.full_name}</span>
      <button type="button" className="btn" onClick={handleLogout}>
        Log out
      </button>
    </header>
  )
}
