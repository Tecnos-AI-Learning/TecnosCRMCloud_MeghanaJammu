// The switch "EN / 日本語" (015 FR-001, FR-002; research.md §6): in the header from 768 px, in the phone menu, and on
// the login page. styles.css shows exactly one at each width.
// - Two real buttons, so Tab, Enter and Space work and the focus stays on the one that was pressed.
// - aria-pressed says which language is chosen; it is also filled and underlined, not only coloured.
// - The two names are the same in both languages. Each has its own `lang`, so 日本語 is read with a
//   Japanese voice.

import { useLanguage } from '../i18n/language.jsx'

export default function LanguageSwitch() {
  const { language, chooseLanguage, t } = useLanguage()

  return (
    <div className="language-switch" role="group" aria-label={t('Language')}>
      <button type="button" className="language-switch__button" lang="en"
        aria-pressed={language === 'en'} onClick={() => chooseLanguage('en')}>
        EN
      </button>
      <button type="button" className="language-switch__button" lang="ja"
        aria-pressed={language === 'ja'} onClick={() => chooseLanguage('ja')}>
        日本語
      </button>
    </div>
  )
}
