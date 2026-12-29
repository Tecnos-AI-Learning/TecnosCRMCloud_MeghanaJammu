// The Reopen question on a Lead's page (004 US3-3, FR-009, FR-020; research.md §11), on the
// shared ActionDialog, as 003's ReopenDialog. Nothing page-specific lives here.
// - An open-stage choice inside a .form-field (New, Contacted, Qualified from
//   GET /api/choices/lead-lists), none chosen at first. If the stages cannot be loaded, the
//   message is shown inside the dialog; the next opening asks again (leadChoices.js).
// - Once a stage is chosen, the warning
//   "Reopen this Lead in <stage>? Its reason and note will be cleared."
// - onConfirm({ stage }) is the caller's request and returns its promise; onClose and
//   returnFocus: see ActionDialog, which also has the answer handling, focus and "busy" rules.
//   No stage chosen -> the server's "Choose an open stage." next to the choice.
//
// e.g. {open && <LeadReopenDialog onConfirm={(body) => api.post(`/leads/${id}/reopen`, body)}
//        onClose={handleClose} returnFocus={button} />}

import { useEffect, useId, useRef, useState } from 'react'
import { useLanguage } from '../i18n/language.jsx'
import { loadOpenLeadStages } from '../leadChoices.js'
import ActionDialog from './ActionDialog.jsx'
import FieldError from './FieldError.jsx'

export default function LeadReopenDialog({ onConfirm, onClose, returnFocus }) {
  const { t, tw } = useLanguage()
  const [stages, setStages] = useState([])
  const [listError, setListError] = useState(null)
  const [stage, setStage] = useState('')
  const stageRef = useRef(null)
  const id = useId()

  useEffect(() => {
    let cancelled = false
    loadOpenLeadStages()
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
              <option value="">{t('Choose a stage')}</option>
              {stages.map((s) => (
                <option key={s} value={s}>
                  {tw('lead_stages', s)}
                </option>
              ))}
            </select>
            <FieldError message={fieldErrors.stage} />
          </div>
          <p className="dialog-warning" aria-live="polite">
            {stage
              ? t('Reopen this Lead in {stage}? Its reason and note will be cleared.', {
                  stage: tw('lead_stages', stage),
                })
              : ''}
          </p>
        </>
      )}
    </ActionDialog>
  )
}
