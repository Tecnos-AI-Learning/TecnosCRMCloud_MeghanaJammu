// The filters and the sort order of the Opportunities pages, as pure functions (011; the rules:
// specs/011-opportunity-filters/contracts/filters.md). No React, no request, no `window` and no date of the
// device, so Node can test them: frontend/tests/opportunityFilters.test.js (`npm test`).
// - A record is one Opportunity as the server sends it. No function changes what it gets.
// - The filters that apply (data-model.md §1): { stage, owner, account, amountFrom, amountTo, dateFrom,
//   dateTo, overdue }. A wrong limit is never in them.
// - The server decides what is overdue and in which order equal records stand. Dates are compared as text.
// - The defaults (NO_FILTERS) and the four orders (SORTS) stand only here.
// - Kept for Back, Forward and a refresh (data-model.md §4): toSaved, readSaved, isSavedFor and dropUnknown. What was
//   kept has no name of an owner or an Account, only ids, and is checked value by value before it is used.

import { mark } from './i18n/translate.js'

// No filter at all.
export const NO_FILTERS = {
  stage: '',
  owner: null, // { id, name }
  account: null, // { id, name }
  amountFrom: null,
  amountTo: null,
  dateFrom: null,
  dateTo: null,
  overdue: false,
}

// The orders of "Sort by"; the first one is the default. The records come in the order of the server (see
// filterAndSort), so `date_first` compares nothing.
export const SORTS = [
  {
    value: 'date_first',
    label: mark('Expected close date (earliest first)'),
    compare: () => 0,
  },
  {
    value: 'date_last',
    label: mark('Expected close date (latest first)'),
    compare: (a, b) => compareTexts(b.expected_close_date, a.expected_close_date),
  },
  {
    value: 'amount_high',
    label: mark('Amount (highest first)'),
    compare: (a, b) => compareAmounts(a.amount, b.amount, -1),
  },
  {
    value: 'amount_low',
    label: mark('Amount (lowest first)'),
    compare: (a, b) => compareAmounts(a.amount, b.amount, 1),
  },
]

// ---- What is typed in the four fields of the limits (T005) ------------------------------------------------

// The messages of the server for an amount and a date (backend/app/schemas/fields.py), word for word.
const AMOUNT_FORMAT_MESSAGE = mark('Amount must be a whole number of yen, 0 or more.')
const AMOUNT_MAX_MESSAGE = mark('Amount must be at most 999,999,999,999 yen.')
const DATE_MESSAGE = mark('Enter a valid date.')
const AMOUNT_ORDER_MESSAGE = mark('This amount must not be lower than "Amount from".')
const DATE_ORDER_MESSAGE = mark('This date must not be before "Expected close date from".')

const AMOUNT_MAX_DIGITS = 12
const DIGITS = /^[0-9]+$/
const GROUPS_OF_THREE = /^[0-9]{1,3}(,[0-9]{3})+$/
const DATE = /^([0-9]{4})-([0-9]{2})-([0-9]{2})$/

const isAbove = (from, to) => from !== null && to !== null && from > to
const right = (value) => ({ value, error: null })
const wrong = (error) => ({ value: null, error })

// '１，０００' -> { value: 1000, error: null }; '' -> no limit; '1.5' -> its message. The same steps in the same order
// as amount() in fields.py; both sides test the cases of frontend/tests/amount-cases.json. It decides on the text,
// before it becomes a number, so a very long number is no problem.
export function readAmount(text) {
  const typed = text.normalize('NFKC').trim()
  if (!typed) return right(null)
  if (!DIGITS.test(typed) && !GROUPS_OF_THREE.test(typed)) return wrong(AMOUNT_FORMAT_MESSAGE)
  const digits = typed.replaceAll(',', '').replace(/^0+/, '')
  if (digits.length > AMOUNT_MAX_DIGITS) return wrong(AMOUNT_MAX_MESSAGE)
  return right(Number(digits))
}

// The value of an <input type="date">: 'YYYY-MM-DD' or ''. `incomplete` is its validity.badInput: a half-typed or
// impossible date, for which the browser gives ''. The year is from 2000 to 2100, as in the form.
export function readDate(text, incomplete = false) {
  if (incomplete) return wrong(DATE_MESSAGE)
  if (!text) return right(null)
  const [, year, month, day] = (DATE.exec(text) ?? []).map(Number)
  // The last day of the month: day 0 of the next one. NaN, for a text that is no date, is never in a range.
  const lastDay = new Date(Date.UTC(year, month, 0)).getUTCDate()
  const exists = month >= 1 && month <= 12 && day >= 1 && day <= lastDay
  return year >= 2000 && year <= 2100 && exists ? right(text) : wrong(DATE_MESSAGE)
}

// typed: { amountFrom, amountTo, dateFrom, dateTo } as texts, dateFromIncomplete and dateToIncomplete (see readDate).
// -> { limits, errors }, each with the four names. With "from" above "to" neither of the two applies, and the message
// is at "to". The controls decide when a message is shown.
export function readLimits(typed) {
  const read = {
    amountFrom: readAmount(typed.amountFrom),
    amountTo: readAmount(typed.amountTo),
    dateFrom: readDate(typed.dateFrom, typed.dateFromIncomplete),
    dateTo: readDate(typed.dateTo, typed.dateToIncomplete),
  }
  if (isAbove(read.amountFrom.value, read.amountTo.value)) {
    read.amountFrom = right(null)
    read.amountTo = wrong(AMOUNT_ORDER_MESSAGE)
  }
  if (isAbove(read.dateFrom.value, read.dateTo.value)) {
    read.dateFrom = right(null)
    read.dateTo = wrong(DATE_ORDER_MESSAGE)
  }
  const each = (part) => Object.fromEntries(Object.entries(read).map(([name, one]) => [name, part(one)]))
  return { limits: each((one) => one.value), errors: each((one) => one.error) }
}

// The messages that stay while the user types (2026-12-31). Both have the four names: `shown`, the messages at the fields
// now, and `errors`, those of readLimits for the newest texts. A message stays only when it is still exactly the error of
// its field. Another error is not shown yet: a new message comes only when a field is left (D14).
export function keepMessages(shown, errors) {
  return Object.fromEntries(
    Object.entries(shown).map(([name, message]) => [name, errors[name] === message ? message : null]),
  )
}

// ---- The filters that apply, and the order (T006) ---------------------------------------------------------

// Within the limits, which are included; null = no limit on this side. A record without a value (an amount of null)
// is never within a limit.
function isWithin(value, from, to) {
  if (from === null && to === null) return true
  return value !== null && (from === null || value >= from) && (to === null || value <= to)
}

// Does the record match ALL filters that are set? An owner and an Account are found by id, never by name; an
// Account that is not available (null) never matches a chosen one.
export function matches(record, filters) {
  const { stage, owner, account, amountFrom, amountTo, dateFrom, dateTo, overdue } = filters
  return (
    (!stage || record.stage === stage) &&
    (!owner || record.owner.id === owner.id) &&
    (!account || record.account?.id === account.id) &&
    isWithin(record.amount, amountFrom, amountTo) &&
    isWithin(record.expected_close_date, dateFrom, dateTo) &&
    (!overdue || record.is_overdue)
  )
}

// The records that match, as a new list. `records` come in the order of the server: open before closed, then by
// date, name and id. sort() is stable, so equal ones keep this order, and `date_first` needs nothing more.
export function filterAndSort(records, filters, sort) {
  const { compare } = SORTS.find((one) => one.value === sort)
  return records
    .filter((record) => matches(record, filters))
    .sort((a, b) => Number(a.is_closed) - Number(b.is_closed) || compare(a, b))
}

function compareTexts(a, b) {
  if (a === b) return 0
  return a < b ? -1 : 1
}

// direction: 1 = the lower amount first, -1 = the higher one. No amount is last in both.
function compareAmounts(a, b, direction) {
  if (a === null || b === null) return Number(a === null) - Number(b === null)
  return (a - b) * direction
}

// The board as it is shown (T018): every column, also an empty one, with the cards that match, sorted by itself. Its
// number and its total are always those of exactly these cards, an empty amount counts as 0, as in board_service.py.
export function filterBoard(board, filters, sort) {
  const columns = board.columns.map((column) => {
    const cards = filterAndSort(column.cards, filters, sort)
    const total = cards.reduce((sum, card) => sum + (card.amount ?? 0), 0)
    return { ...column, cards, count: cards.length, total }
  })
  return { ...board, columns }
}

// After a saved move: is the card on the fresh, full board, but not shown because of the filters? A card that the
// answer does not contain gives false: nothing may hint at a record that is deleted or hidden now (D13).
export function movedCardIsHidden(board, cardId, filters) {
  const card = board.columns.flatMap((column) => column.cards).find((one) => one.id === cardId)
  return card !== undefined && !matches(card, filters)
}

// The number on the button "Filters", 0 to 5: the filters inside it. The stage is always visible and not counted.
export function countActive({ owner, account, amountFrom, amountTo, dateFrom, dateTo, overdue }) {
  return [
    owner !== null,
    account !== null,
    amountFrom !== null || amountTo !== null,
    dateFrom !== null || dateTo !== null,
    overdue,
  ].filter(Boolean).length
}

// Is anything filtered, also only by the stage?
export function isFiltered(filters) {
  return countActive(filters) > 0 || Boolean(filters.stage)
}

// The choices of `field` ('owner' or 'account') in the loaded records: [{ id, name }], each id once. `chosen`, the one
// that is chosen now ({ id, name } or null), stays a choice when it is not in the records (D11). Sorted by name in
// Japanese order, also on a device with another language, then by id.
export function choicesOf(records, field, chosen) {
  const names = new Map(chosen ? [[chosen.id, chosen.name]] : [])
  for (const record of records) {
    const one = record[field]
    if (one) names.set(one.id, one.full_name ?? one.name)
  }
  return [...names]
    .map(([id, name]) => ({ id, name }))
    .sort((a, b) => a.name.localeCompare(b.name, 'ja') || a.id - b.id)
}

// ---- What the history entry keeps for Back, Forward and a refresh (T028; data-model.md §4) ------------------

const AMOUNT_MAX = 10 ** AMOUNT_MAX_DIGITS - 1

// What a page has: { filters, sort, open }, and `query` (page 'list') or `view` (page 'board').
// -> what is kept: one flat object, the owner and the Account only as ids.
export function toSaved({ filters, sort, open, query, view }, userId, page) {
  return {
    user: userId,
    page,
    sort,
    open,
    ...filters,
    owner: filters.owner?.id ?? null,
    account: filters.account?.id ?? null,
    ...(page === 'list' ? { query } : { view }),
  }
}

// Are these the kept values of this user and this page?
export function isSavedFor(saved, userId, page) {
  return typeof saved === 'object' && saved !== null && saved.user === userId && saved.page === page
}

// The values a page opens with, in the shape that toSaved takes. Values of another user or another page give the
// defaults. Everything else is checked by itself: a broken value gives its default. It never throws. The owner and the
// Account have no name yet; dropUnknown gives it with the first answer.
export function readSaved(saved, userId, page) {
  const kept = isSavedFor(saved, userId, page) ? saved : {}
  const id = (value) => (Number.isInteger(value) && value >= 1 ? { id: value, name: null } : null)
  const amount = (value) => (Number.isInteger(value) && value >= 0 && value <= AMOUNT_MAX ? value : null)
  const date = (value) => (typeof value === 'string' ? readDate(value).value : null)
  const filters = {
    stage: typeof kept.stage === 'string' ? kept.stage : NO_FILTERS.stage, // dropUnknown checks it
    owner: id(kept.owner),
    account: id(kept.account),
    amountFrom: amount(kept.amountFrom),
    amountTo: amount(kept.amountTo),
    dateFrom: date(kept.dateFrom),
    dateTo: date(kept.dateTo),
    overdue: kept.overdue === true,
  }
  if (isAbove(filters.amountFrom, filters.amountTo)) filters.amountFrom = filters.amountTo = null
  if (isAbove(filters.dateFrom, filters.dateTo)) filters.dateFrom = filters.dateTo = null
  const { value: sort } = SORTS.find((one) => one.value === kept.sort) ?? SORTS[0]
  const values = { filters, sort, open: kept.open === true }
  if (page === 'board') return { ...values, view: kept.view === 'mine' ? 'mine' : 'all' }
  // isWellFormed: a broken character could not be sent to the server.
  const isText = typeof kept.query === 'string' && kept.query.isWellFormed()
  return { ...values, query: isText ? kept.query.trim() : '' }
}

// Only for values that came back, with the first answer (D11): an owner or an Account that is not in these records goes
// back to "All"; one that is there gets its name from them. `stages`: the names of the stages. A stage that is not one
// of them goes away too; [] = the stages could not be loaded, or the page has no stage filter.
export function dropUnknown(filters, records, stages) {
  const known = (field) =>
    choicesOf(records, field, null).find((choice) => choice.id === filters[field]?.id) ?? null
  return {
    ...filters,
    stage: stages.includes(filters.stage) ? filters.stage : NO_FILTERS.stage,
    owner: known('owner'),
    account: known('account'),
  }
}
