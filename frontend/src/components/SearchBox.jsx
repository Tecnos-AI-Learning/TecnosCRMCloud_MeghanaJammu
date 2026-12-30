// A search box for a list page (US4, FR-013): a text input, "Search" and "Clear".
// onSearch receives the trimmed text ('' means "show the full list").
// e.g. <SearchBox label="Search Accounts by name" value={query} onSearch={setQuery} />
// `value` is the search in force; the box follows it when it changes from outside
// (for example the page's "Clear search" link).
// 015: the page translates `label`.

import { useEffect, useState } from 'react'
import { useLanguage } from '../i18n/language.jsx'
import { SearchIcon } from './Icons.jsx'

export default function SearchBox({ label, value = '', onSearch }) {
  const { t } = useLanguage()
  const [text, setText] = useState(value)

  useEffect(() => {
    setText(value)
  }, [value])

  function handleSubmit(event) {
    event.preventDefault()
    onSearch(text.trim())
  }

  function handleClear() {
    setText('')
    onSearch('')
  }

  return (
    <form className="search-box" role="search" onSubmit={handleSubmit}>
      <label className="visually-hidden" htmlFor="search-text">
        {label}
      </label>
      <input
        id="search-text"
        type="search"
        placeholder={label}
        value={text}
        onChange={(event) => setText(event.target.value)}
      />
      <button type="submit" className="btn btn-primary">
        <SearchIcon />
        {t('Search')}
      </button>
      <button type="button" className="btn" onClick={handleClear} disabled={!text && !value}>
        {t('Clear')}
      </button>
    </form>
  )
}
