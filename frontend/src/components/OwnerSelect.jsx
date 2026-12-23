// The owner drop-down of an edit form (003 research.md §14; US6-3, FR-028). The choices are the
// active users from GET /api/choices/owners (full names only). A current owner who is not
// among them is shown first as "<full name> (inactive)", so a deactivated owner is kept.
// onChange(value, changed): value is the chosen user id as text; changed tells the form whether
// it differs from the current owner (the form sends owner_id only then).
// e.g. <OwnerSelect currentOwner={opportunity.owner} value={ownerId}
//        onChange={(value, changed) => ...} error={fields.owner_id} />
// The 002 Account and Contact forms keep their own copy of this drop-down.

import { useEffect, useState } from 'react'
import { api } from '../api.js'
import FieldError from './FieldError.jsx'

export default function OwnerSelect({ currentOwner, value, onChange, error }) {
  const [owners, setOwners] = useState(null) // null until loaded
  const [loadError, setLoadError] = useState(null)

  useEffect(() => {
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
  }, [])

  let options = (owners ?? []).map((o) => ({ id: o.id, label: o.full_name }))
  if (!options.some((o) => o.id === currentOwner.id)) {
    // "(inactive)" only once the list is known: while it loads, or if it failed, the
    // current owner is the only choice and shown with the plain name.
    const label =
      owners === null ? currentOwner.full_name : `${currentOwner.full_name} (inactive)`
    options = [{ id: currentOwner.id, label }, ...options]
  }

  function handleChange(event) {
    const chosen = event.target.value
    onChange(chosen, chosen !== String(currentOwner.id))
  }

  return (
    <div className="form-field">
      <label htmlFor="owner_id">Owner</label>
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
