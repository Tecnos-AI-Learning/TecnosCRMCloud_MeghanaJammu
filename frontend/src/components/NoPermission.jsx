// Shown inside the layout instead of a page that the user has no right to open (005 FR-028,
// US5-5, US5-6): the API's 403 message and one link. The page asks the server's `allowed`; no
// right and no role is decided here. A hidden record is RecordNotFound, never this.
// e.g. <NoPermission backTo="/accounts" backLabel="Accounts" />
//      <NoPermission backTo={`/accounts/${id}`} backLabel="the Account" />

import { Link } from 'react-router-dom'
import { useLanguage } from '../i18n/language.jsx'
import { mark } from '../i18n/translate.js'

// The only place of this sentence in the frontend.
const NO_PERMISSION_MESSAGE = mark('You do not have permission to do this.')

// The text of the link for each `backLabel`, also for RecordNotFound.jsx. Whole sentences, because Japanese has
// another word order (015 contracts/texts.md, rule 1). A new `backLabel` needs its sentence here.
export const BACK_SENTENCES = {
  Home: mark('← Back to Home'),
  Accounts: mark('← Back to Accounts'),
  Contacts: mark('← Back to Contacts'),
  Leads: mark('← Back to Leads'),
  Opportunities: mark('← Back to Opportunities'),
  'the Account': mark('← Back to the Account'),
  'the Contact': mark('← Back to the Contact'),
  'the Lead': mark('← Back to the Lead'),
  'the Opportunity': mark('← Back to the Opportunity'),
}

export default function NoPermission({ backTo, backLabel }) {
  const { t, tm } = useLanguage()
  return (
    <section>
      <p className="alert alert-error">{tm(NO_PERMISSION_MESSAGE)}</p>
      <p>
        <Link to={backTo}>{t(BACK_SENTENCES[backLabel])}</Link>
      </p>
    </section>
  )
}
