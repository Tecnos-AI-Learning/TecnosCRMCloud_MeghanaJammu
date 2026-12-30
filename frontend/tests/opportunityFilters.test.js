// Tests of src/opportunityFilters.js with Node's own test runner: `npm test` (011 research.md §1).
// The rules: specs/011-opportunity-filters/contracts/filters.md. Every expected result is written by hand.
// The file is imported as a whole, so a missing function makes only its own tests red.

import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { describe, test } from 'node:test'
import * as filters from '../src/opportunityFilters.js'

const AMOUNT_FORMAT = 'Amount must be a whole number of yen, 0 or more.'
const DATE_INVALID = 'Enter a valid date.'
const AMOUNT_ORDER = 'This amount must not be lower than "Amount from".'
const DATE_ORDER = 'This date must not be before "Expected close date from".'

// No filter at all (data-model.md §1), and the four fields as they are when nothing is typed.
const NONE = {
  stage: '', owner: null, account: null,
  amountFrom: null, amountTo: null, dateFrom: null, dateTo: null, overdue: false,
}
const EMPTY = { amountFrom: '', amountTo: '', dateFrom: '', dateTo: '' }
const NO_LIMITS = { amountFrom: null, amountTo: null, dateFrom: null, dateTo: null }
const NO_ERRORS = NO_LIMITS

const KEN = { id: 1, full_name: 'Ken' }
const RIN = { id: 2, full_name: 'Rin' }
const KOBE = { id: 11, name: 'Filter Kobe' }
const OSAKA = { id: 12, name: 'Filter Osaka' }
const NAGOYA = { id: 13, name: 'Filter Nagoya' }

function record(name, values) {
  return {
    id: 100, name, stage: 'New', owner: KEN, account: KOBE, amount: null,
    expected_close_date: '2027-01-10', is_overdue: false, is_closed: false, ...values,
  }
}

// The nine records of quickstart.md section 2, counted from 2026-12-30, in the order of the server: open before
// closed, then by date, name and id.
const NINE = [
  record('K5', { id: 5, stage: 'Proposal', account: OSAKA, expected_close_date: '2026-12-25', is_overdue: true }),
  record('R1', { id: 8, stage: 'Proposal', owner: RIN, account: NAGOYA, amount: 1000000, expected_close_date: '2026-12-26', is_overdue: true }),
  record('K6', { id: 6, stage: 'Proposal', account: OSAKA, amount: 1000000, expected_close_date: '2026-12-27', is_overdue: true }),
  record('K1', { id: 1, stage: 'Negotiation', amount: 999999, expected_close_date: '2027-01-09' }),
  record('R2', { id: 9, owner: RIN, account: NAGOYA, expected_close_date: '2027-01-14' }),
  record('K2', { id: 2, stage: 'Negotiation', amount: 1000000, expected_close_date: '2027-01-19' }),
  record('K4', { id: 4, stage: 'Negotiation', account: OSAKA, amount: 2000001, expected_close_date: '2027-01-19' }),
  record('K3', { id: 3, stage: 'Proposal', amount: 2000000, expected_close_date: '2027-01-29' }),
  record('K7', { id: 7, stage: 'Won', account: OSAKA, amount: 0, expected_close_date: '2027-02-08', is_closed: true }),
]

const names = (records) => records.map((r) => r.name).join(' ')
const found = (chosen, sort = 'date_first', records = NINE) =>
  names(filters.filterAndSort(records, { ...NONE, ...chosen }, sort))

describe('readAmount', () => {
  const cases = JSON.parse(readFileSync(new URL('./amount-cases.json', import.meta.url), 'utf8'))

  test('the shared list has cases', () => {
    assert.ok(cases.length >= 25)
  })

  for (const [text, result] of cases) {
    const name = text.length > 30 ? `${text.length} characters` : JSON.stringify(text)
    test(name, () => {
      const expected = typeof result === 'string' ? { value: null, error: result } : { value: result, error: null }
      assert.deepEqual(filters.readAmount(text), expected)
    })
  }
})

describe('readDate', () => {
  for (const text of [
    '2000-01-01', '2026-12-25', '2100-12-31', '2028-02-29', '2000-02-29', '2026-02-28', '2026-04-30',
  ]) {
    test(`${text} is right`, () => {
      assert.deepEqual(filters.readDate(text), { value: text, error: null })
    })
  }

  for (const text of [
    '0002-12-25', '0020-12-25', '0202-12-25', // while a year is typed
    '1999-12-31', '2101-01-01', '52026-12-25',
    '2026-02-30', '2026-02-29', '2100-02-29', '2026-04-31', '2026-13-01', '2026-00-10', '2026-01-00',
    '2026-1-5', '2026/12/25', '2026-12', ' 2026-12-25', '２０２６-12-25', 'abc',
  ]) {
    test(`${text} is wrong`, () => {
      assert.deepEqual(filters.readDate(text), { value: null, error: DATE_INVALID })
    })
  }

  test('empty is no limit and no error', () => {
    assert.deepEqual(filters.readDate(''), { value: null, error: null })
    assert.deepEqual(filters.readDate('', false), { value: null, error: null })
  })

  test('incomplete is an error, although the browser gives an empty text', () => {
    assert.deepEqual(filters.readDate('', true), { value: null, error: DATE_INVALID })
  })
})

describe('readLimits', () => {
  const read = (typed) => filters.readLimits({ ...EMPTY, ...typed })

  test('nothing typed', () => {
    assert.deepEqual(read({}), { limits: NO_LIMITS, errors: NO_ERRORS })
  })

  test('each limit works without the other', () => {
    assert.deepEqual(read({ amountFrom: '1,000' }), { limits: { ...NO_LIMITS, amountFrom: 1000 }, errors: NO_ERRORS })
    assert.deepEqual(read({ amountTo: '0' }), { limits: { ...NO_LIMITS, amountTo: 0 }, errors: NO_ERRORS })
    assert.deepEqual(read({ dateFrom: '2027-01-09' }), { limits: { ...NO_LIMITS, dateFrom: '2027-01-09' }, errors: NO_ERRORS })
    assert.deepEqual(read({ dateTo: '2027-01-09' }), { limits: { ...NO_LIMITS, dateTo: '2027-01-09' }, errors: NO_ERRORS })
  })

  test('equal limits are right', () => {
    assert.deepEqual(
      read({ amountFrom: '1000000', amountTo: '１，０００，０００', dateFrom: '2027-01-09', dateTo: '2027-01-09' }),
      { limits: { amountFrom: 1000000, amountTo: 1000000, dateFrom: '2027-01-09', dateTo: '2027-01-09' }, errors: NO_ERRORS },
    )
  })

  test('amount "from" above "to": neither applies, the message is at "to", the dates still apply', () => {
    assert.deepEqual(read({ amountFrom: '2000000', amountTo: '1000000', dateFrom: '2027-01-09' }), {
      limits: { ...NO_LIMITS, dateFrom: '2027-01-09' },
      errors: { ...NO_ERRORS, amountTo: AMOUNT_ORDER },
    })
  })

  test('amounts are compared as numbers, not as text', () => {
    assert.deepEqual(read({ amountFrom: '9', amountTo: '10' }).limits, { ...NO_LIMITS, amountFrom: 9, amountTo: 10 })
  })

  test('date "from" after "to": neither applies, the message is at "to", the amounts still apply', () => {
    assert.deepEqual(read({ dateFrom: '2027-01-10', dateTo: '2027-01-09', amountTo: '5' }), {
      limits: { ...NO_LIMITS, amountTo: 5 },
      errors: { ...NO_ERRORS, dateTo: DATE_ORDER },
    })
  })

  test('one wrong and one right: the right one applies', () => {
    assert.deepEqual(read({ amountFrom: '1.5', amountTo: '10', dateFrom: '2027-01-09', dateTo: '1999-01-01' }), {
      limits: { ...NO_LIMITS, amountTo: 10, dateFrom: '2027-01-09' },
      errors: { ...NO_ERRORS, amountFrom: AMOUNT_FORMAT, dateTo: DATE_INVALID },
    })
  })

  test('an incomplete date is wrong at its own field only', () => {
    assert.deepEqual(read({ dateFromIncomplete: true, dateTo: '2027-01-09' }), {
      limits: { ...NO_LIMITS, dateTo: '2027-01-09' },
      errors: { ...NO_ERRORS, dateFrom: DATE_INVALID },
    })
    assert.deepEqual(read({ dateFrom: '2027-01-09', dateToIncomplete: true }), {
      limits: { ...NO_LIMITS, dateFrom: '2027-01-09' },
      errors: { ...NO_ERRORS, dateTo: DATE_INVALID },
    })
  })
})

// Which messages stay while the user types (D14; research.md §5). `shown` are the messages at the fields now, `errors`
// what readLimits says about the newest texts.
describe('keepMessages', () => {
  const keep = (shown, errors) => filters.keepMessages({ ...NO_ERRORS, ...shown }, { ...NO_ERRORS, ...errors })

  test('the same error: the message stays', () => {
    assert.deepEqual(keep({ dateTo: DATE_ORDER }, { dateTo: DATE_ORDER }), { ...NO_ERRORS, dateTo: DATE_ORDER })
  })

  test('right now: the message is gone', () => {
    assert.deepEqual(keep({ dateTo: DATE_INVALID }, {}), NO_ERRORS)
  })

  test('another error now: the message is gone, and the new one is not shown', () => {
    assert.deepEqual(keep({ dateTo: DATE_INVALID }, { dateTo: DATE_ORDER }), NO_ERRORS)
    assert.deepEqual(keep({ dateTo: DATE_ORDER }, { dateTo: DATE_INVALID }), NO_ERRORS)
  })

  test('no message shown: none appears, also with an error', () => {
    assert.deepEqual(keep({}, {}), NO_ERRORS)
    assert.deepEqual(keep({}, { dateFrom: DATE_INVALID, amountTo: AMOUNT_ORDER }), NO_ERRORS)
  })

  test('each field by itself: the other messages do not change, nor does the input', () => {
    const shown = { amountFrom: AMOUNT_FORMAT, amountTo: null, dateFrom: DATE_INVALID, dateTo: DATE_INVALID }
    const errors = { amountFrom: AMOUNT_FORMAT, amountTo: null, dateFrom: DATE_INVALID, dateTo: DATE_ORDER }
    const before = structuredClone([shown, errors])
    assert.deepEqual(filters.keepMessages(shown, errors), {
      amountFrom: AMOUNT_FORMAT, amountTo: null, dateFrom: DATE_INVALID, dateTo: null,
    })
    assert.deepEqual([shown, errors], before)
  })
})

describe('matches', () => {
  const is = (values, chosen) => filters.matches(record('X', values), { ...NONE, ...chosen })

  test('without a filter everything matches', () => {
    for (const r of NINE) assert.equal(filters.matches(r, NONE), true)
    assert.equal(is({ account: null, amount: null }, {}), true)
  })

  test('stage', () => {
    assert.equal(is({ stage: 'Won' }, { stage: 'Won' }), true)
    assert.equal(is({ stage: 'New' }, { stage: 'Won' }), false)
  })

  test('owner: by id, two owners with the same name are two owners', () => {
    const chosen = { owner: { id: 1, name: 'Ken' } }
    assert.equal(is({ owner: KEN }, chosen), true)
    assert.equal(is({ owner: { id: 3, full_name: 'Ken' } }, chosen), false)
  })

  test('Account: by id, two Accounts with the same name are two Accounts', () => {
    const chosen = { account: { id: 11, name: 'Filter Kobe' } }
    assert.equal(is({ account: KOBE }, chosen), true)
    assert.equal(is({ account: { id: 14, name: 'Filter Kobe' } }, chosen), false)
  })

  test('an Account that is not available never matches a chosen Account', () => {
    assert.equal(is({ account: null }, { account: { id: 11, name: 'Filter Kobe' } }), false)
  })

  test('amount: the limits are included', () => {
    const both = { amountFrom: 1000000, amountTo: 2000000 }
    assert.equal(is({ amount: 999999 }, both), false)
    assert.equal(is({ amount: 1000000 }, both), true)
    assert.equal(is({ amount: 2000000 }, both), true)
    assert.equal(is({ amount: 2000001 }, both), false)
  })

  test('amount: without an amount never within a limit, also not within "from 0" or "to 0"', () => {
    assert.equal(is({ amount: null }, { amountFrom: 0 }), false)
    assert.equal(is({ amount: null }, { amountTo: 0 }), false)
    assert.equal(is({ amount: null }, { amountTo: 5 }), false)
  })

  test('amount: ¥0 is an amount and 0 is a limit', () => {
    assert.equal(is({ amount: 0 }, { amountFrom: 0 }), true)
    assert.equal(is({ amount: 0 }, { amountTo: 0 }), true)
    assert.equal(is({ amount: 0 }, { amountFrom: 1 }), false)
    assert.equal(is({ amount: 1 }, { amountTo: 0 }), false)
  })

  test('date: the limits are included', () => {
    const both = { dateFrom: '2027-01-09', dateTo: '2027-01-19' }
    assert.equal(is({ expected_close_date: '2027-01-08' }, both), false)
    assert.equal(is({ expected_close_date: '2027-01-09' }, both), true)
    assert.equal(is({ expected_close_date: '2027-01-12' }, both), true)
    assert.equal(is({ expected_close_date: '2027-01-19' }, both), true)
    assert.equal(is({ expected_close_date: '2027-01-20' }, both), false)
  })

  test('overdue: only the mark of the server counts', () => {
    assert.equal(is({ is_overdue: true, expected_close_date: '2099-01-01' }, { overdue: true }), true)
    assert.equal(is({ is_overdue: false, expected_close_date: '2000-01-01' }, { overdue: true }), false)
  })

  test('all that are set must be true', () => {
    const all = {
      stage: 'Proposal', owner: { id: 1, name: 'Ken' }, account: { id: 12, name: 'Filter Osaka' },
      amountFrom: 1000000, amountTo: 1000000, dateFrom: '2026-12-27', dateTo: '2026-12-27', overdue: true,
    }
    assert.equal(found(all), 'K6')
    for (const wrong of [
      { stage: 'New' }, { owner: { id: 2, name: 'Rin' } }, { account: { id: 11, name: 'Filter Kobe' } },
      { amountFrom: 1000001, amountTo: null }, { amountTo: 999999, amountFrom: null },
      { dateFrom: '2026-12-28', dateTo: null }, { dateTo: '2026-12-26', dateFrom: null },
    ]) {
      assert.equal(found({ ...all, ...wrong }), '', JSON.stringify(wrong))
    }
  })
})

describe('filterAndSort', () => {
  test('without a filter: the order of the server', () => {
    assert.equal(found({}), 'K5 R1 K6 K1 R2 K2 K4 K3 K7')
  })

  test('each filter alone', () => {
    assert.equal(found({ stage: 'Negotiation' }), 'K1 K2 K4')
    assert.equal(found({ owner: { id: 2, name: 'Rin' } }), 'R1 R2')
    assert.equal(found({ account: { id: 12, name: 'Filter Osaka' } }), 'K5 K6 K4 K7')
    assert.equal(found({ amountFrom: 1000000, amountTo: 2000000 }), 'R1 K6 K2 K3')
    assert.equal(found({ dateFrom: '2027-01-09', dateTo: '2027-01-19' }), 'K1 R2 K2 K4')
    assert.equal(found({ overdue: true }), 'K5 R1 K6')
  })

  test('filters that can never match together', () => {
    assert.equal(found({ stage: 'Won', overdue: true }), '')
  })

  test('the four orders of the nine records: open before closed, no amount last, equal ones as before', () => {
    assert.equal(found({}, 'date_last'), 'K3 K2 K4 R2 K1 K6 R1 K5 K7')
    assert.equal(found({}, 'amount_high'), 'K4 K3 R1 K6 K2 K1 K5 R2 K7')
    assert.equal(found({}, 'amount_low'), 'K1 R1 K6 K2 K3 K4 K5 R2 K7')
  })

  // Open: a to d and n; closed: e to h and m. b and c are equal in amount and date, f and g too.
  const closed = { is_closed: true, stage: 'Lost' }
  const MIXED = [
    record('a', { amount: 5, expected_close_date: '2027-01-01' }),
    record('n', { amount: null, expected_close_date: '2027-01-02' }),
    record('b', { amount: 0, expected_close_date: '2027-01-03' }),
    record('c', { amount: 0, expected_close_date: '2027-01-03' }),
    record('d', { amount: 10, expected_close_date: '2027-01-04' }),
    record('e', { amount: 99, expected_close_date: '2026-01-01', ...closed }),
    record('m', { amount: null, expected_close_date: '2026-01-02', ...closed }),
    record('f', { amount: 7, expected_close_date: '2028-01-03', ...closed }),
    record('g', { amount: 7, expected_close_date: '2028-01-03', ...closed }),
    record('h', { amount: 0, expected_close_date: '2028-01-04', ...closed }),
  ]

  test('open and closed ones with equal and empty amounts', () => {
    assert.equal(found({}, 'date_first', MIXED), 'a n b c d e m f g h')
    assert.equal(found({}, 'date_last', MIXED), 'd b c n a h f g m e')
    assert.equal(found({}, 'amount_high', MIXED), 'd a b c n e f g h m')
    assert.equal(found({}, 'amount_low', MIXED), 'b c a d n h f g e m')
  })

  test('amounts are sorted as numbers', () => {
    const three = [9, 10, 100].map((amount) => record(String(amount), { amount }))
    assert.equal(found({}, 'amount_high', three), '100 10 9')
  })

  test('the input list and its records do not change; the result is a new list', () => {
    const input = structuredClone(MIXED)
    const result = filters.filterAndSort(input, NONE, 'amount_high')
    assert.deepEqual(input, MIXED)
    assert.notEqual(result, input)
    assert.notEqual(filters.filterAndSort(input, NONE, 'date_first'), input)
  })

  test('1,000 records in under 100 ms', () => {
    const many = Array.from({ length: 1000 }, (_, i) =>
      record(`M${i}`, {
        id: i, amount: i % 7 === 0 ? null : (i * 7919) % 500, is_closed: i % 5 === 0,
        expected_close_date: `2027-01-${String((i % 28) + 1).padStart(2, '0')}`,
      }),
    )
    const start = performance.now()
    const result = filters.filterAndSort(many, { ...NONE, amountFrom: 0, dateFrom: '2027-01-01' }, 'amount_high')
    const time = performance.now() - start
    assert.equal(result.length, 857) // 1000 without the 143 that have no amount
    assert.ok(time < 100, `${time} ms`)
  })
})

describe('countActive and isFiltered', () => {
  const steps = [
    [{}, 0],
    [{ owner: { id: 1, name: 'Ken' } }, 1],
    [{ account: { id: 11, name: 'Filter Kobe' } }, 2],
    [{ amountFrom: 0 }, 3],
    [{ dateTo: '2027-01-09' }, 4],
    [{ overdue: true }, 5],
    [{ amountTo: 0, dateFrom: '2027-01-01', stage: 'New' }, 5], // both limits count 1, the stage 0
  ]

  test('from 0 to 5', () => {
    let chosen = NONE
    for (const [more, count] of steps) {
      chosen = { ...chosen, ...more }
      assert.equal(filters.countActive(chosen), count, JSON.stringify(more))
      assert.equal(filters.isFiltered(chosen), count > 0)
    }
  })

  test('each limit alone counts, also 0', () => {
    for (const limit of [{ amountFrom: 0 }, { amountTo: 0 }, { dateFrom: '2027-01-01' }, { dateTo: '2027-01-01' }]) {
      assert.equal(filters.countActive({ ...NONE, ...limit }), 1)
    }
  })

  test('the stage alone is a filter, but it is not counted', () => {
    const chosen = { ...NONE, stage: 'Proposal' }
    assert.equal(filters.countActive(chosen), 0)
    assert.equal(filters.isFiltered(chosen), true)
  })
})

describe('choicesOf', () => {
  test('owners: each once, sorted by name, with the full name', () => {
    assert.deepEqual(filters.choicesOf([...NINE].reverse(), 'owner', null), [
      { id: 1, name: 'Ken' }, { id: 2, name: 'Rin' },
    ])
  })

  test('Accounts: each once, sorted by name', () => {
    assert.deepEqual(filters.choicesOf(NINE, 'account', null), [
      { id: 11, name: 'Filter Kobe' }, { id: 13, name: 'Filter Nagoya' }, { id: 12, name: 'Filter Osaka' },
    ])
  })

  test('an Account that is not available is no choice', () => {
    assert.deepEqual(filters.choicesOf([record('X', { account: null })], 'account', null), [])
    assert.deepEqual(filters.choicesOf([record('X', { account: null }), record('Y', {})], 'account', null), [
      { id: 11, name: 'Filter Kobe' },
    ])
  })

  test('two with the same name are two choices, by id', () => {
    const same = [30, 4, 200].map((id) => record('X', { owner: { id, full_name: 'Ken' } }))
    assert.deepEqual(filters.choicesOf(same, 'owner', null), [
      { id: 4, name: 'Ken' }, { id: 30, name: 'Ken' }, { id: 200, name: 'Ken' },
    ])
  })

  test('the order is that of Japanese, on every device: 愛 (ai) before 一 (ichi)', () => {
    const two = ['一', '愛'].map((name, i) => record('X', { account: { id: i + 1, name } }))
    assert.deepEqual(filters.choicesOf(two, 'account', null), [{ id: 2, name: '愛' }, { id: 1, name: '一' }])
  })

  test('the chosen one that is not loaded is added at its place, with its name', () => {
    const chosen = { id: 9, name: 'Mari' }
    assert.deepEqual(filters.choicesOf(NINE, 'owner', chosen), [
      { id: 1, name: 'Ken' }, { id: 9, name: 'Mari' }, { id: 2, name: 'Rin' },
    ])
    assert.deepEqual(filters.choicesOf([], 'owner', chosen), [chosen])
  })

  test('the chosen one that is loaded is there once, with the name of the records', () => {
    assert.deepEqual(filters.choicesOf(NINE, 'owner', { id: 1, name: 'Old name' }), [
      { id: 1, name: 'Ken' }, { id: 2, name: 'Rin' },
    ])
  })
})

// The nine records as the server sends them for the board: six columns in the order of the stages, each with its
// number and its total (an empty amount counts as 0), the cards in the order of the server.
const card = (name) => NINE.find((r) => r.name === name)
function boardOf(cardNames, numbers) {
  const columns = [
    ['New', 10, false], ['Discovery', 25, false], ['Proposal', 50, false],
    ['Negotiation', 75, false], ['Won', 100, true], ['Lost', 0, true],
  ].map(([stage, probability, is_closed], i) => ({
    stage, probability, is_closed, count: numbers[i][0], total: numbers[i][1],
    cards: cardNames[i].split(' ').filter(Boolean).map(card),
  }))
  return { view: 'all', columns }
}
const BOARD = boardOf(
  ['R2', '', 'K5 R1 K6 K3', 'K1 K2 K4', 'K7', ''],
  [[1, 0], [0, 0], [4, 4000000], [3, 4000000], [1, 0], [0, 0]],
)

describe('filterBoard', () => {
  const shown = (chosen, sort = 'date_first', board = BOARD) =>
    filters.filterBoard(board, { ...NONE, ...chosen }, sort)
  const cardsOf = (board) => board.columns.map((c) => names(c.cards))
  const numbersOf = (board) => board.columns.map((c) => [c.count, c.total])

  test('without a filter: the same as the server sends', () => {
    assert.deepEqual(shown({}), BOARD)
  })

  test('the Account Filter Osaka: number and total are those of the shown cards', () => {
    const board = shown({ account: { id: 12, name: 'Filter Osaka' } })
    assert.deepEqual(cardsOf(board), ['', '', 'K5 K6', 'K4', 'K7', ''])
    assert.deepEqual(numbersOf(board), [[0, 0], [0, 0], [2, 1000000], [1, 2000001], [1, 0], [0, 0]])
  })

  test('overdue only', () => {
    const board = shown({ overdue: true })
    assert.deepEqual(cardsOf(board), ['', '', 'K5 R1 K6', '', '', ''])
    assert.deepEqual(numbersOf(board), [[0, 0], [0, 0], [3, 2000000], [0, 0], [0, 0], [0, 0]])
  })

  test('nothing matches: all six columns stay, in their order, with their other values', () => {
    const board = shown({ amountFrom: 999999999999 })
    assert.equal(board.view, 'all')
    assert.deepEqual(
      board.columns.map((c) => [c.stage, c.probability, c.is_closed, c.count, c.total, c.cards]),
      [
        ['New', 10, false, 0, 0, []], ['Discovery', 25, false, 0, 0, []], ['Proposal', 50, false, 0, 0, []],
        ['Negotiation', 75, false, 0, 0, []], ['Won', 100, true, 0, 0, []], ['Lost', 0, true, 0, 0, []],
      ],
    )
  })

  test('each column is sorted by itself, no amount last, equal ones as before', () => {
    assert.deepEqual(cardsOf(shown({}, 'amount_low')), ['R2', '', 'R1 K6 K3 K5', 'K1 K2 K4', 'K7', ''])
    assert.deepEqual(cardsOf(shown({}, 'amount_high')), ['R2', '', 'K3 R1 K6 K5', 'K4 K2 K1', 'K7', ''])
    assert.deepEqual(cardsOf(shown({}, 'date_last')), ['R2', '', 'K3 K6 R1 K5', 'K2 K4 K1', 'K7', ''])
  })

  test('the order changes no number and no total', () => {
    assert.deepEqual(numbersOf(shown({}, 'amount_high')), numbersOf(BOARD))
  })

  test('the largest total is exact: 1,000 cards with 999,999,999,999', () => {
    const cards = Array.from({ length: 1000 }, (_, i) => record(`M${i}`, { id: i, amount: 999999999999 }))
    const board = shown({}, 'date_first', { view: 'all', columns: [{ stage: 'New', cards }] })
    assert.deepEqual(numbersOf(board), [[1000, 999999999999000]])
  })

  test('the input does not change', () => {
    const input = structuredClone(BOARD)
    shown({ overdue: true }, 'amount_high', input)
    assert.deepEqual(input, BOARD)
  })
})

describe('movedCardIsHidden', () => {
  const isHidden = (cardId, chosen, board = BOARD) =>
    filters.movedCardIsHidden(board, cardId, { ...NONE, ...chosen })

  test('the card is on the fresh board and does not match: true', () => {
    assert.equal(isHidden(7, { overdue: true }), true) // K7 is Won
    assert.equal(isHidden(5, { amountTo: 5 }), true) // K5 has no amount
  })

  test('the card matches, in any column: false', () => {
    assert.equal(isHidden(6, { overdue: true }), false)
    assert.equal(isHidden(7, { account: { id: 12, name: 'Filter Osaka' } }), false)
    assert.equal(isHidden(7, {}), false)
  })

  test('the card is not in the answer: false, whatever the filters are', () => {
    assert.equal(isHidden(999, { overdue: true }), false)
    assert.equal(isHidden(999, {}), false)
  })
})

// ---- The values that the history entry keeps (part 3; D10, D11, D20) ---------------------------------------

// What a page opens with when nothing is kept, and one page of each kind with every value set.
const LIST_DEFAULTS = { filters: NONE, sort: 'date_first', open: false, query: '' }
const BOARD_DEFAULTS = { filters: NONE, sort: 'date_first', open: false, view: 'all' }
const ALL_SET = {
  stage: 'Proposal', owner: { id: 1, name: 'Ken' }, account: { id: 11, name: 'Filter Kobe' },
  amountFrom: 0, amountTo: 2000000, dateFrom: '2027-01-09', dateTo: '2027-01-19', overdue: true,
}
const LIST_VALUES = { filters: ALL_SET, sort: 'amount_high', open: true, query: 'kobe' }
const BOARD_VALUES = { filters: { ...ALL_SET, stage: '' }, sort: 'amount_low', open: true, view: 'mine' }

// The same as they stand in the entry, for the user with the id 7 (data-model.md §4).
const SAVED_LIST = {
  user: 7, page: 'list', sort: 'amount_high', open: true, stage: 'Proposal', owner: 1, account: 11,
  amountFrom: 0, amountTo: 2000000, dateFrom: '2027-01-09', dateTo: '2027-01-19', overdue: true, query: 'kobe',
}
const SAVED_BOARD = {
  user: 7, page: 'board', sort: 'amount_low', open: true, stage: '', owner: 1, account: 11,
  amountFrom: 0, amountTo: 2000000, dateFrom: '2027-01-09', dateTo: '2027-01-19', overdue: true, view: 'mine',
}

describe('toSaved', () => {
  test('the list: every value, the owner and the Account only as ids', () => {
    assert.deepEqual(filters.toSaved(LIST_VALUES, 7, 'list'), SAVED_LIST)
  })

  test('the board: with its view, without a search', () => {
    assert.deepEqual(filters.toSaved(BOARD_VALUES, 7, 'board'), SAVED_BOARD)
  })

  test('no name of an owner or an Account is in the kept values', () => {
    for (const [values, page] of [[LIST_VALUES, 'list'], [BOARD_VALUES, 'board']]) {
      const text = JSON.stringify(filters.toSaved(values, 7, page))
      assert.doesNotMatch(text, /Ken|Filter Kobe|name/)
    }
  })

  test('the defaults, and the input does not change', () => {
    assert.deepEqual(filters.toSaved(LIST_DEFAULTS, 7, 'list'), {
      user: 7, page: 'list', sort: 'date_first', open: false, ...NONE, query: '',
    })
    const input = structuredClone(LIST_VALUES)
    filters.toSaved(input, 7, 'list')
    assert.deepEqual(input, LIST_VALUES)
  })
})

describe('readSaved', () => {
  const readList = (saved, userId = 7) => filters.readSaved(saved, userId, 'list')
  const nameless = (values) => ({
    ...values,
    filters: { ...values.filters, owner: { id: 1, name: null }, account: { id: 11, name: null } },
  })

  test('there and back, for both pages; the names are missing until the first answer', () => {
    assert.deepEqual(readList(filters.toSaved(LIST_VALUES, 7, 'list')), nameless(LIST_VALUES))
    assert.deepEqual(filters.readSaved(SAVED_BOARD, 7, 'board'), nameless(BOARD_VALUES))
    assert.deepEqual(readList(filters.toSaved(LIST_DEFAULTS, 7, 'list')), LIST_DEFAULTS)
    assert.deepEqual(filters.readSaved(filters.toSaved(BOARD_DEFAULTS, 7, 'board'), 7, 'board'), BOARD_DEFAULTS)
  })

  test('another user gets the defaults', () => {
    assert.deepEqual(readList(SAVED_LIST, 8), LIST_DEFAULTS)
    assert.deepEqual(readList({ ...SAVED_LIST, user: '7' }), LIST_DEFAULTS)
    assert.deepEqual(readList({ ...SAVED_LIST, user: undefined }), LIST_DEFAULTS)
    assert.deepEqual(filters.readSaved(SAVED_BOARD, 8, 'board'), BOARD_DEFAULTS)
  })

  test('another page gets the defaults', () => {
    assert.deepEqual(readList(SAVED_BOARD), LIST_DEFAULTS)
    assert.deepEqual(filters.readSaved(SAVED_LIST, 7, 'board'), BOARD_DEFAULTS)
  })

  test('nothing kept, or no object at all: the defaults', () => {
    for (const saved of [undefined, null, '', 'list', 0, 7, true, [], [SAVED_LIST], {}]) {
      assert.deepEqual(readList(saved), LIST_DEFAULTS, JSON.stringify(saved))
      assert.deepEqual(filters.readSaved(saved, 7, 'board'), BOARD_DEFAULTS, JSON.stringify(saved))
    }
  })

  // Each value broken by itself: this one gets its default, all others stay.
  const broken = {
    sort: ['name', '', null, 1, 'toString', ['date_last'], undefined],
    open: ['true', 1, null, {}, undefined],
    overdue: ['true', 1, null, [], undefined],
    stage: [null, 5, {}, ['Won'], undefined],
    owner: [0, -1, 1.5, '1', null, NaN, Infinity, { id: 1, name: 'Ken' }, [1], undefined],
    account: [0, -1, 1.5, '11', null, NaN, Infinity, { id: 11, name: 'Filter Kobe' }, [11], undefined],
    amountFrom: [-1, 1.5, '5', NaN, Infinity, 1000000000000, null, [5], undefined],
    amountTo: [-1, 1.5, '5', NaN, Infinity, 1000000000000, null, [5], undefined],
    dateFrom: ['', '2027-02-30', '1999-12-31', '2101-01-01', '2027-1-9', 20270109, null, ['2027-01-09'], undefined],
    dateTo: ['', '2027-02-30', '1999-12-31', '2101-01-01', '2027-1-9', 20270109, null, ['2027-01-09'], undefined],
    query: [null, 5, {}, ['kobe'], 'kobe\ud800', undefined],
  }
  for (const [name, values] of Object.entries(broken)) {
    test(`a broken ${name} gives its default, the others stay`, () => {
      const right = nameless(LIST_VALUES)
      const expected = name in NONE
        ? { ...right, filters: { ...right.filters, [name]: NONE[name] } }
        : { ...right, [name]: LIST_DEFAULTS[name] }
      for (const value of values) {
        assert.deepEqual(readList({ ...SAVED_LIST, [name]: value }), expected, String(value))
      }
    })
  }

  test('a broken view gives "all"', () => {
    for (const view of ['other', '', null, 1, ['mine'], undefined]) {
      assert.equal(filters.readSaved({ ...SAVED_BOARD, view }, 7, 'board').view, 'all')
    }
  })

  test('the limits of an amount: 0 and 999,999,999,999 are right', () => {
    const { filters: read } = readList({ ...SAVED_LIST, amountFrom: 0, amountTo: 999999999999 })
    assert.equal(read.amountFrom, 0)
    assert.equal(read.amountTo, 999999999999)
  })

  test('"from" above "to": neither of the two comes back; the other pair stays', () => {
    const amounts = readList({ ...SAVED_LIST, amountFrom: 2000001 }).filters
    assert.deepEqual([amounts.amountFrom, amounts.amountTo], [null, null])
    assert.deepEqual([amounts.dateFrom, amounts.dateTo], ['2027-01-09', '2027-01-19'])
    const dates = readList({ ...SAVED_LIST, dateFrom: '2027-01-20' }).filters
    assert.deepEqual([dates.dateFrom, dates.dateTo], [null, null])
    assert.deepEqual([dates.amountFrom, dates.amountTo], [0, 2000000])
  })

  test('equal limits come back', () => {
    const read = readList({ ...SAVED_LIST, amountFrom: 5, amountTo: 5, dateFrom: '2027-01-09', dateTo: '2027-01-09' })
    assert.deepEqual([read.filters.amountFrom, read.filters.amountTo], [5, 5])
    assert.deepEqual([read.filters.dateFrom, read.filters.dateTo], ['2027-01-09', '2027-01-09'])
  })

  test('the search is trimmed', () => {
    assert.equal(readList({ ...SAVED_LIST, query: '  kobe　' }).query, 'kobe')
  })

  test('the input does not change', () => {
    const input = structuredClone(SAVED_LIST)
    readList(input)
    assert.deepEqual(input, SAVED_LIST)
  })
})

describe('isSavedFor', () => {
  test('only the kept values of this user and this page', () => {
    assert.equal(filters.isSavedFor(SAVED_LIST, 7, 'list'), true)
    assert.equal(filters.isSavedFor(SAVED_LIST, 8, 'list'), false)
    assert.equal(filters.isSavedFor(SAVED_LIST, 7, 'board'), false)
    for (const saved of [undefined, null, 'list', 7, [], {}]) {
      assert.equal(filters.isSavedFor(saved, 7, 'list'), false, JSON.stringify(saved))
    }
  })
})

describe('dropUnknown', () => {
  const STAGES = ['New', 'Discovery', 'Proposal', 'Negotiation', 'Won', 'Lost']
  const drop = (chosen, stages = STAGES, records = NINE) =>
    filters.dropUnknown({ ...NONE, ...chosen }, records, stages)

  test('an owner and an Account that are loaded stay, with the name of the record', () => {
    assert.deepEqual(drop({ owner: { id: 2, name: null }, account: { id: 12, name: null } }), {
      ...NONE, owner: { id: 2, name: 'Rin' }, account: { id: 12, name: 'Filter Osaka' },
    })
    assert.deepEqual(drop({ owner: { id: 2, name: 'Old name' } }).owner, { id: 2, name: 'Rin' })
  })

  test('an owner or an Account that is not loaded goes back to "All"', () => {
    assert.deepEqual(drop({ owner: { id: 9, name: null }, account: { id: 99, name: null } }), NONE)
    assert.deepEqual(drop({ owner: { id: 1, name: null }, account: { id: 11, name: null } }, STAGES, []), NONE)
  })

  test('each of the two by itself', () => {
    assert.deepEqual(drop({ owner: { id: 1, name: null }, account: { id: 99, name: null } }), {
      ...NONE, owner: { id: 1, name: 'Ken' },
    })
  })

  test('records whose Account is not available do not matter', () => {
    const records = [record('X', { account: null }), record('Y', {})]
    assert.deepEqual(drop({ account: { id: 11, name: null } }, STAGES, records).account, { id: 11, name: 'Filter Kobe' })
    assert.equal(drop({ account: { id: 11, name: null } }, STAGES, [records[0]]).account, null)
  })

  test('the stage stays only when it is one of the names', () => {
    assert.equal(drop({ stage: 'Won' }).stage, 'Won')
    assert.equal(drop({ stage: 'Gone' }).stage, '')
    assert.equal(drop({ stage: 'Won' }, []).stage, '') // the stages failed, or the page is the board
    assert.equal(drop({}).stage, '')
  })

  test('the limits and "Overdue only" stay as they are', () => {
    const limits = { amountFrom: 0, amountTo: 5, dateFrom: '2027-01-09', dateTo: '2027-01-19', overdue: true }
    assert.deepEqual(drop(limits), { ...NONE, ...limits })
  })

  test('the input does not change', () => {
    const input = { ...NONE, stage: 'Gone', owner: { id: 1, name: null } }
    const before = structuredClone(input)
    filters.dropUnknown(input, NINE, STAGES)
    assert.deepEqual(input, before)
  })
})
