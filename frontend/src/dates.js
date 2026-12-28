// Times on screen are always Japan time, whatever the computer's own time zone
// (research.md §10). The API sends UTC with a Z, e.g. "2026-12-22T01:00:00Z".

const JST_FORMAT = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'Asia/Tokyo',
  dateStyle: 'medium',
  timeStyle: 'short',
})

// "2026-12-22T01:00:00Z" -> "22 Dec 2026, 10:00 JST". Empty text for a missing value.
export function formatDateTime(iso) {
  if (!iso) return ''
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return ''
  return `${JST_FORMAT.format(date)} JST`
}

// Dates without a time (003: expected close date, closed date) are shown as they are stored,
// never moved by a day: the date is built in UTC and formatted in UTC (003 research.md §6).
const DATE_ONLY_FORMAT = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'UTC',
  day: 'numeric',
  month: 'short',
  year: 'numeric',
})

// "2026-12-25" -> "25 Dec 2026". Empty text for a missing or unreadable value.
export function formatDate(value) {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value ?? '')
  if (!match) return ''
  const [year, month, day] = match.slice(1).map(Number)
  return DATE_ONLY_FORMAT.format(new Date(Date.UTC(year, month - 1, day)))
}

const TODAY_FORMAT = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'Asia/Tokyo',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
})

// Today in Japan as "2026-12-28", whatever the computer's own time zone. It only fills in the
// date of a new Activity; the server decides what "today" is (009 research.md §8).
export function todayInJapan() {
  const parts = {}
  for (const { type, value } of TODAY_FORMAT.formatToParts(new Date())) parts[type] = value
  return `${parts.year}-${parts.month}-${parts.day}`
}
