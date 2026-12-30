// Create a Lead (/leads/new) or edit one (/leads/:id/edit) (004 US1-1..US1-8, US1-12, US3-8,
// US6-2; FR-001..FR-005, FR-019, FR-029; research.md §2, §3, §11). Phase 2 (T027); the Not a
// fit variant in phase 3 (T039: US3-4, US3-6, US3-8).
// - Create: no stage choice (a new Lead always starts in New, FR-001). Source: a drop-down of
//   the fixed sources (GET /api/choices/lead-lists) or nothing.
// - Before sending, the form checks last name, company and "email or phone" together and shows
//   every problem next to its field ("Enter an email or a phone number." next to both email
//   and phone), with "Some fields are not valid." at the top. Nothing is sent then. The server
//   checks all of it again.
// - Edit of an open Lead: a stage drop-down with the open stages only, and the owner
//   (OwnerSelect: a drop-down, or text for a user who may not change it; 005 US4). The request
//   always sends opened_stage (the stage shown when the form was opened) and the text fields;
//   stage and owner_id ONLY when the user changed them (field by field "last save wins",
//   research.md §3).
// - Edit of a Not a fit Lead (US3-4): the stage as text (it changes only by reopening, FR-005),
//   plus a reason drop-down (the Not a fit reasons from GET /api/choices/lead-lists) and a
//   note, as the lost reason and note of OpportunityFormPage.jsx. Both are always sent for a
//   Not a fit Lead (never for an open one) and checked by the server with the Mark as Not a
//   fit rules on the values after the edit ("Choose a reason.", "Write a note to explain the
//   reason."), shown next to their fields.
// - A converted Lead's edit address: "This Lead has been converted and can no longer be
//   changed." with a link to the Lead's page, and no form (spec Edge Cases).
// - After a refused save the message is shown at the top and everything typed is kept; the
//   form never reloads by itself: 409 lead_converted, lead_not_a_fit or
//   lead_reopened_by_someone_else adds a link to the Lead's page, 404 (deleted by someone else)
//   a link to the Leads list (US3-8, FR-019).
// - After a save: the Lead's page. Cancel goes back without saving (US1-12).
// - Phase 5 (T065; US5, FR-026, FR-027; research.md §8, §12): on create only, a 409
//   possible_duplicate shows the duplicate warning (DuplicateWarning.jsx) above the buttons
//   instead of a message at the top. Changing the first name, last name, company or email
//   removes it; "Save anyway" sends the form as it is now with save_anyway true (after the same
//   checks before sending). "Save anyway" refused: 422 (or a problem found before sending) ->
//   the warning goes, field errors shown, focus on the first one; anything else -> the
//   message at the top, the warning stays and gets the focus back. Both buttons disabled while
//   a save runs.
// - 005 (US5-5, US5-7, FR-028): without the right NoPermission and no form. New: user.allowed.create,
//   asked before the form is mounted, so the form loads nothing. Edit: allowed.edit of the
//   Lead as loaded (a hidden one is not found first), before its state: the message about a
//   converted Lead is only for a user with the right. A 403 of the save keeps the form.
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
import { loadLeadLists } from '../leadChoices.js'

const ID_PATTERN = /^[1-9][0-9]*$/
const CONVERTED_MESSAGE = mark('This Lead has been converted and can no longer be changed.')
const FIELDS_NOT_VALID = mark('Some fields are not valid.')
const LAST_NAME_REQUIRED = mark('Last name is required.')
const COMPANY_REQUIRED = mark('Company is required.')
const EMAIL_OR_PHONE = mark('Enter an email or a phone number.')
// Codes of a save refused because the Lead's state changed since the form was opened (FR-019).
const STATE_CONFLICTS = new Set(['lead_converted', 'lead_not_a_fit', 'lead_reopened_by_someone_else'])

// The text fields, in the order of the form.
const TEXT_FIELDS = ['first_name', 'last_name', 'company', 'job_title', 'email', 'phone',
  'description']
// The order of the create form's fields (each field's id is its name), for the focus after
// a refused "Save anyway".
const FIELD_ORDER = ['first_name', 'last_name', 'company', 'job_title', 'email', 'phone',
  'source', 'description']

function NotFound() {
  return <RecordNotFound backTo="/leads" backLabel="Leads" />
}

export default function LeadFormPage() {
  const { id } = useParams()
  const { user } = useAuth()
  if (id === undefined) {
    if (!user?.allowed?.create?.lead) return <NoPermission backTo="/leads" backLabel="Leads" />
    return <LeadForm key="new" />
  }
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
  const { t, tm, tw, personName } = useLanguage()

  const [lead, setLead] = useState(null) // edit: the Lead as loaded
  const [form, setForm] = useState(null)
  const [sources, setSources] = useState([])
  const [openStages, setOpenStages] = useState([])
  const [reasons, setReasons] = useState([]) // the Not a fit reasons
  const [reason, setReason] = useState('') // a Not a fit Lead only
  const [note, setNote] = useState('')
  const [stage, setStage] = useState('')
  const [ownerId, setOwnerId] = useState('')
  const [ownerChanged, setOwnerChanged] = useState(false)
  const [notFound, setNotFound] = useState(false)
  const [error, setError] = useState(null) // the message at the top
  const [linkAfterError, setLinkAfterError] = useState(null) // { to, label } or null
  const [fields, setFields] = useState({})
  const [saving, setSaving] = useState(false)
  const mounted = useRef(true) // false after the form was left
  // Phase 5 duplicate warning (create only): first name, last name, company and email are
  // compared.
  const currentKey = comparedKey([
    form?.first_name ?? '',
    form?.last_name ?? '',
    form?.company ?? '',
    form?.email ?? '',
  ])
  const duplicate = useDuplicateWarning(currentKey)

  useEffect(() => {
    mounted.current = true
    let cancelled = false
    const loads = [loadLeadLists()]
    if (isEdit) loads.push(api.get(`/leads/${id}`))
    Promise.all(loads)
      .then(([lists, loaded]) => {
        if (cancelled) return
        setSources(lists.sources)
        setOpenStages(lists.stages.filter((s) => s.is_open).map((s) => s.name))
        setReasons(lists.not_a_fit_reasons)
        if (isEdit) {
          setLead(loaded)
          setStage(loaded.stage)
          setOwnerId(String(loaded.owner.id))
          setReason(loaded.not_a_fit_reason ?? '')
          setNote(loaded.not_a_fit_note ?? '')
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
      mounted.current = false
    }
  }, [id, isEdit])

  const backTo = isEdit ? `/leads/${id}` : '/leads'
  const backLabel = isEdit ? t('← Back to the Lead') : t('← Back to Leads')

  if (notFound) return <NotFound />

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

  // The right on the Lead as loaded, before its state; never asked again while the form is open.
  if (isEdit && !lead.allowed?.edit) {
    return <NoPermission backTo={`/leads/${id}`} backLabel="the Lead" />
  }

  // A converted Lead cannot be changed: the message and a link, no form (spec Edge Cases).
  if (isEdit && lead.stage === 'Converted') {
    return (
      <section>
        <p>
          <Link to={backTo}>{backLabel}</Link>
        </p>
        <h1>{t('Edit {name}', { name: personName(lead) })}</h1>
        <p className="alert alert-error" role="alert">
          {tm(CONVERTED_MESSAGE)} <Link to={`/leads/${id}`}>{t('Open the Lead')}</Link>
        </p>
      </section>
    )
  }

  const set = (name) => (value) => setForm((f) => ({ ...f, [name]: value }))
  const isOpen = !isEdit || lead.is_open
  const isNotAFit = isEdit && lead.stage === 'Not a fit'
  // The saved source stays a choice even if the list lacks it.
  const sourceOptions =
    form.source && !sources.includes(form.source) ? [form.source, ...sources] : sources
  // The saved reason stays a choice even if the list lacks it.
  const reasonOptions = reason && !reasons.includes(reason) ? [reason, ...reasons] : reasons

  function buildBody() {
    if (!isEdit) return { ...form }
    const body = { opened_stage: lead.stage, ...form }
    if (isOpen && stage !== lead.stage) body.stage = stage
    if (ownerChanged) body.owner_id = Number(ownerId)
    if (isNotAFit) {
      // Both always sent for a Not a fit Lead (never for an open one).
      body.not_a_fit_reason = reason || null
      body.not_a_fit_note = note
    }
    return body
  }

  // saveAnyway: the warning's "Save anyway" (create only): what the form shows now, with
  // save_anyway true, after the same checks before sending. The form's own save button
  // always checks again.
  async function save(saveAnyway) {
    setError(null)
    setLinkAfterError(null)
    const problems = checkBeforeSending(form)
    setFields(problems)
    if (Object.keys(problems).length > 0) {
      setError(FIELDS_NOT_VALID)
      duplicate.clear()
      if (saveAnyway) duplicate.focusFirstError(FIELD_ORDER, problems)
      return
    }
    setSaving(true)
    const sentKey = currentKey
    const body = buildBody()
    if (saveAnyway) body.save_anyway = true
    try {
      const saved = isEdit
        ? await api.patch(`/leads/${id}`, body)
        : await api.post('/leads', body)
      if (mounted.current) navigate(`/leads/${saved.id}`)
    } catch (err) {
      if (!mounted.current) return
      setSaving(false)
      // The warning only, never a second time as a message at the top.
      if (!isEdit && err.code === 'possible_duplicate') {
        setFields({})
        duplicate.show(err, sentKey)
        return
      }
      // Everything typed is kept; the form does not reload.
      setError(err.message)
      setFields(err.fields ?? {})
      if (isEdit && err.status === 409 && STATE_CONFLICTS.has(err.code)) {
        setLinkAfterError({ to: `/leads/${id}`, label: mark('Open the Lead') })
      } else if (isEdit && err.status === 404) {
        setLinkAfterError({ to: '/leads', label: mark('Go to Leads') })
      }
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
        <Link to={backTo}>{backLabel}</Link>
      </p>
      <h1>{isEdit ? t('Edit {name}', { name: personName(lead) }) : t('New Lead')}</h1>
      {error && (
        <div className="alert alert-error" role="alert">
          {tm(error)}
          {linkAfterError && (
            <>
              {' '}
              <Link to={linkAfterError.to}>{t(linkAfterError.label)}</Link>
            </>
          )}
        </div>
      )}

      <form className="card form-card" onSubmit={handleSubmit} noValidate>
        <FormFields locked={saving}>
          {textField('first_name', t('First name'), { autoComplete: 'off' })}
          {textField('last_name', t('Last name'), { autoComplete: 'off' })}
          {textField('company', t('Company'), { autoComplete: 'off' })}
          {textField('job_title', t('Job title'), { autoComplete: 'off' })}
          {textField('email', t('Email'), { type: 'email', autoComplete: 'off' })}
          {textField('phone', t('Phone'), { type: 'tel', autoComplete: 'off' })}

          <div className="form-field">
            <label htmlFor="source">{t('Source')}</label>
            <select id="source" value={form.source} onChange={(e) => set('source')(e.target.value)}
              aria-invalid={Boolean(fields.source)}>
              <option value="">{t('No source')}</option>
              {sourceOptions.map((s) => (
                <option key={s} value={s}>
                  {tw('lead_sources', s)}
                </option>
              ))}
            </select>
            <FieldError message={fields.source} />
          </div>

          {isEdit && (isOpen ? (
            <div className="form-field">
              <label htmlFor="stage">{t('Stage')}</label>
              <select id="stage" value={stage} onChange={(e) => setStage(e.target.value)}
                aria-invalid={Boolean(fields.stage)}>
                {openStages.map((s) => (
                  <option key={s} value={s}>
                    {tw('lead_stages', s)}
                  </option>
                ))}
              </select>
              <FieldError message={fields.stage} />
            </div>
          ) : (
            // A Not a fit Lead: the stage as text; it changes only by reopening (FR-005).
            <div className="form-field">
              <span className="form-label">{t('Stage')}</span>
              <p className="form-static">{tw('lead_stages', lead.stage)}</p>
            </div>
          ))}

          {isNotAFit && (
            <>
              <div className="form-field">
                <label htmlFor="not_a_fit_reason">{t('Reason')}</label>
                <select id="not_a_fit_reason" value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  aria-invalid={Boolean(fields.not_a_fit_reason)}>
                  {!reason && <option value="">{t('Choose a reason')}</option>}
                  {reasonOptions.map((r) => (
                    <option key={r} value={r}>
                      {tw('not_a_fit_reasons', r)}
                    </option>
                  ))}
                </select>
                <FieldError message={fields.not_a_fit_reason} />
              </div>
              <div className="form-field">
                <label htmlFor="not_a_fit_note">{t('Note')}</label>
                <textarea id="not_a_fit_note" rows={3} value={note}
                  onChange={(e) => setNote(e.target.value)}
                  aria-invalid={Boolean(fields.not_a_fit_note)} />
                <FieldError message={fields.not_a_fit_note} />
              </div>
            </>
          )}

          <div className="form-field">
            <label htmlFor="description">{t('Description')}</label>
            <textarea id="description" rows={4} value={form.description}
              onChange={(e) => set('description')(e.target.value)}
              aria-invalid={Boolean(fields.description)} />
            <FieldError message={fields.description} />
          </div>

          {isEdit && (
            <OwnerSelect
              currentOwner={lead.owner}
              canChange={lead.allowed.change_owner}
              value={ownerId}
              onChange={(value, changed) => {
                setOwnerId(value)
                setOwnerChanged(changed)
              }}
              error={fields.owner_id}
            />
          )}
        </FormFields>

        {!isEdit && duplicate.warning && (
          <DuplicateWarning kind="lead" warning={duplicate.warning} boxRef={duplicate.boxRef}
            onSaveAnyway={() => save(true)} disabled={saving} />
        )}

        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={saving}>
            <SaveIcon />
            {saving ? t('Saving…') : isEdit ? t('Save changes') : t('Create Lead')}
          </button>
          <Link to={backTo} className="btn">
            {t('Cancel')}
          </Link>
        </div>
      </form>
    </section>
  )
}
