// Create an Account (/accounts/new) or edit one (/accounts/:id/edit) (US1-1 to US1-3, US1-5,
// US1-7, US6-2, US6-7, US6-8; FR-001, FR-003, FR-022).
// - Industry comes from GET /api/choices/industries, plus an empty choice.
// - Edit only: the owner drop-down from GET /api/choices/owners (active users). owner_id is
//   sent ONLY when the user picked a different owner, so saving other fields never re-checks
//   or changes the owner (research.md §9). A current owner who is not in the list
//   (deactivated) stays selected, labelled "<full name> (inactive)".
// - Field problems are shown next to their field; the general message at the top.
// - Cancel goes back without saving.
// - 004 (T065; US5, FR-026, FR-027; research.md §8, §12): on create only, a 409
//   possible_duplicate shows the duplicate warning (DuplicateWarning.jsx) above the buttons
//   instead of a message at the top. Changing the name removes it; "Save anyway" sends the
//   form as it is now with save_anyway true. "Save anyway" refused: 422 -> the warning goes,
//   field errors shown, focus on the first one; anything else -> the message at the top, the
//   warning stays and gets the focus back. Both buttons disabled while a save runs.

import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api.js'
import DuplicateWarning, {
  comparedKey,
  focusFirstError,
  useDuplicateWarning,
} from '../components/DuplicateWarning.jsx'
import FieldError from '../components/FieldError.jsx'
import { SaveIcon } from '../components/Icons.jsx'
import RecordNotFound from '../components/RecordNotFound.jsx'

const ID_PATTERN = /^[1-9][0-9]*$/

// The editable fields (FR-001), in form order. All are sent as text; "" is stored as empty.
const TEXT_FIELDS = [
  { name: 'phone', label: 'Phone', type: 'tel' },
  { name: 'website', label: 'Website', hint: 'https:// is optional.' },
  { name: 'street', label: 'Street' },
  { name: 'city', label: 'City' },
  { name: 'prefecture_state', label: 'Prefecture/State' },
  { name: 'postal_code', label: 'Postal code' },
  { name: 'country', label: 'Country' },
]
const ALL_FIELDS = ['name', 'industry', ...TEXT_FIELDS.map((f) => f.name), 'description']
// The order of the form's fields (each field's id is its name), for the focus after errors.
const FIELD_ORDER = [...ALL_FIELDS, 'owner_id']

function emptyForm() {
  return Object.fromEntries(ALL_FIELDS.map((name) => [name, '']))
}

function formFromAccount(account) {
  return Object.fromEntries(ALL_FIELDS.map((name) => [name, account[name] ?? '']))
}

export default function AccountFormPage() {
  const { id } = useParams()
  if (id === undefined) return <AccountForm />
  if (!ID_PATTERN.test(id)) return <RecordNotFound backTo="/accounts" backLabel="Accounts" />
  // key: a different id gives a fresh form.
  return <AccountForm key={id} id={id} />
}

function AccountForm({ id }) {
  const isEdit = id !== undefined
  const navigate = useNavigate()

  const [account, setAccount] = useState(null) // edit: the record as loaded
  const [form, setForm] = useState(isEdit ? null : emptyForm())
  const [ownerId, setOwnerId] = useState('') // edit: the chosen owner, as text
  const [industries, setIndustries] = useState([])
  const [owners, setOwners] = useState([])
  const [notFound, setNotFound] = useState(false)
  const [error, setError] = useState(null)
  const [fields, setFields] = useState({})
  const [saving, setSaving] = useState(false)
  // 004 duplicate warning (create only): the compared field of an Account is its name.
  const currentKey = comparedKey([form?.name ?? ''])
  const duplicate = useDuplicateWarning(currentKey)

  useEffect(() => {
    let cancelled = false
    const loads = [api.get('/choices/industries')]
    if (isEdit) loads.push(api.get(`/accounts/${id}`), api.get('/choices/owners'))
    Promise.all(loads)
      .then(([industryList, loaded, ownerList]) => {
        if (cancelled) return
        setIndustries(industryList)
        if (isEdit) {
          setAccount(loaded)
          setForm(formFromAccount(loaded))
          setOwnerId(String(loaded.owner.id))
          setOwners(ownerList)
        }
      })
      .catch((err) => {
        if (cancelled) return
        if (err.status === 404) setNotFound(true)
        else setError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [id, isEdit])

  const backTo = isEdit ? `/accounts/${id}` : '/accounts'

  if (notFound) return <RecordNotFound backTo="/accounts" backLabel="Accounts" />

  if (!form) {
    return (
      <section>
        <p>
          <Link to={backTo}>← Back</Link>
        </p>
        {error ? <p className="alert alert-error">{error}</p> : <p className="muted">Loading…</p>}
      </section>
    )
  }

  const set = (name) => (value) => setForm((f) => ({ ...f, [name]: value }))

  // The owner choices: active users, plus the current owner if they are not among them.
  let ownerOptions = owners.map((o) => ({ id: o.id, label: o.full_name }))
  if (account && !owners.some((o) => o.id === account.owner.id)) {
    ownerOptions = [
      { id: account.owner.id, label: `${account.owner.full_name} (inactive)` },
      ...ownerOptions,
    ]
  }

  // saveAnyway: the warning's "Save anyway" (create only): what the form shows now, with
  // save_anyway true. The form's own save button always checks again.
  async function save(saveAnyway) {
    setError(null)
    setFields({})
    setSaving(true)
    const sentKey = currentKey
    const body = { ...form }
    if (isEdit && ownerId !== String(account.owner.id)) {
      body.owner_id = Number(ownerId)
    }
    if (saveAnyway) body.save_anyway = true
    try {
      const saved = isEdit
        ? await api.patch(`/accounts/${id}`, body)
        : await api.post('/accounts', body)
      navigate(`/accounts/${saved.id}`)
    } catch (err) {
      setSaving(false)
      // The warning only, never a second time as a message at the top.
      if (!isEdit && err.code === 'possible_duplicate') {
        duplicate.show(err, sentKey)
        return
      }
      setError(err.message)
      setFields(err.fields ?? {})
      if (!saveAnyway) {
        duplicate.clear()
      } else if (err.status === 422) {
        duplicate.clear()
        focusFirstError(FIELD_ORDER, err.fields)
      } else {
        duplicate.focusBox() // the warning and the typing stay (research.md §12 (c))
      }
    }
  }

  function handleSubmit(event) {
    event.preventDefault()
    save(false)
  }

  return (
    <section>
      <p>
        <Link to={backTo}>← {isEdit ? 'Back to the Account' : 'Back to Accounts'}</Link>
      </p>
      <h1>{isEdit ? `Edit ${account.name}` : 'New Account'}</h1>
      {error && <p className="alert alert-error">{error}</p>}

      <form className="card form-card" onSubmit={handleSubmit} noValidate>
        <TextField id="name" label="Account name" value={form.name} onChange={set('name')}
          error={fields.name} />

        <div className="form-field">
          <label htmlFor="industry">Industry</label>
          <select id="industry" value={form.industry} onChange={(e) => set('industry')(e.target.value)}
            aria-invalid={Boolean(fields.industry)}>
            <option value="">(none)</option>
            {industries.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
          <FieldError message={fields.industry} />
        </div>

        {TEXT_FIELDS.map((f) => (
          <TextField key={f.name} id={f.name} label={f.label} type={f.type} hint={f.hint}
            value={form[f.name]} onChange={set(f.name)} error={fields[f.name]} />
        ))}

        <div className="form-field">
          <label htmlFor="description">Description</label>
          <textarea id="description" rows={4} value={form.description}
            onChange={(e) => set('description')(e.target.value)}
            aria-invalid={Boolean(fields.description)} />
          <FieldError message={fields.description} />
        </div>

        {isEdit && (
          <div className="form-field">
            <label htmlFor="owner_id">Owner</label>
            <select id="owner_id" value={ownerId} onChange={(e) => setOwnerId(e.target.value)}
              aria-invalid={Boolean(fields.owner_id)}>
              {ownerOptions.map((o) => (
                <option key={o.id} value={String(o.id)}>
                  {o.label}
                </option>
              ))}
            </select>
            <FieldError message={fields.owner_id} />
          </div>
        )}

        {!isEdit && duplicate.warning && (
          <DuplicateWarning kind="account" warning={duplicate.warning} boxRef={duplicate.boxRef}
            onSaveAnyway={() => save(true)} disabled={saving} />
        )}

        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={saving}>
            <SaveIcon />
            {saving ? 'Saving…' : isEdit ? 'Save changes' : 'Create Account'}
          </button>
          <Link to={backTo} className="btn">
            Cancel
          </Link>
        </div>
      </form>
    </section>
  )
}

function TextField({ id, label, value, onChange, error, type = 'text', hint }) {
  return (
    <div className="form-field">
      <label htmlFor={id}>{label}</label>
      <input id={id} type={type} value={value} onChange={(e) => onChange(e.target.value)}
        aria-invalid={Boolean(error)} />
      {hint && <p className="muted field-hint">{hint}</p>}
      <FieldError message={error} />
    </div>
  )
}
