// "Rough note" and "Fill in with AI" at the top of the "Log activity" form (008 US4; research.md §14, §16, §18).
// It keeps nothing itself: everything is in ActivitiesSection.jsx, whose "Save" and "Cancel" must be able to end a
// running request. ActivityForm.jsx passes the props on.
// - note, onNoteChange(text). The note is never saved. Enter makes a new line. Only the server checks it.
// - working, failure: of useAiRequest. failure.note is the message at the field; every other one stands above the button.
// - result: what the last answer did, in English (marked in ActivitiesSection.jsx), or null.
// - madeByAi: an answer has changed this form, so "Made by AI. Please check." is shown until it is closed (D30), next to
//   the result or alone.
// - onStart(): sends the note. Both buttons have type="button", so they never save.
// - Focus and screen reader as in VisitSummary.jsx: no answer moves the focus, aria-disabled keeps it on the button, and
//   the places for the messages are always in the page, so each message is read once. The fieldset of the form disables
//   everything here during a save and a delete.

import { useId, useRef } from 'react'
import { useLanguage } from '../i18n/language.jsx'
import { ignoreSecondClick } from '../useAiRequest.js'
import FieldError from './FieldError.jsx'
import { FillInIcon } from './Icons.jsx'

export default function RoughNote({
  note,
  onNoteChange,
  working,
  failure,
  result,
  madeByAi,
  onStart,
}) {
  const { t, tm } = useLanguage()
  const id = useId()
  const buttonRef = useRef(null)
  const errorId = failure?.note ? `${id}-error` : undefined

  // event.detail: 2 or more = the next click of a double click, 0 = the keyboard (as in VisitSummary.jsx).
  function press(event) {
    if (event.detail > 1) return
    ignoreSecondClick() // also while the AI works: the answer can come between the two clicks
    if (working) return
    onStart()
  }

  function tryAgain(event) {
    buttonRef.current.focus()
    press(event)
  }

  return (
    <div className="rough-note">
      <div className="form-field">
        <label htmlFor={`${id}-note`}>{t('Rough note')}</label>
        <textarea
          id={`${id}-note`}
          rows={3}
          value={note}
          onChange={(event) => onNoteChange(event.target.value)}
          aria-invalid={Boolean(errorId)}
          aria-describedby={errorId ? `${id}-hint ${errorId}` : `${id}-hint`}
        />
        <p className="field-hint muted" id={`${id}-hint`}>
          {t('Write a few words. The AI fills in the form, and you check it before you save.')}
        </p>
        {/* Always there, so a screen reader reads the message when it appears: the focus stays on the button. */}
        <div role="alert">
          <FieldError id={errorId} message={failure?.note} />
        </div>
      </div>

      <div className={failure?.message ? 'alert alert-error ai-message' : undefined}>
        <p className="alert-line" role="alert">
          {failure?.message && tm(failure.message)}
        </p>
        {failure?.tryAgain && (
          <button type="button" className="btn" onClick={tryAgain}>
            {t('Try again')}
          </button>
        )}
      </div>
      <p className="rough-note__result" role="status">
        {result && <span>{t(result)}</span>}
        {result && madeByAi && ' '}
        {madeByAi && <span>{t('Made by AI. Please check.')}</span>}
      </p>

      <div className="ai-start">
        <button type="button" className="btn ai-button" ref={buttonRef} onClick={press}
          aria-disabled={working || undefined}>
          <FillInIcon />
          {t('Fill in with AI')}
        </button>
        <p className="ai-start__status muted" role="status">
          {working && t('The AI is working…')}
        </p>
      </div>
    </div>
  )
}
