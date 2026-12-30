// A link that opens a record in a new tab, so nothing typed on the page is lost (004
// research.md §12 (a): the duplicate warning and the Convert page's line about a Contact with
// the same email). The link says so in its own text, so a screen reader reads it too.
// rel="noopener noreferrer": the new tab gets no handle on this page.

import { useLanguage } from '../i18n/language.jsx'

export default function NewTabLink({ to, children }) {
  const { t } = useLanguage()
  return (
    <a href={to} target="_blank" rel="noopener noreferrer">
      {children} <span className="new-tab-note">{t('(opens in a new tab)')}</span>
    </a>
  )
}
