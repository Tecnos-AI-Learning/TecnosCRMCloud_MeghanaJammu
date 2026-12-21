// The sidebar on every page after login (FR-017, FR-018). It lists the entries in nav.js
// and hides administrator-only entries from standard users. The user comes from
// AuthContext, refreshed on every page change (RequireLogin), so a changed user type
// shows at once.

import { NavLink } from 'react-router-dom'
import { useAuth } from '../auth.jsx'
import nav from '../nav.js'

export default function Sidebar() {
  const { user } = useAuth()
  const isAdmin = Boolean(user?.is_active && user?.user_type === 'admin')
  const entries = nav.filter((entry) => !entry.adminOnly || isAdmin)

  return (
    <nav className="app-sidebar" aria-label="Main menu">
      <ul>
        {entries.map((entry) => (
          <li key={entry.path}>
            {/* end: "Home" (/) is highlighted only on the home page itself. */}
            <NavLink to={entry.path} end={entry.path === '/'}>
              {entry.label}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  )
}
