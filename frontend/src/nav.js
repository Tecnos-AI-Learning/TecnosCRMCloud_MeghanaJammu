// The sidebar entries (spec FR-018): only sections that exist.
// Each entry: { label, path, adminOnly }. adminOnly entries are hidden from standard users.
// Later stories and features append their own entries here:
//   US5: { label: 'Users', path: '/users', adminOnly: true }
//   US6: { label: 'My Password', path: '/my-password', adminOnly: false }

const nav = [{ label: 'Home', path: '/', adminOnly: false }]

export default nav
