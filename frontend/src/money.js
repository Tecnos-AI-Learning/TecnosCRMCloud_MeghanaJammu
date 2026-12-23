// Amounts on screen (003 research.md §4, FR-010). The API sends whole yen as a JSON number,
// or null when there is no amount.

const YEN = new Intl.NumberFormat('en-US')

// 1200000 -> "¥1,200,000", 0 -> "¥0", null -> "—".
export function formatYen(amount) {
  if (amount === null || amount === undefined) return '—'
  return `¥${YEN.format(amount)}`
}
