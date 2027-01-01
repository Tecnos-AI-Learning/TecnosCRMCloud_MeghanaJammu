// Where the floating quiet panel stands (009 US9, E3, FR-036; research.md §10 "Dragging"). Only the calculation, without
// React; QuietPanel.jsx measures and draws. All numbers are px in the window.
// - area: the page area { left, top, right, bottom }: beside the sidebar, below the header, inside the scroll bars.
// - size: the panel { width, height }.
// - place: 'left' or 'right' (a bottom corner), or { left, top }, the upper left corner of the panel at a free place.

// The gap between the panel and every limit. The same everywhere, so a panel dragged completely into a bottom corner is
// exactly in this corner.
export const GAP = 16

// The smallest and the greatest left and top of the panel. In an area that is too small the left and top limits win.
function limits(area, size) {
  const left = area.left + GAP
  const top = area.top + GAP
  return {
    left,
    top,
    right: Math.max(left, area.right - GAP - size.width),
    bottom: Math.max(top, area.bottom - GAP - size.height),
  }
}

// At most half of the window, and never more than the room between the header and the bottom of the window.
export function greatestHeight(area) {
  return Math.max(0, Math.min(area.bottom / 2, area.bottom - area.top - 2 * GAP))
}

// Where this place really is now: { left, top }, always inside the limits.
export function shownAt(place, area, size) {
  const limit = limits(area, size)
  if (place === 'left') return { left: limit.left, top: limit.bottom }
  if (place === 'right') return { left: limit.right, top: limit.bottom }
  return {
    left: Math.min(Math.max(place.left, limit.left), limit.right),
    top: Math.min(Math.max(place.top, limit.top), limit.bottom),
  }
}

// The place to remember after a drag: a bottom corner when the panel is exactly in it, otherwise whole numbers.
export function placeAfterDrag(shown, area, size) {
  const limit = limits(area, size)
  const isAt = (left) => Math.abs(shown.left - left) < 1 && Math.abs(shown.top - limit.bottom) < 1
  if (isAt(limit.right)) return 'right'
  if (isAt(limit.left)) return 'left'
  return { left: Math.round(shown.left), top: Math.round(shown.top) }
}

// Is the middle of the panel in the right half of the page area?
export function isInRightHalf(shown, area, size) {
  return shown.left + size.width / 2 > (area.left + area.right) / 2
}

// The saved text: 'left', 'right' or '120,300'. Everything that cannot be read means bottom right.
export function placeToText(place) {
  return typeof place === 'string' ? place : `${place.left},${place.top}`
}

export function textToPlace(text) {
  if (text === 'left' || text === 'right') return text
  const parts = (text ?? '').split(',')
  const numbers = parts.map((part) => (part.trim() === '' ? NaN : Number(part))) // Number('') is 0
  if (numbers.length !== 2 || !numbers.every(Number.isFinite)) return 'right'
  return { left: numbers[0], top: numbers[1] }
}
