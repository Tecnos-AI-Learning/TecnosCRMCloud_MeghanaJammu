// Shown inside the layout for any unknown address after login (US3-6).
// Logged-out visitors never see it: the route sits behind RequireLogin, so they go to /login.

import { Link } from 'react-router-dom'
import { useLanguage } from '../i18n/language.jsx'

export default function NotFoundPage() {
  const { t } = useLanguage()
  return (
    <section>
      <h1>{t('Page not found')}</h1>
      <p className="muted">{t('There is no page at this address.')}</p>
      <p>
        <Link to="/">{t('Go to Home')}</Link>
      </p>
    </section>
  )
}
