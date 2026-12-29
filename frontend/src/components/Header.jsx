// The header on every page after login (FR-017): the menu button, app name, the user's full
// name, Log out. Icons since 001 T063 (research.md §17). Our logo directly before the app name, at
// every width (001 T074, research.md §19 (c)): decoration, not a link.
// The menu button (003 FR-034, US8-1, US8-3) is a real <button>, so Enter and Space work as a
// click. It shows only the three-lines icon; its label comes from Layout and is its accessible
// name (aria-label) and tooltip (title): "Hide menu" while the menu is shown, "Show menu"
// while it is hidden. aria-controls points at the sidebar (id="app-sidebar"), which stays in
// the page also while hidden.
// On a phone (styles.css) the header is one row: menu icon, app name, Log out icon. The full
// name and the "Log out" text are then not displayed; the full name is at the top of the phone
// menu instead (Sidebar.jsx), and Log out keeps its name through aria-label.
// 015: the language switch between the name and Log out; on a phone it is in the phone menu instead.

import { useNavigate } from 'react-router-dom'
import { useAuth } from '../auth.jsx'
import { useLanguage } from '../i18n/language.jsx'
import { LogOutIcon, MenuIcon, PersonIcon } from './Icons.jsx'
import LanguageSwitch from './LanguageSwitch.jsx'
import Logo from './Logo.jsx'

export default function Header({ menuLabel, menuExpanded, onMenuButton, menuButtonRef }) {
  const { user, logout } = useAuth()
  const { t } = useLanguage()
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
        className="app-header__button app-header__menu-button"
        aria-label={menuLabel}
        title={menuLabel}
        aria-expanded={menuExpanded}
        aria-controls="app-sidebar"
        onClick={onMenuButton}
      >
        <MenuIcon />
      </button>
      <span className="app-header__name">
        <Logo size={28} reversed />
        Tecnos CRM Cloud
      </span>
      <span className="app-header__user">
        <PersonIcon />
        <span className="app-header__user-name">{user?.full_name}</span>
      </span>
      <LanguageSwitch />
      <button
        type="button"
        className="app-header__button app-header__logout"
        aria-label={t('Log out')}
        title={t('Log out')}
        onClick={handleLogout}
      >
        <LogOutIcon />
        <span className="app-header__logout-text">{t('Log out')}</span>
      </button>
    </header>
  )
}
