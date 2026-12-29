// The Leads list (/leads; 004 US1-10, US1-11, US7-3, FR-006, FR-007, FR-035; research.md §11).
// - Groups "Open" (chosen when the list opens), "Not a fit", "Converted" and "All": buttons in a
//   group, the chosen one with aria-pressed="true" (as the board's "All" / "My Opportunities"),
//   so a screen reader also hears which one is chosen. The server sorts each group.
// - The search box sends the trimmed text as ?q= (first name, last name, "First Last" or
//   company), inside the chosen group. The search stays when the group changes, and the group
//   stays when the search changes. Both are kept only while the list is open (research.md §11).
// - Every request gets a number; an answer that is not the latest one is ignored, so an older
//   answer never replaces a newer one when the user switches quickly.
// - An empty group has its own message; a search without a match says so, with "Clear search".
// - Columns: name (a link to the Lead's page), company, stage, email, phone, owner; "Not a fit"
//   adds the reason, "Converted" the converted time (JST). The table sits in a table box and
//   every cell has a data-label, so on a phone each row is a card (003 FR-038).
// - "New Lead" only when the server says that the user may create one (005 FR-026).

import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import { LeadsIcon, NewIcon } from '../components/Icons.jsx'
import SearchBox from '../components/SearchBox.jsx'
import { useLanguage } from '../i18n/language.jsx'
import { mark } from '../i18n/translate.js'

const GROUPS = [
  { value: 'open', label: mark('Open'), empty: mark('No open Leads.') },
  { value: 'not_a_fit', label: mark('Not a fit'), empty: mark('No Leads are marked Not a fit.') },
  { value: 'converted', label: mark('Converted'), empty: mark('No Leads have been converted yet.') },
  { value: 'all', label: mark('All'), empty: mark('No Leads yet.') },
]

export default function LeadsPage() {
  const { user } = useAuth()
  const { t, tm, tw, personName, formatDateTime } = useLanguage()
  const [group, setGroup] = useState('open')
  const [query, setQuery] = useState('')
  const [leads, setLeads] = useState(null) // null while loading
  const [shownGroup, setShownGroup] = useState('open') // the group of the rows shown
  const [error, setError] = useState(null)
  const lastRequest = useRef(0)

  useEffect(() => {
    const requestNumber = ++lastRequest.current
    setLeads(null)
    setError(null)
    const params = new URLSearchParams({ group })
    if (query) params.set('q', query)
    api
      .get(`/leads?${params}`)
      .then((list) => {
        if (requestNumber !== lastRequest.current) return // an older answer: ignored
        setLeads(list)
        setShownGroup(group)
      })
      .catch((err) => {
        // e.g. 403 from the central permission check. 401s are handled by api.js.
        if (requestNumber === lastRequest.current) setError(err.message)
      })
  }, [group, query])

  // Leaving the page: any answer still on its way is ignored.
  useEffect(() => () => {
    lastRequest.current += 1
  }, [])

  const groupInfo = GROUPS.find((g) => g.value === shownGroup)
  const showReason = shownGroup === 'not_a_fit'
  const showConverted = shownGroup === 'converted'

  return (
    <section>
      <div className="page-header">
        <h1>{t('Leads')}</h1>
        {user?.allowed?.create?.lead && (
          <Link to="/leads/new" className="btn btn-primary">
            <NewIcon />
            {t('New Lead')}
          </Link>
        )}
      </div>

      <div className="board-toolbar">
        <div className="board-views" role="group" aria-label={t('Which Leads')}>
          {GROUPS.map((g) => (
            <button key={g.value} type="button" className="btn board-view-button"
              aria-pressed={group === g.value} onClick={() => setGroup(g.value)}>
              {t(g.label)}
            </button>
          ))}
        </div>
      </div>

      <SearchBox label={t('Search Leads by name or company')} value={query} onSearch={setQuery} />

      {error && <p className="alert alert-error">{tm(error)}</p>}
      {!error && leads === null && <p className="muted">{t('Loading…')}</p>}

      {leads && leads.length === 0 && !query && (
        <p className="muted empty-list">
          <LeadsIcon size={24} />
          {t(groupInfo.empty)}
        </p>
      )}
      {leads && leads.length === 0 && query && (
        <p className="muted">
          {t('No records match your search.')}{' '}
          <button type="button" className="link-button" onClick={() => setQuery('')}>
            {t('Clear search')}
          </button>
        </p>
      )}

      {leads && leads.length > 0 && (
        <div className="table-box">
          <table className="data-table">
            <thead>
              <tr>
                <th>{tw('person', 'Name')}</th>
                <th>{t('Company')}</th>
                <th>{t('Stage')}</th>
                {showReason && <th>{t('Reason')}</th>}
                {showConverted && <th>{tw('dates', 'Converted')}</th>}
                <th>{t('Email')}</th>
                <th>{t('Phone')}</th>
                <th>{t('Owner')}</th>
              </tr>
            </thead>
            <tbody>
              {leads.map((lead) => (
                <tr key={lead.id}>
                  <td data-label={tw('person', 'Name')} className="cell-text">
                    <Link to={`/leads/${lead.id}`}>{personName(lead)}</Link>
                  </td>
                  <td data-label={t('Company')} className="cell-text">
                    {lead.company}
                  </td>
                  <td data-label={t('Stage')} className="cell-nowrap">
                    {tw('lead_stages', lead.stage)}
                  </td>
                  {showReason && (
                    <td data-label={t('Reason')} className="cell-nowrap">
                      {tw('not_a_fit_reasons', lead.not_a_fit_reason)}
                    </td>
                  )}
                  {showConverted && (
                    <td data-label={tw('dates', 'Converted')} className="cell-nowrap">
                      {formatDateTime(lead.converted_at)}
                    </td>
                  )}
                  <td data-label={t('Email')} className="cell-text">
                    {lead.email}
                  </td>
                  <td data-label={t('Phone')} className="cell-text">
                    {lead.phone}
                  </td>
                  <td data-label={t('Owner')} className="cell-text">
                    {lead.owner.full_name}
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
