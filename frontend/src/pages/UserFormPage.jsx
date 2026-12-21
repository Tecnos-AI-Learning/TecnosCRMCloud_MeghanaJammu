// Create a user (/users/new) or edit one (/users/:id) (US5-2 to US5-10, US5-13).
// - Passwords are typed twice and compared here; the API receives them once (FR-010).
// - On your own account there is no way to deactivate yourself or change your own type (FR-012).
// - After administrators change their own password or email here, their login has ended
//   (FR-025), so the page clears the token and goes to the login page.
// - Field problems are shown next to their field; any other error message at the top.

import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, goToLogin } from '../api.js'
import { useAuth } from '../auth.jsx'
import FieldError from '../components/FieldError.jsx'
import { statusLabel, USER_TYPE_OPTIONS, userTypeLabel } from '../userLabels.js'
import NotFoundPage from './NotFoundPage.jsx'

const PASSWORDS_DIFFER = 'The two passwords do not match.'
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

function UserTypeField({ value, onChange, error }) {
  return (
    <div className="form-field">
      <label htmlFor="user_type">User type</label>
      <select
        id="user_type"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        aria-invalid={Boolean(error)}
      >
        {USER_TYPE_OPTIONS.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
      <FieldError message={error} />
    </div>
  )
}

// ---------------------------------------------------------------------------
// New user

function NewUser() {
  const navigate = useNavigate()
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    user_type: 'standard',
    password: '',
    password_confirm: '',
  })
  const [error, setError] = useState(null)
  const [fields, setFields] = useState({})
  const [saving, setSaving] = useState(false)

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
      await api.post('/users', {
        full_name: form.full_name,
        email: form.email,
        password: form.password,
        user_type: form.user_type,
      })
      navigate('/users')
    } catch (err) {
      showApiError(err, setError, setFields)
      setSaving(false)
    }
  }

  return (
    <section>
      <p>
        <Link to="/users">← Back to Users</Link>
      </p>
      <h1>New user</h1>
      {error && <p className="alert alert-error">{error}</p>}

      <form className="card form-card" onSubmit={handleSubmit} noValidate>
        <TextField id="full_name" label="Full name" value={form.full_name}
          onChange={set('full_name')} error={fields.full_name} />
        <TextField id="email" label="Email" type="email" autoComplete="off" value={form.email}
          onChange={set('email')} error={fields.email} />
        <UserTypeField value={form.user_type} onChange={set('user_type')} error={fields.user_type} />
        <TextField id="password" label="Starting password" type="password"
          autoComplete="new-password" value={form.password} onChange={set('password')}
          error={fields.password} />
        <TextField id="password_confirm" label="Starting password again" type="password"
          autoComplete="new-password" value={form.password_confirm}
          onChange={set('password_confirm')} error={fields.password_confirm} />
        <p className="muted form-hint">At least 8 characters.</p>
        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={saving}>
            {saving ? 'Saving…' : 'Create user'}
          </button>
          <Link to="/users" className="btn">
            Cancel
          </Link>
        </div>
      </form>
    </section>
  )
}

// ---------------------------------------------------------------------------
// Edit user

function EditUser({ id }) {
  const { user: me, refreshUser } = useAuth()
  const [target, setTarget] = useState(null) // the user as last saved
  const [details, setDetails] = useState(null) // the details form
  const [passwords, setPasswords] = useState({ new_password: '', new_password_confirm: '' })
  const [error, setError] = useState(null)
  const [notice, setNotice] = useState(null)
  const [detailFields, setDetailFields] = useState({})
  const [passwordFields, setPasswordFields] = useState({})
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    let cancelled = false
    api
      .get(`/users/${id}`)
      .then((u) => {
        if (cancelled) return
        setTarget(u)
        setDetails({ full_name: u.full_name, email: u.email, user_type: u.user_type })
      })
      .catch((err) => {
        if (!cancelled) setError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [id])

  if (!target) {
    return (
      <section>
        <p>
          <Link to="/users">← Back to Users</Link>
        </p>
        {error ? <p className="alert alert-error">{error}</p> : <p className="muted">Loading…</p>}
      </section>
    )
  }

  const isSelf = me?.id === target.id

  function startAction() {
    setBusy(true)
    setError(null)
    setNotice(null)
    setDetailFields({})
    setPasswordFields({})
  }

  function saved(updated, message) {
    setTarget(updated)
    setDetails({ full_name: updated.full_name, email: updated.email, user_type: updated.user_type })
    setNotice(message)
    setBusy(false)
  }

  async function saveDetails(event) {
    event.preventDefault()
    startAction()
    const body = { full_name: details.full_name, email: details.email }
    // Your own type is never sent, so you cannot change yourself to Standard User.
    if (!isSelf) body.user_type = details.user_type
    try {
      const updated = await api.patch(`/users/${target.id}`, body)
      if (isSelf && updated.email !== target.email) {
        // Changing your own email ends your own login (FR-025, US5-13).
        goToLogin('Your email was changed. Please log in with the new email.')
        return
      }
      saved(updated, 'Changes saved.')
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
        `Deactivate ${target.full_name}? They will be logged out and cannot log in until reactivated.`,
      )
    ) {
      return
    }
    startAction()
    try {
      const updated = await api.patch(`/users/${target.id}`, { is_active: isActive })
      saved(updated, isActive ? 'User reactivated.' : 'User deactivated.')
    } catch (err) {
      setError(err.message) // e.g. last_admin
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
        goToLogin('Your password was changed. Please log in with the new password.')
        return
      }
      setNotice(`Password set. ${target.full_name} has been logged out and must log in with the new password.`)
      setBusy(false)
    } catch (err) {
      showApiError(err, setError, setPasswordFields)
      setBusy(false)
    }
  }

  return (
    <section>
      <p>
        <Link to="/users">← Back to Users</Link>
      </p>
      <h1>{target.full_name}</h1>
      <p className="muted">
        {userTypeLabel(target.user_type)} ·{' '}
        <span className={target.is_active ? 'badge badge-active' : 'badge badge-inactive'}>
          {statusLabel(target.is_active)}
        </span>
      </p>

      {error && <p className="alert alert-error">{error}</p>}
      {notice && <p className="alert alert-success">{notice}</p>}

      <form className="card form-card" onSubmit={saveDetails} noValidate>
        <h2>Details</h2>
        <TextField id="full_name" label="Full name" value={details.full_name}
          onChange={(v) => setDetails((d) => ({ ...d, full_name: v }))}
          error={detailFields.full_name} />
        <TextField id="email" label="Email" type="email" autoComplete="off" value={details.email}
          onChange={(v) => setDetails((d) => ({ ...d, email: v }))} error={detailFields.email} />
        {isSelf ? (
          <div className="form-field">
            <span className="form-label">User type</span>
            <p className="form-static">
              {userTypeLabel(target.user_type)}{' '}
              <span className="muted">(you cannot change your own user type)</span>
            </p>
          </div>
        ) : (
          <UserTypeField value={details.user_type}
            onChange={(v) => setDetails((d) => ({ ...d, user_type: v }))}
            error={detailFields.user_type} />
        )}
        {isSelf && (
          <p className="muted form-hint">
            If you change your own email, you will be logged out and must log in with the new one.
          </p>
        )}
        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={busy}>
            Save changes
          </button>
        </div>
      </form>

      <form className="card form-card" onSubmit={savePassword} noValidate>
        <h2>Set a new password</h2>
        <p className="muted form-hint">
          {isSelf
            ? 'You will be logged out and must log in with the new password.'
            : 'The user will be logged out everywhere and must log in with the new password.'}
        </p>
        <TextField id="new_password" label="New password" type="password"
          autoComplete="new-password" value={passwords.new_password}
          onChange={(v) => setPasswords((p) => ({ ...p, new_password: v }))}
          error={passwordFields.new_password} />
        <TextField id="new_password_confirm" label="New password again" type="password"
          autoComplete="new-password" value={passwords.new_password_confirm}
          onChange={(v) => setPasswords((p) => ({ ...p, new_password_confirm: v }))}
          error={passwordFields.new_password_confirm} />
        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={busy}>
            Set password
          </button>
        </div>
      </form>

      <div className="card form-card">
        <h2>Status</h2>
        <p>
          This user is <strong>{statusLabel(target.is_active)}</strong>.
        </p>
        {target.is_active && isSelf && (
          <p className="muted">You cannot deactivate your own account.</p>
        )}
        {target.is_active && !isSelf && (
          <button type="button" className="btn btn-danger" disabled={busy}
            onClick={() => setActive(false)}>
            Deactivate
          </button>
        )}
        {!target.is_active && (
          <button type="button" className="btn btn-primary" disabled={busy}
            onClick={() => setActive(true)}>
            Reactivate
          </button>
        )}
      </div>
    </section>
  )
}
