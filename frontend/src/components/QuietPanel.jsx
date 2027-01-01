// The quiet panel (009 US7, E10, FR-029 to FR-035, FR-048; research.md §10): the user's three quietest deals on every
// page except Home. It stands in Layout.jsx, which stays when the page changes, so the panel stays too.
// - Loading (endpoint 52): on every page change except to Home (location.key). A newer page change makes an older
//   answer worthless. The old content stays until the answer comes; an error or an empty list removes the panel, without a
//   message. The filters of the Opportunities pages do not change location.key, so they load nothing here.
// - The content is kept with the login token it was loaded with, and drawn only while this is the stored token.
// - Tablet and PC: it floats, without a saved place at the bottom right; small or open and the place are remembered as the
//   hidden menu in Layout.jsx.
// - Phone: a part of the page at its top. The remembered choice is neither used nor changed; "Open" counts only for the
//   present location.key, so the next page shows it small at once.
// - Focus: the panel never takes it when it appears. When the focused link or the whole panel goes away, the focus goes to the
//   button of the panel, or to the heading of the page. The button is one element that changes its icon and its name.
// - Nothing becomes unusable: the free space at the end of the page follows the measured height, and an element behind the
//   panel that gets the focus by keyboard or by the app is scrolled free.
//   Only in the two bottom corners: at a free place the page does not scroll by itself, but the free space stays.
// - Moving (US9, E3): the title line is dragged with the mouse or one finger, and a button goes to the other bottom corner.
//   panelPlace.js calculates; here the page is measured and the place is written directly to the element, so a drag renders
//   nothing (only the name of the button when the middle of the page is crossed). A place outside the page area is shown
//   inside it, but stays saved as it is. In a corner the panel has "bottom" and grows upwards, otherwise "top".

import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { api, getToken } from '../api.js'
import { useLanguage } from '../i18n/language.jsx'
import { useIsPhone } from '../screen.js'
import {
  GAP,
  greatestHeight,
  isInRightHalf,
  placeAfterDrag,
  placeToText,
  shownAt,
  textToPlace,
} from '../panelPlace.js'
import { GripIcon, MakeSmallIcon, MoveLeftIcon, MoveRightIcon, OpenPanelIcon } from './Icons.jsx'

const SMALL_KEY = 'tecnos_crm_quiet_panel_small'
const PLACE_KEY = 'tecnos_crm_quiet_panel_place'

// The panel stands GAP above the edge of the window, and 8 px stay free above it.
const ROOM_ABOVE = 8
const ROOM = GAP + ROOM_ABOVE

const DRAG_BEGINS = 5 // px: a smaller movement is not a drag

function readSmall() {
  try {
    return window.localStorage.getItem(SMALL_KEY) === 'true'
  } catch {
    return false // storage refused: open
  }
}

function saveSmall(small) {
  try {
    window.localStorage.setItem(SMALL_KEY, small ? 'true' : 'false')
  } catch {
    // Storage refused: the choice works for this visit only.
  }
}

function readPlace() {
  try {
    return textToPlace(window.localStorage.getItem(PLACE_KEY))
  } catch {
    return textToPlace(null) // storage refused: bottom right
  }
}

function savePlace(place) {
  try {
    window.localStorage.setItem(PLACE_KEY, placeToText(place))
  } catch {
    // Storage refused: the place is valid for this visit only.
  }
}

const isCorner = (place) => typeof place === 'string'

// The heading of the page, or <main> while the page has none. What cannot get the focus by itself is made focusable only
// for this moment: otherwise a later click on the page would put the focus on it.
function focusPage() {
  const main = document.querySelector('.app-main')
  const target = main?.querySelector('h1') ?? main
  if (!target) return
  if (!target.hasAttribute('tabindex')) {
    target.setAttribute('tabindex', '-1')
    target.addEventListener('blur', () => target.removeAttribute('tabindex'), { once: true })
  }
  target.focus({ preventScroll: true })
}

// Scrolls the page up when this element really is behind the panel, but never so far that its own top goes out of view.
function scrollFree(element, panel) {
  const box = element.getBoundingClientRect()
  const cover = panel.getBoundingClientRect()
  const overlaps =
    box.left < cover.right && box.right > cover.left && box.top < cover.bottom && box.bottom > cover.top
  if (!overlaps) return
  const distance = Math.min(box.bottom - cover.top + ROOM_ABOVE, box.top - ROOM_ABOVE)
  if (distance > 0) window.scrollBy(0, distance)
}

export default function QuietPanel() {
  const { t, tw } = useLanguage()
  const isPhone = useIsPhone()
  const location = useLocation()
  const isHome = location.pathname === '/'

  const [content, setContent] = useState(null) // { token, deals }: the last answer; null after an error
  const [small, setSmall] = useState(readSmall) // tablet and PC
  const [phoneOpenKey, setPhoneOpenKey] = useState(null) // phone: the location.key of the page on which it was opened

  const [isRight, setIsRight] = useState(true) // the middle of the panel is in the right half of the page area

  const panelRef = useRef(null)
  const buttonRef = useRef(null)
  const placeRef = useRef(null) // the remembered place
  if (placeRef.current === null) placeRef.current = readPlace()
  const dragRef = useRef(null) // { id, x, y, from, place }: place only after the first 5 px
  const measuredRef = useRef(null) // { area, size, shown }

  const isShown = !isHome && content !== null && content.deals.length > 0 && content.token === getToken()
  const isOpen = isPhone ? phoneOpenKey === location.key : !small
  const isFloating = isShown && !isPhone

  // ---- Loading ----------------------------------------------------------------------------

  useEffect(() => {
    setPhoneOpenKey(null) // also for a later "Back" to this page
    if (isHome) return undefined
    let isNewest = true
    const token = getToken()
    const use = (next) => {
      if (isNewest && getToken() === token) setContent(next)
    }
    api.get('/my-day/quiet-deals').then(
      (deals) => use({ token, deals }),
      () => use(null),
    )
    return () => {
      isNewest = false
    }
  }, [location.key])

  // ---- Small and open ---------------------------------------------------------------------

  function toggle() {
    if (isPhone) {
      setPhoneOpenKey(isOpen ? null : location.key)
      return
    }
    saveSmall(isOpen)
    setSmall(isOpen)
  }

  // ---- Focus ------------------------------------------------------------------------------

  // Read before the page changes, because a focused element that is taken away leaves no trace. Whatever the reason
  // was (an answer, a new page, a narrower window), the focus is then put back before the next display.
  const hadFocus = Boolean(panelRef.current?.contains(document.activeElement))
  useLayoutEffect(() => {
    if (!hadFocus || document.activeElement !== document.body) return
    if (buttonRef.current) buttonRef.current.focus()
    else focusPage()
  })

  // ---- The place on tablet and PC ---------------------------------------------------------

  // Writes the place to the element, from the last measured numbers.
  function draw() {
    const { area, size } = measuredRef.current
    const place = dragRef.current?.place ?? placeRef.current
    const shown = shownAt(place, area, size)
    measuredRef.current.shown = shown
    const { style } = panelRef.current
    style.left = `${shown.left}px`
    style.top = isCorner(place) ? '' : `${shown.top}px`
    style.bottom = isCorner(place) ? `${area.bottom - shown.top - size.height}px` : ''
    setIsRight(isInRightHalf(shown, area, size))
  }

  // Measures the page area and the panel, and draws. It also sets the free space at the end of the page, and in a corner
  // scroll-padding-bottom (styles.css). The header scrolls away with the page, but its height stays the upper limit.
  function measure() {
    const panel = panelRef.current
    const root = document.documentElement
    const area = {
      left: panel.closest('.app-main').getBoundingClientRect().left + window.scrollX,
      top: document.querySelector('.app-header').getBoundingClientRect().height,
      right: root.clientWidth, // without the scroll bars
      bottom: root.clientHeight,
    }
    panel.style.maxHeight = `${greatestHeight(area)}px`
    const { width, height } = panel.getBoundingClientRect()
    measuredRef.current = { area, size: { width, height } }
    draw()
    const space = `${panel.offsetHeight + ROOM}px`
    root.style.setProperty('--quiet-panel-space', space)
    root.style.setProperty('--quiet-panel-scroll', isCorner(dragRef.current?.place ?? placeRef.current) ? space : '0px')
  }

  // After every render (small or open, new content, the menu), before the display.
  useLayoutEffect(() => {
    if (isFloating) measure()
  })

  // And when the window, the header, the page area or the panel changes its size without one. measure() reads only refs, so
  // the function of the first render stays right.
  useLayoutEffect(() => {
    if (!isFloating) return undefined
    const panel = panelRef.current
    const observer = new ResizeObserver(measure)
    for (const element of [panel, panel.closest('.app-main'), document.querySelector('.app-header')]) {
      observer.observe(element)
    }
    window.addEventListener('resize', measure)
    return () => {
      observer.disconnect()
      window.removeEventListener('resize', measure)
      dragRef.current = null // also when the window becomes a phone during a drag; nothing is saved then
      panel.style.cssText = ''
      document.documentElement.style.removeProperty('--quiet-panel-space')
      document.documentElement.style.removeProperty('--quiet-panel-scroll')
    }
  }, [isFloating])

  // ---- Moving -----------------------------------------------------------------------------

  function moveTo(place) {
    placeRef.current = place
    savePlace(place)
    measure()
  }

  function startDrag(event) {
    if (!isFloating || dragRef.current || !event.isPrimary || event.button !== 0) return
    if (event.target.closest('button')) return
    event.currentTarget.setPointerCapture(event.pointerId)
    dragRef.current = { id: event.pointerId, x: event.clientX, y: event.clientY, from: measuredRef.current.shown }
  }

  function drag(event) {
    const current = dragRef.current
    if (current?.id !== event.pointerId) return
    const x = event.clientX - current.x
    const y = event.clientY - current.y
    const isFirst = !current.place
    if (isFirst && Math.hypot(x, y) < DRAG_BEGINS) return
    current.place = { left: current.from.left + x, top: current.from.top + y }
    if (isFirst) measure() // no corner any more: scroll-padding-bottom
    else draw()
  }

  // Let go, cancelled by the browser, or the pointer was lost: the panel stays where it is.
  function endDrag(event) {
    const current = dragRef.current
    if (current?.id !== event.pointerId) return
    dragRef.current = null
    if (!current.place) return
    const { area, size, shown } = measuredRef.current
    moveTo(placeAfterDrag(shown, area, size))
  }

  // ---- Nothing behind the panel becomes unusable ------------------------------------------

  // The one rule for an element that gets the focus. It waits for the next frame, when the browser and the page have
  // made their own scrolling. Not while a mouse button is down: the page would move away under the click, and the list
  // of a drop-down would close. A key ends that too: after such a list the browser may send no pointerup.
  useEffect(() => {
    if (!isFloating) return undefined
    let frame = 0
    let isPressed = false
    const handlePress = () => {
      isPressed = true
    }
    const handleRelease = () => {
      isPressed = false
    }
    function handleFocusIn({ target }) {
      cancelAnimationFrame(frame)
      if (isPressed || !isCorner(placeRef.current)) return
      frame = requestAnimationFrame(() => {
        const panel = panelRef.current
        if (!panel || document.activeElement !== target) return
        // <main> holds the panel; a dialog is above everything and the page behind it does not matter.
        if (panel.contains(target) || target.contains(panel) || target.closest('dialog')) return
        scrollFree(target, panel)
      })
    }
    document.addEventListener('pointerdown', handlePress, true)
    document.addEventListener('pointerup', handleRelease, true)
    document.addEventListener('pointercancel', handleRelease, true)
    document.addEventListener('keydown', handleRelease, true)
    document.addEventListener('focusin', handleFocusIn)
    return () => {
      cancelAnimationFrame(frame)
      document.removeEventListener('pointerdown', handlePress, true)
      document.removeEventListener('pointerup', handleRelease, true)
      document.removeEventListener('pointercancel', handleRelease, true)
      document.removeEventListener('keydown', handleRelease, true)
      document.removeEventListener('focusin', handleFocusIn)
    }
  }, [isFloating])

  // ---- Panel ------------------------------------------------------------------------------

  if (!isShown) return null

  const buttonName = isOpen ? t('Make small') : tw('panel', 'Open')
  const moveName = isRight ? t('Move to the left') : t('Move to the right')
  return (
    <section
      ref={panelRef}
      className={`quiet-panel ${isPhone ? '' : 'quiet-panel--floating'} ${isOpen ? '' : 'quiet-panel--small'}`}
      aria-labelledby="quiet-panel-title"
    >
      <div
        className="quiet-panel__head"
        onPointerDown={startDrag}
        onPointerMove={drag}
        onPointerUp={endDrag}
        onPointerCancel={endDrag}
        onLostPointerCapture={endDrag}
      >
        {!isPhone && <GripIcon />}
        <span id="quiet-panel-title" className="quiet-panel__title">
          {t('Quiet deals')}
        </span>
        {!isPhone && (
          <button
            type="button"
            className="quiet-panel__button"
            aria-label={moveName}
            title={moveName}
            onClick={() => moveTo(isRight ? 'left' : 'right')}
          >
            {isRight ? <MoveLeftIcon /> : <MoveRightIcon />}
          </button>
        )}
        <button
          ref={buttonRef}
          type="button"
          className="quiet-panel__button"
          aria-label={buttonName}
          title={buttonName}
          aria-expanded={isOpen}
          onClick={toggle}
        >
          {isOpen ? <MakeSmallIcon /> : <OpenPanelIcon />}
        </button>
      </div>
      {isOpen && (
        <ul className="quiet-panel__deals">
          {content.deals.map((deal) => (
            <li key={deal.id} className="quiet-panel__deal">
              <span className="quiet-panel__name">
                <Link to={`/opportunities/${deal.id}`}>{deal.name}</Link>
              </span>
              <span className="quiet-panel__days">{t('{count} days', { count: deal.quiet_days })}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
