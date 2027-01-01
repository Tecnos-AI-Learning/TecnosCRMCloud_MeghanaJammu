// The chosen language and the functions that follow it (015 FR-003 to FR-007; research.md §4, §5).
// - A switch only renders again: no page is mounted again and no request starts. Never give a component a
//   `key` with the language, and never put the language (or t, tm, tw) into the list of an effect.
// - The choice is written ONLY by a click (chooseLanguage). Following the browser or another tab writes
//   nothing, so two tabs can never answer each other in a circle.
// - The browser can block its storage: then the choice counts until the page is loaded again.
// - Dates and times follow the language too: pages take formatDate, formatDateTime and formatMonth from here, never from
//   dates.js. In the same way personName(contact or lead) gives the name in the right order (FR-014), never contactName.js.
// e.g. const { t, tm, tw, formatDate, personName } = useLanguage()

import { createContext, useCallback, useContext, useEffect, useLayoutEffect, useMemo, useState } from 'react'
import { contactFullName } from '../contactName.js'
import { formatDate, formatDateTime, formatMonth } from '../dates.js'
import ja from './ja.json'
import { createTranslator, firstLanguage } from './translate.js'

const LANGUAGE_KEY = 'tecnos_crm_language'

// Everything that follows one language.
function functionsFor(language) {
  return {
    ...createTranslator(language, ja),
    formatDate: (value) => formatDate(value, language),
    formatDateTime: (iso) => formatDateTime(iso, language),
    formatMonth: (month) => formatMonth(month, language),
    personName: (person) => contactFullName(person, language),
  }
}

const FUNCTIONS = { en: functionsFor('en'), ja: functionsFor('ja') }

function readLanguage() {
  return firstLanguage(
    () => window.localStorage.getItem(LANGUAGE_KEY),
    window.navigator.languages ?? [window.navigator.language],
  )
}

const LanguageContext = createContext(null)

export function LanguageProvider({ children }) {
  const [language, setLanguage] = useState(readLanguage)

  // The language of the page for fonts and screen readers. A layout effect runs before the browser paints, so it is
  // right before the first text is seen, and at every switch.
  useLayoutEffect(() => {
    document.documentElement.lang = language
  }, [language])

  // Another tab chose a language. The browser sends "storage" only to the OTHER tabs. The listener in auth.jsx is
  // separate and reacts only to the login token.
  useEffect(() => {
    function handleStorage(event) {
      if (event.key === LANGUAGE_KEY && Object.hasOwn(FUNCTIONS, event.newValue ?? '')) {
        setLanguage(event.newValue)
      }
    }
    window.addEventListener('storage', handleStorage)
    return () => window.removeEventListener('storage', handleStorage)
  }, [])

  const chooseLanguage = useCallback((chosen) => {
    setLanguage(chosen)
    try {
      window.localStorage.setItem(LANGUAGE_KEY, chosen)
    } catch {
      // Storage blocked: the choice works until the page is loaded again.
    }
  }, [])

  const value = useMemo(
    () => ({ language, chooseLanguage, ...FUNCTIONS[language] }),
    [language, chooseLanguage],
  )

  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>
}

export function useLanguage() {
  const context = useContext(LanguageContext)
  if (!context) throw new Error('useLanguage must be used inside <LanguageProvider>.')
  return context
}
