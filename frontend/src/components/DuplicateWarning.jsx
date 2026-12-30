// The duplicate warning of the Account, Contact and Lead create forms (004 US5, FR-026,
// FR-027; research.md §8, §11, §12; T064). Shown only on create, never on edit.
//
// - The heading (the server's message, "This Account may already exist:" ...) and the list
//   only when there are visible matches; the fixed hidden-Account sentence when
//   hidden_account is true; both when both apply.
// - Each match is a link that opens in a new tab (NewTabLink), so nothing typed is lost:
//   Account: name, city, owner. Contact: name, email, and its Account only when the server
//   sent one (the user may see it). Lead: name, company, email.
// - role="alert" and the focus on the box when it appears (useDuplicateWarning).
// - "Save anyway" is type="button"; the form's own Cancel is the only Cancel.
//
// useDuplicateWarning(comparedKey) keeps the warning together with the compared values that
// were checked (research.md §12 (b)): a warning whose values are no longer in the form is
// never shown, so "Save anyway" is never offered for values that were not checked.

import { useCallback, useEffect, useRef, useState } from 'react'
import { useLanguage } from '../i18n/language.jsx'
import { mark } from '../i18n/translate.js'
import NewTabLink from './NewTabLink.jsx'

// Shown with t, here and on the Convert page (015).
export const HIDDEN_ACCOUNT_SENTENCE = mark(
  'An Account with this name already exists, but you do not have access to it. Ask your manager.',
)

// The compared fields of each form, as one text (spec Edge Cases): changing any of them
// removes the warning; changing another field keeps it.
export function comparedKey(values) {
  return JSON.stringify(values)
}

export function useDuplicateWarning(currentKey) {
  const [warning, setWarning] = useState(null) // { message, records, hiddenAccount, key }
  const [focusRequest, setFocusRequest] = useState(0)
  const [wrongField, setWrongField] = useState(null) // { id }, a new object for each request
  const boxRef = useRef(null)
  const keyRef = useRef(currentKey)
  keyRef.current = currentKey

  // A compared field was changed: the warning goes away; the next save checks again.
  useEffect(() => {
    if (warning && warning.key !== currentKey) setWarning(null)
  }, [warning, currentKey])

  // The focus goes to the box when it appears, and back to it when asked.
  useEffect(() => {
    if (focusRequest > 0 && boxRef.current) boxRef.current.focus()
  }, [focusRequest])

  // The focus on a wrong field, after the render: until then the fields are still disabled (005
  // research.md §8), and a disabled field cannot get the focus.
  useEffect(() => {
    if (wrongField) document.getElementById(wrongField.id)?.focus()
  }, [wrongField])

  // Show the warning of a 409 possible_duplicate answer for the values sent (`sentKey`).
  // Nothing is shown when a compared field changed while the request was running.
  const show = useCallback((err, sentKey) => {
    if (sentKey !== keyRef.current) {
      setWarning(null)
      return
    }
    setWarning({
      message: err.message,
      records: err.matches?.records ?? [],
      hiddenAccount: Boolean(err.matches?.hidden_account),
      key: sentKey,
    })
    setFocusRequest((n) => n + 1)
  }, [])

  const clear = useCallback(() => setWarning(null), [])
  const focusBox = useCallback(() => setFocusRequest((n) => n + 1), [])

  // After a refused "Save anyway" with field errors: the focus on the first field with an error, in
  // the order of the form (each field's id is its name).
  const focusFirstError = useCallback((order, fields) => {
    setWrongField({ id: order.find((name) => fields?.[name]) ?? order[0] })
  }, [])

  // Never shown for other values than the checked ones, also before the effect above ran.
  const shown = warning && warning.key === currentKey ? warning : null
  return { warning: shown, boxRef, show, clear, focusBox, focusFirstError }
}

function MatchLine({ kind, record }) {
  const { t, personName } = useLanguage()
  if (kind === 'account') {
    return (
      <>
        <NewTabLink to={`/accounts/${record.id}`}>{record.name}</NewTabLink>
        <span className="duplicate-warning__detail">{t('City: {city}', { city: record.city || '—' })}</span>
        <span className="duplicate-warning__detail">{t('Owner: {name}', { name: record.owner.full_name })}</span>
      </>
    )
  }
  if (kind === 'contact') {
    return (
      <>
        <NewTabLink to={`/contacts/${record.id}`}>{personName(record)}</NewTabLink>
        <span className="duplicate-warning__detail">{record.email || t('No email')}</span>
        {/* The Contact's Account only when the user may see it (FR-027). */}
        {record.account && (
          <span className="duplicate-warning__detail">
            {t('Account:')}{' '}
            <NewTabLink to={`/accounts/${record.account.id}`}>{record.account.name}</NewTabLink>
          </span>
        )}
      </>
    )
  }
  return (
    <>
      <NewTabLink to={`/leads/${record.id}`}>{personName(record)}</NewTabLink>
      <span className="duplicate-warning__detail">{record.company}</span>
      <span className="duplicate-warning__detail">{record.email || t('No email')}</span>
    </>
  )
}

export default function DuplicateWarning({ kind, warning, boxRef, onSaveAnyway, disabled }) {
  const { t, tm } = useLanguage()
  return (
    <div className="duplicate-warning" role="alert" tabIndex={-1} ref={boxRef}>
      {warning.records.length > 0 && (
        <>
          <p className="duplicate-warning__heading">{tm(warning.message)}</p>
          <ul className="duplicate-warning__list">
            {warning.records.map((record) => (
              <li key={record.id}>
                <MatchLine kind={kind} record={record} />
              </li>
            ))}
          </ul>
        </>
      )}
      {warning.hiddenAccount && (
        <p className="duplicate-warning__hidden">{t(HIDDEN_ACCOUNT_SENTENCE)}</p>
      )}
      <p className="duplicate-warning__actions">
        <button type="button" className="btn" onClick={onSaveAnyway} disabled={disabled}>
          {t('Save anyway')}
        </button>
      </p>
    </div>
  )
}
