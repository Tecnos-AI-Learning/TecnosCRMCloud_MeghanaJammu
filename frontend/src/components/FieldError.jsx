// The message shown under a form field, e.g. <FieldError message={fields.email} />.
// 015: the page keeps the message in English; tm translates it here, for every form.

import { useLanguage } from '../i18n/language.jsx'

export default function FieldError({ message }) {
  const { tm } = useLanguage()
  if (!message) return null
  return <p className="field-error">{tm(message)}</p>
}
