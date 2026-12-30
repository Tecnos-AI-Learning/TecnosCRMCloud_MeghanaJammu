// A Lead's page (/leads/:id; 004 US1-9, US2-13, US2-14, US3-7, US4-1, US4-3, US4-4, FR-004,
// FR-019..FR-022, FR-024, FR-025, FR-035; research.md §10, §11). Phase 2 (T026); Mark as Not a
// fit and Reopen in phase 3 (T038: US3-1..US3-3, US3-6, US3-7, FR-008, FR-009, FR-020).
// - Every field, the stage, the owner's full name, when it was created and last changed (JST).
//   A Not a fit Lead also shows its reason and note. A converted Lead also shows who converted
//   it and when (JST), and its three links: "—" (null: never created or deleted later), "Not
//   available" (the user may not see it; no name, no link) or the record's name as a link.
// - Actions: an open Lead offers Edit, "Mark as Not a fit" (NotAFitDialog), "Convert" and
//   Delete; a Not a fit Lead offers Edit, "Reopen" (LeadReopenDialog) and Delete ("Delete
//   <name>?"); a converted Lead offers none (FR-021). "Convert" (phase 4c, T055: US2-1, US2-17)
//   only opens the Convert page (/leads/:id/convert, LeadConvertPage.jsx), which shows any
//   refusal itself; like Edit it clears the message and cannot be used while an action runs.
//   Each button also needs the right (005 FR-026, US5-9): lead.allowed from the server, `edit`
//   (Edit, Mark as Not a fit, Reopen), `convert` and `delete`. Without it the button is not there.
// - Focus and message rules of OpportunityDetailPage.jsx (FR-035): the message area at the top
//   (role="alert", above the name) shows a refused or failed action; it stays through the new
//   fetch and is cleared when the next action starts (Edit, Mark as Not a fit, Convert, Reopen,
//   Delete) or another page opens. While an action runs (and while the Lead is fetched again) the
//   buttons cannot be used.
// - Focus: Cancel / Escape in a dialog -> back on the button that opened it (ActionDialog);
//   after a success -> the page heading, because that button is gone (the stage changed).
// - The dialogs stay open with everything typed after a field error, 409 try_again (005 FR-049), a
//   lost connection or a status of 500 or above (ActionDialog); after 403, 404 or any other 409
//   they close and the answer goes to handleFailure below (FR-020).
// - A failed action (US3-7, US4-3, FR-025), as handleFailure of OpportunityDetailPage.jsx:
//   - 404 (deleted by someone else): only the not-found page with a link to the Leads list;
//   - 403 or 409 (refused; e.g. converted by someone else): the message at the top, the Lead is
//     fetched again while the old page stays visible, the message stays, the focus goes to the
//     page heading; if that fetch fails the old page stays and its message is added (a 404 of
//     that fetch shows the not-found page);
//   - a lost connection or a status of 500 or above: the message at the top, the focus on the
//     page heading, no new fetch.
// - Delete (phase 6, T069: US8-1..US8-3, US8-6, FR-037, FR-038): after "Delete <name>?" is
//   confirmed, the delete waits 5 seconds with "Deleting <name>… Undo" (useDelayedDelete,
//   UndoBar) and only then is sent; during the wait and until the answer is handled, Edit, Mark
//   as Not a fit, Convert, Reopen and Delete cannot be used. A failure after the wait goes to
//   handleFailure above. Leaving the page during the wait deletes nothing; leaving after the
//   delete was sent does not move the user to the Leads list. 015: the bar builds the name when it
//   is shown, so its order follows a switch.

import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api.js'
import ContactLink from '../components/ContactLink.jsx'
import { DeleteIcon, EditIcon } from '../components/Icons.jsx'
import LeadReopenDialog from '../components/LeadReopenDialog.jsx'
import NotAFitDialog from '../components/NotAFitDialog.jsx'
import RecordNotFound from '../components/RecordNotFound.jsx'
import UndoBar from '../components/UndoBar.jsx'
import { useLanguage } from '../i18n/language.jsx'
import { useDelayedDelete } from '../useDelayedDelete.js'

// A record id is a positive whole number: /leads/abc is not a Lead.
const ID_PATTERN = /^[1-9][0-9]*$/

// A refusal after which the Lead is fetched again (someone else may have changed it).
const REFUSALS_THAT_RELOAD = new Set([403, 409])

function NotFound() {
  return <RecordNotFound backTo="/leads" backLabel="Leads" />
}

export default function LeadDetailPage() {
  const { id } = useParams()
  if (!ID_PATTERN.test(id)) return <NotFound />
  // key: a different id gives a fresh page.
  return <LeadDetail key={id} id={id} />
}

function LeadDetail({ id }) {
  const navigate = useNavigate()
  const { t, tm, tw, personName, formatDateTime } = useLanguage()
  const [lead, setLead] = useState(null)
  const [loadError, setLoadError] = useState(null)
  const [notFound, setNotFound] = useState(false)
  const [messages, setMessages] = useState([]) // the top message area
  const [busy, setBusy] = useState(false)
  const [dialog, setDialog] = useState(null) // null, 'not-a-fit' or 'reopen'
  const mounted = useRef(true)
  const headingRef = useRef(null)
  const notAFitButtonRef = useRef(null)
  const reopenButtonRef = useRef(null)
  const delayedDelete = useDelayedDelete({ headingRef })
  // The page's actions cannot be used while an action runs or during the delete's wait.
  const locked = busy || delayedDelete.active

  useEffect(() => {
    mounted.current = true
    let cancelled = false
    api
      .get(`/leads/${id}`)
      .then((l) => {
        if (!cancelled) setLead(l)
      })
      .catch((err) => {
        if (cancelled) return
        if (err.status === 404) setNotFound(true)
        else setLoadError(err.message)
      })
    return () => {
      cancelled = true
      mounted.current = false
    }
  }, [id])

  function focusHeading() {
    headingRef.current?.focus()
  }

  // A new action on the page clears the last message.
  function startAction() {
    setMessages([])
  }

  // After an action failed. The page stays busy until the end, so nothing can be started on
  // an old state (as OpportunityDetailPage.jsx).
  async function handleFailure(err) {
    if (err.status === 404) {
      setNotFound(true) // deleted by someone else: only the not-found page (US4-3, US4-4)
      return
    }
    setMessages([err.message])
    if (REFUSALS_THAT_RELOAD.has(err.status)) {
      // The old page stays visible while the Lead is fetched again (US3-7).
      try {
        const fresh = await api.get(`/leads/${id}`)
        if (mounted.current) setLead(fresh)
      } catch (fetchErr) {
        if (!mounted.current) return
        if (fetchErr.status === 404) {
          setNotFound(true)
          return
        }
        // The old page and the refusal message stay; the fetch's message is added.
        setMessages((current) => [...current, fetchErr.message])
      }
      if (!mounted.current) return
      setBusy(false)
      focusHeading()
      return
    }
    // A lost connection, a status of 500 or above, or anything else: nothing was refused,
    // so nothing new to fetch.
    setBusy(false)
    focusHeading()
  }

  function openDialog(name) {
    startAction()
    setDialog(name)
  }

  // The request of a dialog (`not-a-fit` or `reopen`). The page is busy while it runs; when
  // the dialog stays open after a failure (422, try_again, lost connection, 500 or above) the
  // page is usable again behind it.
  function dialogRequest(action) {
    return async (body) => {
      setBusy(true)
      try {
        return await api.post(`/leads/${lead.id}/${action}`, body)
      } catch (err) {
        setBusy(false)
        throw err
      }
    }
  }

  // The dialog closed: saved, refused (403, 404, 409 but not try_again) or cancelled.
  function handleDialogClose({ result, error }) {
    setDialog(null)
    if (result) {
      // The saved Lead from the answer. The button that opened the dialog is gone now (the
      // stage changed), so the focus goes to the page heading.
      setLead(result)
      setBusy(false)
      focusHeading()
    } else if (error) {
      setBusy(true)
      handleFailure(error)
    }
    // Cancelled: the dialog put the focus back on the button that opened it.
  }

  function handleDelete() {
    startAction()
    // FR-024; Cancel: nothing
    if (!window.confirm(t('Delete {name}?', { name: personName(lead) }))) return
    const leadId = lead.id // the Lead whose question was confirmed
    delayedDelete.start({
      name: null, // not kept: the bar builds it with personName when it is shown (015 research.md §4)
      // Sent by the timer after the wait (US8-1). stillHere(): the page is still shown.
      send: async (stillHere) => {
        try {
          await api.del(`/leads/${leadId}`)
          if (stillHere()) navigate('/leads')
        } catch (err) {
          if (stillHere()) await handleFailure(err) // US8-6, FR-025
        }
      },
    })
  }

  if (notFound) return <NotFound />

  if (!lead) {
    return (
      <section>
        <p>
          <Link to="/leads">{t('← Back to Leads')}</Link>
        </p>
        {loadError ? (
          <p className="alert alert-error">{tm(loadError)}</p>
        ) : (
          <p className="muted">{t('Loading…')}</p>
        )}
      </section>
    )
  }

  const isConverted = lead.stage === 'Converted'
  const isNotAFit = lead.stage === 'Not a fit'
  // A button needs the state AND the right. A converted Lead is read-only: no action (FR-021).
  // Only an open Lead can be converted (FR-011).
  const canEdit = !isConverted && lead.allowed?.edit
  const canDelete = !isConverted && lead.allowed?.delete
  const canConvert = !isConverted && !isNotAFit && lead.allowed?.convert
  return (
    <section>
      <p>
        <Link to="/leads">{t('← Back to Leads')}</Link>
      </p>

      {messages.length > 0 && (
        <div className="alert alert-error top-message" role="alert">
          {messages.map((message, i) => (
            <p key={i} className="alert-line">
              {tm(message)}
            </p>
          ))}
        </div>
      )}

      <div className="page-header">
        <h1 ref={headingRef} tabIndex={-1}>
          {personName(lead)}
        </h1>
        {(canEdit || canDelete || canConvert) && (
          <div className="header-actions">
            {canEdit && (
              <Link
                to={`/leads/${lead.id}/edit`}
                className="btn btn-primary"
                aria-disabled={locked || undefined}
                onClick={(event) => {
                  if (locked) event.preventDefault()
                  else startAction()
                }}
              >
                <EditIcon />
                {t('Edit')}
              </Link>
            )}
            {canEdit && isNotAFit && (
              <button type="button" className="btn" ref={reopenButtonRef}
                onClick={() => openDialog('reopen')} disabled={locked}>
                {t('Reopen')}
              </button>
            )}
            {canEdit && !isNotAFit && (
              <button type="button" className="btn" ref={notAFitButtonRef}
                onClick={() => openDialog('not-a-fit')} disabled={locked}>
                {t('Mark as Not a fit')}
              </button>
            )}
            {canConvert && (
              <Link
                to={`/leads/${lead.id}/convert`}
                className="btn"
                aria-disabled={locked || undefined}
                onClick={(event) => {
                  if (locked) event.preventDefault()
                  else startAction()
                }}
              >
                {t('Convert')}
              </Link>
            )}
            {canDelete && (
              <button type="button" className="btn btn-danger" ref={delayedDelete.deleteButtonRef}
                onClick={handleDelete} disabled={locked}>
                <DeleteIcon />
                {t('Delete')}
              </button>
            )}
          </div>
        )}
      </div>

      {delayedDelete.phase === 'waiting' && (
        <UndoBar
          name={personName(lead)}
          onUndo={delayedDelete.undo}
          buttonRef={delayedDelete.undoButtonRef}
        />
      )}

      <div className="card">
        <dl className="detail-grid">
          <Detail label={t('Company')} value={lead.company} />
          <Detail label={t('Job title')} value={lead.job_title} />
          <Detail
            label={t('Email')}
            value={lead.email && <a href={`mailto:${lead.email}`}>{lead.email}</a>}
          />
          <Detail label={t('Phone')} value={lead.phone} />
          <Detail label={t('Stage')} value={tw('lead_stages', lead.stage)} />
          {isNotAFit && (
            <>
              <Detail label={t('Reason')} value={tw('not_a_fit_reasons', lead.not_a_fit_reason)} />
              <Detail
                label={t('Note')}
                value={lead.not_a_fit_note && (
                  <span className="pre-wrap">{lead.not_a_fit_note}</span>
                )}
              />
            </>
          )}
          <Detail label={t('Source')} value={tw('lead_sources', lead.source)} />
          <Detail
            label={t('Description')}
            value={lead.description && <span className="pre-wrap">{lead.description}</span>}
          />
          <Detail label={t('Owner')} value={lead.owner.full_name} />
          <Detail label={t('Created')} value={formatDateTime(lead.created_at)} />
          <Detail label={t('Last changed')} value={formatDateTime(lead.updated_at)} />
          {isConverted && (
            <>
              <Detail label={t('Converted by')} value={lead.converted_by?.full_name} />
              <Detail label={tw('dates', 'Converted')} value={formatDateTime(lead.converted_at)} />
              <Detail
                label={t('Account')}
                value={<LinkedRecord link={lead.converted_account} path="/accounts" />}
              />
              <Detail
                label={t('Contact')}
                value={<ContactLink link={lead.converted_contact} />}
              />
              <Detail
                label={t('Opportunity')}
                value={<LinkedRecord link={lead.converted_opportunity} path="/opportunities" />}
              />
            </>
          )}
        </dl>
      </div>

      {dialog === 'not-a-fit' && (
        <NotAFitDialog
          onConfirm={dialogRequest('not-a-fit')}
          onClose={handleDialogClose}
          returnFocus={notAFitButtonRef.current}
        />
      )}
      {dialog === 'reopen' && (
        <LeadReopenDialog
          onConfirm={dialogRequest('reopen')}
          onClose={handleDialogClose}
          returnFocus={reopenButtonRef.current}
        />
      )}
    </section>
  )
}

// One link of a converted Lead (FR-022): null -> "—", { available: false } -> "Not available"
// (no name, no link), else the record's name as a link.
function LinkedRecord({ link, path }) {
  const { t } = useLanguage()
  if (!link) return <span className="muted">—</span>
  if (!link.available) return <span className="muted">{t('Not available')}</span>
  return <Link to={`${path}/${link.id}`}>{link.name}</Link>
}

function Detail({ label, value }) {
  return (
    <>
      <dt>{label}</dt>
      <dd>{value || <span className="muted">—</span>}</dd>
    </>
  )
}
