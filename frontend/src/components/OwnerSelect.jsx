// The owner of a record in the four edit forms (003 research.md §14; 005 US4, FR-020 to FR-025,
// research.md §7). A form for a new record has no owner field.
// - canChange (`allowed.change_owner` of the record) false: the owner as text, and the choices are
//   not requested.
// - Otherwise a drop-down with the users whom this user may choose (GET /api/choices/owners, full
//   names only). A present owner who is not among them is shown first, so they can always stay.
// - "(inactive)" comes only from `is_active` of the present owner, never from the choices: a CEO or
//   someone of another team is not in them either.
// - If the choices cannot be loaded, the present owner stays chosen, the message is shown at this
//   field and the rest of the form works.
// onChange(value, changed): value is the chosen user id as text; changed tells the form whether
// it differs from the present owner (the form sends owner_id only then).
// e.g. <OwnerSelect currentOwner={lead.owner} canChange={lead.allowed.change_owner}
//        value={ownerId} onChange={(value, changed) => ...} error={fields.owner_id} />

import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { useLanguage } from '../i18n/language.jsx'
import FieldError from './FieldError.jsx'

export default function OwnerSelect({ currentOwner, canChange, value, onChange, error }) {
  const { t } = useLanguage()
  const [owners, setOwners] = useState(null) // null until loaded
  const [loadError, setLoadError] = useState(null)

  useEffect(() => {
    if (!canChange) return undefined
    let cancelled = false
    api
      .get('/choices/owners')
      .then((list) => {
        if (!cancelled) setOwners(list)
      })
      .catch((err) => {
        if (!cancelled) setLoadError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [canChange])

  // A typed name, never translated; only "(inactive)" is.
  const currentLabel =
    currentOwner.is_active === false
      ? t('{name} (inactive)', { name: currentOwner.full_name })
      : currentOwner.full_name

  if (!canChange) {
    return (
      <div className="form-field">
        <span className="form-label">{t('Owner')}</span>
        <p className="form-static">{currentLabel}</p>
      </div>
    )
  }

  let options = (owners ?? []).map((o) => ({ id: o.id, label: o.full_name }))
  if (!options.some((o) => o.id === currentOwner.id)) {
    // Also while the list loads, or if it failed: then the present owner is the only choice.
    options = [{ id: currentOwner.id, label: currentLabel }, ...options]
  }

  function handleChange(event) {
    const chosen = event.target.value
    onChange(chosen, chosen !== String(currentOwner.id))
  }

  return (
    <div className="form-field">
      <label htmlFor="owner_id">{t('Owner')}</label>
      <select id="owner_id" value={value} onChange={handleChange} aria-invalid={Boolean(error)}>
        {options.map((o) => (
          <option key={o.id} value={String(o.id)}>
            {o.label}
          </option>
        ))}
      </select>
      <FieldError message={error ?? loadError} />
    </div>
  )
}
