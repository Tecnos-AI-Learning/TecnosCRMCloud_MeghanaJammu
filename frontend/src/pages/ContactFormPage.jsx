// Create a Contact (/contacts/new, /contacts/new?accountId=7) or edit one
// (/contacts/:id/edit) (US2-1 to US2-3, US2-5, US3-3, US6-2, US6-7, US6-8; FR-006, FR-008,
// FR-022).
// - Account drop-down from GET /api/choices/accounts, with a "No Account" choice. ?accountId=
//   pre-selects that Account, but only if it is in the list.
// - Edit only: the owner drop-down works as in AccountFormPage (a current owner who is not in
//   the list is shown as "<full name> (inactive)").
// - Edit: owner_id is sent ONLY when the user changed it. account_id is sent when the user
//   changed it ("No Account" sends null) AND when it is unchanged and not empty, so a save
//   with an Account deleted in the meantime is refused next to the Account field (US2-6).
//   It is left out only when the Contact had no visible Account and "No Account" was left:
//   a Contact whose Account the user may not see then keeps that link (research.md §9, §13).
// - Field problems are shown next to their field (account_id included); the general message
//   at the top.
// - After saving: back to the Account's page when opened with ?accountId= (US3-3), otherwise
//   to the Contact's page. Cancel goes back without saving.
// - 004 (T065; US5, FR-026, FR-027; research.md §8, §12): on create only, a 409
//   possible_duplicate shows the duplicate warning (DuplicateWarning.jsx) above the buttons
//   instead of a message at the top. Changing the first name, last name, email or Account
//   removes it; "Save anyway" sends the form as it is now with save_anyway true and then goes
//   to the same page as a normal save. "Save anyway" refused: 422 -> the warning goes, field
//   errors shown, focus on the first one; anything else -> the message at the top, the
//   warning stays and gets the focus back. Both buttons disabled while a save runs.

import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api } from '../api.js'
import DuplicateWarning, {
  comparedKey,
  focusFirstError,
  useDuplicateWarning,
} from '../components/DuplicateWarning.jsx'
import FieldError from '../components/FieldError.jsx'
import { SaveIcon } from '../components/Icons.jsx'
import RecordNotFound from '../components/RecordNotFound.jsx'
import { contactFullName } from '../contactName.js'

const ID_PATTERN = /^[1-9][0-9]*$/

// The text fields (FR-006), in form order. "" is stored as empty.
const TEXT_FIELDS = [
  { name: 'first_name', label: 'First name' },
  { name: 'last_name', label: 'Last name' },
  { name: 'job_title', label: 'Job title' },
  { name: 'email', label: 'Email', type: 'email' },
  { name: 'phone', label: 'Phone', type: 'tel' },
]

// The order of the form's fields (each field's id is its name), for the focus after errors.
const FIELD_ORDER = [...TEXT_FIELDS.map((f) => f.name), 'account_id', 'owner_id']

function emptyForm() {
  return Object.fromEntries(TEXT_FIELDS.map((f) => [f.name, '']))
}

function formFromContact(contact) {
  return Object.fromEntries(TEXT_FIELDS.map((f) => [f.name, contact[f.name] ?? '']))
}

export default function ContactFormPage() {
  const { id } = useParams()
  const [searchParams] = useSearchParams()
  const rawAccountId = searchParams.get('accountId')
  const fromAccountId = rawAccountId && ID_PATTERN.test(rawAccountId) ? rawAccountId : null

  if (id === undefined) return <ContactForm key={`new-${fromAccountId}`} fromAccountId={fromAccountId} />
  if (!ID_PATTERN.test(id)) return <RecordNotFound backTo="/contacts" backLabel="Contacts" />
  // key: a different id gives a fresh form.
  return <ContactForm key={id} id={id} fromAccountId={fromAccountId} />
}

function ContactForm({ id, fromAccountId }) {
  const isEdit = id !== undefined
  const navigate = useNavigate()

  const [contact, setContact] = useState(null) // edit: the record as loaded
  const [form, setForm] = useState(null)
  const [accountId, setAccountId] = useState('') // the chosen Account, as text; '' = none
  const [initialAccountId, setInitialAccountId] = useState('')
  const [ownerId, setOwnerId] = useState('') // edit: the chosen owner, as text
  const [accounts, setAccounts] = useState([])
  const [owners, setOwners] = useState([])
  const [returnAccountId, setReturnAccountId] = useState(null) // ?accountId= found in the list
  const [notFound, setNotFound] = useState(false)
  const [error, setError] = useState(null)
  const [fields, setFields] = useState({})
  const [saving, setSaving] = useState(false)
  // 004 duplicate warning (create only): first name, last name, email and Account are compared.
  const currentKey = comparedKey([
    form?.first_name ?? '',
    form?.last_name ?? '',
    form?.email ?? '',
    accountId,
  ])
  const duplicate = useDuplicateWarning(currentKey)

  useEffect(() => {
    let cancelled = false
    const loads = [api.get('/choices/accounts')]
    if (isEdit) loads.push(api.get(`/contacts/${id}`), api.get('/choices/owners'))
    Promise.all(loads)
      .then(([accountList, loaded, ownerList]) => {
        if (cancelled) return
        setAccounts(accountList)
        const fromAccount = accountList.some((a) => String(a.id) === fromAccountId)
          ? fromAccountId
          : null
        setReturnAccountId(fromAccount)
        if (isEdit) {
          const current = loaded.account ? String(loaded.account.id) : ''
          setContact(loaded)
          setForm(formFromContact(loaded))
          setAccountId(current)
          setInitialAccountId(current)
          setOwnerId(String(loaded.owner.id))
          setOwners(ownerList)
        } else {
          setForm(emptyForm())
          setAccountId(fromAccount ?? '')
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
  }, [id, isEdit, fromAccountId])

  // Where Back and Cancel go: the Account when opened from it, else the Contact or the list.
  const backTo = returnAccountId
    ? `/accounts/${returnAccountId}`
    : isEdit
      ? `/contacts/${id}`
      : '/contacts'
  const backLabel = returnAccountId
    ? 'Back to the Account'
    : isEdit
      ? 'Back to the Contact'
      : 'Back to Contacts'

  if (notFound) return <RecordNotFound backTo="/contacts" backLabel="Contacts" />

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

  // The Account choices; the current Account is kept as a choice even if the list lacks it.
  let accountOptions = accounts
  if (contact?.account && !accounts.some((a) => a.id === contact.account.id)) {
    accountOptions = [contact.account, ...accounts]
  }

  // The owner choices: active users, plus the current owner if they are not among them.
  let ownerOptions = owners.map((o) => ({ id: o.id, label: o.full_name }))
  if (contact && !owners.some((o) => o.id === contact.owner.id)) {
    ownerOptions = [
      { id: contact.owner.id, label: `${contact.owner.full_name} (inactive)` },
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
    if (isEdit) {
      // Left out only for "No Account" before and after (keeps a hidden link).
      if (accountId || initialAccountId) body.account_id = accountId ? Number(accountId) : null
      if (ownerId !== String(contact.owner.id)) body.owner_id = Number(ownerId)
    } else if (accountId) {
      body.account_id = Number(accountId)
    }
    if (saveAnyway) body.save_anyway = true
    try {
      const saved = isEdit
        ? await api.patch(`/contacts/${id}`, body)
        : await api.post('/contacts', body)
      // The same next page after "Save anyway" as after a normal save.
      navigate(returnAccountId ? `/accounts/${returnAccountId}` : `/contacts/${saved.id}`)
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
        <Link to={backTo}>← {backLabel}</Link>
      </p>
      <h1>{isEdit ? `Edit ${contactFullName(contact)}` : 'New Contact'}</h1>
      {error && <p className="alert alert-error">{error}</p>}

      <form className="card form-card" onSubmit={handleSubmit} noValidate>
        {TEXT_FIELDS.map((f) => (
          <TextField key={f.name} id={f.name} label={f.label} type={f.type}
            value={form[f.name]} onChange={set(f.name)} error={fields[f.name]} />
        ))}

        <div className="form-field">
          <label htmlFor="account_id">Account</label>
          <select id="account_id" value={accountId} onChange={(e) => setAccountId(e.target.value)}
            aria-invalid={Boolean(fields.account_id)}>
            <option value="">No Account</option>
            {accountOptions.map((a) => (
              <option key={a.id} value={String(a.id)}>
                {a.name}
              </option>
            ))}
          </select>
          <FieldError message={fields.account_id} />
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
          <DuplicateWarning kind="contact" warning={duplicate.warning} boxRef={duplicate.boxRef}
            onSaveAnyway={() => save(true)} disabled={saving} />
        )}

        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={saving}>
            <SaveIcon />
            {saving ? 'Saving…' : isEdit ? 'Save changes' : 'Create Contact'}
          </button>
          <Link to={backTo} className="btn">
            Cancel
          </Link>
        </div>
      </form>
    </section>
  )
}

function TextField({ id, label, value, onChange, error, type = 'text' }) {
  return (
    <div className="form-field">
      <label htmlFor={id}>{label}</label>
      <input id={id} type={type} value={value} onChange={(e) => onChange(e.target.value)}
        aria-invalid={Boolean(error)} />
      <FieldError message={error} />
    </div>
  )
}
