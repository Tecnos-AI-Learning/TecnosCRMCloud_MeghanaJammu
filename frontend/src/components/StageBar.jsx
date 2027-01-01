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
//   (event.detail above 1), and for half a second after a saved click every click or tap (1), because a phone may count
//   each tap as 1. An ignored click on the link does not navigate. The keyboard (0) always works.
// - Screen reader: a group named "Stage"; aria-current on the current stage; "New, finished" on a finished one; and one
//   hidden role="status", always there and empty at first, so "Stage changed to …" is read when it comes.
// - On a phone it shows nothing yet (its own form comes with T015).
//
// e.g. <StageBar kind="opportunity" stages={stages} stage={o.stage} canEdit={o.allowed.edit} locked={busy}
//        savedStage={savedStage} onChoose={(stage, element) => …} />

import { useLayoutEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import { useLanguage } from '../i18n/language.jsx'
import { useIsPhone } from '../screen.js'
import { stageBar } from '../stageBar.js'
import { EndMarkIcon, FinishedIcon } from './Icons.jsx'

// So long after a saved click the next click or tap is ignored, as for "Done" (009 research.md §8).
const SAVED_PAUSE_MS = 500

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
  const savedAt = useRef(null) // performance.now() of the last saved click

  // A layout effect: it runs before the buttons can be clicked again.
  useLayoutEffect(() => {
    if (savedStage) savedAt.current = performance.now()
  }, [savedStage])

  if (isPhone) return null

  const { steps, endMark } = stageBar({ kind, stages, stage, canEdit, canConvert, locked })

  function nameOf(englishStage) {
    return kind === 'lead' ? tw('lead_stages', englishStage) : tw('opportunity_stages', englishStage)
  }

  function isSecondClick(event) {
    if (event.detail > 1) return true
    const inPause = savedAt.current !== null && performance.now() - savedAt.current < SAVED_PAUSE_MS
    return event.detail === 1 && inPause
  }

  function handleConvertClick(event) {
    if (locked || isSecondClick(event)) event.preventDefault()
    else onConvert?.()
  }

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

  // One stage: a link, a button or text.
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
    if (item.opensConvert) {
      return (
        <Link to={convertTo} className="stage-bar__item stage-bar__item--action"
          aria-disabled={item.disabled || undefined} onClick={handleConvertClick}>
          {dotAndName(item)}
        </Link>
      )
    }
    return (
      <button type="button" className="stage-bar__item stage-bar__item--action" disabled={item.disabled}
        onClick={(event) => {
          if (!isSecondClick(event)) onChoose(item.stage, event.currentTarget)
        }}>
        {dotAndName(item)}
      </button>
    )
  }

  return (
    <div className="stage-bar" role="group" aria-label={t('Stage')}>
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
      <p className="visually-hidden" role="status">
        {savedStage && t('Stage changed to {stage}.', { stage: nameOf(savedStage) })}
      </p>
    </div>
  )
}
