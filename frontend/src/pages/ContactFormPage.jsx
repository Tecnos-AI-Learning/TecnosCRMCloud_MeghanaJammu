// Create a Contact (/contacts/new, /contacts/new?accountId=7) or edit one
// (/contacts/:id/edit) (US2-1 to US2-3, US2-5, US3-3, US6-2, US6-7, US6-8; FR-006, FR-008,
// FR-022).
// - Account drop-down from GET /api/choices/accounts, with a "No Account" choice. ?accountId=
//   pre-selects that Account, but only if it is in the list.
// - Edit only: the owner (OwnerSelect: a drop-down, or text for a user who may not change it;
//   005 US4).
// - An Account the user may not see (account_hidden, 005 FR-018): an extra first entry "Account not
//   available", chosen when the form opens. "No Account" is a different entry.
// - Edit: owner_id is sent ONLY when the user changed it. account_id (005 T060, research.md §9, §13):
//   - "Account not available" still chosen: not sent, so the link stays;
//   - changed: the id of the other Account, or null for "No Account" (also after a hidden one);
//   - unchanged and visible when the form was opened: the id is sent, so a save with an Account
//     deleted or hidden in the meantime is refused next to the Account field (US2-6);
//   - no Account before and after: not sent.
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
// - 005 (US5-5, US5-7, FR-028): without the right NoPermission and no form. New: user.allowed.create,
//   asked before the form is mounted, so the form loads nothing. Edit: allowed.edit of the
//   Contact as loaded (a hidden one is not found first). A 403 of the save keeps the form.
// - 005 (US8-5, FR-039): the fields are locked while a save runs, and the focus goes back to the field it
//   was in (FormFields.jsx).
// - 005 (T081, research.md §8): when the user has left the form before the answer comes, the answer does
//   nothing (`mounted`): it never takes the user away from the next page.

import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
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
// The value of the "Account not available" entry (never sent).
const ACCOUNT_NOT_AVAILABLE = 'not-available'

// The text fields (FR-006), in form order. "" is stored as empty.
const TEXT_FIELDS = [
  { name: 'first_name', label: mark('First name') },
  { name: 'last_name', label: mark('Last name') },
  { name: 'job_title', label: mark('Job title') },
  { name: 'email', label: mark('Email'), type: 'email' },
  { name: 'phone', label: mark('Phone'), type: 'tel' },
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
  const { user } = useAuth()
  const rawAccountId = searchParams.get('accountId')
  const fromAccountId = rawAccountId && ID_PATTERN.test(rawAccountId) ? rawAccountId : null

  if (id === undefined) {
    if (!user?.allowed?.create?.contact) {
      return <NoPermission backTo="/contacts" backLabel="Contacts" />
    }
    return <ContactForm key={`new-${fromAccountId}`} fromAccountId={fromAccountId} />
  }
  if (!ID_PATTERN.test(id)) return <RecordNotFound backTo="/contacts" backLabel="Contacts" />
  // key: a different id gives a fresh form.
  return <ContactForm key={id} id={id} fromAccountId={fromAccountId} />
}

function ContactForm({ id, fromAccountId }) {
  const isEdit = id !== undefined
  const navigate = useNavigate()
  const { t, tm, personName } = useLanguage()

  const [contact, setContact] = useState(null) // edit: the record as loaded
  const [form, setForm] = useState(null)
  // The chosen Account, as text; '' = "No Account"; ACCOUNT_NOT_AVAILABLE = the hidden one.
  const [accountId, setAccountId] = useState('')
  const [initialAccountId, setInitialAccountId] = useState('')
  const [ownerId, setOwnerId] = useState('') // edit: the chosen owner, as text
  const [accounts, setAccounts] = useState([])
  const [returnAccountId, setReturnAccountId] = useState(null) // ?accountId= found in the list
  const [notFound, setNotFound] = useState(false)
  const [error, setError] = useState(null)
  const [fields, setFields] = useState({})
  const [saving, setSaving] = useState(false)
  const mounted = useRef(true) // false after the form was left
  // 004 duplicate warning (create only): first name, last name, email and Account are compared.
  const currentKey = comparedKey([
    form?.first_name ?? '',
    form?.last_name ?? '',
    form?.email ?? '',
    accountId,
  ])
  const duplicate = useDuplicateWarning(currentKey)

  useEffect(() => {
    mounted.current = true
    let cancelled = false
    const loads = [api.get('/choices/accounts')]
    if (isEdit) loads.push(api.get(`/contacts/${id}`))
    Promise.all(loads)
      .then(([accountList, loaded]) => {
        if (cancelled) return
        setAccounts(accountList)
        const fromAccount = accountList.some((a) => String(a.id) === fromAccountId)
          ? fromAccountId
          : null
        setReturnAccountId(fromAccount)
        if (isEdit) {
          let current = ''
          if (loaded.account) current = String(loaded.account.id)
          else if (loaded.account_hidden) current = ACCOUNT_NOT_AVAILABLE
          setContact(loaded)
          setForm(formFromContact(loaded))
          setAccountId(current)
          setInitialAccountId(current)
          setOwnerId(String(loaded.owner.id))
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
      mounted.current = false
    }
  }, [id, isEdit, fromAccountId])

  // Where Back and Cancel go: the Account when opened from it, else the Contact or the list.
  const backTo = returnAccountId
    ? `/accounts/${returnAccountId}`
    : isEdit
      ? `/contacts/${id}`
      : '/contacts'
  const backLabel = returnAccountId
    ? t('← Back to the Account')
    : isEdit
      ? t('← Back to the Contact')
      : t('← Back to Contacts')

  if (notFound) return <RecordNotFound backTo="/contacts" backLabel="Contacts" />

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

  // The right on the Contact as loaded; never asked again while the form is open.
  if (isEdit && !contact.allowed?.edit) {
    return <NoPermission backTo={`/contacts/${id}`} backLabel="the Contact" />
  }

  const set = (name) => (value) => setForm((f) => ({ ...f, [name]: value }))

  // The Account choices; the current Account is kept as a choice even if the list lacks it.
  let accountOptions = accounts
  if (contact?.account && !accounts.some((a) => a.id === contact.account.id)) {
    accountOptions = [contact.account, ...accounts]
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
      // Not sent for "Account not available" (the link stays) and for no Account before and after.
      if (accountId !== ACCOUNT_NOT_AVAILABLE && (accountId || initialAccountId)) {
        body.account_id = accountId ? Number(accountId) : null
      }
      if (ownerId !== String(contact.owner.id)) body.owner_id = Number(ownerId)
    } else if (accountId) {
      body.account_id = Number(accountId)
    }
    if (saveAnyway) body.save_anyway = true
    try {
      const saved = isEdit
        ? await api.patch(`/contacts/${id}`, body)
        : await api.post('/contacts', body)
      if (!mounted.current) return
      // The same next page after "Save anyway" as after a normal save.
      navigate(returnAccountId ? `/accounts/${returnAccountId}` : `/contacts/${saved.id}`)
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
        <Link to={backTo}>{backLabel}</Link>
      </p>
      <h1>{isEdit ? t('Edit {name}', { name: personName(contact) }) : t('New Contact')}</h1>
      {error && <p className="alert alert-error">{tm(error)}</p>}

      <form className="card form-card" onSubmit={handleSubmit} noValidate>
        <FormFields locked={saving}>
          {TEXT_FIELDS.map((f) => (
            <TextField key={f.name} id={f.name} label={t(f.label)} type={f.type}
              value={form[f.name]} onChange={set(f.name)} error={fields[f.name]} />
          ))}

          <div className="form-field">
            <label htmlFor="account_id">{t('Account')}</label>
            <select id="account_id" value={accountId} onChange={(e) => setAccountId(e.target.value)}
              aria-invalid={Boolean(fields.account_id)}>
              {contact?.account_hidden && (
                <option value={ACCOUNT_NOT_AVAILABLE}>{t('Account not available')}</option>
              )}
              <option value="">{t('No Account')}</option>
              {accountOptions.map((a) => (
                <option key={a.id} value={String(a.id)}>
                  {a.name}
                </option>
              ))}
            </select>
            <FieldError message={fields.account_id} />
          </div>

          {isEdit && (
            <OwnerSelect
              currentOwner={contact.owner}
              canChange={contact.allowed.change_owner}
              value={ownerId}
              onChange={(value) => setOwnerId(value)}
              error={fields.owner_id}
            />
          )}
        </FormFields>

        {!isEdit && duplicate.warning && (
          <DuplicateWarning kind="contact" warning={duplicate.warning} boxRef={duplicate.boxRef}
            onSaveAnyway={() => save(true)} disabled={saving} />
        )}

        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={saving}>
            <SaveIcon />
            {saving ? t('Saving…') : isEdit ? t('Save changes') : t('Create Contact')}
          </button>
          <Link to={backTo} className="btn">
            {t('Cancel')}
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
