// The frame around every page after login (FR-017): header, sidebar and the page.
//
// The header's menu button hides and shows the sidebar (003 US8, US9-8..US9-10, FR-034,
// FR-035, FR-038; research.md §15). Two separate states:
// - menuHidden (tablet and PC): the remembered choice, read from and written to localStorage
//   (MENU_HIDDEN_KEY), each inside try/catch: if the browser refuses storage, the button still
//   works for this visit. No remembered value -> shown. It is read in the state's first value,
//   before the first display, so a hidden menu never flashes when a page opens (§15 (g)).
// - phoneMenuOpen (phone only, never saved): the menu over the page. Closed on every page
//   change, with Escape, by a tap outside the menu, and by every menu entry (also the entry of
//   the page already open). Set to closed when the window becomes wider than a phone (§15 (d)).
// On a phone the remembered choice is neither used nor changed.
// While the phone menu is open the page behind it is inert (cannot be used or reached with
// Tab); the header stays usable (§15 (c)).
// Focus: when the phone menu opens, its first entry; when it closes without a page change
// ("Hide menu", Escape, a tap outside, the entry of the page already open = same pathname,
// §15 (f)), the header's menu button.
// The quiet panel (009 US7) stands inside <main>, before the page: it stays when the page changes, and it is inert too
// behind the open phone menu.

import { useEffect, useRef, useState } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import { useLanguage } from '../i18n/language.jsx'
import { useIsPhone } from '../screen.js'
import Header from './Header.jsx'
import QuietPanel from './QuietPanel.jsx'
import Sidebar from './Sidebar.jsx'

const MENU_HIDDEN_KEY = 'tecnos_crm_menu_hidden'

function readMenuHidden() {
  try {
    return window.localStorage.getItem(MENU_HIDDEN_KEY) === 'true'
  } catch {
    return false // storage refused: shown
  }
}

function saveMenuHidden(hidden) {
  try {
    window.localStorage.setItem(MENU_HIDDEN_KEY, hidden ? 'true' : 'false')
  } catch {
    // Storage refused: the choice works for this visit only.
  }
}

export default function Layout() {
  const { t } = useLanguage()
  const isPhone = useIsPhone()
  const location = useLocation()
  const [menuHidden, setMenuHidden] = useState(readMenuHidden)
  const [phoneMenuOpen, setPhoneMenuOpen] = useState(false)
  const menuButtonRef = useRef(null)
  const sidebarRef = useRef(null)

  const phoneOpen = isPhone && phoneMenuOpen

  // Every page change closes the phone menu.
  useEffect(() => {
    setPhoneMenuOpen(false)
  }, [location.key])

  // Wider than a phone: the phone menu is closed, so it is not still open when the window
  // becomes narrow again (§15 (d)).
  useEffect(() => {
    if (!isPhone) setPhoneMenuOpen(false)
  }, [isPhone])

  // The phone menu has just opened: the focus goes to its first entry.
  useEffect(() => {
    if (phoneOpen) sidebarRef.current?.querySelector('a')?.focus()
  }, [phoneOpen])

  // Closed without a page change: the focus goes back to the menu button.
  function closePhoneMenuToButton() {
    setPhoneMenuOpen(false)
    menuButtonRef.current?.focus()
  }

  // Escape closes the phone menu.
  useEffect(() => {
    if (!phoneOpen) return undefined
    function handleKeyDown(event) {
      if (event.key === 'Escape') closePhoneMenuToButton()
    }
    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [phoneOpen])

  function handleMenuButton() {
    if (isPhone) {
      if (phoneMenuOpen) closePhoneMenuToButton()
      else setPhoneMenuOpen(true)
      return
    }
    const next = !menuHidden
    saveMenuHidden(next)
    setMenuHidden(next)
  }

  // Every entry closes the phone menu. The entry of the page already open (the same pathname)
  // changes no page, so the focus goes back to the menu button; another entry opens its page.
  function handleEntryChosen(path) {
    if (!phoneOpen) return
    if (path === location.pathname) closePhoneMenuToButton()
    else setPhoneMenuOpen(false)
  }

  const menuShown = isPhone ? phoneMenuOpen : !menuHidden
  const shellClass = [
    'app-shell',
    !isPhone && menuHidden && 'app-shell--menu-hidden',
    phoneOpen && 'app-shell--phone-menu-open',
  ]
    .filter(Boolean)
    .join(' ')

  return (
    <div className={shellClass}>
      <Header
        menuLabel={menuShown ? t('Hide menu') : t('Show menu')}
        menuExpanded={menuShown}
        onMenuButton={handleMenuButton}
        menuButtonRef={menuButtonRef}
      />
      <Sidebar sidebarRef={sidebarRef} onEntryChosen={handleEntryChosen} />
      {/* The dimmed page behind the open phone menu: a tap here closes the menu. */}
      {phoneOpen && (
        <div className="menu-backdrop" aria-hidden="true" onClick={closePhoneMenuToButton} />
      )}
      <main className="app-main" inert={phoneOpen}>
        <QuietPanel />
        <Outlet />
      </main>
    </div>
  )
}
