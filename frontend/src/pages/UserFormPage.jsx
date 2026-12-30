// Create a user (/users/new) or edit one (/users/:id) (US5-2 to US5-10, US5-13).
// - Passwords are typed twice and compared here; the API receives them once (FR-010).
// - On your own account there is no way to deactivate yourself or change your own role (FR-012).
// - 005 (US1-4 to US1-9, US1-20, FR-029): role and manager. GET /users/form-choices gives the
//   roles, which of them need a manager, and the active Sales Managers by name. So this form has
//   no rule about roles. No role is chosen in advance. All rules are checked by the server.
// - Edit sends role and manager_id only when they were changed. Deactivate and Reactivate send
//   only is_active, so they also work for a user without a manager (005 FR-009).
// - After administrators change their own password or email here, their login has ended
//   (FR-025), so the page clears the token and goes to the login page.
// - Field problems are shown next to their field; any other error message at the top.
// - 005 (US8-5, FR-039): the fields are locked while a save runs, and the focus goes back to the field it
//   was in (FormFields.jsx).
//   Edit: `busy` locks both forms, also while Deactivate or Reactivate runs.
// - 005 (T081, research.md §8): New user: when the user has left the form before the answer comes, the
//   answer does nothing (`mounted`). Edit: Deactivate and Reactivate keep what was typed (keepTyped).
// - 015: errors, notices and the two sentences for the login page are kept in English and translated where they
//   are shown. A notice is a text and its values, so a name in it is never translated and the text follows a switch.

import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, goToLogin } from '../api.js'
import { useAuth } from '../auth.jsx'
import FieldError from '../components/FieldError.jsx'
import FormFields from '../components/FormFields.jsx'
import { SaveIcon } from '../components/Icons.jsx'
import { useLanguage } from '../i18n/language.jsx'
import { mark } from '../i18n/translate.js'
import { statusLabel } from '../userLabels.js'
import NotFoundPage from './NotFoundPage.jsx'

const PASSWORDS_DIFFER = mark('The two passwords do not match.')
// A user id is a positive whole number: /users/abc is not a user page at all.
const USER_ID_PATTERN = /^[1-9][0-9]*$/

export default function UserFormPage() {
  const { id } = useParams()
  if (id === undefined) return <NewUser />
  if (!USER_ID_PATTERN.test(id)) return <NotFoundPage />
  // key: a different user id gives a fresh form.
  return <EditUser key={id} id={id} />
}

// An API error: field messages next to the fields, the message at the top.
// email_taken has no "fields" from the API, so it is also shown next to Email.
function showApiError(err, setError, setFields) {
  setError(err.message)
  const fields = { ...(err.fields ?? {}) }
  if (err.code === 'email_taken') fields.email = err.message
  setFields(fields)
}

function TextField({ id, label, value, onChange, error, type = 'text', autoComplete }) {
  return (
    <div className="form-field">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        type={type}
        value={value}
        autoComplete={autoComplete}
        onChange={(e) => onChange(e.target.value)}
        aria-invalid={Boolean(error)}
      />
      <FieldError message={error} />
    </div>
  )
}

const managerValue = (user) => (user.manager ? String(user.manager.id) : '')

const needsManager = (choices, role) =>
  choices.roles.some((option) => option.name === role && option.needs_manager)

// The role and, only for a role that needs one, the manager. `value` is { role, manager_id },
// both as text; '' = nothing chosen. `target` is the user who is edited: they cannot be their own
// manager, and their saved manager stays a choice even if the list lacks them.
function RoleFields({ choices, value, onChange, fields, target = null }) {
  const { t, tw } = useLanguage()
  let managers = choices.managers.filter((m) => m.id !== target?.id)
  if (target?.manager && !managers.some((m) => m.id === target.manager.id)) {
    managers = [target.manager, ...managers]
  }
  return (
    <>
      <div className="form-field">
        <label htmlFor="role">{t('Role')}</label>
        <select
          id="role"
          value={value.role}
          onChange={(e) => onChange({ role: e.target.value })}
          aria-invalid={Boolean(fields.role)}
        >
          {!target && <option value="">{t('Choose a role')}</option>}
          {choices.roles.map((option) => (
            <option key={option.name} value={option.name}>
              {tw('roles', option.name)}
            </option>
          ))}
        </select>
        <FieldError message={fields.role} />
      </div>
      {needsManager(choices, value.role) && (
        <div className="form-field">
          <label htmlFor="manager_id">{t('Manager')}</label>
          <select
            id="manager_id"
            value={value.manager_id}
            onChange={(e) => onChange({ manager_id: e.target.value })}
            aria-invalid={Boolean(fields.manager_id)}
            aria-describedby={managers.length === 0 ? 'no-managers' : undefined}
          >
            <option value="">{t('Choose a manager')}</option>
            {managers.map((m) => (
              <option key={m.id} value={m.id}>
                {m.full_name}
              </option>
            ))}
          </select>
          {managers.length === 0 && (
            <p id="no-managers" className="field-note">
              {t('There is no active Sales Manager yet. Create one first.')}
            </p>
          )}
          <FieldError message={fields.manager_id} />
        </div>
      )}
    </>
  )
}

// Shown until everything the page needs is loaded.
function NotLoaded({ error }) {
  const { t, tm } = useLanguage()
  return (
    <section>
      <p>
        <Link to="/users">{t('← Back to Users')}</Link>
      </p>
      {error ? <p className="alert alert-error">{tm(error)}</p> : <p className="muted">{t('Loading…')}</p>}
    </section>
  )
}

// ---------------------------------------------------------------------------
// New user

function NewUser() {
  const { t, tm } = useLanguage()
  const navigate = useNavigate()
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    role: '',
    manager_id: '',
    password: '',
    password_confirm: '',
  })
  const [choices, setChoices] = useState(null) // roles and managers
  const [error, setError] = useState(null)
  const [fields, setFields] = useState({})
  const [saving, setSaving] = useState(false)
  const mounted = useRef(true) // false after the form was left

  useEffect(() => {
    mounted.current = true
    let cancelled = false
    api
      .get('/users/form-choices')
      .then((loaded) => {
        if (!cancelled) setChoices(loaded)
      })
      .catch((err) => {
        if (!cancelled) setError(err.message)
      })
    return () => {
      cancelled = true
      mounted.current = false
    }
  }, [])

  if (!choices) return <NotLoaded error={error} />

  const set = (name) => (value) => setForm((f) => ({ ...f, [name]: value }))

  async function handleSubmit(event) {
    event.preventDefault()
    setError(null)
    setFields({})
    if (form.password !== form.password_confirm) {
      setFields({ password_confirm: PASSWORDS_DIFFER })
      return
    }
    setSaving(true)
    try {
      const body = {
        full_name: form.full_name,
        email: form.email,
        password: form.password,
        role: form.role,
      }
      // Never a manager who is no longer on the screen, after another role was chosen.
      if (needsManager(choices, form.role)) {
        body.manager_id = form.manager_id ? Number(form.manager_id) : null
      }
      await api.post('/users', body)
      if (mounted.current) navigate('/users')
    } catch (err) {
      if (!mounted.current) return
      showApiError(err, setError, setFields)
      setSaving(false)
    }
  }

  return (
    <section>
      <p>
        <Link to="/users">{t('← Back to Users')}</Link>
      </p>
      <h1>{t('New user')}</h1>
      {error && <p className="alert alert-error">{tm(error)}</p>}

      <form className="card form-card" onSubmit={handleSubmit} noValidate>
        <FormFields locked={saving}>
          <TextField id="full_name" label={t('Full name')} value={form.full_name}
            onChange={set('full_name')} error={fields.full_name} />
          <TextField id="email" label={t('Email')} type="email" autoComplete="off" value={form.email}
            onChange={set('email')} error={fields.email} />
          <RoleFields choices={choices} value={form} fields={fields}
            onChange={(changed) => setForm((f) => ({ ...f, ...changed }))} />
          <TextField id="password" label={t('Starting password')} type="password"
            autoComplete="new-password" value={form.password} onChange={set('password')}
            error={fields.password} />
          <TextField id="password_confirm" label={t('Starting password again')} type="password"
            autoComplete="new-password" value={form.password_confirm}
            onChange={set('password_confirm')} error={fields.password_confirm} />
          <p className="muted form-hint">{t('At least 8 characters.')}</p>
        </FormFields>
        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={saving}>
            <SaveIcon />
            {saving ? t('Saving…') : t('Create user')}
          </button>
          <Link to="/users" className="btn">
            {t('Cancel')}
          </Link>
        </div>
      </form>
    </section>
  )
}

// ---------------------------------------------------------------------------
// Edit user

// The details form, from the user as last saved.
function detailsFrom(user) {
  return {
    full_name: user.full_name,
    email: user.email,
    role: user.role,
    manager_id: managerValue(user),
  }
}

// The details form after Deactivate or Reactivate, decided for each field: a field the user has not
// changed gets the new saved value, and only a really changed one keeps what was typed. saveDetails
// compares the form with the saved user, so an old role left in the form would look like a change
// and undo what another administrator has saved meanwhile.
function keepTyped(details, before, updated) {
  const old = detailsFrom(before)
  const fresh = detailsFrom(updated)
  return Object.fromEntries(
    Object.keys(fresh).map((name) => [name, details[name] === old[name] ? fresh[name] : details[name]]),
  )
}

function EditUser({ id }) {
  const { user: me, refreshUser } = useAuth()
  const { t, tm, tw } = useLanguage()
  const [target, setTarget] = useState(null) // the user as last saved
  const [choices, setChoices] = useState(null) // roles and managers
  const [details, setDetails] = useState(null) // the details form
  const [passwords, setPasswords] = useState({ new_password: '', new_password_confirm: '' })
  const [error, setError] = useState(null)
  const [notice, setNotice] = useState(null) // { message, values }: English, with its values
  const [detailFields, setDetailFields] = useState({})
  const [passwordFields, setPasswordFields] = useState({})
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    let cancelled = false
    Promise.all([api.get(`/users/${id}`), api.get('/users/form-choices')])
      .then(([u, loadedChoices]) => {
        if (cancelled) return
        setChoices(loadedChoices)
        setDetails(detailsFrom(u))
        setTarget(u)
      })
      .catch((err) => {
        if (!cancelled) setError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [id])

  if (!target) return <NotLoaded error={error} />

  const isSelf = me?.id === target.id

  function startAction() {
    setBusy(true)
    setError(null)
    setNotice(null)
    setDetailFields({})
    setPasswordFields({})
  }

  function saved(updated, message, newDetails) {
    setTarget(updated)
    setDetails(newDetails)
    setNotice({ message })
    setBusy(false)
  }

  async function saveDetails(event) {
    event.preventDefault()
    startAction()
    const body = { full_name: details.full_name, email: details.email }
    // Your own role is never sent (FR-012). Role and manager only when changed, so saving a name
    // does not undo what another administrator has changed meanwhile.
    if (!isSelf) {
      if (details.role !== target.role) body.role = details.role
      if (needsManager(choices, details.role) && details.manager_id !== managerValue(target)) {
        body.manager_id = details.manager_id ? Number(details.manager_id) : null
      }
    }
    try {
      const updated = await api.patch(`/users/${target.id}`, body)
      if (isSelf && updated.email !== target.email) {
        // Changing your own email ends your own login (FR-025, US5-13).
        goToLogin(mark('Your email was changed. Please log in with the new email.'))
        return
      }
      saved(updated, mark('Changes saved.'), detailsFrom(updated))
      if (isSelf) refreshUser().catch(() => {}) // show the new name in the header
    } catch (err) {
      showApiError(err, setError, setDetailFields)
      setBusy(false)
    }
  }

  async function setActive(isActive) {
    if (
      !isActive &&
      !window.confirm(
        t('Deactivate {name}? They will be logged out and cannot log in until reactivated.', {
          name: target.full_name,
        }),
      )
    ) {
      return
    }
    startAction()
    try {
      const updated = await api.patch(`/users/${target.id}`, { is_active: isActive })
      const message = isActive ? mark('User reactivated.') : mark('User deactivated.')
      // `details` is still what the form shows: its fields are locked while this runs.
      saved(updated, message, keepTyped(details, target, updated))
    } catch (err) {
      setError(err.message) // e.g. last_admin, manager_has_team
      setBusy(false)
    }
  }

  async function savePassword(event) {
    event.preventDefault()
    startAction()
    if (passwords.new_password !== passwords.new_password_confirm) {
      setPasswordFields({ new_password_confirm: PASSWORDS_DIFFER })
      setBusy(false)
      return
    }
    try {
      await api.put(`/users/${target.id}/password`, { new_password: passwords.new_password })
      setPasswords({ new_password: '', new_password_confirm: '' })
      if (isSelf) {
        // Setting your own password here ends your own login (FR-025, US5-13).
        goToLogin(mark('Your password was changed. Please log in with the new password.'))
        return
      }
      setNotice({
        message: mark('Password set. {name} has been logged out and must log in with the new password.'),
        values: { name: target.full_name },
      })
      setBusy(false)
    } catch (err) {
      showApiError(err, setError, setPasswordFields)
      setBusy(false)
    }
  }

  // One whole sentence, divided where the status stands, so the status can be bold in both languages.
  const [beforeStatus, afterStatus] = t('This user is {status}.', { status: '\n' }).split('\n')

  return (
    <section>
      <p>
        <Link to="/users">{t('← Back to Users')}</Link>
      </p>
      <h1>{target.full_name}</h1>
      <p className="muted">
        {tw('roles', target.role)} ·{' '}
        <span className={target.is_active ? 'badge badge-active' : 'badge badge-inactive'}>
          {t(statusLabel(target.is_active))}
        </span>
      </p>

      {error && <p className="alert alert-error">{tm(error)}</p>}
      {notice && <p className="alert alert-success">{t(notice.message, notice.values)}</p>}

      <form className="card form-card" onSubmit={saveDetails} noValidate>
        <h2>{t('Details')}</h2>
        <FormFields locked={busy}>
          <TextField id="full_name" label={t('Full name')} value={details.full_name}
            onChange={(v) => setDetails((d) => ({ ...d, full_name: v }))}
            error={detailFields.full_name} />
          <TextField id="email" label={t('Email')} type="email" autoComplete="off" value={details.email}
            onChange={(v) => setDetails((d) => ({ ...d, email: v }))} error={detailFields.email} />
          {isSelf ? (
            <div className="form-field">
              <span className="form-label">{t('Role')}</span>
              <p className="form-static">
                {tw('roles', target.role)} <span className="muted">{t('(you cannot change your own role)')}</span>
              </p>
            </div>
          ) : (
            <RoleFields choices={choices} value={details} fields={detailFields} target={target}
              onChange={(changed) => setDetails((d) => ({ ...d, ...changed }))} />
          )}
          {isSelf && (
            <p className="muted form-hint">{t('Changing your email logs you out.')}</p>
          )}
        </FormFields>
        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={busy}>
            <SaveIcon />
            {t('Save changes')}
          </button>
        </div>
      </form>

      <form className="card form-card" onSubmit={savePassword} noValidate>
        <h2>{t('Set a new password')}</h2>
        <p className="muted form-hint">
          {isSelf ? t('This logs you out.') : t('This logs the user out everywhere.')}
        </p>
        <FormFields locked={busy}>
          <TextField id="new_password" label={t('New password')} type="password"
            autoComplete="new-password" value={passwords.new_password}
            onChange={(v) => setPasswords((p) => ({ ...p, new_password: v }))}
            error={passwordFields.new_password} />
          <TextField id="new_password_confirm" label={t('New password again')} type="password"
            autoComplete="new-password" value={passwords.new_password_confirm}
            onChange={(v) => setPasswords((p) => ({ ...p, new_password_confirm: v }))}
            error={passwordFields.new_password_confirm} />
        </FormFields>
        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={busy}>
            <SaveIcon />
            {t('Set password')}
          </button>
        </div>
      </form>

      <div className="card form-card">
        <h2>{t('Status')}</h2>
        <p>
          {beforeStatus}
          <strong>{t(statusLabel(target.is_active))}</strong>
          {afterStatus}
        </p>
        {target.is_active && isSelf && (
          <p className="muted">{t('You cannot deactivate your own account.')}</p>
        )}
        {target.is_active && !isSelf && (
          <button type="button" className="btn btn-danger" disabled={busy}
            onClick={() => setActive(false)}>
            {t('Deactivate')}
          </button>
        )}
        {!target.is_active && (
          <button type="button" className="btn btn-primary" disabled={busy}
            onClick={() => setActive(true)}>
            {t('Reactivate')}
          </button>
        )}
      </div>
    </section>
  )
}
