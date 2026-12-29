// The sidebar on every page after login (FR-017, FR-018). It lists the entries in nav.js; an
// entry with `needs` only when the server allows it (user.allowed, 005 FR-027). The user comes
// from AuthContext, refreshed on every page change (RequireLogin), so a changed role shows with
// the next page.
// 003 (FR-034, US9-9, research.md §15): id="app-sidebar" for the header button's
// aria-controls. Hidden, it is only not displayed (display: none in styles.css), so it stays
// in the page and Tab cannot reach it. Every entry's click tells Layout, which closes the
// phone menu, also for the entry of the page already open.
// 001 T063 (research.md §17): the user's full name at the top, as plain text (not a link), so
// the phone menu's focus still goes to "Home" (Layout focuses the first link). styles.css shows
// it only on a phone, where the header does not show the name: exactly one of the two is
// displayed at each width. 015: the same for the language switch, directly below the name. It has only
// buttons, so the first link is still "Home", and a switch does not close the menu.

import { NavLink } from 'react-router-dom'
import { useAuth } from '../auth.jsx'
import { useLanguage } from '../i18n/language.jsx'
import nav from '../nav.js'
import LanguageSwitch from './LanguageSwitch.jsx'

export default function Sidebar({ sidebarRef, onEntryChosen }) {
  const { user } = useAuth()
  const { t } = useLanguage()
  const entries = nav.filter((entry) => !entry.needs || user?.allowed?.[entry.needs])

  return (
    <nav id="app-sidebar" ref={sidebarRef} className="app-sidebar" aria-label={t('Main menu')}>
      <p className="app-sidebar__user">{user?.full_name}</p>
      <LanguageSwitch />
      <ul>
        {entries.map(({ icon: EntryIcon, ...entry }) => (
          <li key={entry.path}>
            {/* end: "Home" (/) is highlighted only on the home page itself. */}
            <NavLink to={entry.path} end={entry.path === '/'}
              onClick={() => onEntryChosen?.(entry.path)}>
              <EntryIcon size={20} />
              {t(entry.label)}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  )
}
