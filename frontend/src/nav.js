// The sidebar entries (spec FR-018): only sections that exist.
// Each entry: { label, path, icon, adminOnly }. adminOnly entries are hidden from standard users.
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
  { label: 'Home', path: '/', icon: HomeIcon, adminOnly: false },
  // 004 (FR-034): between Home and Accounts, at the start of the sales cycle; marked as current
  // on every /leads/... page (the list, a Lead's page, its form, its Convert page).
  { label: 'Leads', path: '/leads', icon: LeadsIcon, adminOnly: false },
  // 002: marked as current on every /accounts/... and /contacts/... page (Sidebar: only
  // Home uses `end`).
  { label: 'Accounts', path: '/accounts', icon: AccountsIcon, adminOnly: false },
  { label: 'Contacts', path: '/contacts', icon: ContactsIcon, adminOnly: false },
  // 003: marked as current on every /opportunities/... page (the board, the list, a page, the
  // form).
  { label: 'Opportunities', path: '/opportunities', icon: OpportunitiesIcon, adminOnly: false },
  { label: 'Users', path: '/users', icon: UsersIcon, adminOnly: true },
  { label: 'My Password', path: '/my-password', icon: PasswordIcon, adminOnly: false },
]

export default nav
