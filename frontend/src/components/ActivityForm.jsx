// The form of an Activity inside the Activities section (009 US1-1..US1-7, US1-15, US1-16, US5-3,
// US5-4, US2-6, FR-003..FR-006, FR-011, FR-019; research.md §8). It keeps nothing itself: the typed values, the
// running save and the last failure are in ActivitiesSection, so no load can empty the form.
// - values: { type, activity_date, text, next_action, due_date }, all text; onChange(name, value).
// - onSave(dateErrors): dateErrors is null, or { field: message } for a half-typed or impossible
//   date. The browser gives an empty value for such a date, so the server could not see it.
// - failure: null or { fields, messages, notFound } (formFailure below), a NEW object for every
//   failed save. Field errors are next to their fields. Any other messages are directly above
//   "Save" and "Cancel", with role="alert"; for a deleted record notFoundLink is part of it.
// - saving: the whole fieldset is disabled, so nothing typed during the save can be lost when the
//   form closes (research.md §8 (p)).
// - Focus: when the form opens, the text field. After a failed save the first wrong field, or
//   "Save" when no field is wrong. The section sets `failure` and `saving` together, so the fields
//   and "Save" are enabled again when the effect runs (a disabled one cannot get the focus).
// - myDayOwner: the name of the record's owner when it is not the user, else null. With a next
//   action (not only spaces) the form says in whose My Day the follow-up will appear. Always null
//   until My Day exists (MY_DAY_EXISTS in ActivitiesSection).
// - disabled (the five-second wait of the record's delete): nothing can be used and the focus is
//   not moved, also not later.
// - roughNote: the props of RoughNote.jsx, or null without the AI (008). It stands above the fields and is none of
//   them: it is not in FIELD_ORDER, never saved, and the focus still goes to the text field.

import { Fragment, useEffect, useId, useRef } from 'react'
import { Link } from 'react-router-dom'
import { ACTIVITY_TYPES } from '../activityTypes.js'
import { useLanguage } from '../i18n/language.jsx'
import { mark } from '../i18n/translate.js'
import FieldError from './FieldError.jsx'
import { SaveIcon } from './Icons.jsx'
import RoughNote from './RoughNote.jsx'

// The form's fields in their order on the screen, for "the first wrong field".
const FIELD_ORDER = ['type', 'activity_date', 'text', 'next_action', 'due_date']
const DATE_FIELDS = ['activity_date', 'due_date']
const DATE_INVALID_MESSAGE = mark('Enter a valid date.')

// What the form shows for a failed save. An error on a field the form does not have (`record`)
// becomes a message above the buttons, so it never disappears silently. `messages` is a list in
// English: each one is translated by itself where it is shown (015 research.md §2).
export function formFailure(error) {
  const fields = {}
  const others = []
  for (const [name, message] of Object.entries(error.fields ?? {})) {
    if (FIELD_ORDER.includes(name)) fields[name] = message
    else others.push(message)
  }
  const hasFieldError = Object.keys(fields).length > 0
  return {
    fields,
    messages: others.length > 0 || hasFieldError ? others : [error.message],
    notFound: error.status === 404,
  }
}

export default function ActivityForm({
  values,
  onChange,
  onSave,
  onCancel,
  saving,
  failure,
  disabled,
  myDayOwner,
  notFoundLink,
  roughNote,
}) {
  const { t, tm, tw } = useLanguage()
  const formId = useId()
  const inputs = useRef({}) // field name -> its element
  const saveButtonRef = useRef(null)
  const footRef = useRef(null)
  const fields = failure?.fields ?? {}

  // The form opened.
  useEffect(() => {
    if (!disabled) inputs.current.text?.focus()
    // Runs once per opening.
  }, [])

  // A save failed. Only when `failure` changes: a failure that came while the section was
  // disabled does not move the focus afterwards either.
  useEffect(() => {
    if (!failure || disabled) return
    const firstWrong = FIELD_ORDER.find((name) => failure.fields[name])
    if (firstWrong) {
      inputs.current[firstWrong]?.focus()
      return
    }
    // The message and the buttons are one block: scroll to both, so the message is seen.
    saveButtonRef.current?.focus({ preventScroll: true })
    footRef.current?.scrollIntoView({ block: 'nearest' })
  }, [failure])

  function handleSubmit(event) {
    event.preventDefault()
    if (disabled || saving) return
    const dateErrors = {}
    for (const name of DATE_FIELDS) {
      if (inputs.current[name]?.validity.badInput) dateErrors[name] = DATE_INVALID_MESSAGE
    }
    onSave(Object.keys(dateErrors).length > 0 ? dateErrors : null)
  }

  // What every field has in common.
  const field = (name) => ({
    id: `${formId}-${name}`,
    ref: (element) => {
      inputs.current[name] = element
    },
    value: values[name],
    onChange: (event) => onChange(name, event.target.value),
    'aria-invalid': Boolean(fields[name]),
  })

  return (
    <form className="card activity-form" onSubmit={handleSubmit} noValidate>
      {/* One fieldset, so the whole form is disabled at once; the typed values stay in it. */}
      <fieldset className="activity-form__fields" disabled={disabled || saving}>
        <legend className="visually-hidden">{t('Log activity')}</legend>

        {roughNote && <RoughNote {...roughNote} />}

        <div className="activity-form__row">
          <div className="form-field">
            <label htmlFor={`${formId}-type`}>{t('Type')}</label>
            <select {...field('type')}>
              {ACTIVITY_TYPES.map((type) => (
                <option key={type} value={type}>
                  {tw('activity_types', type)}
                </option>
              ))}
            </select>
            <FieldError message={fields.type} />
          </div>
          <div className="form-field">
            <label htmlFor={`${formId}-activity_date`}>{t('Date')}</label>
            <input type="date" {...field('activity_date')} />
            <FieldError message={fields.activity_date} />
          </div>
        </div>

        <div className="form-field">
          <label htmlFor={`${formId}-text`}>{t('Text')}</label>
          <textarea rows={3} {...field('text')} />
          <FieldError message={fields.text} />
        </div>

        <div className="activity-form__row">
          <div className="form-field">
            <label htmlFor={`${formId}-next_action`}>{t('Next action')}</label>
            <input type="text" {...field('next_action')} />
            <FieldError message={fields.next_action} />
          </div>
          <div className="form-field">
            <label htmlFor={`${formId}-due_date`}>{t('Due date')}</label>
            <input type="date" {...field('due_date')} />
            <FieldError message={fields.due_date} />
          </div>
        </div>

        {/* Always there, so a screen reader reads the sentence when it appears. */}
        <div aria-live="polite">
          {myDayOwner && values.next_action.trim() !== '' && (
            <p className="activity-form__my-day">
              {t("This follow-up will appear in {name}'s My Day.", { name: myDayOwner })}
            </p>
          )}
        </div>

        <div ref={footRef}>
          {failure?.messages.length > 0 && (
            <div className="alert alert-error activity-message" role="alert">
              {failure.messages.map((message, i) => (
                <Fragment key={i}>
                  {i > 0 && ' '}
                  {tm(message)}
                </Fragment>
              ))}
              {failure.notFound && (
                <>
                  {' '}
                  <Link to={notFoundLink.to}>{t(notFoundLink.label)}</Link>
                </>
              )}
            </div>
          )}
          <div className="form-actions activity-form__actions">
            <button type="submit" className="btn btn-primary" ref={saveButtonRef} disabled={saving}>
              <SaveIcon />
              {saving ? t('Saving…') : t('Save')}
            </button>
            <button type="button" className="btn" onClick={onCancel} disabled={saving}>
              {t('Cancel')}
            </button>
          </div>
        </div>
      </fieldset>
    </form>
  )
}
