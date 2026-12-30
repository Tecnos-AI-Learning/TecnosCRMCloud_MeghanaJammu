// The Contacts list (/contacts; US2-4, US4, FR-010, FR-013): the Contacts the user may see,
// sorted by last name, first name by the server. The full name links to the Contact's page,
// the Account name to the Account's page. The search box sends the trimmed text as ?q=
// (first name, last name or "First Last"); an empty search shows the full list. "New Contact"
// only when the server says that the user may create one (005 FR-026). An Account the user may not
// see (account_hidden) is "Account not available", with no link (005 US2-7).

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import { ContactsIcon, NewIcon } from '../components/Icons.jsx'
import SearchBox from '../components/SearchBox.jsx'
import { useLanguage } from '../i18n/language.jsx'

export default function ContactsPage() {
  const { user } = useAuth()
  const { t, tm, tw, personName } = useLanguage()
  const [contacts, setContacts] = useState(null)
  const [error, setError] = useState(null)
  const [query, setQuery] = useState('')

  useEffect(() => {
    let cancelled = false
    setContacts(null)
    setError(null)
    const path = query ? `/contacts?q=${encodeURIComponent(query)}` : '/contacts'
    api
      .get(path)
      .then((list) => {
        if (!cancelled) setContacts(list)
      })
      .catch((err) => {
        // e.g. 403 from the central permission check. 401s are handled by api.js.
        if (!cancelled) setError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [query])

  return (
    <section>
      <div className="page-header">
        <h1>{t('Contacts')}</h1>
        {user?.allowed?.create?.contact && (
          <Link to="/contacts/new" className="btn btn-primary">
            <NewIcon />
            {t('New Contact')}
          </Link>
        )}
      </div>

      <SearchBox label={t('Search Contacts by name')} value={query} onSearch={setQuery} />

      {error && <p className="alert alert-error">{tm(error)}</p>}
      {!error && contacts === null && <p className="muted">{t('Loading…')}</p>}

      {contacts && contacts.length === 0 && !query && (
        <p className="muted empty-list">
          <ContactsIcon size={24} />
          {t('No Contacts yet.')}
        </p>
      )}
      {contacts && contacts.length === 0 && query && (
        <p className="muted">
          {t('No records match your search.')}{' '}
          <button type="button" className="link-button" onClick={() => setQuery('')}>
            {t('Clear search')}
          </button>
        </p>
      )}

      {/* Table box and data-label: on a phone each row is a card (003 research.md §16 (d)). */}
      {contacts && contacts.length > 0 && (
        <div className="table-box">
          <table className="data-table">
            <thead>
              <tr>
                <th>{tw('person', 'Name')}</th>
                <th>{t('Account')}</th>
                <th>{t('Job title')}</th>
                <th>{t('Email')}</th>
                <th>{t('Phone')}</th>
                <th>{t('Owner')}</th>
              </tr>
            </thead>
            <tbody>
              {contacts.map((c) => (
                <tr key={c.id}>
                  <td data-label={tw('person', 'Name')} className="cell-text">
                    <Link to={`/contacts/${c.id}`}>{personName(c)}</Link>
                  </td>
                  <td data-label={t('Account')} className="cell-text">
                    {c.account && <Link to={`/accounts/${c.account.id}`}>{c.account.name}</Link>}
                    {c.account_hidden && <span className="muted">{t('Account not available')}</span>}
                  </td>
                  <td data-label={t('Job title')} className="cell-text">
                    {c.job_title}
                  </td>
                  <td data-label={t('Email')} className="cell-text">
                    {c.email}
                  </td>
                  <td data-label={t('Phone')} className="cell-text">
                    {c.phone}
                  </td>
                  <td data-label={t('Owner')} className="cell-text">
                    {c.owner.full_name}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
