// Three simple line icons for the header (001 T063, research.md §17), drawn by us as inline
// SVG: no icon package. They take the text colour (stroke="currentColor") and are only
// decoration: aria-hidden, and focusable="false" so older browsers never Tab into them. The
// button around each icon carries the name (aria-label).

function Icon({ size, children }) {
  return (
    <svg
      className="icon"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {children}
    </svg>
  )
}

// Three lines: the menu.
export function MenuIcon({ size = 24 }) {
  return (
    <Icon size={size}>
      <path d="M4 6.5h16M4 12h16M4 17.5h16" />
    </Icon>
  )
}

// A head and shoulders: the logged-in user.
export function PersonIcon({ size = 20 }) {
  return (
    <Icon size={size}>
      <circle cx="12" cy="8" r="3.5" />
      <path d="M5 20c0-3.6 3.1-6 7-6s7 2.4 7 6" />
    </Icon>
  )
}

// An open door frame with an arrow going out: log out.
export function LogOutIcon({ size = 20 }) {
  return (
    <Icon size={size}>
      <path d="M10 4.5H5.5v15H10" />
      <path d="M14.5 8l4 4-4 4M18.5 12H9" />
    </Icon>
  )
}
