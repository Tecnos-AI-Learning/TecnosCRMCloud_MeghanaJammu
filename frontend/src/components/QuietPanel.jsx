// The quiet panel (009 US7, E10, FR-029 to FR-035, FR-048; research.md §10): the user's three quietest deals on every
// page except Home. It stands in Layout.jsx, which stays when the page changes, so the panel stays too.
// - Loading (endpoint 52): on every page change except to Home (location.key). A newer page change makes an older
//   answer worthless. The old content stays until the answer comes; an error or an empty list removes the panel, without a
//   message. The filters of the Opportunities pages do not change location.key, so they load nothing here.
// - The content is kept with the login token it was loaded with, and drawn only while this is the stored token.
// - Tablet and PC: fixed at the bottom right; small or open is remembered as the hidden menu in Layout.jsx.
// - Phone: a part of the page at its top. The remembered choice is neither used nor changed; "Open" counts only for the
//   present location.key, so the next page shows it small at once.
// - Focus: the panel never takes it when it appears. When the focused link or the whole panel goes away, the focus goes to the
//   button of the panel, or to the heading of the page. The button is one element that changes its icon and its name.
// - Nothing becomes unusable: the free space at the end of the page follows the measured height, and an element behind the
//   panel that gets the focus by keyboard or by the app is scrolled free.
// Phase 7 adds the grip and the move button to the title line, and the free places.

import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { api, getToken } from '../api.js'
import { useLanguage } from '../i18n/language.jsx'
import { useIsPhone } from '../screen.js'
import { MakeSmallIcon, OpenPanelIcon } from './Icons.jsx'

const SMALL_KEY = 'tecnos_crm_quiet_panel_small'

// The panel stands 16 px above the edge of the window (styles.css, .quiet-panel--floating), and 8 px stay free above it.
const ROOM_ABOVE = 8
const ROOM = 16 + ROOM_ABOVE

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

  const panelRef = useRef(null)
  const buttonRef = useRef(null)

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

  // ---- Nothing behind the panel becomes unusable ------------------------------------------

  // The free space at the end of the page, and scroll-padding-bottom (styles.css). None without a floating panel.
  useLayoutEffect(() => {
    if (!isFloating) return undefined
    const panel = panelRef.current
    const root = document.documentElement
    const update = () => root.style.setProperty('--quiet-panel-space', `${panel.offsetHeight + ROOM}px`)
    update()
    const observer = new ResizeObserver(update)
    observer.observe(panel)
    return () => {
      observer.disconnect()
      root.style.removeProperty('--quiet-panel-space')
    }
  }, [isFloating])

  // The one rule for an element that gets the focus. It waits for the next frame, when the browser and the page have
  // made their own scrolling. Not while a mouse button is down: the page would move away under the click, and the list
  // of a drop-down would close.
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
      if (isPressed) return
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
    document.addEventListener('focusin', handleFocusIn)
    return () => {
      cancelAnimationFrame(frame)
      document.removeEventListener('pointerdown', handlePress, true)
      document.removeEventListener('pointerup', handleRelease, true)
      document.removeEventListener('pointercancel', handleRelease, true)
      document.removeEventListener('focusin', handleFocusIn)
    }
  }, [isFloating])

  // ---- Panel ------------------------------------------------------------------------------

  if (!isShown) return null

  const buttonName = isOpen ? t('Make small') : tw('panel', 'Open')
  return (
    <section
      ref={panelRef}
      className={`quiet-panel ${isPhone ? '' : 'quiet-panel--floating'} ${isOpen ? '' : 'quiet-panel--small'}`}
      aria-labelledby="quiet-panel-title"
    >
      <div className="quiet-panel__head">
        <span id="quiet-panel-title" className="quiet-panel__title">
          {t('Quiet deals')}
        </span>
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
