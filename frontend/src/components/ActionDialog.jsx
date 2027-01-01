// The frame shared by the Lost and Reopen dialogs (003 FR-024, research.md §14). It holds no
// page- or board-specific code: the caller sends the request and decides what happens after
// the dialog closes, so the Opportunity's page (phase 3) and the board (phase 4) use it alike.
//
// - A native <dialog> opened with showModal(): the rest of the page cannot be used meanwhile.
// - When it opens, the focus goes to the first field (the first entry of fieldRefs).
// - Escape (the dialog's `cancel` event) counts as Cancel. Cancel closes the dialog and puts
//   the focus back on `returnFocus` (the element that opened it), then calls
//   onClose({ cancelled: true }).
// - In the first 500 ms after the opening, a click or tap on Confirm is ignored (012 FR-011, research.md §4): the second
//   tap of a double tap on a stage must not confirm a question that nobody has read. Enter and Space always work.
// - Confirm calls send(), which returns the promise of the request. While it runs, Confirm and
//   Cancel are disabled and Escape does nothing (no double clicks, no "cancelled" action that
//   is saved anyway). Then, by the answer:
//   - success: the dialog closes and onClose({ result }) gets the saved Opportunity;
//   - 403, 404 and every 409 except try_again: the dialog closes and onClose({ error }) hands the
//     error to the caller, which shows the message and decides about a reload and the focus;
//   - 422, 409 try_again (two saves blocked each other and nothing was saved; 005 FR-049), a lost
//     connection (network_error), any status of 500 or above, or anything else: the dialog STAYS
//     OPEN with everything typed and its buttons work again; field errors are shown next to their
//     fields (fieldErrors, given to children), any other message at the top of the dialog. The
//     focus goes to the first field with an error, else to the first field.
// - listError: the message when the dialog's own list (lost reasons, stages) could not be
//   loaded; shown at the top. The caller mounts a new dialog for each opening, so opening it
//   again asks for the list again.
// - 015: `title` and `confirmLabel` come already translated from the calling dialog; the messages come in English
//   and are translated here.
//
// e.g. <ActionDialog title="Mark as Lost" confirmLabel="Mark as Lost"
//        fieldRefs={{ lost_reason: reasonRef, lost_note: noteRef }} listError={listError}
//        send={() => onConfirm(values)} onClose={onClose} returnFocus={button}>
//        {({ fieldErrors }) => <>…fields…</>}
//      </ActionDialog>

import { useEffect, useId, useRef, useState } from 'react'
import { useLanguage } from '../i18n/language.jsx'

// Answers after which the dialog closes and the caller takes over (FR-024). Decided by the CODE
// for try_again: the same question can be sent again (005 FR-049).
const CLOSING_STATUSES = new Set([403, 404, 409])

// So long after the opening a click or tap on Confirm is ignored, as after a change in StageBar.jsx.
const OPENED_PAUSE_MS = 500

function closesTheDialog(err) {
  return CLOSING_STATUSES.has(err.status) && err.code !== 'try_again'
}

export default function ActionDialog({
  title,
  confirmLabel,
  fieldRefs,
  listError,
  send,
  onClose,
  returnFocus,
  children,
}) {
  const { t, tm } = useLanguage()
  const dialogRef = useRef(null)
  const busyRef = useRef(false) // read by the native listeners below
  const openedAt = useRef(null) // performance.now() at the opening
  const [busy, setBusy] = useState(false)
  const [fieldErrors, setFieldErrors] = useState({})
  const [message, setMessage] = useState(null)
  const titleId = useId()

  const fieldNames = Object.keys(fieldRefs)
  const focusField = (name) => fieldRefs[name ?? fieldNames[0]]?.current?.focus()

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog.open) dialog.showModal()
    openedAt.current = performance.now()
    focusField()
    // While a request runs, Escape must not close the dialog. Stopping the keydown itself
    // (before the browser turns it into a `cancel`) works even when the focus has left the
    // disabled Confirm button.
    function blockEscapeWhileBusy(event) {
      if (event.key === 'Escape' && busyRef.current) event.preventDefault()
    }
    document.addEventListener('keydown', blockEscapeWhileBusy, true)
    return () => {
      document.removeEventListener('keydown', blockEscapeWhileBusy, true)
      if (dialog.open) dialog.close()
    }
    // Runs once per opening; the caller mounts a new dialog each time.
  }, [])

  function setRunning(value) {
    busyRef.current = value
    setBusy(value)
  }

  function close() {
    if (dialogRef.current?.open) dialogRef.current.close()
  }

  function cancel() {
    if (busyRef.current) return
    close()
    returnFocus?.focus()
    onClose({ cancelled: true })
  }

  // Escape: the browser's own closing is stopped; it counts as Cancel (when not busy).
  function handleCancelEvent(event) {
    event.preventDefault()
    cancel()
  }

  // detail: 1 or more for a click or tap, 0 for the keyboard (also Enter in a field). An ignored click does not submit.
  function handleConfirmClick(event) {
    const inPause = openedAt.current !== null && performance.now() - openedAt.current < OPENED_PAUSE_MS
    if (event.detail >= 1 && inPause) event.preventDefault()
  }

  async function handleSubmit(event) {
    event.preventDefault()
    if (busyRef.current) return
    setMessage(null)
    setFieldErrors({})
    setRunning(true)
    try {
      const result = await send()
      close()
      onClose({ result })
    } catch (err) {
      if (closesTheDialog(err)) {
        close()
        onClose({ error: err })
        return
      }
      // Stays open with everything typed.
      setRunning(false)
      const known = Object.fromEntries(
        Object.entries(err.fields ?? {}).filter(([name]) => fieldNames.includes(name)),
      )
      const firstWithError = fieldNames.find((name) => known[name])
      if (firstWithError) {
        setFieldErrors(known)
      } else {
        setMessage(err.message)
      }
      focusField(firstWithError)
    }
  }

  return (
    <dialog
      ref={dialogRef}
      className="action-dialog"
      aria-labelledby={titleId}
      onCancel={handleCancelEvent}
    >
      <h2 id={titleId}>{title}</h2>
      {listError && (
        <p className="alert alert-error dialog-message" role="alert">
          {tm(listError)}
        </p>
      )}
      {message && (
        <p className="alert alert-error dialog-message" role="alert">
          {tm(message)}
        </p>
      )}
      <form onSubmit={handleSubmit} noValidate>
        {children({ fieldErrors, busy })}
        <div className="form-actions dialog-actions">
          <button type="submit" className="btn btn-primary" onClick={handleConfirmClick} disabled={busy}>
            {busy ? t('Saving…') : confirmLabel}
          </button>
          <button type="button" className="btn" onClick={cancel} disabled={busy}>
            {t('Cancel')}
          </button>
        </div>
      </form>
    </dialog>
  )
}
