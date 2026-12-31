// "Prepare me for a visit" and the summary, on the pages of an Opportunity and an Account (008 US1, US3, US5, US6;
// research.md §16, §17, §19, §20).
// - kind: 'opportunity' or 'account', with recordId. The page shows it only when user.ai is there, and is itself a new
//   one for another record (its key is the id). So the summary and a running request survive a new load of the record or
//   of the user, and are gone with the page. Nothing is saved.
// - disabled (delayedDelete.active of the page): a running request is dropped, and no button can be used. Nothing here
//   moves the focus then: it belongs to "Undo".
// - The old summary stays until the new one is there, also when the new one fails.
// - The message stands directly above the button, never below it.
// - Four parts: the AI wrote three, and "Open next actions" is a list of the app from what users typed. All of it is
//   plain text and never goes through t, tm or tw. Only the three parts of the AI have `lang`. On an Account an open
//   next action also has the name of its Opportunity, as typed; on an Opportunity the server sends null.
// - The summary stays in the language of its click. While the app is in the other language, a hint says so (D33). It
//   comes only from the values that are here, and it is not there while a new summary is made.
// - Focus: no answer moves it. While the AI works the button has aria-disabled, so it keeps the focus. "Try again" goes
//   away when it is pressed, so before that the focus goes to the main button.
// - Screen reader: two places that are always in the page, so a new text in them is read once: role="status" for the
//   start and the end, role="alert" for a failure. "The summary is ready." is only for them.

import { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'
import { useLanguage } from '../i18n/language.jsx'
import { useAiRequest } from '../useAiRequest.js'
import { VisitIcon } from './Icons.jsx'

export default function VisitSummary({ kind, recordId, disabled }) {
  const { language, t, tm, formatDate } = useLanguage()
  const { working, failure, start, drop } = useAiRequest()
  const [summary, setSummary] = useState(null) // the last answer of the server
  const [ready, setReady] = useState(false) // a summary has just come, for the screen reader
  const buttonRef = useRef(null)

  useEffect(() => {
    if (disabled) drop()
  }, [disabled])

  // event.detail: 2 or more = the next click of a double click, ignored also when the first request has already
  // failed (as "Show more", 013). 0 = the keyboard, always works.
  function ask(event) {
    if (event.detail > 1 || disabled || working) return
    setReady(false)
    start(
      (signal) =>
        api.post('/ai/visit-summary', { [`${kind}_id`]: recordId, language }, { signal }),
      (answer) => {
        setSummary(answer)
        setReady(true)
      },
    )
  }

  function tryAgain(event) {
    buttonRef.current.focus()
    // The message goes away, so the second click of a double click lands on something else: it takes no focus away.
    document.addEventListener(
      'mousedown',
      (next) => {
        if (next.detail > 1) next.preventDefault()
      },
      { once: true },
    )
    ask(event)
  }

  return (
    <div className="visit-summary">
      <div className={failure ? 'alert alert-error visit-summary__message' : undefined}>
        <p className="alert-line" role="alert">
          {failure && tm(failure.message)}
        </p>
        {failure?.tryAgain && (
          <button type="button" className="btn" onClick={tryAgain} disabled={disabled}>
            {t('Try again')}
          </button>
        )}
      </div>

      <div className="visit-summary__start">
        <button type="button" className="btn ai-button" ref={buttonRef} onClick={ask}
          disabled={disabled} aria-disabled={working || undefined}>
          <VisitIcon />
          {t('Prepare me for a visit')}
        </button>
        <p className="visit-summary__status muted" role="status">
          {working && t('The AI is working…')}
          {ready && <span className="visually-hidden">{t('The summary is ready.')}</span>}
        </p>
      </div>

      {summary && (
        <div className="card visit-summary__card">
          <h2>{t('Visit summary')}</h2>
          <p className="visit-summary__hint">{t('Made by AI. Please check.')}</p>
          {!working && summary.language !== language && (
            <p className="visit-summary__hint">
              {t(
                'This summary was made before you changed the language. Press the button again for a new one.',
              )}
            </p>
          )}
          {summary.left_out && (
            <p className="visit-summary__hint">
              {t('This record has a lot of data. Some of it was not read for this summary.')}
            </p>
          )}

          <h3>{t('Situation')}</h3>
          <p className="pre-wrap" lang={summary.language}>
            {summary.situation}
          </p>

          <h3>{t('What happened last')}</h3>
          {summary.last_events === null ? (
            <p>{t('No Activities yet.')}</p>
          ) : (
            <p className="pre-wrap" lang={summary.language}>
              {summary.last_events}
            </p>
          )}

          <h3>{t('Open next actions')}</h3>
          <p className="visit-summary__hint">{t('Listed from the Activities, not made by AI.')}</p>
          {summary.open_next_actions.length === 0 ? (
            <p>{t('No open next actions.')}</p>
          ) : (
            <ul className="visit-summary__list">
              {/* The list never changes, so its place is a good key. */}
              {summary.open_next_actions.map((action, i) => (
                <li key={i}>
                  <span className="pre-wrap">{action.next_action}</span>{' '}
                  {action.due_date && (
                    <span className="cell-nowrap">
                      {t('(due {date})', { date: formatDate(action.due_date) })}
                    </span>
                  )}
                  {action.late && <span className="overdue-mark">{t('Late')}</span>}
                  {action.opportunity && (
                    <p>
                      {t('Opportunity:')} {action.opportunity}
                    </p>
                  )}
                </li>
              ))}
            </ul>
          )}

          <h3>{t('Suggestions for the visit')}</h3>
          <p className="pre-wrap" lang={summary.language}>
            {summary.suggestions}
          </p>
        </div>
      )}
    </div>
  )
}
