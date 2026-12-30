// "My Password": any logged-in user changes their own password (US6, FR-016).
// - The current password is checked by the API; a wrong one is shown next to its field.
// - The new password is typed twice and compared here; the API receives it once.
// - The user stays logged in afterwards (the API does not end any login).
// - 005 (US8-5, FR-039): the fields are locked while a save runs, and the focus goes back to the field it
//   was in (FormFields.jsx).

import { useState } from 'react'
import FieldError from '../components/FieldError.jsx'
import FormFields from '../components/FormFields.jsx'
import { SaveIcon } from '../components/Icons.jsx'
import { api } from '../api.js'
import { useLanguage } from '../i18n/language.jsx'
import { mark } from '../i18n/translate.js'

const PASSWORDS_DIFFER = mark('The two passwords do not match.')
const EMPTY_FORM = { current_password: '', new_password: '', new_password_confirm: '' }

function PasswordField({ id, label, value, onChange, error, autoComplete }) {
  return (
    <div className="form-field">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        type="password"
        value={value}
        autoComplete={autoComplete}
        onChange={(e) => onChange(e.target.value)}
        aria-invalid={Boolean(error)}
      />
      <FieldError message={error} />
    </div>
  )
}

export default function MyPasswordPage() {
  const { t, tm } = useLanguage()
  const [form, setForm] = useState(EMPTY_FORM)
  const [error, setError] = useState(null)
  const [notice, setNotice] = useState(null)
  const [fields, setFields] = useState({})
  const [saving, setSaving] = useState(false)

  const set = (name) => (value) => setForm((f) => ({ ...f, [name]: value }))

  async function handleSubmit(event) {
    event.preventDefault()
    setError(null)
    setNotice(null)
    setFields({})
    if (form.new_password !== form.new_password_confirm) {
      setFields({ new_password_confirm: PASSWORDS_DIFFER })
      return
    }
    setSaving(true)
    try {
      await api.put('/me/password', {
        current_password: form.current_password,
        new_password: form.new_password,
      })
      setForm(EMPTY_FORM)
      setNotice(mark('Your password was changed. Use the new password the next time you log in.'))
    } catch (err) {
      setError(err.message)
      setFields(err.fields ?? {})
    } finally {
      setSaving(false)
    }
  }

  return (
    <section>
      <h1>{t('My Password')}</h1>
      {error && <p className="alert alert-error">{tm(error)}</p>}
      {notice && <p className="alert alert-success">{tm(notice)}</p>}

      <form className="card form-card" onSubmit={handleSubmit} noValidate>
        <FormFields locked={saving}>
          <PasswordField id="current_password" label={t('Current password')}
            autoComplete="current-password" value={form.current_password}
            onChange={set('current_password')} error={fields.current_password} />
          <PasswordField id="new_password" label={t('New password')} autoComplete="new-password"
            value={form.new_password} onChange={set('new_password')} error={fields.new_password} />
          <PasswordField id="new_password_confirm" label={t('New password again')}
            autoComplete="new-password" value={form.new_password_confirm}
            onChange={set('new_password_confirm')} error={fields.new_password_confirm} />
          <p className="muted form-hint">{t('At least 8 characters. You stay logged in.')}</p>
        </FormFields>
        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={saving}>
            <SaveIcon />
            {saving ? t('Saving…') : t('Change password')}
          </button>
        </div>
      </form>
    </section>
  )
}
