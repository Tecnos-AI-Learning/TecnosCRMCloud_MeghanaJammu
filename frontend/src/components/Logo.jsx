// Our own logo "Rising steps" (001 T074, research.md §19 (c)). Not the company logo.
// - normal: wine red square, white steps (the login page; frontend/public/favicon.svg is the same
//   drawing for the browser tab: change both together);
// - reversed: white square, wine red steps, for the wine red header.
// The colours are fixed here on purpose: a logo does not change with the style.
// Only decoration: the app name is always next to it.
// e.g. <Logo size={48} />    <Logo size={28} reversed />

const WINE_RED = '#A61C4B'
const WHITE = '#fff'
const AMBER = '#FBAE40'

export default function Logo({ size, reversed = false }) {
  const square = reversed ? WHITE : WINE_RED
  const steps = reversed ? WINE_RED : WHITE
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className="logo"
      viewBox="0 0 48 48"
      width={size}
      height={size}
      aria-hidden="true"
      focusable="false"
    >
      <rect width="48" height="48" rx="11" fill={square} />
      <rect x="10" y="27" width="7" height="11" rx="2" fill={steps} />
      <rect x="20.5" y="20" width="7" height="18" rx="2" fill={steps} />
      <rect x="31" y="17" width="7" height="21" rx="2" fill={steps} />
      <circle cx="34.5" cy="11" r="3.5" fill={AMBER} />
    </svg>
  )
}
