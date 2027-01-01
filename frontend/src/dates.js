// Times on screen are always Japan time, whatever the computer's own time zone
// (research.md §10). The API sends UTC with a Z, e.g. "2026-12-22T01:00:00Z".
// 015: `language` is 'ja' for the Japanese form; without it the form is English. Pages take the format functions from
// useLanguage(), which gives the language by itself (015 contracts/texts.md, rule 9).

const JST_FORMAT = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'Asia/Tokyo',
  dateStyle: 'medium',
  timeStyle: 'short',
})

// Every part is named: the short form of the browser would write 0:05 instead of 00:05 after midnight.
const JST_FORMAT_JA = new Intl.DateTimeFormat('ja-JP', {
  timeZone: 'Asia/Tokyo',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
})

// "2026-12-22T01:00:00Z" -> "22 Dec 2026, 10:00 JST", in Japanese "2026/12/22 10:00 JST". Empty text for a
// missing value.
export function formatDateTime(iso, language) {
  if (!iso) return ''
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return ''
  return `${(language === 'ja' ? JST_FORMAT_JA : JST_FORMAT).format(date)} JST`
}

// Dates without a time (003: expected close date, closed date) are shown as they are stored,
// never moved by a day: the date is built in UTC and formatted in UTC (003 research.md §6).
const DATE_ONLY_FORMAT = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'UTC',
  day: 'numeric',
  month: 'short',
  year: 'numeric',
})

const DATE_ONLY_FORMAT_JA = new Intl.DateTimeFormat('ja-JP', {
  timeZone: 'UTC',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
})

// "2026-12-25" -> "25 Dec 2026", in Japanese "2026/12/25". Empty text for a missing or unreadable value.
export function formatDate(value, language) {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value ?? '')
  if (!match) return ''
  const [year, month, day] = match.slice(1).map(Number)
  const format = language === 'ja' ? DATE_ONLY_FORMAT_JA : DATE_ONLY_FORMAT
  return format.format(new Date(Date.UTC(year, month - 1, day)))
}

// A month (007: the bars of the expected revenue), built and formatted in UTC like a date.
const MONTH_FORMAT = new Intl.DateTimeFormat('en-GB', { timeZone: 'UTC', month: 'short', year: 'numeric' })

const MONTH_FORMAT_JA = new Intl.DateTimeFormat('ja-JP', { timeZone: 'UTC', month: 'long', year: 'numeric' })

// "2027-01" -> "Jan 2027", in Japanese "2027年1月". Empty text for a missing or unreadable value.
export function formatMonth(value, language) {
  const match = /^(\d{4})-(\d{2})$/.exec(value ?? '')
  if (!match) return ''
  const [year, month] = match.slice(1).map(Number)
  const format = language === 'ja' ? MONTH_FORMAT_JA : MONTH_FORMAT
  return format.format(new Date(Date.UTC(year, month - 1, 1)))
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
