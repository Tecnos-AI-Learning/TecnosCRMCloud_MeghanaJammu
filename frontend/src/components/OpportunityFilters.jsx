// The filters and "Sort by" of the Opportunities list and board (011 US1 to US3; specs/011-opportunity-filters/
// research.md §0, §4, §5, §9), and next to them the hook with their values.
//
//   const controls = useOpportunityFilters()
//   <OpportunityFilters controls={controls} records={loaded} stages={names} stagesError={message} />
//
// - The hook keeps the filters that APPLY, the order and whether "Filters" is open. The page shows
//   filterAndSort(records, controls.filters, controls.sort).
// - When all values are equal, `filters` stays the SAME object, so nothing is calculated again.
// - The choices for owner and Account come only from `records`, which the server allowed. The names of the chosen
//   ones stay in the memory of the page, so they are still choices when a search does not find them (D11).
// - `stages`: the names of the stages, only on the list. Without it there is no stage filter.
// - `disabled`: only on the board, while a move runs. What is typed and its messages stay.
// - "Clear filters" (also in the page's message for no match) clears the filters and all that is typed, never the
//   order, and puts the focus on "Filters". The two date fields and the amounts are mounted again for it.
// - The state and the messages are English; only what is shown is translated.

import { useEffect, useId, useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import { useLanguage } from '../i18n/language.jsx'
import { mark } from '../i18n/translate.js'
import { choicesOf, countActive, isFiltered, matches, readLimits } from '../opportunityFilters.js'
import FieldError from './FieldError.jsx'

const NO_FILTERS = {
  stage: '',
  owner: null, // { id, name }
  account: null, // { id, name }
  amountFrom: null,
  amountTo: null,
  dateFrom: null,
  dateTo: null,
  overdue: false,
}

const SORTS = [
  { value: 'date_first', label: mark('Expected close date (earliest first)') },
  { value: 'date_last', label: mark('Expected close date (latest first)') },
  { value: 'amount_high', label: mark('Amount (highest first)') },
  { value: 'amount_low', label: mark('Amount (lowest first)') },
]

// The four fields of the limits, with nothing typed and without a message.
const NOTHING_TYPED = { amountFrom: '', amountTo: '', dateFrom: '', dateTo: '' }
const NO_MESSAGES = { amountFrom: null, amountTo: null, dateFrom: null, dateTo: null }

export function useOpportunityFilters() {
  const [filters, setFilters] = useState(NO_FILTERS)
  const [sort, setSort] = useState('date_first')
  const [open, setOpen] = useState(false)
  const [clears, setClears] = useState(0) // how often everything was cleared: the key of the typed fields
  const filtersButtonRef = useRef(null)

  // Some new values; the others stay.
  function change(values) {
    setFilters((current) => {
      const isEqual = Object.entries(values).every(([name, value]) => current[name] === value)
      return isEqual ? current : { ...current, ...values }
    })
  }

  function clear() {
    change(NO_FILTERS)
    setClears((count) => count + 1)
    filtersButtonRef.current?.focus()
  }

  return { filters, change, sort, setSort, open, setOpen, clears, clear, filtersButtonRef }
}

export function ClearFiltersButton({ controls, className, disabled }) {
  const { t } = useLanguage()
  return (
    <button type="button" className={className} disabled={disabled} onClick={controls.clear}
      data-clear-filters="">
      {t('Clear filters')}
    </button>
  )
}

// One list of choices: "All ..." first, then the names as typed.
function ChoiceField({ label, all, choices, chosen, onChoose }) {
  const id = useId()
  return (
    <div className="form-field">
      <label htmlFor={id}>{label}</label>
      <select id={id} value={chosen?.id ?? ''}
        onChange={(event) => onChoose(choices.find((c) => String(c.id) === event.target.value) ?? null)}>
        <option value="">{all}</option>
        {choices.map((choice) => (
          <option key={choice.id} value={choice.id}>
            {choice.name}
          </option>
        ))}
      </select>
    </div>
  )
}

// The finished press (D15, research.md §4). Pressing the mouse takes the focus from a field BEFORE the click. If the typed
// amount applied then, the rows or cards would move under the pointer and the pressed one would not react. So after a
// `mousedown` on something that reacts to a click, the leaving of the field waits until the press is finished:
// - click: first the amount applies, then the click goes on, but only when the pressed element is still in the page.
//   Otherwise nothing opens (a browser would open the link of a removed card). A press on "Clear filters" clears
//   directly, without applying the typed amount first. On a check box the amount applies directly AFTER the click: the
//   browser has already changed the box, and a render before React sees that would undo it;
// - every other end: pointerup or mouseup (after the click, which belongs to the same step of the browser), the window
//   loses the focus, the end of a drag, or the next mousedown. NOT pointercancel: it comes when a drag starts.
// A drag: no row or card may move in the page while it runs. So at dragstart nothing applies yet; the pressed record is
// only compared with what is typed. One that does not match is not dragged, and the amount applies. One that matches is
// dragged, and the amount applies at drop or dragend, AFTER the board has handled the event: the drop can be on a card
// that the amount removes, and React gives no event to an element that is gone.
// The listeners are on the document, because a link of the menu or the header can be pressed too. Without a field that
// was left by the press they do nothing.
//
// `leave` applies what is typed; `stays(id)`: would the record still be shown then? Returns what a field calls when it
// loses the focus.
function useFinishedPress(leave, stays) {
  const leaveRef = useRef(leave)
  const staysRef = useRef(stays)
  const pressRef = useRef(null) // { element, left }: the press that is not finished; left: a field waits for it
  useEffect(() => {
    leaveRef.current = leave
    staysRef.current = stays
  })

  useEffect(() => {
    let dragging = false

    function finish() {
      const press = pressRef.current
      pressRef.current = null
      if (press?.left) flushSync(() => leaveRef.current())
    }

    function handleMouseDown(event) {
      dragging = false // the browser sends no mousedown during a drag
      finish() // a press whose end never reached the page
      // What reacts to a click; on anything else the leaving does not wait.
      const element = event.target instanceof Element
        ? event.target.closest('a[href], button, label, input[type="checkbox"], [data-card-id]')
        : null
      pressRef.current = element && { element, left: false }
    }

    function handleClick(event) {
      const press = pressRef.current
      if (event.target instanceof Element && event.target.closest('[data-clear-filters]')) {
        pressRef.current = null // its own click clears all
        return
      }
      if (event.target instanceof HTMLInputElement) return // a check box: handleUp ends the press
      finish()
      if (!press?.left || press.element.isConnected) return
      event.preventDefault()
      event.stopPropagation()
    }

    // Finger: pointerup comes before mousedown, so there is no press yet and nothing happens.
    function handleUp() {
      const press = pressRef.current
      if (!press) return
      setTimeout(() => {
        if (pressRef.current === press) finish()
      }, 0)
    }

    function handleDragStart(event) {
      const press = pressRef.current
      const pressed = press?.left ? press.element.closest('[data-card-id]') : null
      dragging = !pressed || staysRef.current(Number(pressed.dataset.cardId))
      if (dragging) return
      event.preventDefault() // no drag
      event.stopPropagation() // the board does not hear of it, so no column is marked
      finish()
    }

    function handleDragEnd() {
      dragging = false
      finish()
    }

    function handleWindowBlur() {
      if (!dragging) finish()
    }

    // true: before all other listeners of the page, also those of React. drop and dragend: after them (above).
    document.addEventListener('mousedown', handleMouseDown, true)
    document.addEventListener('click', handleClick, true)
    document.addEventListener('pointerup', handleUp, true)
    document.addEventListener('mouseup', handleUp, true)
    document.addEventListener('dragstart', handleDragStart, true)
    document.addEventListener('drop', handleDragEnd)
    document.addEventListener('dragend', handleDragEnd)
    window.addEventListener('blur', handleWindowBlur)
    return () => {
      document.removeEventListener('mousedown', handleMouseDown, true)
      document.removeEventListener('click', handleClick, true)
      document.removeEventListener('pointerup', handleUp, true)
      document.removeEventListener('mouseup', handleUp, true)
      document.removeEventListener('dragstart', handleDragStart, true)
      document.removeEventListener('drop', handleDragEnd)
      document.removeEventListener('dragend', handleDragEnd)
      window.removeEventListener('blur', handleWindowBlur)
      pressRef.current = null
    }
  }, [])

  return function handleBlur() {
    if (pressRef.current) pressRef.current.left = true
    else leaveRef.current()
  }
}

// "Amount from / to" and "Expected close date from / to". They keep what is TYPED; `onLimits` gets only what applies.
// `matchesWith(id, limits)`: does this record match the other filters and these limits?
// - A date applies at every change that makes it complete and right. An amount applies when its field is left, or
//   with Enter (not the Enter that ends a Japanese input).
// - A message appears when a field is left, never while typing, and goes away as soon as that value is right. Every
//   later change is read with the amounts as they were when they were left.
function LimitFields({ onLimits, matchesWith }) {
  const { t } = useLanguage()
  const id = useId()
  const [typed, setTyped] = useState(NOTHING_TYPED)
  const [messages, setMessages] = useState(NO_MESSAGES)
  // The newest texts, also before the next render, and the amounts as they were when a field was left.
  const texts = useRef(NOTHING_TYPED)
  const amounts = useRef({ amountFrom: '', amountTo: '' })
  const dateFromRef = useRef(null)
  const dateToRef = useRef(null)

  function read(amountTexts) {
    return readLimits({
      ...texts.current,
      ...amountTexts,
      dateFromIncomplete: dateFromRef.current.validity.badInput,
      dateToIncomplete: dateToRef.current.validity.badInput,
    })
  }

  // Applies what is right. `left`: a field was left, so every message is shown; otherwise messages only go away.
  function apply(left) {
    const { limits, errors } = read(amounts.current)
    onLimits(limits)
    setMessages((shown) =>
      left
        ? errors
        : Object.fromEntries(Object.entries(shown).map(([name, message]) => [name, errors[name] && message])),
    )
  }

  function leave() {
    const { amountFrom, amountTo } = texts.current
    amounts.current = { amountFrom, amountTo }
    apply(true)
  }

  const handleBlur = useFinishedPress(leave, (cardId) => matchesWith(cardId, read().limits))

  function type(name, text) {
    texts.current = { ...texts.current, [name]: text }
    setTyped(texts.current)
  }

  // What the input and its message need to belong together.
  const fieldProps = (name) => ({
    id: `${id}-${name}`,
    value: typed[name],
    'aria-invalid': Boolean(messages[name]),
    'aria-describedby': messages[name] ? `${id}-${name}-error` : undefined,
    onBlur: handleBlur,
  })

  function amountField(name, label) {
    return (
      <div className="form-field">
        <label htmlFor={`${id}-${name}`}>{label}</label>
        <input type="text" inputMode="numeric" {...fieldProps(name)}
          onChange={(event) => type(name, event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter' && !event.nativeEvent.isComposing) leave()
          }} />
        <FieldError message={messages[name]} id={`${id}-${name}-error`} />
      </div>
    )
  }

  function dateField(name, label, ref) {
    return (
      <div className="form-field">
        <label htmlFor={`${id}-${name}`}>{label}</label>
        <input type="date" ref={ref} {...fieldProps(name)}
          onChange={(event) => {
            type(name, event.target.value)
            apply(false)
          }}
          // A half date that is emptied gives no change event, because its value was empty before too.
          onKeyUp={() => {
            if (messages[name]) apply(false)
          }} />
        <FieldError message={messages[name]} id={`${id}-${name}-error`} />
      </div>
    )
  }

  return (
    <>
      {amountField('amountFrom', t('Amount from (¥)'))}
      {amountField('amountTo', t('Amount to (¥)'))}
      {dateField('dateFrom', t('Expected close date from'), dateFromRef)}
      {dateField('dateTo', t('Expected close date to'), dateToRef)}
    </>
  )
}

export default function OpportunityFilters({ controls, records, stages, stagesError, disabled }) {
  const { t, tw } = useLanguage()
  const id = useId()
  const { filters, change, sort, setSort, open, setOpen } = controls
  const active = countActive(filters)

  function matchesWith(cardId, limits) {
    const record = records.find((one) => one.id === cardId)
    return !record || matches(record, { ...filters, ...limits })
  }

  return (
    <fieldset className="opportunity-filters" disabled={disabled}>
      <div className="opportunity-filters__row">
        <div className="form-field opportunity-filters__sort">
          <label htmlFor={`${id}-sort`}>{t('Sort by')}</label>
          <select id={`${id}-sort`} value={sort} onChange={(event) => setSort(event.target.value)}>
            {SORTS.map((choice) => (
              <option key={choice.value} value={choice.value}>
                {t(choice.label)}
              </option>
            ))}
          </select>
        </div>
        {stages && (
          <div className="form-field">
            <label htmlFor={`${id}-stage`}>{t('Stage')}</label>
            <select id={`${id}-stage`} value={filters.stage}
              onChange={(event) => change({ stage: event.target.value })}
              aria-describedby={stagesError ? `${id}-stage-error` : undefined}>
              <option value="">{t('All stages')}</option>
              {stages.map((stage) => (
                <option key={stage} value={stage}>
                  {tw('opportunity_stages', stage)}
                </option>
              ))}
            </select>
            <FieldError message={stagesError} id={`${id}-stage-error`} />
          </div>
        )}
        <div className="opportunity-filters__buttons">
          <button type="button" className="btn opportunity-filters__toggle" ref={controls.filtersButtonRef}
            aria-expanded={open} aria-controls={`${id}-fields`} onClick={() => setOpen(!open)}>
            {active > 0 ? t('Filters ({count})', { count: active }) : t('Filters')}
          </button>
          {isFiltered(filters) && <ClearFiltersButton controls={controls} className="btn" />}
        </div>
      </div>

      {/* hidden, not removed: what is typed and its messages are still there when it opens again. */}
      <div className="opportunity-filters__fields" id={`${id}-fields`} hidden={!open}>
        <ChoiceField label={t('Owner')} all={t('All owners')} chosen={filters.owner}
          choices={choicesOf(records, 'owner', filters.owner)}
          onChoose={(owner) => change({ owner })} />
        <ChoiceField label={t('Account')} all={t('All Accounts')} chosen={filters.account}
          choices={choicesOf(records, 'account', filters.account)}
          onChoose={(account) => change({ account })} />
        {/* The key: "Clear filters" also empties wrong amounts and half-typed dates. */}
        <LimitFields key={controls.clears} onLimits={change} matchesWith={matchesWith} />
        <label className="opportunity-filters__overdue">
          <input type="checkbox" checked={filters.overdue}
            onChange={(event) => change({ overdue: event.target.checked })} />
          {t('Overdue only')}
        </label>
      </div>
    </fieldset>
  )
}
