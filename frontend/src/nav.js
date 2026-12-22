// The sidebar entries (spec FR-018): only sections that exist.
// Each entry: { label, path, adminOnly }. adminOnly entries are hidden from standard users.
// Later features append their own entries here.

const nav = [
  { label: 'Home', path: '/', adminOnly: false },
  // 002: marked as current on every /accounts/... page (Sidebar: only Home uses `end`).
  { label: 'Accounts', path: '/accounts', adminOnly: false },
  { label: 'Users', path: '/users', adminOnly: true },
  { label: 'My Password', path: '/my-password', adminOnly: false },
]

export default nav
