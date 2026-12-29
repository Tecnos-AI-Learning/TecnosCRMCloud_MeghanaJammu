// Create an Account (/accounts/new) or edit one (/accounts/:id/edit) (US1-1 to US1-3, US1-5,
// US1-7, US6-2, US6-7, US6-8; FR-001, FR-003, FR-022).
// - Industry comes from GET /api/choices/industries, plus an empty choice.
// - Edit only: the owner (OwnerSelect: a drop-down, or text for a user who may not change it;
//   005 US4). owner_id is sent ONLY when the user picked a different owner, so saving other
//   fields never changes the owner.
// - Field problems are shown next to their field; the general message at the top.
// - Cancel goes back without saving.
// - 004 (T065; US5, FR-026, FR-027; research.md §8, §12): on create only, a 409
//   possible_duplicate shows the duplicate warning (DuplicateWarning.jsx) above the buttons
//   instead of a message at the top. Changing the name removes it; "Save anyway" sends the
//   form as it is now with save_anyway true. "Save anyway" refused: 422 -> the warning goes,
//   field errors shown, focus on the first one; anything else -> the message at the top, the
//   warning stays and gets the focus back. Both buttons disabled while a save runs.
// - 005 (US5-5, US5-7, FR-028): without the right NoPermission and no form. New: user.allowed.create,
//   asked before the form is mounted, so the form loads nothing. Edit: allowed.edit of the
//   Account as loaded (a hidden one is not found first). A 403 of the save keeps the form.
// - 005 (US8-5, FR-039): the fields are locked while a save runs, and the focus goes back to the field it
//   was in (FormFields.jsx).
// - 005 (T081, research.md §8): when the user has left the form before the answer comes, the answer does
//   nothing (`mounted`): it never takes the user away from the next page.

import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import DuplicateWarning, {
  comparedKey,
  useDuplicateWarning,
} from '../components/DuplicateWarning.jsx'
import FieldError from '../components/FieldError.jsx'
import FormFields from '../components/FormFields.jsx'
import { SaveIcon } from '../components/Icons.jsx'
import NoPermission from '../components/NoPermission.jsx'
import OwnerSelect from '../components/OwnerSelect.jsx'
import RecordNotFound from '../components/RecordNotFound.jsx'
import { useLanguage } from '../i18n/language.jsx'
import { mark } from '../i18n/translate.js'

const ID_PATTERN = /^[1-9][0-9]*$/

// The editable fields (FR-001), in form order. All are sent as text; "" is stored as empty.
const TEXT_FIELDS = [
  { name: 'phone', label: mark('Phone'), type: 'tel' },
  { name: 'website', label: mark('Website'), hint: mark('https:// is optional.') },
  { name: 'street', label: mark('Street') },
  { name: 'city', label: mark('City') },
  { name: 'prefecture_state', label: mark('Prefecture/State') },
  { name: 'postal_code', label: mark('Postal code') },
  { name: 'country', label: mark('Country') },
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
  const { user } = useAuth()
  if (id === undefined) {
    if (!user?.allowed?.create?.account) {
      return <NoPermission backTo="/accounts" backLabel="Accounts" />
    }
    return <AccountForm />
  }
  if (!ID_PATTERN.test(id)) return <RecordNotFound backTo="/accounts" backLabel="Accounts" />
  // key: a different id gives a fresh form.
  return <AccountForm key={id} id={id} />
}

function AccountForm({ id }) {
  const isEdit = id !== undefined
  const navigate = useNavigate()
  const { t, tm, tw } = useLanguage()

  const [account, setAccount] = useState(null) // edit: the record as loaded
  const [form, setForm] = useState(isEdit ? null : emptyForm())
  const [ownerId, setOwnerId] = useState('') // edit: the chosen owner, as text
  const [industries, setIndustries] = useState([])
  const [notFound, setNotFound] = useState(false)
  const [error, setError] = useState(null)
  const [fields, setFields] = useState({})
  const [saving, setSaving] = useState(false)
  const mounted = useRef(true) // false after the form was left
  // 004 duplicate warning (create only): the compared field of an Account is its name.
  const currentKey = comparedKey([form?.name ?? ''])
  const duplicate = useDuplicateWarning(currentKey)

  useEffect(() => {
    mounted.current = true
    let cancelled = false
    const loads = [api.get('/choices/industries')]
    if (isEdit) loads.push(api.get(`/accounts/${id}`))
    Promise.all(loads)
      .then(([industryList, loaded]) => {
        if (cancelled) return
        setIndustries(industryList)
        if (isEdit) {
          setAccount(loaded)
          setForm(formFromAccount(loaded))
          setOwnerId(String(loaded.owner.id))
        }
      })
      .catch((err) => {
        if (cancelled) return
        if (err.status === 404) setNotFound(true)
        else setError(err.message)
      })
    return () => {
      cancelled = true
      mounted.current = false
    }
  }, [id, isEdit])

  const backTo = isEdit ? `/accounts/${id}` : '/accounts'

  if (notFound) return <RecordNotFound backTo="/accounts" backLabel="Accounts" />

  if (!form) {
    return (
      <section>
        <p>
          <Link to={backTo}>{t('← Back')}</Link>
        </p>
        {error ? <p className="alert alert-error">{tm(error)}</p> : <p className="muted">{t('Loading…')}</p>}
      </section>
    )
  }

  // The right on the Account as loaded; never asked again while the form is open.
  if (isEdit && !account.allowed?.edit) {
    return <NoPermission backTo={`/accounts/${id}`} backLabel="the Account" />
  }

  const set = (name) => (value) => setForm((f) => ({ ...f, [name]: value }))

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
      if (mounted.current) navigate(`/accounts/${saved.id}`)
    } catch (err) {
      if (!mounted.current) return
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
        duplicate.focusFirstError(FIELD_ORDER, err.fields)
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
        <Link to={backTo}>{isEdit ? t('← Back to the Account') : t('← Back to Accounts')}</Link>
      </p>
      <h1>{isEdit ? t('Edit {name}', { name: account.name }) : t('New Account')}</h1>
      {error && <p className="alert alert-error">{tm(error)}</p>}

      <form className="card form-card" onSubmit={handleSubmit} noValidate>
        <FormFields locked={saving}>
          <TextField id="name" label={t('Account name')} value={form.name} onChange={set('name')}
            error={fields.name} />

          <div className="form-field">
            <label htmlFor="industry">{t('Industry')}</label>
            <select id="industry" value={form.industry} onChange={(e) => set('industry')(e.target.value)}
              aria-invalid={Boolean(fields.industry)}>
              <option value="">{t('(none)')}</option>
              {industries.map((industry) => (
                <option key={industry} value={industry}>
                  {tw('industries', industry)}
                </option>
              ))}
            </select>
            <FieldError message={fields.industry} />
          </div>

          {TEXT_FIELDS.map((f) => (
            <TextField key={f.name} id={f.name} label={t(f.label)} type={f.type}
              hint={f.hint && t(f.hint)}
              value={form[f.name]} onChange={set(f.name)} error={fields[f.name]} />
          ))}

          <div className="form-field">
            <label htmlFor="description">{t('Description')}</label>
            <textarea id="description" rows={4} value={form.description}
              onChange={(e) => set('description')(e.target.value)}
              aria-invalid={Boolean(fields.description)} />
            <FieldError message={fields.description} />
          </div>

          {isEdit && (
            <OwnerSelect
              currentOwner={account.owner}
              canChange={account.allowed.change_owner}
              value={ownerId}
              onChange={(value) => setOwnerId(value)}
              error={fields.owner_id}
            />
          )}
        </FormFields>

        {!isEdit && duplicate.warning && (
          <DuplicateWarning kind="account" warning={duplicate.warning} boxRef={duplicate.boxRef}
            onSaveAnyway={() => save(true)} disabled={saving} />
        )}

        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={saving}>
            <SaveIcon />
            {saving ? t('Saving…') : isEdit ? t('Save changes') : t('Create Account')}
          </button>
          <Link to={backTo} className="btn">
            {t('Cancel')}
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
