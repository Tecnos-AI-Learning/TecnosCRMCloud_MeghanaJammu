// Create a Lead (/leads/new) or edit one (/leads/:id/edit) (004 US1-1..US1-8, US1-12, US3-8,
// US6-2; FR-001..FR-005, FR-019, FR-029; research.md §2, §3, §11). Phase 2 (T027).
// - Create: no stage choice (a new Lead always starts in New, FR-001). Source: a drop-down of
//   the fixed sources (GET /api/choices/lead-lists) or nothing.
// - Before sending, the form checks last name, company and "email or phone" together and shows
//   every problem next to its field ("Enter an email or a phone number." next to both email
//   and phone), with "Some fields are not valid." at the top. Nothing is sent then. The server
//   checks all of it again.
// - Edit of an open Lead: a stage drop-down with the open stages only, and the owner
//   (OwnerSelect, an inactive owner shown as "(inactive)"). The request always sends
//   opened_stage (the stage shown when the form was opened) and the text fields; stage and
//   owner_id ONLY when the user changed them (field by field "last save wins", research.md §3).
// - Edit of a Not a fit Lead: the stage as text. Until phase 3 (T039) there are no reason or
//   note fields (2026-12-24, research.md §11): the other fields and the owner only.
// - A converted Lead's edit address: "This Lead has been converted and can no longer be
//   changed." with a link to the Lead's page, and no form (spec Edge Cases).
// - After a refused save the message is shown at the top and everything typed is kept; the
//   form never reloads by itself: 409 lead_converted, lead_not_a_fit or
//   lead_reopened_by_someone_else adds a link to the Lead's page, 404 (deleted by someone else)
//   a link to the Leads list (US3-8, FR-019).
// - After a save: the Lead's page. Cancel goes back without saving (US1-12).

import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api.js'
import FieldError from '../components/FieldError.jsx'
import OwnerSelect from '../components/OwnerSelect.jsx'
import RecordNotFound from '../components/RecordNotFound.jsx'
import { contactFullName } from '../contactName.js'
import { loadLeadLists } from '../leadChoices.js'

const ID_PATTERN = /^[1-9][0-9]*$/
const CONVERTED_MESSAGE = 'This Lead has been converted and can no longer be changed.'
const FIELDS_NOT_VALID = 'Some fields are not valid.'
const LAST_NAME_REQUIRED = 'Last name is required.'
const COMPANY_REQUIRED = 'Company is required.'
const EMAIL_OR_PHONE = 'Enter an email or a phone number.'
// Codes of a save refused because the Lead's state changed since the form was opened (FR-019).
const STATE_CONFLICTS = new Set(['lead_converted', 'lead_not_a_fit', 'lead_reopened_by_someone_else'])

// The text fields, in the order of the form.
const TEXT_FIELDS = ['first_name', 'last_name', 'company', 'job_title', 'email', 'phone',
  'description']

function NotFound() {
  return <RecordNotFound backTo="/leads" backLabel="Leads" />
}

export default function LeadFormPage() {
  const { id } = useParams()
  if (id === undefined) return <LeadForm key="new" />
  if (!ID_PATTERN.test(id)) return <NotFound />
  // key: a different id gives a fresh form.
  return <LeadForm key={id} id={id} />
}

// The text fields and the source, from the loaded Lead (edit) or empty (create).
function formFrom(lead) {
  const form = { source: lead?.source ?? '' }
  for (const name of TEXT_FIELDS) form[name] = lead?.[name] ?? ''
  return form
}

// The checks made before sending (research.md §2): all problems together.
function checkBeforeSending(form) {
  const problems = {}
  if (!form.last_name.trim()) problems.last_name = LAST_NAME_REQUIRED
  if (!form.company.trim()) problems.company = COMPANY_REQUIRED
  if (!form.email.trim() && !form.phone.trim()) {
    problems.email = EMAIL_OR_PHONE
    problems.phone = EMAIL_OR_PHONE
  }
  return problems
}

function LeadForm({ id }) {
  const isEdit = id !== undefined
  const navigate = useNavigate()

  const [lead, setLead] = useState(null) // edit: the Lead as loaded
  const [form, setForm] = useState(null)
  const [sources, setSources] = useState([])
  const [openStages, setOpenStages] = useState([])
  const [stage, setStage] = useState('')
  const [ownerId, setOwnerId] = useState('')
  const [ownerChanged, setOwnerChanged] = useState(false)
  const [notFound, setNotFound] = useState(false)
  const [error, setError] = useState(null) // the message at the top
  const [linkAfterError, setLinkAfterError] = useState(null) // { to, label } or null
  const [fields, setFields] = useState({})
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    let cancelled = false
    const loads = [loadLeadLists()]
    if (isEdit) loads.push(api.get(`/leads/${id}`))
    Promise.all(loads)
      .then(([lists, loaded]) => {
        if (cancelled) return
        setSources(lists.sources)
        setOpenStages(lists.stages.filter((s) => s.is_open).map((s) => s.name))
        if (isEdit) {
          setLead(loaded)
          setStage(loaded.stage)
          setOwnerId(String(loaded.owner.id))
        }
        setForm(formFrom(loaded))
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

  const backTo = isEdit ? `/leads/${id}` : '/leads'
  const backLabel = isEdit ? 'Back to the Lead' : 'Back to Leads'

  if (notFound) return <NotFound />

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

  // A converted Lead cannot be changed: the message and a link, no form (spec Edge Cases).
  if (isEdit && lead.stage === 'Converted') {
    return (
      <section>
        <p>
          <Link to={backTo}>← {backLabel}</Link>
        </p>
        <h1>Edit {contactFullName(lead)}</h1>
        <p className="alert alert-error" role="alert">
          {CONVERTED_MESSAGE} <Link to={`/leads/${id}`}>Open the Lead</Link>
        </p>
      </section>
    )
  }

  const set = (name) => (value) => setForm((f) => ({ ...f, [name]: value }))
  const isOpen = !isEdit || lead.is_open
  // The saved source stays a choice even if the list lacks it.
  const sourceOptions =
    form.source && !sources.includes(form.source) ? [form.source, ...sources] : sources

  function buildBody() {
    if (!isEdit) return { ...form }
    const body = { opened_stage: lead.stage, ...form }
    if (isOpen && stage !== lead.stage) body.stage = stage
    if (ownerChanged) body.owner_id = Number(ownerId)
    return body
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError(null)
    setLinkAfterError(null)
    const problems = checkBeforeSending(form)
    setFields(problems)
    if (Object.keys(problems).length > 0) {
      setError(FIELDS_NOT_VALID)
      return
    }
    setSaving(true)
    try {
      const saved = isEdit
        ? await api.patch(`/leads/${id}`, buildBody())
        : await api.post('/leads', buildBody())
      navigate(`/leads/${saved.id}`)
    } catch (err) {
      // Everything typed is kept; the form does not reload.
      setError(err.message)
      setFields(err.fields ?? {})
      if (isEdit && err.status === 409 && STATE_CONFLICTS.has(err.code)) {
        setLinkAfterError({ to: `/leads/${id}`, label: 'Open the Lead' })
      } else if (isEdit && err.status === 404) {
        setLinkAfterError({ to: '/leads', label: 'Go to Leads' })
      }
      setSaving(false)
    }
  }

  function textField(name, label, { type = 'text', ...rest } = {}) {
    return (
      <div className="form-field">
        <label htmlFor={name}>{label}</label>
        <input id={name} type={type} value={form[name]}
          onChange={(e) => set(name)(e.target.value)} aria-invalid={Boolean(fields[name])}
          {...rest} />
        <FieldError message={fields[name]} />
      </div>
    )
  }

  return (
    <section>
      <p>
        <Link to={backTo}>← {backLabel}</Link>
      </p>
      <h1>{isEdit ? `Edit ${contactFullName(lead)}` : 'New Lead'}</h1>
      {error && (
        <div className="alert alert-error" role="alert">
          {error}
          {linkAfterError && (
            <>
              {' '}
              <Link to={linkAfterError.to}>{linkAfterError.label}</Link>
            </>
          )}
        </div>
      )}

      <form className="card form-card" onSubmit={handleSubmit} noValidate>
        {textField('first_name', 'First name', { autoComplete: 'off' })}
        {textField('last_name', 'Last name', { autoComplete: 'off' })}
        {textField('company', 'Company', { autoComplete: 'off' })}
        {textField('job_title', 'Job title', { autoComplete: 'off' })}
        {textField('email', 'Email', { type: 'email', autoComplete: 'off' })}
        {textField('phone', 'Phone', { type: 'tel', autoComplete: 'off' })}

        <div className="form-field">
          <label htmlFor="source">Source</label>
          <select id="source" value={form.source} onChange={(e) => set('source')(e.target.value)}
            aria-invalid={Boolean(fields.source)}>
            <option value="">No source</option>
            {sourceOptions.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <FieldError message={fields.source} />
        </div>

        {isEdit && (isOpen ? (
          <div className="form-field">
            <label htmlFor="stage">Stage</label>
            <select id="stage" value={stage} onChange={(e) => setStage(e.target.value)}
              aria-invalid={Boolean(fields.stage)}>
              {openStages.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            <FieldError message={fields.stage} />
          </div>
        ) : (
          // A Not a fit Lead: the stage as text; it changes only by reopening (FR-005).
          <div className="form-field">
            <span className="form-label">Stage</span>
            <p className="form-static">{lead.stage}</p>
          </div>
        ))}

        <div className="form-field">
          <label htmlFor="description">Description</label>
          <textarea id="description" rows={4} value={form.description}
            onChange={(e) => set('description')(e.target.value)}
            aria-invalid={Boolean(fields.description)} />
          <FieldError message={fields.description} />
        </div>

        {isEdit && (
          <OwnerSelect
            currentOwner={lead.owner}
            value={ownerId}
            onChange={(value, changed) => {
              setOwnerId(value)
              setOwnerChanged(changed)
            }}
            error={fields.owner_id}
          />
        )}

        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={saving}>
            {saving ? 'Saving…' : isEdit ? 'Save changes' : 'Create Lead'}
          </button>
          <Link to={backTo} className="btn">
            Cancel
          </Link>
        </div>
      </form>
    </section>
  )
}
