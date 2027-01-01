// An Opportunity's page (/opportunities/:id; 003 US1-11, US3-1..US3-7, US3-19, US4-1, US4-2,
// FR-002, FR-004, FR-016..FR-019, FR-024; research.md §14): every field, the Account (a link,
// or "Account not available" without a link when the user may not see it), the probability of
// its stage, the Forecast of an open one (007 FR-002), "Overdue" when overdue, the owner's full name and when it was created and last
// changed, in Japan time.
// - Actions: Edit; an open one offers "Mark as Won" (window.confirm, then POST …/won) and
//   "Mark as Lost" (the shared LostDialog); a closed one offers "Reopen" (the shared
//   ReopenDialog) instead; Delete ("Delete <name>? Its Activities will be deleted too.", 009
//   FR-013). Each button also needs the right (005 FR-026, US5-9): opportunity.allowed from the
//   server, `edit` (all except Delete) and `delete`. Without it the button is not there.
// - Under the name, its buttons and "Undo": the stage bar (012, StageBar.jsx), when the stages are loaded; if that fails
//   there is only no bar, without a message. A click on an open stage of an open Opportunity is saved at once
//   (POST …/move). Won and Lost do the same as their buttons, and an open stage of a closed one opens Reopen with this
//   stage chosen. The bar is locked like the buttons at the top.
// - Before the details: "Prepare me for a visit" (008), only when the server says that the AI can be used (user.ai).
//   It has no key of its own: this page has one (the id), so another record gives a new one, and the summary survives
//   a new fetch of the record. The same key as the Activities section next to it would break both. During a delete's
//   wait it cannot be used, and a running request is dropped.
// - After the details: the Activities section (009 FR-008). It loads by itself, and an open form
//   in it survives a new fetch of the record, because the old page stays and the section's key is
//   only the record's id. It is disabled only during a delete's wait, not by a running Won.
// - While a Won, Lost, Reopen or Delete request or a move from the stage bar runs (and while the
//   record is fetched again after a refusal), the page's action buttons cannot be used.
// - The message area at the top (role="alert", above the name) shows a refused or failed
//   action. It stays through the new fetch and is cleared when the next action starts (Edit,
//   Mark as Won, Mark as Lost, Reopen, Delete, a stage in the bar) or another page opens.
// - After a refusal, also of a delete (403, or 409 such as already_won) the record
//   is fetched again while the old page stays visible; if that fetch fails (lost connection,
//   server error) the old page and the message stay, and the fetch's message is added. A 404,
//   of the action or of that fetch, shows only the not-found page (deleted by someone else).
// - A lost connection or a status of 500 or above on Mark as Won, Delete or a move from the bar:
//   the message is shown and the record is not fetched again. (In the dialogs these, and 409 try_again, keep the dialog
//   open; see ActionDialog.)
// - Focus: Cancel / Escape in a dialog -> back on the button that opened it, at the top or in the
//   bar (dialog.element), or on the page heading when that button is gone (012 research §3);
//   after a success or a new fetch -> the page heading. Also the page heading (phase 8 review,
//   research §14) when Mark as Won, Delete or a move from the bar fails with a lost connection or
//   a status of 500 or above.
// - Delete goes to /opportunities, or back to the Account's page when the router state has
//   { fromAccountId } (set by the Account's section, T072). The "board" links go to
//   /opportunities, the board.
// - Delete (004 phase 6, T069: 004 US8-1..US8-3, US8-6, FR-037, FR-038): after the question
//   is confirmed, the delete waits 5 seconds with "Deleting <name>… Undo" (useDelayedDelete,
//   UndoBar) and only then is sent; during the wait and until the answer is handled, Edit, Mark
//   as Won, Mark as Lost, Reopen and Delete cannot be used. A failure after the wait goes to
//   handleFailure, like every other action (since 005 stop 4a a refused delete also fetches the
//   record again, so a button without its right goes away; the buttons stay locked until then).
//   Leaving the page during the wait deletes nothing;
//   leaving after the delete was sent does not move the user to another page.

import { useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import ActivitiesSection from '../components/ActivitiesSection.jsx'
import { DeleteIcon, EditIcon } from '../components/Icons.jsx'
import LostDialog from '../components/LostDialog.jsx'
import RecordNotFound from '../components/RecordNotFound.jsx'
import ReopenDialog from '../components/ReopenDialog.jsx'
import StageBar from '../components/StageBar.jsx'
import UndoBar from '../components/UndoBar.jsx'
import VisitSummary from '../components/VisitSummary.jsx'
import { useLanguage } from '../i18n/language.jsx'
import { mark } from '../i18n/translate.js'
import { formatYen } from '../money.js'
import { loadStages } from '../opportunityChoices.js'
import { useDelayedDelete } from '../useDelayedDelete.js'

// A record id is a positive whole number: /opportunities/abc is not an Opportunity.
const ID_PATTERN = /^[1-9][0-9]*$/

// A refusal after which the record is fetched again (someone else may have changed it).
const REFUSALS_THAT_RELOAD = new Set([403, 409])

function NotFound() {
  return <RecordNotFound backTo="/opportunities" backLabel="Opportunities" />
}

export default function OpportunityDetailPage() {
  const { id } = useParams()
  if (!ID_PATTERN.test(id)) return <NotFound />
  // key: a different id gives a fresh page.
  return <OpportunityDetail key={id} id={id} />
}

function OpportunityDetail({ id }) {
  const { user } = useAuth()
  const { t, tm, tw, formatDate, formatDateTime } = useLanguage()
  const location = useLocation()
  const fromAccountId = location.state?.fromAccountId
  const back = fromAccountId
    ? { to: `/accounts/${fromAccountId}`, label: mark('← Back to the Account') }
    : { to: '/opportunities', label: mark('← Back to Opportunities') }

  const navigate = useNavigate()
  const [opportunity, setOpportunity] = useState(null)
  const [loadError, setLoadError] = useState(null)
  const [notFound, setNotFound] = useState(false)
  const [messages, setMessages] = useState([]) // the top message area
  const [busy, setBusy] = useState(false)
  // null, or { name: 'lost' or 'reopen', element: the clicked one, stage: the one chosen in the bar for Reopen }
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
      .get(`/opportunities/${id}`)
      .then((o) => {
        if (!cancelled) setOpportunity(o)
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
    loadStages()
      .then((list) => {
        if (!cancelled) setStages(list)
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

  // After an action succeeded: show the saved Opportunity from the answer.
  function showSaved(saved) {
    setOpportunity(saved)
    setBusy(false)
    focusHeading()
  }

  // After an action failed (Won, Delete, a move from the bar, or a dialog that closed with an error). The page stays
  // locked until the end, so nothing can be started on an old state.
  async function handleFailure(err) {
    if (err.status === 404) {
      setNotFound(true) // deleted by someone else: only the not-found page (US3-19)
      return
    }
    setMessages([err.message])
    if (REFUSALS_THAT_RELOAD.has(err.status)) {
      // The old page stays visible while the record is fetched again.
      try {
        const fresh = await api.get(`/opportunities/${id}`)
        if (mounted.current) setOpportunity(fresh)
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

  async function handleWon() {
    startAction()
    if (!window.confirm(t('Mark this Opportunity as Won?'))) return // FR-016; Cancel: nothing
    setBusy(true)
    try {
      showSaved(await api.post(`/opportunities/${opportunity.id}/won`))
    } catch (err) {
      await handleFailure(err)
    }
  }

  // `stage` only for Reopen from the bar: it is already chosen in the question.
  function openDialog(name, element, stage) {
    startAction()
    setDialog({ name, element, stage })
  }

  // A click in the stage bar (012), which offers only what the state and the rights allow.
  async function chooseStage(stage, element) {
    if (opportunity.is_closed) return openDialog('reopen', element, stage)
    if (stage === 'Won') return handleWon()
    if (stage === 'Lost') return openDialog('lost', element)
    startAction()
    setBusy(true)
    try {
      const saved = await api.post(`/opportunities/${opportunity.id}/move`, { stage })
      showSaved(saved)
      setSavedStage(saved.stage)
    } catch (err) {
      await handleFailure(err)
    }
  }

  // The request of a dialog. The page is busy while it runs; when the dialog stays open after
  // a failure (422, try_again, lost connection, 500 or above) the page is usable again behind it.
  function dialogRequest(action) {
    return async (body) => {
      setBusy(true)
      try {
        return await api.post(`/opportunities/${opportunity.id}/${action}`, body)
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
    const name = opportunity.name
    // FR-004, 009 FR-013; Cancel: nothing
    if (!window.confirm(t('Delete {name}? Its Activities will be deleted too.', { name }))) return
    const opportunityId = opportunity.id // the Opportunity whose question was confirmed
    delayedDelete.start({
      name,
      // Sent by the timer after the wait (004 US8-1). stillHere(): the page is still shown.
      send: async (stillHere) => {
        try {
          await api.del(`/opportunities/${opportunityId}`)
          if (stillHere()) navigate(fromAccountId ? `/accounts/${fromAccountId}` : '/opportunities')
        } catch (err) {
          // Awaited: the buttons stay locked until the record is here again (005 US5-8).
          if (stillHere()) await handleFailure(err) // 004 US8-6, FR-025
        }
      },
    })
  }

  if (notFound) return <NotFound />

  if (!opportunity) {
    return (
      <section>
        <p>
          <Link to={back.to}>{t(back.label)}</Link>
        </p>
        {loadError ? (
          <p className="alert alert-error">{tm(loadError)}</p>
        ) : (
          <p className="muted">{t('Loading…')}</p>
        )}
      </section>
    )
  }

  const o = opportunity
  // The rights from the server (005 FR-026); the state is checked at each button.
  const canEdit = o.allowed?.edit
  const canDelete = o.allowed?.delete
  return (
    <section>
      <p>
        <Link to={back.to}>{t(back.label)}</Link>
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
          {o.name}
        </h1>
        {(canEdit || canDelete) && (
          <div className="header-actions">
            {canEdit && (
              <Link
                to={`/opportunities/${o.id}/edit`}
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
            {canEdit && o.is_closed && (
              <button type="button" className="btn"
                onClick={(event) => openDialog('reopen', event.currentTarget)} disabled={locked}>
                {t('Reopen')}
              </button>
            )}
            {canEdit && !o.is_closed && (
              <>
                <button type="button" className="btn" onClick={handleWon} disabled={locked}>
                  {t('Mark as Won')}
                </button>
                <button type="button" className="btn"
                  onClick={(event) => openDialog('lost', event.currentTarget)} disabled={locked}>
                  {t('Mark as Lost')}
                </button>
              </>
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
          name={delayedDelete.name}
          onUndo={delayedDelete.undo}
          buttonRef={delayedDelete.undoButtonRef}
        />
      )}

      {stages && (
        <StageBar
          kind="opportunity"
          stages={stages}
          stage={o.stage}
          canEdit={canEdit}
          locked={locked}
          savedStage={savedStage}
          onChoose={chooseStage}
        />
      )}

      {user?.ai && (
        <VisitSummary kind="opportunity" recordId={o.id} disabled={delayedDelete.active} />
      )}

      <div className="card">
        <dl className="detail-grid">
          <Detail
            label={t('Account')}
            value={
              o.account ? (
                <Link to={`/accounts/${o.account.id}`}>{o.account.name}</Link>
              ) : (
                t('Account not available')
              )
            }
          />
          <Detail label={t('Stage')} value={tw('opportunity_stages', o.stage)} />
          {!o.is_closed && <Detail label={t('Forecast')} value={tw('forecasts', o.forecast)} />}
          <Detail label={t('Probability')} value={`${o.probability}%`} />
          <Detail label={t('Amount')} value={o.amount === null ? null : formatYen(o.amount)} />
          <Detail
            label={t('Expected close date')}
            value={
              <>
                {formatDate(o.expected_close_date)}
                {o.is_overdue && <span className="overdue-mark">{t('Overdue')}</span>}
              </>
            }
          />
          <Detail label={t('Closed date')} value={formatDate(o.closed_date)} />
          {o.stage === 'Lost' && (
            <>
              <Detail label={t('Lost reason')} value={tw('lost_reasons', o.lost_reason)} />
              <Detail
                label={t('Note')}
                value={o.lost_note && <span className="pre-wrap">{o.lost_note}</span>}
              />
            </>
          )}
          <Detail
            label={t('Description')}
            value={o.description && <span className="pre-wrap">{o.description}</span>}
          />
          <Detail label={t('Owner')} value={o.owner.full_name} />
          <Detail label={t('Created')} value={formatDateTime(o.created_at)} />
          <Detail label={t('Last changed')} value={formatDateTime(o.updated_at)} />
        </dl>
      </div>

      <ActivitiesSection
        key={o.id}
        kind="opportunity"
        recordId={o.id}
        owner={o.owner}
        canLog={o.allowed?.log_activity}
        disabled={delayedDelete.active}
      />

      {dialog?.name === 'lost' && (
        <LostDialog
          onConfirm={dialogRequest('lost')}
          onClose={handleDialogClose}
          returnFocus={dialog.element}
        />
      )}
      {dialog?.name === 'reopen' && (
        <ReopenDialog
          closedStage={o.stage}
          initialStage={dialog.stage}
          onConfirm={dialogRequest('reopen')}
          onClose={handleDialogClose}
          returnFocus={dialog.element}
        />
      )}
    </section>
  )
}

function Detail({ label, value }) {
  return (
    <>
      <dt>{label}</dt>
      <dd>{value || <span className="muted">—</span>}</dd>
    </>
  )
}
