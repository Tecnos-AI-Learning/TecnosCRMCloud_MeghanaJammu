// The sidebar entries (spec FR-018): only sections that exist.
// Each entry: { label, path, adminOnly }. adminOnly entries are hidden from standard users.
// Later features append their own entries here.

const nav = [
  { label: 'Home', path: '/', adminOnly: false },
  // 004 (FR-034): between Home and Accounts, at the start of the sales cycle; marked as current
  // on every /leads/... page (the list, a Lead's page, its form, its Convert page).
  { label: 'Leads', path: '/leads', adminOnly: false },
  // 002: marked as current on every /accounts/... and /contacts/... page (Sidebar: only
  // Home uses `end`).
  { label: 'Accounts', path: '/accounts', adminOnly: false },
  { label: 'Contacts', path: '/contacts', adminOnly: false },
  // 003: marked as current on every /opportunities/... page (the board, the list, a page, the
  // form).
  { label: 'Opportunities', path: '/opportunities', adminOnly: false },
  { label: 'Users', path: '/users', adminOnly: true },
  { label: 'My Password', path: '/my-password', adminOnly: false },
]

export default nav
