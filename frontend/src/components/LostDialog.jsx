// The lost reason question (003 US3-3, US3-4, FR-017, FR-024; research.md §14), shared by the
// Opportunity's page (phase 3) and the board (phase 4). Nothing page-specific lives here.
// - A reason drop-down (none chosen at first; the reasons in the spec's order from
//   GET /api/choices/lost-reasons) and a note, each inside a .form-field (so the 16 px phone
//   rule reaches them). If the reasons cannot be loaded, the message is shown inside the
//   dialog; the next opening asks again (a failed load is not remembered, opportunityChoices.js).
// - onConfirm({ lost_reason, lost_note }) is the caller's request and returns its promise;
//   onClose({ result } | { error } | { cancelled: true }) and returnFocus: see ActionDialog.
// The answer handling, focus and the "busy" rules are in ActionDialog.
//
// e.g. {open && <LostDialog onConfirm={(body) => api.post(`/opportunities/${id}/lost`, body)}
//        onClose={handleClose} returnFocus={button} />}

import { useEffect, useId, useRef, useState } from 'react'
import { useLanguage } from '../i18n/language.jsx'
import { loadLostReasons } from '../opportunityChoices.js'
import ActionDialog from './ActionDialog.jsx'
import FieldError from './FieldError.jsx'

export default function LostDialog({ onConfirm, onClose, returnFocus }) {
  const { t, tw } = useLanguage()
  const [reasons, setReasons] = useState([])
  const [listError, setListError] = useState(null)
  const [reason, setReason] = useState('')
  const [note, setNote] = useState('')
  const reasonRef = useRef(null)
  const noteRef = useRef(null)
  const id = useId()

  useEffect(() => {
    let cancelled = false
    loadLostReasons()
      .then((list) => {
        if (!cancelled) setReasons(list)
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
      title={t('Mark as Lost')}
      confirmLabel={t('Mark as Lost')}
      fieldRefs={{ lost_reason: reasonRef, lost_note: noteRef }}
      listError={listError}
      send={() => onConfirm({ lost_reason: reason || null, lost_note: note })}
      onClose={onClose}
      returnFocus={returnFocus}
    >
      {({ fieldErrors }) => (
        <>
          <div className="form-field">
            <label htmlFor={`${id}-reason`}>{t('Lost reason')}</label>
            <select id={`${id}-reason`} ref={reasonRef} value={reason}
              onChange={(e) => setReason(e.target.value)}
              aria-invalid={Boolean(fieldErrors.lost_reason)}>
              <option value="">{t('Choose a reason')}</option>
              {reasons.map((r) => (
                <option key={r} value={r}>
                  {tw('lost_reasons', r)}
                </option>
              ))}
            </select>
            <FieldError message={fieldErrors.lost_reason} />
          </div>
          <div className="form-field">
            <label htmlFor={`${id}-note`}>{t('Note')}</label>
            <textarea id={`${id}-note`} ref={noteRef} rows={3} value={note}
              onChange={(e) => setNote(e.target.value)}
              aria-invalid={Boolean(fieldErrors.lost_note)} />
            <FieldError message={fieldErrors.lost_note} />
          </div>
        </>
      )}
    </ActionDialog>
  )
}
