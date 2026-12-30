// The Not a fit question on a Lead's page (004 US3-1, US3-2, FR-008, FR-020; research.md §11),
// on the shared ActionDialog, as 003's LostDialog. Nothing page-specific lives here.
// - A reason drop-down (none chosen at first; the reasons in the spec's order from
//   GET /api/choices/lead-lists) and a note, each inside a .form-field (so the 16 px phone rule
//   reaches them). If the reasons cannot be loaded, the message is shown inside the dialog; the
//   next opening asks again (a failed load is not remembered, leadChoices.js).
// - onConfirm({ not_a_fit_reason, not_a_fit_note }) is the caller's request and returns its
//   promise; onClose({ result } | { error } | { cancelled: true }) and returnFocus: see
//   ActionDialog, which also has the answer handling (stay open on 422, 409 try_again, lost
//   connection, 500 or above; close on 403, 404 and every other 409), the focus and the "busy"
//   rules.
//
// e.g. {open && <NotAFitDialog onConfirm={(body) => api.post(`/leads/${id}/not-a-fit`, body)}
//        onClose={handleClose} returnFocus={button} />}

import { useEffect, useId, useRef, useState } from 'react'
import { useLanguage } from '../i18n/language.jsx'
import { loadNotAFitReasons } from '../leadChoices.js'
import ActionDialog from './ActionDialog.jsx'
import FieldError from './FieldError.jsx'

export default function NotAFitDialog({ onConfirm, onClose, returnFocus }) {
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
    loadNotAFitReasons()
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
      title={t('Mark as Not a fit')}
      confirmLabel={t('Mark as Not a fit')}
      fieldRefs={{ not_a_fit_reason: reasonRef, not_a_fit_note: noteRef }}
      listError={listError}
      send={() => onConfirm({ not_a_fit_reason: reason || null, not_a_fit_note: note })}
      onClose={onClose}
      returnFocus={returnFocus}
    >
      {({ fieldErrors }) => (
        <>
          <div className="form-field">
            <label htmlFor={`${id}-reason`}>{t('Reason')}</label>
            <select id={`${id}-reason`} ref={reasonRef} value={reason}
              onChange={(e) => setReason(e.target.value)}
              aria-invalid={Boolean(fieldErrors.not_a_fit_reason)}>
              <option value="">{t('Choose a reason')}</option>
              {reasons.map((r) => (
                <option key={r} value={r}>
                  {tw('not_a_fit_reasons', r)}
                </option>
              ))}
            </select>
            <FieldError message={fieldErrors.not_a_fit_reason} />
          </div>
          <div className="form-field">
            <label htmlFor={`${id}-note`}>{t('Note')}</label>
            <textarea id={`${id}-note`} ref={noteRef} rows={3} value={note}
              onChange={(e) => setNote(e.target.value)}
              aria-invalid={Boolean(fieldErrors.not_a_fit_note)} />
            <FieldError message={fieldErrors.not_a_fit_note} />
          </div>
        </>
      )}
    </ActionDialog>
  )
}
