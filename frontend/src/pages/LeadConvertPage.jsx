// The Convert page of a Lead (/leads/:id/convert; 004 US2-1..US2-8, US2-11, US2-12, US2-16,
// US2-18, US2-19, US3-8; FR-011..FR-014, FR-018, FR-019, FR-023, FR-035; contracts/api.md
// endpoints 42, 43, 44; research.md §6, §11, §12). Phase 4c (T054).
//
// Opening the page (42 GET /api/leads/{id}/convert):
// - 404, or an id that is not a number: the not-found page with a link to the Leads list;
// - 403: NoPermission with a link to the Lead's page (005 US5-6, FR-028), and no form;
// - 409 (converted or Not a fit), a lost connection or a status of 500 or above: the message with
//   a link to the Lead's page, and no form.
//
// Account part (FR-012): the visible Accounts whose name matches the Lead's company, as cards
// with name, city and owner; "Use existing" (any visible Account from a list); "Create new".
// With a match nothing is chosen in advance; without one "Create new" is chosen. Without any
// visible Account there is no "Use existing". A hidden Account with the same name is only
// mentioned with the fixed sentence of FR-027, as information (no warning, no "Save anyway").
//
// Contact part (FR-013, research.md §12; 43 GET /api/leads/{id}/convert/contacts):
// - loaded again after every change of the Account, also for "Create new" (without
//   account_id), because the information line about a Contact with the same email is needed
//   there too. The Contact choice starts again after every Account change, so a Contact of
//   the Account chosen before is never sent;
// - every request gets a number; an answer whose number is not the latest is ignored, also
//   after the page was left;
// - while no Account is chosen: "Choose an Account first.", 43 is not called, "Convert" can be
//   used (it then shows the Account message next to the Account choice);
// - matches come first, with the advance choice rule of the Account part; with no Contacts to
//   choose from, or with a new Account, there is no "Use existing";
// - a lost connection or a status of 500 or above: the message and "Try again" inside the
//   part. Before "Try again" is removed, the focus moves to the part's heading;
// - 403, 404 or 409 (the Lead changed meanwhile): everything is kept, the message at the top
//   with a link (403, 409: the Lead's page; 404: the Leads list), the focus on the page heading;
// - "Convert" is disabled while the part loads, after its load failed, or was refused.
// - Changing the Account keeps the focus on the Account choice (nothing is focused by code).
// - The links of the line about a Contact with the same email open in a new tab and say so
//   (NewTabLink; 2026-12-24, research.md §12 (a)), so nothing chosen or typed is lost.
//
// Opportunity part (FR-014): "Create an Opportunity" ticked at first, the name filled with the
// Lead's company, the stage New shown as text, the expected close date empty (required), the
// amount optional (sent as typed, as OpportunityFormPage.jsx). What was typed is kept after an
// Account change, a refused save, and when the box is unticked and ticked again. Not ticked:
// `opportunity: null`.
//
// Convert (44):
// - nothing chosen, or "Use existing" without a record: nothing is sent, the message next to
//   that choice, the focus there. A half-typed or impossible date: "Enter a valid date.", as
//   OpportunityFormPage.jsx;
// - field errors next to their field, the focus on the first one in the order of the page;
// - 403, 404, 409 (also convert_try_again), a lost connection, 500 and above: the message at
//   the top, everything kept, the focus on the page heading; a link to the Lead's page for 403
//   and for the 409 answers about the Lead's state, to the Leads list for 404. The page never
//   reloads by itself;
// - while the request runs every choice, field and button is disabled (no double click);
// - after a success: the Lead's page.

import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api.js'
import { HIDDEN_ACCOUNT_SENTENCE } from '../components/DuplicateWarning.jsx'
import FieldError from '../components/FieldError.jsx'
import { AccountsIcon, ContactsIcon, OpportunitiesIcon } from '../components/Icons.jsx'
import NewTabLink from '../components/NewTabLink.jsx'
import NoPermission from '../components/NoPermission.jsx'
import RecordNotFound from '../components/RecordNotFound.jsx'
import { useLanguage } from '../i18n/language.jsx'
import { mark } from '../i18n/translate.js'

const ID_PATTERN = /^[1-9][0-9]*$/
const CHOOSE_ACCOUNT = mark('Choose an Account.')
const CHOOSE_ACCOUNT_FROM_LIST = mark('Choose an Account from the list.')
const CHOOSE_ACCOUNT_FIRST = mark('Choose an Account first.')
const CHOOSE_CONTACT = mark('Choose a Contact.')
const CHOOSE_CONTACT_FROM_LIST = mark('Choose a Contact from the list.')
const DATE_INVALID_MESSAGE = mark('Enter a valid date.')

// 409 codes about the Lead's state: the message gets a link to the Lead's page.
const LEAD_STATE_CONFLICTS = new Set(['lead_already_converted', 'lead_reopen_before_convert'])

// The values of the radio choices. A match is `match-<id>`.
const NEW = 'new'
const LIST = 'list'
const MATCH = 'match-'

// The field errors in the order of the page (the focus goes to the first one).
const FIELD_ORDER = [
  'account_choice',
  'account_id',
  'contact_choice',
  'contact_id',
  'opportunity.name',
  'opportunity.expected_close_date',
  'opportunity.amount',
]
const ACCOUNT_SELECT_ID = 'convert-account-id'
const CONTACT_SELECT_ID = 'convert-contact-id'
const OPPORTUNITY_FIELD_IDS = {
  'opportunity.name': 'convert-opportunity-name',
  'opportunity.expected_close_date': 'convert-expected-close-date',
  'opportunity.amount': 'convert-amount',
}

const LEADS_LINK = { to: '/leads', label: mark('Go to Leads') }

// The states of the Contact part in which "Convert" cannot be used (research.md §12).
const CONTACT_PART_BLOCKS = new Set(['loading', 'failed', 'refused'])

function NotFound() {
  return <RecordNotFound backTo="/leads" backLabel="Leads" />
}

// A lost connection or a status of 500 or above: "Try again" makes sense.
function isFailure(err) {
  return err.status === 0 || err.status >= 500
}

// The Account the choice stands for: 'new', an Account id (text), or '' (none chosen yet).
function accountKeyOf(choice, listId) {
  if (choice === NEW) return NEW
  if (choice === LIST) return listId
  if (choice.startsWith(MATCH)) return choice.slice(MATCH.length)
  return ''
}

// The chosen existing Contact's id (text), or '' (none, or "Create new").
function contactIdOf(choice, listId) {
  if (choice === LIST) return listId
  if (choice.startsWith(MATCH)) return choice.slice(MATCH.length)
  return ''
}

function without(fields, names) {
  const rest = { ...fields }
  for (const name of names) delete rest[name]
  return rest
}

// The checked radio of a group, else its first one.
function radioIn(container) {
  return (
    container?.querySelector('input[type="radio"]:checked') ??
    container?.querySelector('input[type="radio"]') ??
    null
  )
}

export default function LeadConvertPage() {
  const { id } = useParams()
  if (!ID_PATTERN.test(id)) return <NotFound />
  // key: a different id gives a fresh page.
  return <LeadConvert key={id} id={id} />
}

function LeadConvert({ id }) {
  const navigate = useNavigate()
  const { t, tm, tw, personName } = useLanguage()
  const leadPath = `/leads/${id}`
  const leadLink = { to: leadPath, label: mark('Open the Lead') }

  const [data, setData] = useState(null) // the answer of 42
  const [openError, setOpenError] = useState(null)
  const [notFound, setNotFound] = useState(false)
  const [noPermission, setNoPermission] = useState(false) // only when the page opens

  const [accountChoice, setAccountChoice] = useState('') // '', NEW, LIST or a match
  const [accountListId, setAccountListId] = useState('') // the Account chosen in the list
  // status: 'waiting' (no Account chosen), 'loading', 'failed' ("Try again"), 'refused' or
  // 'ready'; key: the Account it was loaded for.
  const [contactPart, setContactPart] = useState({ status: 'waiting' })
  const [contactChoice, setContactChoice] = useState('') // '', NEW, LIST or a match
  const [contactListId, setContactListId] = useState('')
  const [withOpportunity, setWithOpportunity] = useState(true)
  const [opportunity, setOpportunity] = useState({
    name: '',
    expected_close_date: '',
    amount: '',
  })
  const [fields, setFields] = useState({})
  const [top, setTop] = useState(null) // the message at the top: { message, link } or null
  const [busy, setBusy] = useState(false)

  const mounted = useRef(true)
  const contactRequest = useRef(0) // the number of the latest request of the Contact part
  const headingRef = useRef(null)
  const contactHeadingRef = useRef(null)
  const accountGroupRef = useRef(null)
  const contactGroupRef = useRef(null)
  const dateInput = useRef(null)
  const pendingFocus = useRef(null) // what to focus after the next render

  // The focus is moved after the render that shows (or enables) its target.
  useEffect(() => {
    const target = pendingFocus.current
    if (!target) return
    pendingFocus.current = null
    target()
  })

  useEffect(() => {
    mounted.current = true
    let cancelled = false
    api
      .get(`/leads/${id}/convert`)
      .then((loaded) => {
        if (cancelled) return
        setData(loaded)
        setOpportunity((o) => ({ ...o, name: loaded.lead.company }))
        // Without a match "Create new" is chosen, so the Contact part is loaded at once.
        if (loaded.account_matches.length === 0) {
          setAccountChoice(NEW)
          loadContactPart(NEW)
        }
      })
      .catch((err) => {
        if (cancelled) return
        if (err.status === 404) setNotFound(true)
        else if (err.status === 403) setNoPermission(true)
        else setOpenError(err.message) // 409, lost connection, 500 and above
      })
    return () => {
      cancelled = true
      mounted.current = false
      contactRequest.current += 1 // every answer still on its way is ignored
    }
    // loadContactPart only uses refs, setters and `id`.
  }, [id])

  function focusLater(target) {
    pendingFocus.current = target
  }

  function focusHeading() {
    headingRef.current?.focus()
  }

  // The element of a field error, for the focus.
  function fieldElement(name) {
    if (name === 'account_choice') return radioIn(accountGroupRef.current)
    if (name === 'account_id') {
      return document.getElementById(ACCOUNT_SELECT_ID) ?? radioIn(accountGroupRef.current)
    }
    if (name === 'contact_choice') return radioIn(contactGroupRef.current)
    if (name === 'contact_id') {
      return document.getElementById(CONTACT_SELECT_ID) ?? radioIn(contactGroupRef.current)
    }
    return document.getElementById(OPPORTUNITY_FIELD_IDS[name])
  }

  // Load the Contact part for the Account `key` ('new', an id, or '' = none chosen).
  function loadContactPart(key) {
    contactRequest.current += 1
    const number = contactRequest.current
    if (key === '') {
      setContactPart({ status: 'waiting' })
      return
    }
    setContactPart({ status: 'loading', key })
    const query = key === NEW ? '' : `?account_id=${key}`
    api
      .get(`/leads/${id}/convert/contacts${query}`)
      .then((part) => {
        if (number !== contactRequest.current) return // an older answer
        setContactPart({
          status: 'ready',
          key,
          contacts: part.contacts,
          emailElsewhere: part.email_elsewhere,
        })
        // With a match nothing is chosen; otherwise (also no Contacts, or a new Account)
        // "Create new" is chosen.
        const hasMatch = key !== NEW && part.contacts.some((c) => c.is_match)
        setContactChoice(hasMatch ? '' : NEW)
      })
      .catch((err) => {
        if (number !== contactRequest.current) return
        if (isFailure(err)) {
          // Only the Contact part shows it, with "Try again".
          setContactPart({ status: 'failed', key, message: err.message })
          return
        }
        // 403, 404 or 409: the Lead changed meanwhile (research.md §12, 2026-12-24).
        setContactPart({ status: 'refused', key })
        setTop({ message: err.message, link: err.status === 404 ? LEADS_LINK : leadLink })
        focusLater(focusHeading)
      })
  }

  const accountKey = accountKeyOf(accountChoice, accountListId)

  // Every change of the Account choice. The focus stays where the user is.
  function changeAccount(choice, listId) {
    const before = accountKey
    const after = accountKeyOf(choice, listId)
    setAccountChoice(choice)
    setAccountListId(listId)
    setTop(null)
    setFields((f) => without(f, ['account_choice', 'account_id']))
    if (after === before) return
    // Another Account: the Contact choice starts again (FR-013).
    setContactChoice('')
    setContactListId('')
    setFields((f) => without(f, ['contact_choice', 'contact_id']))
    loadContactPart(after)
  }

  function changeContact(choice, listId) {
    setContactChoice(choice)
    setContactListId(listId)
    setFields((f) => without(f, ['contact_choice', 'contact_id']))
  }

  function retryContactPart() {
    // "Try again" is removed while the part loads: the focus goes to the part's heading first.
    contactHeadingRef.current?.focus()
    setTop(null)
    loadContactPart(accountKey)
  }

  function setOpportunityField(name) {
    return (event) => {
      const value = event.target.value
      setOpportunity((o) => ({ ...o, [name]: value }))
    }
  }

  // The problems found before sending; nothing is sent when there is one.
  function checkBeforeSending() {
    const problems = {}
    if (accountKey === '') {
      if (accountChoice === LIST) problems.account_id = CHOOSE_ACCOUNT_FROM_LIST
      else problems.account_choice = CHOOSE_ACCOUNT
    } else if (contactPart.status === 'ready' && contactPart.key === accountKey) {
      const contactId = contactIdOf(contactChoice, contactListId)
      if (contactChoice === '') problems.contact_choice = CHOOSE_CONTACT
      else if (contactChoice !== NEW && !contactPart.contacts.some((c) => String(c.id) === contactId)) {
        // "Use existing" without a Contact; never a Contact of another Account.
        problems.contact_id = CHOOSE_CONTACT_FROM_LIST
      }
    }
    if (withOpportunity && dateInput.current?.validity.badInput) {
      problems['opportunity.expected_close_date'] = DATE_INVALID_MESSAGE
    }
    return problems
  }

  function buildBody() {
    const body = {
      account_choice: accountKey === NEW ? 'new' : 'existing',
      contact_choice: contactChoice === NEW ? 'new' : 'existing',
      opportunity: withOpportunity ? { ...opportunity } : null,
    }
    if (accountKey !== NEW) body.account_id = Number(accountKey)
    if (contactChoice !== NEW) body.contact_id = Number(contactIdOf(contactChoice, contactListId))
    return body
  }

  async function handleConvert(event) {
    event.preventDefault()
    // As the disabled button: never while converting, or while the Contact part is not loaded.
    if (busy || CONTACT_PART_BLOCKS.has(contactPart.status)) return
    setTop(null)
    const problems = checkBeforeSending()
    const firstProblem = FIELD_ORDER.find((name) => problems[name])
    if (firstProblem) {
      setFields(problems)
      focusLater(() => fieldElement(firstProblem)?.focus())
      return
    }
    setFields({})
    setBusy(true)
    try {
      await api.post(`/leads/${id}/convert`, buildBody())
      if (mounted.current) navigate(leadPath)
    } catch (err) {
      if (!mounted.current) return
      // Everything chosen and typed is kept; the page does not reload.
      setBusy(false)
      const errorFields = err.fields ?? {}
      const firstError = FIELD_ORDER.find((name) => errorFields[name])
      if (err.status === 422 && firstError) {
        setFields(errorFields)
        setTop({ message: err.message, link: null })
        focusLater(() => fieldElement(firstError)?.focus())
        return
      }
      let link = null
      if (err.status === 404) link = LEADS_LINK
      else if (err.status === 403) link = leadLink
      else if (err.status === 409 && LEAD_STATE_CONFLICTS.has(err.code)) link = leadLink
      setTop({ message: err.message, link })
      focusLater(focusHeading)
    }
  }

  if (notFound) return <NotFound />
  if (noPermission) return <NoPermission backTo={leadPath} backLabel="the Lead" />

  if (!data) {
    return (
      <section>
        <p>
          <Link to={leadPath}>{t('← Back to the Lead')}</Link>
        </p>
        {openError ? (
          <>
            <h1>{t('Convert Lead')}</h1>
            <p className="alert alert-error" role="alert">
              {tm(openError)} <Link to={leadPath}>{t('Open the Lead')}</Link>
            </p>
          </>
        ) : (
          <p className="muted">{t('Loading…')}</p>
        )}
      </section>
    )
  }

  const { lead, account_matches: accountMatches, accounts } = data
  const leadName = personName(lead)
  const contactReady = contactPart.status === 'ready' && contactPart.key === accountKey
  const contacts = contactReady ? contactPart.contacts : []
  const contactMatches = contacts.filter((c) => c.is_match)
  const convertDisabled = busy || CONTACT_PART_BLOCKS.has(contactPart.status)

  return (
    <section>
      <p>
        <Link to={leadPath}>{t('← Back to the Lead')}</Link>
      </p>

      {top && (
        <div className="alert alert-error top-message" role="alert">
          {tm(top.message)}
          {top.link && (
            <>
              {' '}
              <Link to={top.link.to}>{t(top.link.label)}</Link>
            </>
          )}
        </div>
      )}

      <h1 ref={headingRef} tabIndex={-1}>
        {t('Convert {name}', { name: leadName })}
      </h1>
      <p className="muted convert-lead">
        {lead.company}
        {lead.email ? ` · ${lead.email}` : ''}
      </p>

      <form onSubmit={handleConvert} noValidate>
        {/* disabled while the conversion runs: every choice, field and button inside. */}
        <fieldset className="choice-group" disabled={busy}>
          <section className="card form-card">
            <fieldset className="choice-group" ref={accountGroupRef}>
              <legend>
                <h2>
                  <AccountsIcon size={18} />
                  {t('Account')}
                </h2>
              </legend>
              {data.hidden_account && <p className="field-note">{t(HIDDEN_ACCOUNT_SENTENCE)}</p>}
              {accountMatches.length > 0 && (
                <p className="field-note">
                  {t("Accounts with the same name as the Lead's company:")}
                </p>
              )}
              <div className="choice-list">
                {accountMatches.map((match) => (
                  <label key={match.id} className="choice choice--card">
                    <input type="radio" name="account" value={`${MATCH}${match.id}`}
                      checked={accountChoice === `${MATCH}${match.id}`}
                      onChange={() => changeAccount(`${MATCH}${match.id}`, accountListId)}
                      aria-invalid={Boolean(fields.account_choice || fields.account_id)} />
                    <span className="choice__text">
                      <span className="choice__title">{match.name}</span>
                      <span className="choice__detail">{t('City: {city}', { city: match.city || '—' })}</span>
                      <span className="choice__detail">
                        {t('Owner: {name}', { name: match.owner.full_name })}
                      </span>
                    </span>
                  </label>
                ))}
                {accounts.length > 0 && (
                  <label className="choice">
                    <input type="radio" name="account" value={LIST}
                      checked={accountChoice === LIST}
                      onChange={() => changeAccount(LIST, accountListId)}
                      aria-invalid={Boolean(fields.account_choice || fields.account_id)} />
                    <span className="choice__text">
                      <span className="choice__title">{t('Use existing')}</span>
                      <span className="choice__detail">{t('Choose any Account from the list.')}</span>
                    </span>
                  </label>
                )}
                {accountChoice === LIST && (
                  <div className="form-field choice-indent">
                    <label htmlFor={ACCOUNT_SELECT_ID}>{t('Account from the list')}</label>
                    <select id={ACCOUNT_SELECT_ID} value={accountListId}
                      onChange={(e) => changeAccount(LIST, e.target.value)}
                      aria-invalid={Boolean(fields.account_id)}>
                      <option value="">{t('Choose an Account')}</option>
                      {accounts.map((a) => (
                        <option key={a.id} value={String(a.id)}>
                          {a.name}
                        </option>
                      ))}
                    </select>
                    <FieldError message={fields.account_id} />
                  </div>
                )}
                <label className="choice">
                  <input type="radio" name="account" value={NEW}
                    checked={accountChoice === NEW}
                    onChange={() => changeAccount(NEW, accountListId)}
                    aria-invalid={Boolean(fields.account_choice || fields.account_id)} />
                  <span className="choice__text">
                    <span className="choice__title">{t('Create new')}</span>
                    <span className="choice__detail">
                      {t('A new Account named {name}.', { name: lead.company })}
                    </span>
                  </span>
                </label>
              </div>
              <FieldError message={fields.account_choice} />
              {accountChoice !== LIST && <FieldError message={fields.account_id} />}
            </fieldset>
          </section>

          <section className="card form-card">
            <fieldset className="choice-group" ref={contactGroupRef}>
              <legend>
                <h2 ref={contactHeadingRef} tabIndex={-1}>
                  <ContactsIcon size={18} />
                  {t('Contact')}
                </h2>
              </legend>
              <div aria-live="polite">
                {contactPart.status === 'waiting' && <p className="muted">{t(CHOOSE_ACCOUNT_FIRST)}</p>}
                {contactPart.status === 'loading' && <p className="muted">{t('Loading Contacts…')}</p>}
                {contactPart.status === 'failed' && (
                  <p className="alert alert-error">{tm(contactPart.message)}</p>
                )}
              </div>
              {contactPart.status === 'failed' && (
                <p>
                  <button type="button" className="btn" onClick={retryContactPart}>
                    {t('Try again')}
                  </button>
                </p>
              )}
              {contactReady && (
                <>
                  {contactMatches.length > 0 && (
                    <p className="field-note">
                      {t("Contacts of this Account with the Lead's email or name:")}
                    </p>
                  )}
                  <div className="choice-list">
                    {contactMatches.map((match) => (
                      <label key={match.id} className="choice choice--card">
                        <input type="radio" name="contact" value={`${MATCH}${match.id}`}
                          checked={contactChoice === `${MATCH}${match.id}`}
                          onChange={() => changeContact(`${MATCH}${match.id}`, contactListId)}
                          aria-invalid={Boolean(fields.contact_choice || fields.contact_id)} />
                        <span className="choice__text">
                          <span className="choice__title">{personName(match)}</span>
                          <span className="choice__detail">{match.email || t('No email')}</span>
                        </span>
                      </label>
                    ))}
                    {contacts.length > 0 && (
                      <label className="choice">
                        <input type="radio" name="contact" value={LIST}
                          checked={contactChoice === LIST}
                          onChange={() => changeContact(LIST, contactListId)}
                          aria-invalid={Boolean(fields.contact_choice || fields.contact_id)} />
                        <span className="choice__text">
                          <span className="choice__title">{t('Use existing')}</span>
                          <span className="choice__detail">
                            {t('Choose any Contact of this Account from the list.')}
                          </span>
                        </span>
                      </label>
                    )}
                    {contactChoice === LIST && (
                      <div className="form-field choice-indent">
                        <label htmlFor={CONTACT_SELECT_ID}>{t('Contact from the list')}</label>
                        <select id={CONTACT_SELECT_ID} value={contactListId}
                          onChange={(e) => changeContact(LIST, e.target.value)}
                          aria-invalid={Boolean(fields.contact_id)}>
                          <option value="">{t('Choose a Contact')}</option>
                          {contacts.map((c) => (
                            <option key={c.id} value={String(c.id)}>
                              {personName(c)}
                              {c.email ? ` (${c.email})` : ''}
                            </option>
                          ))}
                        </select>
                        <FieldError message={fields.contact_id} />
                      </div>
                    )}
                    <label className="choice">
                      <input type="radio" name="contact" value={NEW}
                        checked={contactChoice === NEW}
                        onChange={() => changeContact(NEW, contactListId)}
                        aria-invalid={Boolean(fields.contact_choice || fields.contact_id)} />
                      <span className="choice__text">
                        <span className="choice__title">{t('Create new')}</span>
                        <span className="choice__detail">
                          {t('A new Contact for {name}.', { name: leadName })}
                        </span>
                      </span>
                    </label>
                  </div>
                  {contactPart.emailElsewhere.length > 0 && (
                    <div className="field-note">
                      <p className="alert-line">{t('A Contact with this email already exists:')}</p>
                      <ul className="convert-elsewhere">
                        {contactPart.emailElsewhere.map((c) => (
                          <li key={c.id}>
                            {/* New tab: nothing chosen or typed here is lost (research §12 (a)). */}
                            <NewTabLink to={`/contacts/${c.id}`}>{personName(c)}</NewTabLink>
                            {/* The Contact's Account only when the user may see it (FR-013). */}
                            {c.account && (
                              <>
                                {t(', Account: ')}
                                <NewTabLink to={`/accounts/${c.account.id}`}>
                                  {c.account.name}
                                </NewTabLink>
                              </>
                            )}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </>
              )}
              <FieldError message={fields.contact_choice} />
              {contactChoice !== LIST && <FieldError message={fields.contact_id} />}
            </fieldset>
          </section>

          <section className="card form-card">
            <fieldset className="choice-group">
              <legend>
                <h2>
                  <OpportunitiesIcon size={18} />
                  {t('Opportunity')}
                </h2>
              </legend>
              <label className="choice choice-checkbox">
                <input type="checkbox" checked={withOpportunity}
                  onChange={(e) => setWithOpportunity(e.target.checked)} />
                <span className="choice__text">
                  <span className="choice__title">{t('Create an Opportunity')}</span>
                </span>
              </label>
              {withOpportunity && (
                <>
                  <div className="form-field">
                    <label htmlFor={OPPORTUNITY_FIELD_IDS['opportunity.name']}>
                      {t('Opportunity name')}
                    </label>
                    <input id={OPPORTUNITY_FIELD_IDS['opportunity.name']} type="text"
                      value={opportunity.name} onChange={setOpportunityField('name')}
                      aria-invalid={Boolean(fields['opportunity.name'])} />
                    <FieldError message={fields['opportunity.name']} />
                  </div>
                  <div className="form-field">
                    <span className="form-label">{t('Stage')}</span>
                    <p className="form-static">{tw('opportunity_stages', 'New')}</p>
                  </div>
                  <div className="form-field">
                    <label htmlFor={OPPORTUNITY_FIELD_IDS['opportunity.expected_close_date']}>
                      {t('Expected close date')}
                    </label>
                    <input id={OPPORTUNITY_FIELD_IDS['opportunity.expected_close_date']}
                      type="date" ref={dateInput} value={opportunity.expected_close_date}
                      onChange={setOpportunityField('expected_close_date')}
                      aria-invalid={Boolean(fields['opportunity.expected_close_date'])} />
                    <FieldError message={fields['opportunity.expected_close_date']} />
                  </div>
                  <div className="form-field">
                    <label htmlFor={OPPORTUNITY_FIELD_IDS['opportunity.amount']}>
                      {t('Amount (¥)')}
                    </label>
                    <input id={OPPORTUNITY_FIELD_IDS['opportunity.amount']} type="text"
                      inputMode="numeric" value={opportunity.amount}
                      onChange={setOpportunityField('amount')}
                      aria-invalid={Boolean(fields['opportunity.amount'])} />
                    <FieldError message={fields['opportunity.amount']} />
                  </div>
                </>
              )}
            </fieldset>
          </section>

          <div className="form-actions">
            <button type="submit" className="btn btn-primary" disabled={convertDisabled}>
              {busy ? t('Converting…') : t('Convert')}
            </button>
            <Link to={leadPath} className="btn" aria-disabled={busy || undefined}
              onClick={(event) => {
                if (busy) event.preventDefault()
              }}>
              {t('Cancel')}
            </Link>
          </div>
        </fieldset>
      </form>
    </section>
  )
}
