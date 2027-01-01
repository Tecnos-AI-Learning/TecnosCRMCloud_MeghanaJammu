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
// - Under the name, its buttons and "Undo": the stage bar (012, StageBar.jsx), when the stages are
//   loaded; if that fails there is only no bar, without a message. A click on an open stage of an
//   open Lead is saved at once (PATCH with only opened_stage and stage). Not a fit does the same as
//   its button, Converted the same as the Convert link, and an open stage of a Not a fit Lead opens
//   Reopen with this stage chosen. On a converted Lead nothing can be clicked. The bar is locked
//   like the buttons at the top.
// - Focus and message rules of OpportunityDetailPage.jsx (FR-035): the message area at the top
//   (role="alert", above the name) shows a refused or failed action; it stays through the new
//   fetch and is cleared when the next action starts (Edit, Mark as Not a fit, Convert, Reopen,
//   Delete, a stage in the bar) or another page opens. While an action runs (and while the Lead is
//   fetched again) the buttons cannot be used.
// - Focus: Cancel / Escape in a dialog -> back on the button that opened it, at the top or in the
//   bar (dialog.element, ActionDialog), or on the page heading when that button is gone (012
//   research §3); after a success -> the page heading, because that button is gone (the stage
//   changed).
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
import StageBar from '../components/StageBar.jsx'
import UndoBar from '../components/UndoBar.jsx'
import { useLanguage } from '../i18n/language.jsx'
import { loadLeadLists } from '../leadChoices.js'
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
  // null, or { name: 'not-a-fit' or 'reopen', element: the clicked one, stage: the one chosen in the bar for Reopen }
  const [dialog, setDialog] = useState(null)
  const [stages, setStages] = useState(null) // for the stage bar; null = not loaded, so no bar
  const [savedStage, setSavedStage] = useState(null) // the stage that the last click in the bar saved
  const mounted = useRef(true)
  const headingRef = useRef(null)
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

  // In its own effect: the page does not wait for the bar. A failure is silent; the stage is also in the details.
  useEffect(() => {
    let cancelled = false
    loadLeadLists()
      .then((lists) => {
        if (!cancelled) setStages(lists.stages)
      })
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [])

  function focusHeading() {
    headingRef.current?.focus()
  }

  // A new action on the page clears the last message, and the bar's sentence for a screen reader.
  function startAction() {
    setMessages([])
    setSavedStage(null)
  }

  // After an action succeeded: show the saved Lead from the answer. The clicked button can be gone
  // now (the stage changed), so the focus goes to the page heading.
  function showSaved(saved) {
    setLead(saved)
    setBusy(false)
    focusHeading()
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

  // `stage` only for Reopen from the bar: it is already chosen in the question.
  function openDialog(name, element, stage) {
    startAction()
    setDialog({ name, element, stage })
  }

  // A click in the stage bar (012), which offers only what the state and the rights allow.
  // Converted does not come here: it is a link to the Convert page.
  async function chooseStage(stage, element) {
    if (!lead.is_open) return openDialog('reopen', element, stage)
    if (stage === 'Not a fit') return openDialog('not-a-fit', element)
    startAction()
    setBusy(true)
    try {
      // Only these two, so no other field changes (FR-007). opened_stage: the stage this page shows.
      const saved = await api.patch(`/leads/${lead.id}`, { opened_stage: lead.stage, stage })
      showSaved(saved)
      setSavedStage(saved.stage)
    } catch (err) {
      await handleFailure(err)
    }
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
      showSaved(result)
    } else if (error) {
      setBusy(true)
      handleFailure(error)
    } else if (!dialog.element.isConnected) {
      focusHeading() // cancelled, and the clicked button is gone, e.g. the window is phone-sized now
    }
    // Otherwise cancelled: the dialog put the focus back on the button that opened it.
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
              <button type="button" className="btn"
                onClick={(event) => openDialog('reopen', event.currentTarget)} disabled={locked}>
                {t('Reopen')}
              </button>
            )}
            {canEdit && !isNotAFit && (
              <button type="button" className="btn"
                onClick={(event) => openDialog('not-a-fit', event.currentTarget)} disabled={locked}>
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

      {stages && (
        <StageBar
          kind="lead"
          stages={stages}
          stage={lead.stage}
          canEdit={canEdit}
          canConvert={canConvert}
          locked={locked}
          savedStage={savedStage}
          convertTo={`/leads/${lead.id}/convert`}
          onConvert={startAction}
          onChoose={chooseStage}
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

      {dialog?.name === 'not-a-fit' && (
        <NotAFitDialog
          onConfirm={dialogRequest('not-a-fit')}
          onClose={handleDialogClose}
          returnFocus={dialog.element}
        />
      )}
      {dialog?.name === 'reopen' && (
        <LeadReopenDialog
          initialStage={dialog.stage}
          onConfirm={dialogRequest('reopen')}
          onClose={handleDialogClose}
          returnFocus={dialog.element}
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
