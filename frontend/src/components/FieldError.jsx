// The message shown under a form field, e.g. <FieldError message={fields.email} />.
// 015: the page keeps the message in English; tm translates it here, for every form.
// 011: `id` only where the field names its message with aria-describedby.

import { useLanguage } from '../i18n/language.jsx'

export default function FieldError({ message, id }) {
  const { tm } = useLanguage()
  if (!message) return null
  return (
    <p className="field-error" id={id}>
      {tm(message)}
    </p>
  )
}
