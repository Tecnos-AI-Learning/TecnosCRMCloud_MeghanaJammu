// Create an Opportunity (/opportunities/new) or edit one (/opportunities/:id/edit) (003 US1-1..
// US1-10, US1-14, US3-9..US3-11, US3-20, US3-21, US6-3, US6-7; FR-001, FR-003, FR-008..FR-011,
// FR-017, FR-019, FR-028; research.md §6, §8, §14).
// - Account drop-down from GET /api/choices/accounts. On create, when there is no Account at
//   all: "You need an Account first." with a link "New Account" (spec Edge Cases), the link only
//   when the user may create an Account (005 FR-026). On edit, an
//   Account the user may not see ("account": null) is an extra first entry "Account not
//   available", chosen; while it is chosen the Account counts as unchanged.
// - Stage drop-down: the open stages only (GET /api/choices/stages), New chosen on create.
// - Forecast (007 FR-002 to FR-004): directly after the stage, with a hint. New: "By stage" is chosen, and it is
//   always sent. Edit: sent only when the user changed it, as the stage. Not there for a closed Opportunity.
// - Amount: a text field, sent as typed (the server reads "1,200,000", full-width digits ...).
// - Expected close date: <input type="date">; a half-typed or impossible date gives an empty
//   value, so the form checks validity.badInput first: "Enter a valid date." without sending.
// - Edit: the request always sends opened_stage (the stage shown when the form was opened),
//   name, amount, expected_close_date and description; stage, account_id and owner_id ONLY
//   when the user changed them (field by field "last save wins", research.md §8). The owner:
//   OwnerSelect, a drop-down, or text for a user who may not change it (005 US4).
// - After a refused save the message is shown at the top and everything typed is kept; the
//   form never reloads by itself: 409 (closed or reopened by someone else) adds a link to the
//   Opportunity's page, 404 (deleted by someone else) a link to the board (/opportunities).
// - After a save: the Opportunity's page. Cancel goes back without saving.
// - Opened from an Account's page (/opportunities/new?accountId=7; T073, US5-3, FR-027,
//   research.md §14 (b)): as returnAccountId in ContactFormPage, ?accountId= counts only when
//   that Account is in the loaded Account list. Then it is chosen, and Save, Cancel and the back
//   link go to that Account's page; after Save also when another Account was chosen in the
//   form. Otherwise it is ignored and the form works as when opened from the board. Create only.
// - A closed (Won or Lost) Opportunity (T054, US3-9..US3-11): the stage is shown as text, with
//   no stage field and no closed date field; opened_stage is that closed stage. A Lost one also
//   has a lost reason drop-down and a note (GET /api/choices/lost-reasons), both always sent
//   and checked by the server with the Mark as Lost rules. A Won one keeps the amount field;
//   emptying it is refused by the server next to the field.
// - 005 (US5-5, US5-7, FR-028): without the right NoPermission and no form. New: user.allowed.create,
//   asked before the form is mounted, so the form loads nothing. Edit: allowed.edit of the
//   Opportunity as loaded (a hidden one is not found first). A 403 of the save keeps the form.
// - 005 (US8-5, FR-039): the fields are locked while a save runs, and the focus goes back to the field it
//   was in (FormFields.jsx).
// - 005 (T081, research.md §8): when the user has left the form before the answer comes, the answer does
//   nothing (`mounted`): it never takes the user away from the next page.

import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import FieldError from '../components/FieldError.jsx'
import FormFields from '../components/FormFields.jsx'
import { NewIcon, SaveIcon } from '../components/Icons.jsx'
import NoPermission from '../components/NoPermission.jsx'
import OwnerSelect from '../components/OwnerSelect.jsx'
import RecordNotFound from '../components/RecordNotFound.jsx'
import { DEFAULT_FORECAST, FORECASTS } from '../forecasts.js'
import { useLanguage } from '../i18n/language.jsx'
import { mark } from '../i18n/translate.js'
import { loadLostReasons, loadOpenStages } from '../opportunityChoices.js'

const ID_PATTERN = /^[1-9][0-9]*$/
const DATE_INVALID_MESSAGE = mark('Enter a valid date.')
// The value of the "Account not available" entry (never sent).
const ACCOUNT_NOT_AVAILABLE = 'not-available'
// Codes of a save refused because the stage changed since the form was opened (FR-019).
const STAGE_CONFLICTS = new Set(['already_closed', 'reopened_by_someone_else'])

function NotFound() {
  return <RecordNotFound backTo="/opportunities" backLabel="Opportunities" />
}

export default function OpportunityFormPage() {
  const { id } = useParams()
  const [searchParams] = useSearchParams()
  const { user } = useAuth()
  const rawAccountId = searchParams.get('accountId')
  const fromAccountId = rawAccountId && ID_PATTERN.test(rawAccountId) ? rawAccountId : null

  if (id === undefined) {
    if (!user?.allowed?.create?.opportunity) {
      return <NoPermission backTo="/opportunities" backLabel="Opportunities" />
    }
    return <OpportunityForm key={`new-${fromAccountId}`} fromAccountId={fromAccountId} />
  }
  if (!ID_PATTERN.test(id)) return <NotFound />
  // key: a different id gives a fresh form.
  return <OpportunityForm key={id} id={id} />
}

// The text fields, from the loaded Opportunity (edit) or empty (create).
function formFrom(opportunity) {
  return {
    name: opportunity?.name ?? '',
    amount: opportunity?.amount == null ? '' : String(opportunity.amount),
    expected_close_date: opportunity?.expected_close_date ?? '',
    description: opportunity?.description ?? '',
  }
}

function OpportunityForm({ id, fromAccountId = null }) {
  const isEdit = id !== undefined
  const { t, tm, tw } = useLanguage()
  const { user } = useAuth()
  const navigate = useNavigate()
  const dateInput = useRef(null)

  const [opportunity, setOpportunity] = useState(null) // edit: the record as loaded
  const [form, setForm] = useState(null)
  const [accounts, setAccounts] = useState([])
  const [stages, setStages] = useState([]) // the open stages
  const [accountId, setAccountId] = useState('') // as text; '' = none chosen yet
  const [initialAccountId, setInitialAccountId] = useState('')
  const [stage, setStage] = useState('New')
  const [forecast, setForecast] = useState(DEFAULT_FORECAST)
  const [ownerId, setOwnerId] = useState('')
  const [ownerChanged, setOwnerChanged] = useState(false)
  const [lostReasons, setLostReasons] = useState([]) // a Lost one only
  const [lostReason, setLostReason] = useState('')
  const [lostNote, setLostNote] = useState('')
  // Create from an Account's page: ?accountId= found in the Account list, else null.
  const [returnAccountId, setReturnAccountId] = useState(null)
  const [notFound, setNotFound] = useState(false)
  const [error, setError] = useState(null) // the message at the top
  const [linkAfterError, setLinkAfterError] = useState(null) // { to, label } or null
  const [fields, setFields] = useState({})
  const [saving, setSaving] = useState(false)
  const mounted = useRef(true) // false after the form was left

  useEffect(() => {
    mounted.current = true
    let cancelled = false
    const loads = [api.get('/choices/accounts'), loadOpenStages()]
    if (isEdit) loads.push(api.get(`/opportunities/${id}`))
    Promise.all(loads)
      .then(async ([accountList, openStages, loaded]) => {
        // A Lost one also needs the lost reasons (only then, so the other forms do not
        // depend on that list).
        const reasons = loaded?.stage === 'Lost' ? await loadLostReasons() : []
        if (cancelled) return
        setAccounts(accountList)
        setStages(openStages)
        if (isEdit) {
          const current = loaded.account ? String(loaded.account.id) : ACCOUNT_NOT_AVAILABLE
          setOpportunity(loaded)
          setAccountId(current)
          setInitialAccountId(current)
          setStage(loaded.stage)
          setForecast(loaded.forecast)
          setOwnerId(String(loaded.owner.id))
          setLostReasons(reasons)
          setLostReason(loaded.lost_reason ?? '')
          setLostNote(loaded.lost_note ?? '')
        } else if (fromAccountId && accountList.some((a) => String(a.id) === fromAccountId)) {
          // Counts only when that Account is in the list; otherwise ignored.
          setReturnAccountId(fromAccountId)
          setAccountId(fromAccountId)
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
  }, [id, isEdit, fromAccountId])

  // Where Back and Cancel go: the Account when opened from it, else the Opportunity or the board.
  const backTo = returnAccountId
    ? `/accounts/${returnAccountId}`
    : isEdit
      ? `/opportunities/${id}`
      : '/opportunities'
  const backLabel = returnAccountId
    ? t('← Back to the Account')
    : isEdit
      ? t('← Back to the Opportunity')
      : t('← Back to Opportunities')

  if (notFound) return <NotFound />

  if (!form) {
    return (
      <section>
        <p>
          <Link to={backTo}>{t('← Back')}</Link>
        </p>
        {error ? (
          <p className="alert alert-error">{tm(error)}</p>
        ) : (
          <p className="muted">{t('Loading…')}</p>
        )}
      </section>
    )
  }

  // The right on the Opportunity as loaded; never asked again while the form is open.
  if (isEdit && !opportunity.allowed?.edit) {
    return <NoPermission backTo={`/opportunities/${id}`} backLabel="the Opportunity" />
  }

  const set = (name) => (value) => setForm((f) => ({ ...f, [name]: value }))
  const isClosed = isEdit && opportunity.is_closed
  const isLost = isEdit && opportunity.stage === 'Lost'
  // The saved reason stays a choice even if the list lacks it.
  const reasonOptions =
    lostReason && !lostReasons.includes(lostReason) ? [lostReason, ...lostReasons] : lostReasons

  // The Account choices; the current Account is kept as a choice even if the list lacks it,
  // and an Account the user may not see is the first entry, "Account not available". Only that
  // entry is a text of the app: it is translated here, because the names are typed (015 FR-012).
  let accountOptions = accounts.map((a) => ({ value: String(a.id), label: a.name }))
  if (opportunity?.account && !accounts.some((a) => a.id === opportunity.account.id)) {
    accountOptions = [
      { value: String(opportunity.account.id), label: opportunity.account.name },
      ...accountOptions,
    ]
  }
  if (isEdit && !opportunity.account) {
    accountOptions = [
      { value: ACCOUNT_NOT_AVAILABLE, label: t('Account not available') },
      ...accountOptions,
    ]
  }
  const noAccounts = !isEdit && accounts.length === 0

  function buildBody() {
    if (!isEdit) {
      return {
        ...form,
        account_id: accountId ? Number(accountId) : null,
        stage,
        forecast,
      }
    }
    const body = { opened_stage: opportunity.stage, ...form }
    if (stage !== opportunity.stage) body.stage = stage
    if (forecast !== opportunity.forecast) body.forecast = forecast
    if (accountId !== initialAccountId && accountId !== ACCOUNT_NOT_AVAILABLE) {
      body.account_id = Number(accountId)
    }
    if (ownerChanged) body.owner_id = Number(ownerId)
    if (isLost) {
      // Both always sent for a Lost one (never for open or Won ones).
      body.lost_reason = lostReason || null
      body.lost_note = lostNote
    }
    return body
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError(null)
    setLinkAfterError(null)
    setFields({})
    // A half-typed or impossible date: the field's value is empty, but it is not "required".
    if (dateInput.current?.validity.badInput) {
      setFields({ expected_close_date: DATE_INVALID_MESSAGE })
      return
    }
    setSaving(true)
    try {
      const saved = isEdit
        ? await api.patch(`/opportunities/${id}`, buildBody())
        : await api.post('/opportunities', buildBody())
      if (!mounted.current) return
      // Back to the Account it was opened from, even if another Account was chosen.
      navigate(returnAccountId ? `/accounts/${returnAccountId}` : `/opportunities/${saved.id}`)
    } catch (err) {
      if (!mounted.current) return
      // Everything typed is kept; the form does not reload.
      setError(err.message)
      setFields(err.fields ?? {})
      if (isEdit && err.status === 409 && STAGE_CONFLICTS.has(err.code)) {
        setLinkAfterError({ to: `/opportunities/${id}`, label: mark('Open the Opportunity') })
      } else if (isEdit && err.status === 404) {
        setLinkAfterError({ to: '/opportunities', label: mark('Go to Opportunities') })
      }
      setSaving(false)
    }
  }

  return (
    <section>
      <p>
        <Link to={backTo}>{backLabel}</Link>
      </p>
      <h1>{isEdit ? t('Edit {name}', { name: opportunity.name }) : t('New Opportunity')}</h1>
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
          <div className="form-field">
            <label htmlFor="name">{t('Opportunity name')}</label>
            <input id="name" type="text" value={form.name}
              onChange={(e) => set('name')(e.target.value)} aria-invalid={Boolean(fields.name)} />
            <FieldError message={fields.name} />
          </div>

          <div className="form-field">
            <label htmlFor="account_id">{t('Account')}</label>
            <select id="account_id" value={accountId} onChange={(e) => setAccountId(e.target.value)}
              aria-invalid={Boolean(fields.account_id)}>
              {!isEdit && <option value="">{t('Choose an Account')}</option>}
              {accountOptions.map((a) => (
                <option key={a.value} value={a.value}>
                  {a.label}
                </option>
              ))}
            </select>
            {noAccounts && (
              <p className="field-note">
                {t('You need an Account first.')}
                {user?.allowed?.create?.account && (
                  <>
                    {' '}
                    <Link to="/accounts/new">
                      <NewIcon />
                      {t('New Account')}
                    </Link>
                  </>
                )}
              </p>
            )}
            <FieldError message={fields.account_id} />
          </div>

          {isClosed ? (
            // A closed one: the stage as text; it changes only by reopening (FR-003).
            <div className="form-field">
              <span className="form-label">{t('Stage')}</span>
              <p className="form-static">{tw('opportunity_stages', opportunity.stage)}</p>
            </div>
          ) : (
            <div className="form-field">
              <label htmlFor="stage">{t('Stage')}</label>
              <select id="stage" value={stage} onChange={(e) => setStage(e.target.value)}
                aria-invalid={Boolean(fields.stage)}>
                {stages.map(({ name: stageName }) => (
                  <option key={stageName} value={stageName}>
                    {tw('opportunity_stages', stageName)}
                  </option>
                ))}
              </select>
              <FieldError message={fields.stage} />
            </div>
          )}

          {!isClosed && (
            <div className="form-field">
              <label htmlFor="forecast">{t('Forecast')}</label>
              <select id="forecast" value={forecast} onChange={(e) => setForecast(e.target.value)}
                aria-invalid={Boolean(fields.forecast)} aria-describedby="forecast-hint">
                {FORECASTS.map((choice) => (
                  <option key={choice} value={choice}>
                    {tw('forecasts', choice)}
                  </option>
                ))}
              </select>
              <p className="field-hint muted" id="forecast-hint">
                {t('By stage: amount x probability. Commit: the full amount. Not counted: nothing.')}
              </p>
              <FieldError message={fields.forecast} />
            </div>
          )}

          {isLost && (
            <>
              <div className="form-field">
                <label htmlFor="lost_reason">{t('Lost reason')}</label>
                <select id="lost_reason" value={lostReason}
                  onChange={(e) => setLostReason(e.target.value)}
                  aria-invalid={Boolean(fields.lost_reason)}>
                  {!lostReason && <option value="">{t('Choose a reason')}</option>}
                  {reasonOptions.map((r) => (
                    <option key={r} value={r}>
                      {tw('lost_reasons', r)}
                    </option>
                  ))}
                </select>
                <FieldError message={fields.lost_reason} />
              </div>
              <div className="form-field">
                <label htmlFor="lost_note">{t('Note')}</label>
                <textarea id="lost_note" rows={3} value={lostNote}
                  onChange={(e) => setLostNote(e.target.value)}
                  aria-invalid={Boolean(fields.lost_note)} />
                <FieldError message={fields.lost_note} />
              </div>
            </>
          )}

          <div className="form-field">
            <label htmlFor="amount">{t('Amount (¥)')}</label>
            <input id="amount" type="text" inputMode="numeric" value={form.amount}
              onChange={(e) => set('amount')(e.target.value)} aria-invalid={Boolean(fields.amount)} />
            <FieldError message={fields.amount} />
          </div>

          <div className="form-field">
            <label htmlFor="expected_close_date">{t('Expected close date')}</label>
            <input id="expected_close_date" type="date" ref={dateInput}
              value={form.expected_close_date}
              onChange={(e) => set('expected_close_date')(e.target.value)}
              aria-invalid={Boolean(fields.expected_close_date)} />
            <FieldError message={fields.expected_close_date} />
          </div>

          <div className="form-field">
            <label htmlFor="description">{t('Description')}</label>
            <textarea id="description" rows={4} value={form.description}
              onChange={(e) => set('description')(e.target.value)}
              aria-invalid={Boolean(fields.description)} />
            <FieldError message={fields.description} />
          </div>

          {isEdit && (
            <OwnerSelect
              currentOwner={opportunity.owner}
              canChange={opportunity.allowed.change_owner}
              value={ownerId}
              onChange={(value, changed) => {
                setOwnerId(value)
                setOwnerChanged(changed)
              }}
              error={fields.owner_id}
            />
          )}
        </FormFields>

        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={saving}>
            <SaveIcon />
            {saving ? t('Saving…') : isEdit ? t('Save changes') : t('Create Opportunity')}
          </button>
          <Link to={backTo} className="btn">
            {t('Cancel')}
          </Link>
        </div>
      </form>
    </section>
  )
}
