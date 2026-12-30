// "1 Opportunity" or "3 Opportunities": the number of the Opportunities that are shown (011 FR-011, FR-019).

import { useLanguage } from '../i18n/language.jsx'

export default function OpportunityCount({ count }) {
  const { t } = useLanguage()
  return <>{count === 1 ? t('1 Opportunity') : t('{count} Opportunities', { count })}</>
}
