// The sidebar entries (spec FR-018): only sections that exist.
// Each entry: { label, path, icon, needs }. needs (optional) is the name of a value in the
// logged-in user's `allowed`, for example manage_users: the entry is shown only when the server
// says yes (005 FR-027). No role is named here.
// icon: from components/Icons.jsx, shown before the label (001 research.md §19).
// Later features append their own entries here.

import {
  AccountsIcon,
  ContactsIcon,
  HomeIcon,
  LeadsIcon,
  OpportunitiesIcon,
  PasswordIcon,
  UsersIcon,
} from './components/Icons.jsx'

const nav = [
  { label: 'Home', path: '/', icon: HomeIcon },
  // 004 (FR-034): between Home and Accounts, at the start of the sales cycle; marked as current
  // on every /leads/... page (the list, a Lead's page, its form, its Convert page).
  { label: 'Leads', path: '/leads', icon: LeadsIcon },
  // 002: marked as current on every /accounts/... and /contacts/... page (Sidebar: only
  // Home uses `end`).
  { label: 'Accounts', path: '/accounts', icon: AccountsIcon },
  { label: 'Contacts', path: '/contacts', icon: ContactsIcon },
  // 003: marked as current on every /opportunities/... page (the board, the list, a page, the
  // form).
  { label: 'Opportunities', path: '/opportunities', icon: OpportunitiesIcon },
  { label: 'Users', path: '/users', icon: UsersIcon, needs: 'manage_users' },
  { label: 'My Password', path: '/my-password', icon: PasswordIcon },
]

export default nav
