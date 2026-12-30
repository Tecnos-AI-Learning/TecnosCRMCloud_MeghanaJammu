// Shown inside the layout when a record does not exist (or the user may not see it):
// the API's 404 message and a link back to the list (spec Edge Cases).
// e.g. <RecordNotFound backTo="/accounts" backLabel="Accounts" />

import { Link } from 'react-router-dom'
import { useLanguage } from '../i18n/language.jsx'
import { mark } from '../i18n/translate.js'
import { BACK_SENTENCES } from './NoPermission.jsx'

export const NOT_FOUND_MESSAGE = mark('The requested item was not found.')

export default function RecordNotFound({ backTo, backLabel }) {
  const { t, tm } = useLanguage()
  return (
    <section>
      <p className="alert alert-error">{tm(NOT_FOUND_MESSAGE)}</p>
      <p>
        <Link to={backTo}>{t(BACK_SENTENCES[backLabel])}</Link>
      </p>
    </section>
  )
}
