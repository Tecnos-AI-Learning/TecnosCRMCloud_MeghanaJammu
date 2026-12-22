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
