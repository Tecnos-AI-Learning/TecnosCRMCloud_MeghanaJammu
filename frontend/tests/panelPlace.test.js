// Tests of src/panelPlace.js with Node's own test runner: `npm test` (009 T053, US9-5 to US9-9, E3).
// Every expected result is written by hand.

import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  greatestHeight,
  isInRightHalf,
  placeAfterDrag,
  placeToText,
  shownAt,
  textToPlace,
} from '../src/panelPlace.js'

// A window of 1280 x 800 with the menu (220) and the header (56); the open panel.
const AREA = { left: 220, top: 56, right: 1280, bottom: 800 }
const SIZE = { width: 290, height: 200 }

test('a place inside the page area stays as it is', () => {
  assert.deepEqual(shownAt({ left: 500, top: 300 }, AREA, SIZE), { left: 500, top: 300 })
})

test('each of the four limits, with a gap of 16 px', () => {
  assert.deepEqual(shownAt({ left: 0, top: 300 }, AREA, SIZE), { left: 236, top: 300 })
  assert.deepEqual(shownAt({ left: 500, top: -50 }, AREA, SIZE), { left: 500, top: 72 })
  assert.deepEqual(shownAt({ left: 5000, top: 300 }, AREA, SIZE), { left: 974, top: 300 })
  assert.deepEqual(shownAt({ left: 500, top: 5000 }, AREA, SIZE), { left: 500, top: 584 })
})

test('the two bottom corners', () => {
  assert.deepEqual(shownAt('left', AREA, SIZE), { left: 236, top: 584 })
  assert.deepEqual(shownAt('right', AREA, SIZE), { left: 974, top: 584 })
})

test('opening the small panel at the right edge moves it inside', () => {
  const place = { left: 1040, top: 300 }
  assert.deepEqual(shownAt(place, AREA, { width: 220, height: 42 }), { left: 1040, top: 300 })
  assert.deepEqual(shownAt(place, AREA, SIZE), { left: 974, top: 300 })
})

test('an area that is too small: the top and left limits win', () => {
  const tooSmall = { left: 220, top: 56, right: 400, bottom: 150 }
  for (const place of ['left', 'right', { left: 0, top: 0 }, { left: 5000, top: 5000 }]) {
    assert.deepEqual(shownAt(place, tooSmall, SIZE), { left: 236, top: 72 })
  }
})

test('the greatest height: half of the window, or the room below the header', () => {
  assert.equal(greatestHeight(AREA), 400)
  assert.equal(greatestHeight({ ...AREA, bottom: 150 }), 62)
  assert.equal(greatestHeight({ ...AREA, bottom: 60 }), 0)
})

test('dragged completely into a bottom corner: saved as this corner', () => {
  const drag = (left, top) => placeAfterDrag(shownAt({ left, top }, AREA, SIZE), AREA, SIZE)
  assert.equal(drag(0, 5000), 'left')
  assert.equal(drag(5000, 5000), 'right')
  // Only at the bottom or only at the side is a free place.
  assert.deepEqual(drag(600, 5000), { left: 600, top: 584 })
  assert.deepEqual(drag(5000, 300), { left: 974, top: 300 })
  assert.deepEqual(drag(0, 0), { left: 236, top: 72 })
})

test('the left and the right half of the page area', () => {
  // The middle of the area is 750, so the middle of the panel is there with left = 605.
  assert.equal(isInRightHalf({ left: 604, top: 300 }, AREA, SIZE), false)
  assert.equal(isInRightHalf({ left: 606, top: 300 }, AREA, SIZE), true)
  assert.equal(isInRightHalf(shownAt('left', AREA, SIZE), AREA, SIZE), false)
  assert.equal(isInRightHalf(shownAt('right', AREA, SIZE), AREA, SIZE), true)
})

test('the saved text and back', () => {
  for (const [place, text] of [
    ['left', 'left'],
    ['right', 'right'],
    [{ left: 120, top: 300 }, '120,300'],
    [{ left: 0, top: 0 }, '0,0'],
  ]) {
    assert.equal(placeToText(place), text)
    assert.deepEqual(textToPlace(text), place)
  }
})

test('a missing or damaged value means bottom right', () => {
  const damaged = [null, undefined, '', ',', '5,', ',5', ' , ', '5', 'a,b', 'NaN,1', 'Infinity,1', '1,2,3', 'Left', '{}']
  for (const text of damaged) {
    assert.equal(textToPlace(text), 'right', `value: ${text}`)
  }
})
