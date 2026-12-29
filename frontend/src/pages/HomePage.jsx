// The home page (FR-019): a welcome that greets the user by name.

import { useAuth } from '../auth.jsx'
import { useLanguage } from '../i18n/language.jsx'

export default function HomePage() {
  const { user } = useAuth()
  const { t } = useLanguage()

  return (
    <section>
      <h1>{t('Welcome, {name}', { name: user?.full_name ?? '' })}</h1>
      {/* "the menu", not "the menu on the left": it can be hidden (003 research.md §16 (c)). */}
      <p className="muted">{t('This is Tecnos CRM Cloud. Use the menu to get started.')}</p>
    </section>
  )
}
