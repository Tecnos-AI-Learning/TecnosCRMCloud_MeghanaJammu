// The Contact of a converted Lead (015 FR-014b, US2-15 to US2-17; 015 research.md §9; 004 FR-022).
// - null -> "—"; { available: false } -> "Not available" (no name, no link, no request); else a link.
// - The server sends the name as one text, "First Last". Nobody can know where a name with several words is divided,
//   so in Japanese the Contact itself is read (endpoint 17) and personName gives the right order.
// - English shows the name of the server and sends nothing. A failed request shows that name too, without a message;
//   an expired login goes to the login page through api.js.

import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { useLanguage } from '../i18n/language.jsx'

export default function ContactLink({ link }) {
  const { t } = useLanguage()
  if (!link) return <span className="muted">—</span>
  if (!link.available) return <span className="muted">{t('Not available')}</span>
  // key: another Contact starts again with its own request.
  return <AvailableContact key={link.id} link={link} />
}

function AvailableContact({ link }) {
  const { language, t, personName } = useLanguage()
  const [contact, setContact] = useState(undefined) // undefined: no answer yet; null: the request failed
  const sent = useRef(false)
  const isJapanese = language === 'ja'

  // The one effect of a page that may depend on the language (015 contracts/texts.md, rule 4): only Japanese needs the
  // two names, so an English page never sends this request.
  // Sent once while the page is open, also after a failure. There is no "cancelled" flag on purpose: a switch to English
  // and StrictMode (which runs the effect, its cleanup and the effect again) must not throw the only answer away. A late
  // answer changes nothing on an English screen, because English does not show it.
  useEffect(() => {
    if (!isJapanese || sent.current) return
    sent.current = true
    api.get(`/contacts/${link.id}`).then(setContact, () => setContact(null))
  }, [isJapanese, link.id])

  if (isJapanese && contact === undefined) return <span className="muted">{t('Loading…')}</span>
  return <Link to={`/contacts/${link.id}`}>{isJapanese && contact ? personName(contact) : link.name}</Link>
}
