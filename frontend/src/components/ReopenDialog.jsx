// The reopen question (003 US2-11, US3-6, US3-7, FR-018, FR-024; research.md §14), shared by the
// Opportunity's page (phase 3) and the board (phase 4). Nothing page-specific lives here.
// - An open-stage choice inside a .form-field (the open stages from GET /api/choices/stages),
//   none chosen at first, or `initialStage` already chosen (the board, where the card was
//   moved to that stage). If the stages cannot be loaded, the message is shown inside the
//   dialog; the next opening asks again.
// - Once a stage is chosen, the warning for the closed stage the screen shows (`closedStage`):
//   Won  -> "Reopen this Opportunity in <stage>? Its closed date will be cleared."
//   Lost -> "Reopen this Opportunity in <stage>? Its closed date, lost reason and note will be
//           cleared."
// - onConfirm({ stage }) is the caller's request and returns its promise; onClose and
//   returnFocus: see ActionDialog, which also has the answer handling, focus and "busy" rules.
//
// e.g. {open && <ReopenDialog closedStage={o.stage}
//        onConfirm={(body) => api.post(`/opportunities/${id}/reopen`, body)}
//        onClose={handleClose} returnFocus={button} />}

import { useEffect, useId, useRef, useState } from 'react'
import { useLanguage } from '../i18n/language.jsx'
import { loadOpenStages } from '../opportunityChoices.js'
import ActionDialog from './ActionDialog.jsx'
import FieldError from './FieldError.jsx'

// `closedStage` is the stored English stage; `stage` comes as it is shown (015). `t` is from useLanguage().
function warningFor(t, closedStage, stage) {
  if (closedStage === 'Lost') {
    return t(
      'Reopen this Opportunity in {stage}? Its closed date, lost reason and note will be cleared.',
      { stage },
    )
  }
  return t('Reopen this Opportunity in {stage}? Its closed date will be cleared.', { stage })
}

export default function ReopenDialog({ closedStage, initialStage = '', onConfirm, onClose, returnFocus }) {
  const { t, tw } = useLanguage()
  const [stages, setStages] = useState([])
  const [listError, setListError] = useState(null)
  const [stage, setStage] = useState(initialStage)
  const stageRef = useRef(null)
  const id = useId()

  useEffect(() => {
    let cancelled = false
    loadOpenStages()
      .then((list) => {
        if (!cancelled) setStages(list)
      })
      .catch((err) => {
        if (!cancelled) setListError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [])

  // A stage given by the caller stays a choice even before (or without) the loaded list.
  const names = stages.map((s) => s.name)
  if (initialStage && !names.includes(initialStage)) names.unshift(initialStage)

  return (
    <ActionDialog
      title={t('Reopen')}
      confirmLabel={t('Reopen')}
      fieldRefs={{ stage: stageRef }}
      listError={listError}
      send={() => onConfirm({ stage: stage || null })}
      onClose={onClose}
      returnFocus={returnFocus}
    >
      {({ fieldErrors }) => (
        <>
          <div className="form-field">
            <label htmlFor={`${id}-stage`}>{t('Reopen in stage')}</label>
            <select id={`${id}-stage`} ref={stageRef} value={stage}
              onChange={(e) => setStage(e.target.value)}
              aria-invalid={Boolean(fieldErrors.stage)}>
              {!initialStage && <option value="">{t('Choose a stage')}</option>}
              {names.map((stageName) => (
                <option key={stageName} value={stageName}>
                  {tw('opportunity_stages', stageName)}
                </option>
              ))}
            </select>
            <FieldError message={fieldErrors.stage} />
          </div>
          <p className="dialog-warning" aria-live="polite">
            {stage ? warningFor(t, closedStage, tw('opportunity_stages', stage)) : ''}
          </p>
        </>
      )}
    </ActionDialog>
  )
}
