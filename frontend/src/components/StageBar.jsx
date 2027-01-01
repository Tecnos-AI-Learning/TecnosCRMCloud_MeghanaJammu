// The stage bar of an Opportunity or a Lead (012; research.md §1, §4 to §6): the steps as dots on a line and the end mark
// (Lost, Not a fit) beside them. The rules are in stageBar.js. The bar saves nothing: it only tells the page which stage
// was clicked, and the page has the actions, the questions and the messages.
// - kind: "lead" or "opportunity". stages: the list of the server, in order. stage: the stored English stage.
// - canEdit, canConvert: the rights. locked: the page is busy, or a delete waits. Then what can be clicked is disabled.
// - onChoose(stage, element): the English stage, and the element that was clicked (for the focus after Cancel).
// - convertTo, onConvert: only for a Lead. "Converted" is a link to the Convert page; onConvert is called when it is
//   followed. While locked it is aria-disabled and does not navigate, like the Convert link at the top of the page.
// - savedStage: the English stage after a click that saved at once, otherwise null.
// - What can be clicked is a real button (or the link). Everything else is text, also for a user without the right.
// - One double click or double tap never changes the stage twice (FR-011): the second click of a double click is ignored
//   (event.detail above 1), and for half a second after the stage of the record changed every click or tap (1), because a
//   phone may count each tap as 1. This holds for every change, also after a question (the second tap on "Reopen" must
//   not hit "Move to …"), but not for the first display. An ignored click on the link does not navigate. The keyboard
//   (0) always works.
// - Screen reader: a group named "Stage"; aria-current on the current stage; "New, finished" on a finished one; and one
//   hidden role="status", always there and empty at first, so "Stage changed to …" is read when it comes.
// - Phone (useIsPhone, up to 767 px; FR-017 to FR-020): instead of the dots the name of the current stage, "Step 3 of 5",
//   small segments (only decoration), "Move to …" for the next stage and the button "Other stages" with a list of
//   everything else that can be clicked. The clicks, the link and the lock follow the same rules as on a PC.
//   - The list is closed at first. Escape closes it with the focus on its button, and it closes when the stage of the
//     record changes. It stays open behind a question, so Cancel finds the clicked entry again, and while locked.
// - The hidden sentence is the same element in both forms, so a change of the window's size does not read it again.
//
// e.g. <StageBar kind="opportunity" stages={stages} stage={o.stage} canEdit={o.allowed.edit} locked={busy}
//        savedStage={savedStage} onChoose={(stage, element) => …} />

import { useId, useLayoutEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { useLanguage } from '../i18n/language.jsx'
import { useIsPhone } from '../screen.js'
import { stageBar } from '../stageBar.js'
import { EndMarkIcon, FinishedIcon, OpenListIcon } from './Icons.jsx'

// So long after a change of the stage the next click or tap is ignored, as for "Done" (009 research.md §8).
const CHANGED_PAUSE_MS = 500

// What can be clicked, in both forms: the link to the Convert page or a button.
function StageAction({ item, convertTo, onConvertClick, onStageClick, className, children }) {
  if (item.opensConvert) {
    return (
      <Link to={convertTo} className={className} aria-disabled={item.disabled || undefined} onClick={onConvertClick}>
        {children}
      </Link>
    )
  }
  return (
    <button type="button" className={className} disabled={item.disabled}
      onClick={(event) => onStageClick(event, item.stage)}>
      {children}
    </button>
  )
}

export default function StageBar({
  kind,
  stages,
  stage,
  canEdit,
  canConvert,
  locked,
  savedStage,
  convertTo,
  onConvert,
  onChoose,
}) {
  const { t, tw } = useLanguage()
  const isPhone = useIsPhone()
  const shownStage = useRef(stage) // the stage of the last display
  const changedAt = useRef(null) // performance.now() of the last change of the stage; null = none since the first display

  // A layout effect: it runs before the buttons can be clicked again.
  useLayoutEffect(() => {
    if (shownStage.current === stage) return
    shownStage.current = stage
    changedAt.current = performance.now()
  }, [stage])

  // Phone: the stage at which "Other stages" was opened; null = closed. Another stage closes the list.
  const [openedAt, setOpenedAt] = useState(null)
  if (openedAt !== null && openedAt !== stage) setOpenedAt(null)
  const listOpen = openedAt === stage
  const listId = useId()
  const listButtonRef = useRef(null)

  const { steps, endMark, stepNumber, next, others } = stageBar({ kind, stages, stage, canEdit, canConvert, locked })

  function nameOf(englishStage) {
    return kind === 'lead' ? tw('lead_stages', englishStage) : tw('opportunity_stages', englishStage)
  }

  function isSecondClick(event) {
    if (event.detail > 1) return true
    const inPause = changedAt.current !== null && performance.now() - changedAt.current < CHANGED_PAUSE_MS
    return event.detail === 1 && inPause
  }

  function handleConvertClick(event) {
    if (locked || isSecondClick(event)) event.preventDefault()
    else onConvert?.()
  }

  function handleStageClick(event, clickedStage) {
    if (!isSecondClick(event)) onChoose(clickedStage, event.currentTarget)
  }

  const clicks = { convertTo, onConvertClick: handleConvertClick, onStageClick: handleStageClick }

  // The dot and the name of one stage. A finished one is read as one sentence instead of its name.
  function dotAndName(item) {
    return (
      <>
        <span className="stage-bar__dot" aria-hidden="true">
          {item === endMark ? item.current && <EndMarkIcon /> : item.finished && <FinishedIcon />}
        </span>
        <span className="stage-bar__name" aria-hidden={item.finished || undefined}>
          {nameOf(item.stage)}
        </span>
        {item.finished && (
          <span className="visually-hidden">{t('{stage}, finished', { stage: nameOf(item.stage) })}</span>
        )}
      </>
    )
  }

  // PC and tablet, one stage: a link, a button or text.
  function stageItem(item) {
    if (!item.canClick) {
      // "step" only for a step: the end mark is not one.
      const current = item === endMark ? true : 'step'
      return (
        <span className="stage-bar__item" aria-current={item.current ? current : undefined}>
          {dotAndName(item)}
        </span>
      )
    }
    return (
      <StageAction item={item} {...clicks} className="stage-bar__item stage-bar__item--action">
        {dotAndName(item)}
      </StageAction>
    )
  }

  function dotsForm() {
    return (
      <>
        <ol className="stage-bar__steps">
          {steps.map((step) => (
            <li
              key={step.stage}
              className={`stage-bar__step${step.finished ? ' stage-bar__step--finished' : ''}${step.current ? ' stage-bar__step--current' : ''}`}
            >
              {stageItem(step)}
            </li>
          ))}
        </ol>
        <div className={`stage-bar__end${endMark.current ? ' stage-bar__end--current' : ''}`}>{stageItem(endMark)}</div>
      </>
    )
  }

  function handleEscape(event) {
    if (event.key !== 'Escape' || !listOpen) return
    event.preventDefault()
    event.stopPropagation()
    setOpenedAt(null)
    listButtonRef.current?.focus()
  }

  function phoneForm() {
    return (
      <>
        <div className="stage-bar__now">
          <span className="stage-bar__now-name">
            {endMark.current && <EndMarkIcon />}
            {nameOf(stage)}
          </span>
          {stepNumber !== null && (
            <span className="muted">{t('Step {step} of {count}', { step: stepNumber, count: steps.length })}</span>
          )}
        </div>
        <div className="stage-bar__segments" aria-hidden="true">
          {steps.map((step) => (
            <span
              key={step.stage}
              className={`stage-bar__segment${step.finished || step.current ? ' stage-bar__segment--filled' : ''}`}
            />
          ))}
        </div>
        {(next || others.length > 0) && (
          <div onKeyDown={handleEscape}>
            <div className="stage-bar__buttons">
              {next && (
                <StageAction item={next} {...clicks} className="btn btn-primary">
                  {t('Move to {stage}', { stage: nameOf(next.stage) })}
                </StageAction>
              )}
              {others.length > 0 && (
                <button type="button" className="btn" ref={listButtonRef} disabled={locked}
                  aria-expanded={listOpen} aria-controls={listOpen ? listId : undefined}
                  onClick={() => setOpenedAt(listOpen ? null : stage)}>
                  {t('Other stages')}
                  <OpenListIcon />
                </button>
              )}
            </div>
            {listOpen && others.length > 0 && (
              <ul id={listId} className="move-to__list" aria-label={t('Other stages')}>
                {others.map((item) => (
                  <li key={item.stage}>
                    <StageAction item={item} {...clicks} className="move-to__stage stage-bar__choice">
                      {nameOf(item.stage)}
                    </StageAction>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </>
    )
  }

  return (
    <div className={`stage-bar${isPhone ? ' stage-bar--phone' : ''}`} role="group" aria-label={t('Stage')}>
      {isPhone ? phoneForm() : dotsForm()}
      <p className="visually-hidden" role="status">
        {savedStage && t('Stage changed to {stage}.', { stage: nameOf(savedStage) })}
      </p>
    </div>
  )
}
