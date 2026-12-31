// An Account's page (/accounts/:id; US1-6, US3, US5, FR-002, FR-004, FR-011): every field,
// the owner's full name and when it was created and last changed, in Japan time, then its
// Activities section (009 FR-008), its Contacts section and (003 US5, FR-027) its Opportunities
// section. "Delete" asks first, saying how many Contacts (of those the user may see, research.md
// §5) will be kept without an Account, and always that its Activities will be deleted too (009
// FR-013). It does not wait for the Activities section.
// Before the details: "Prepare me for a visit" (008 US3), only when the server says that the AI can be
// used (user.ai). It has no key of its own, as on the Opportunity's page: the Activities section next
// to it has the same id as its key, and two equal keys would break both. During a delete's wait it
// cannot be used, and a running request is dropped.
// Rights (005 FR-026): Edit, Delete and "Log activity" by account.allowed, "New Contact" and "New
// Opportunity" by user.allowed.create, all from the server. Without the right the button is not
// there.
// A failed Delete (004 US4-3, FR-025, research.md §11): 404 (deleted by someone else) shows
// the not-found page with the link to the Accounts list; every other failure (refused, e.g.
// 409 account_has_opportunities or 403; lost connection; server error) shows the message at
// the top of the page, above the name (role="alert"), and puts the focus on the page heading.
// The message goes away when Delete is chosen again or another page opens. After a 403 (not after
// another failure) the Account is also fetched again (005 US5-8): the old page and the message
// stay, the buttons are locked until the answer; 404 -> the not-found page, another failure of
// that fetch -> its message is added.
// Delete (004 phase 6, T070: 004 US8-1..US8-4, US8-6, FR-037..FR-039; research.md §13):
// - "Delete" can be used only when both the Contacts and the Opportunities sections have loaded
//   or failed to load, so the refusal below is never missed.
// - With at least one Opportunity shown in its section: the server's refusal text is shown at
//   once at the top, the focus goes to the page heading; no question, no wait, no request.
// - Otherwise (no Opportunity shown: none, hidden ones, or the section failed): the question
//   (with the sentence about the Contacts that are kept), then 5 seconds with "Deleting <name>…
//   Undo" (useDelayedDelete, UndoBar), then the delete; the server's answer, also its refusal
//   because of Opportunities, goes to handleDeleteFailure (the rules above).
// - During the wait and until the answer is handled, Edit, "New Contact", "New Opportunity" and
//   Delete cannot be used, and nothing in the Activities section (009 FR-013); the back link, the
//   sidebar and the names in the Contacts and Opportunities sections stay usable (leaving the
//   page deletes nothing). Leaving after the delete was sent does not move
//   the user to another page.

import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import ActivitiesSection from '../components/ActivitiesSection.jsx'
import {
  ContactsIcon,
  DeleteIcon,
  EditIcon,
  NewIcon,
  OpportunitiesIcon,
} from '../components/Icons.jsx'
import RecordNotFound from '../components/RecordNotFound.jsx'
import UndoBar from '../components/UndoBar.jsx'
import VisitSummary from '../components/VisitSummary.jsx'
import { useLanguage } from '../i18n/language.jsx'
import { mark } from '../i18n/translate.js'
import { formatYen } from '../money.js'
import { useDelayedDelete } from '../useDelayedDelete.js'

// The server's text for 409 account_has_opportunities (backend/app/errors.py, 003 FR-015),
// shown at once when the page shows at least one Opportunity (004 FR-039).
const HAS_OPPORTUNITIES = mark(
  'This Account has Opportunities. Delete them or move them to another Account first.',
)

// A record id is a positive whole number: /accounts/abc is not an Account.
const ID_PATTERN = /^[1-9][0-9]*$/

export default function AccountDetailPage() {
  const { id } = useParams()
  if (!ID_PATTERN.test(id)) return <RecordNotFound backTo="/accounts" backLabel="Accounts" />
  // key: a different id gives a fresh page.
  return <AccountDetail key={id} id={id} />
}

// The confirmation text, e.g. "Delete Kobe Steel Works? 2 Contacts will be kept without an
// Account. Its Activities will be deleted too." With no Contacts there is no sentence about them.
// contactCount is null when the Contacts section could not be loaded: then the question gives no
// number. The sentence about the Activities is always there, without a number (009 FR-013).
// Four whole texts, never joined from pieces: Japanese has another word order (015). `t` is from useLanguage().
function deleteQuestion(t, name, contactCount) {
  if (contactCount === null) {
    return t(
      'Delete {name}? Its Contacts will be kept without an Account. Its Activities will be deleted too.',
      { name },
    )
  }
  if (contactCount === 0) return t('Delete {name}? Its Activities will be deleted too.', { name })
  if (contactCount === 1) {
    return t(
      'Delete {name}? 1 Contact will be kept without an Account. Its Activities will be deleted too.',
      { name },
    )
  }
  return t(
    'Delete {name}? {count} Contacts will be kept without an Account. Its Activities will be deleted too.',
    { name, count: contactCount },
  )
}

function AccountDetail({ id }) {
  const navigate = useNavigate()
  const { user } = useAuth()
  const { t, tm, tw, formatDateTime } = useLanguage()
  const [account, setAccount] = useState(null)
  const [error, setError] = useState(null)
  const [notFound, setNotFound] = useState(false)
  // Number of Contacts in the Contacts section; null until that section has loaded, and
  // still null if it failed to load.
  const [contactCount, setContactCount] = useState(null)
  // True once the Contacts section has either loaded or failed: Delete waits for that.
  const [contactsDone, setContactsDone] = useState(false)
  // Number of Opportunities shown in the Opportunities section; null until that section has
  // loaded, and still null if it failed to load (004 FR-039).
  const [opportunityCount, setOpportunityCount] = useState(null)
  // True once the Opportunities section has either loaded or failed: Delete waits for that too.
  const [opportunitiesDone, setOpportunitiesDone] = useState(false)
  const [messages, setMessages] = useState([]) // the top message area
  const mounted = useRef(true)
  const headingRef = useRef(null)
  // The wait and the running delete: the page's actions cannot be used meanwhile.
  const delayedDelete = useDelayedDelete({ headingRef })
  const locked = delayedDelete.active

  // A failed delete (004 FR-025).
  async function handleDeleteFailure(err) {
    if (err.status === 404) {
      setNotFound(true) // deleted by someone else in the meantime (004 FR-025)
      return
    }
    // Every other failure, e.g. 409 account_has_opportunities, a lost connection or a server
    // error: the message at the top, the focus on the heading.
    setMessages([err.message])
    if (err.status === 403) {
      // The rights changed while the page was open: the old page stays visible while the Account
      // is fetched again, so a button without its right goes away (005 US5-8).
      try {
        const fresh = await api.get(`/accounts/${id}`)
        if (mounted.current) setAccount(fresh)
      } catch (fetchErr) {
        if (!mounted.current) return
        if (fetchErr.status === 404) {
          setNotFound(true)
          return
        }
        // The old page and the refusal message stay; the fetch's message is added.
        setMessages((current) => [...current, fetchErr.message])
      }
      if (!mounted.current) return // the page was left meanwhile
    }
    headingRef.current?.focus()
  }

  function handleDelete() {
    setMessages([]) // a new action clears the last message
    if (opportunityCount > 0) {
      // At least one Opportunity is shown: the refusal at once, no question, no wait, no
      // request (004 US8-4, FR-039).
      setMessages([HAS_OPPORTUNITIES])
      headingRef.current?.focus()
      return
    }
    const name = account.name
    if (!window.confirm(deleteQuestion(t, name, contactCount))) return // US5-2; Cancel: nothing
    const accountId = account.id // the Account whose question was confirmed
    delayedDelete.start({
      name,
      // Sent by the timer after the wait (004 US8-1). stillHere(): the page is still shown.
      send: async (stillHere) => {
        try {
          await api.del(`/accounts/${accountId}`)
          if (stillHere()) navigate('/accounts')
        } catch (err) {
          // Awaited: the buttons stay locked until the record is here again (005 US5-8).
          if (stillHere()) await handleDeleteFailure(err) // 004 US8-4, US8-6
        }
      },
    })
  }

  useEffect(() => {
    mounted.current = true
    let cancelled = false
    api
      .get(`/accounts/${id}`)
      .then((a) => {
        if (!cancelled) setAccount(a)
      })
      .catch((err) => {
        if (cancelled) return
        if (err.status === 404) setNotFound(true)
        else setError(err.message)
      })
    return () => {
      cancelled = true
      mounted.current = false
    }
  }, [id])

  if (notFound) return <RecordNotFound backTo="/accounts" backLabel="Accounts" />

  if (!account) {
    return (
      <section>
        <p>
          <Link to="/accounts">{t('← Back to Accounts')}</Link>
        </p>
        {error ? <p className="alert alert-error">{tm(error)}</p> : <p className="muted">{t('Loading…')}</p>}
      </section>
    )
  }

  // The rights from the server (005 FR-026). Without the right the button is not there.
  const canEdit = account.allowed?.edit
  const canDelete = account.allowed?.delete

  return (
    <section>
      <p>
        <Link to="/accounts">{t('← Back to Accounts')}</Link>
      </p>

      {messages.length > 0 && (
        <div className="alert alert-error top-message" role="alert">
          {messages.map((message, i) => (
            <p key={i} className="alert-line">
              {tm(message)}
            </p>
          ))}
        </div>
      )}

      <div className="page-header">
        <h1 ref={headingRef} tabIndex={-1}>
          {account.name}
        </h1>
        {(canEdit || canDelete) && (
          <div className="header-actions">
            {canEdit && (
              <Link
                to={`/accounts/${account.id}/edit`}
                className="btn btn-primary"
                aria-disabled={locked || undefined}
                onClick={(event) => {
                  if (locked) event.preventDefault()
                }}
              >
                <EditIcon />
                {t('Edit')}
              </Link>
            )}
            {canDelete && (
              <button
                type="button"
                className="btn btn-danger"
                ref={delayedDelete.deleteButtonRef}
                onClick={handleDelete}
                // Both sections first: the count in the question needs the Contacts, the refusal at
                // once needs the Opportunities (004 FR-039). If a section failed, Delete still works
                // (the question then gives no number; the server answers after the wait).
                disabled={!contactsDone || !opportunitiesDone || locked}
              >
                <DeleteIcon />
                {t('Delete')}
              </button>
            )}
          </div>
        )}
      </div>

      {delayedDelete.phase === 'waiting' && (
        <UndoBar
          name={delayedDelete.name}
          onUndo={delayedDelete.undo}
          buttonRef={delayedDelete.undoButtonRef}
        />
      )}

      {user?.ai && (
        <VisitSummary kind="account" recordId={account.id} disabled={delayedDelete.active} />
      )}

      <div className="card">
        <dl className="detail-grid">
          <Detail label={t('Industry')} value={tw('industries', account.industry)} />
          <Detail label={t('Phone')} value={account.phone} />
          <Detail
            label={t('Website')}
            value={
              account.website && (
                // Only http/https addresses can be stored (research.md §8).
                <a href={account.website} target="_blank" rel="noopener noreferrer">
                  {account.website}
                </a>
              )
            }
          />
          <Detail label={t('Street')} value={account.street} />
          <Detail label={t('City')} value={account.city} />
          <Detail label={t('Prefecture/State')} value={account.prefecture_state} />
          <Detail label={t('Postal code')} value={account.postal_code} />
          <Detail label={t('Country')} value={account.country} />
          <Detail
            label={t('Description')}
            value={account.description && <span className="pre-wrap">{account.description}</span>}
          />
          <Detail label={t('Owner')} value={account.owner.full_name} />
          <Detail label={t('Created')} value={formatDateTime(account.created_at)} />
          <Detail label={t('Last changed')} value={formatDateTime(account.updated_at)} />
        </dl>
      </div>

      {/* Loads by itself; Delete does not wait for it (009 FR-013). */}
      <ActivitiesSection
        key={account.id}
        kind="account"
        recordId={account.id}
        owner={account.owner}
        canLog={account.allowed?.log_activity}
        disabled={delayedDelete.active}
      />

      <AccountContacts
        accountId={account.id}
        locked={locked}
        onLoaded={(list) => {
          setContactCount(list.length)
          setContactsDone(true)
        }}
        onFailed={() => setContactsDone(true)}
      />

      {/* Loads by itself: if it fails, only this section shows the message; the rest of the
          page, including Delete, still works (003 research.md §14 (a)). */}
      <AccountOpportunities
        accountId={account.id}
        locked={locked}
        onLoaded={(list) => {
          setOpportunityCount(list.length)
          setOpportunitiesDone(true)
        }}
        onFailed={() => setOpportunitiesDone(true)}
      />
    </section>
  )
}

// "New Contact" / "New Opportunity" of a section: like Edit, it cannot be used during the
// delete's wait (aria-disabled, a click does nothing; 004 research.md §13 (c)).
function SectionNewLink({ to, locked, children }) {
  return (
    <Link
      to={to}
      className="btn btn-primary"
      aria-disabled={locked || undefined}
      onClick={(event) => {
        if (locked) event.preventDefault()
      }}
    >
      <NewIcon />
      {children}
    </Link>
  )
}

// The Account's Contacts section (US3-1, US3-2, FR-011): the Contacts linked to this Account
// that the user may see. A name opens the Contact's page with { fromAccountId } in the router
// state, so its back link returns here. "New Contact" opens the form with this Account chosen.
// onLoaded(list) passes the loaded list up to the page (for the count in the delete question),
// so the list is loaded only once. onFailed() tells the page the section could not be loaded.
function AccountContacts({ accountId, locked, onLoaded, onFailed }) {
  const { user } = useAuth()
  const { t, tm, tw, personName } = useLanguage()
  const [contacts, setContacts] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    let cancelled = false
    api
      .get(`/contacts?account_id=${accountId}`)
      .then((list) => {
        if (cancelled) return
        setContacts(list)
        onLoaded?.(list)
      })
      .catch((err) => {
        if (cancelled) return
        setError(err.message)
        onFailed?.()
      })
    return () => {
      cancelled = true
    }
  }, [accountId])

  return (
    <div className="related-section">
      <div className="page-header">
        <h2>
          <ContactsIcon size={20} />
          {t('Contacts')}
        </h2>
        {user?.allowed?.create?.contact && (
          <SectionNewLink to={`/contacts/new?accountId=${accountId}`} locked={locked}>
            {t('New Contact')}
          </SectionNewLink>
        )}
      </div>

      {error && <p className="alert alert-error">{tm(error)}</p>}
      {!error && contacts === null && <p className="muted">{t('Loading…')}</p>}
      {contacts && contacts.length === 0 && (
        <p className="muted empty-list">
          <ContactsIcon size={24} />
          {t('No Contacts yet.')}
        </p>
      )}

      {/* Table box and data-label: on a phone each row is a card (003 research.md §16 (d)). */}
      {contacts && contacts.length > 0 && (
        <div className="table-box">
          <table className="data-table">
            <thead>
              <tr>
                <th>{tw('person', 'Name')}</th>
                <th>{t('Job title')}</th>
                <th>{t('Email')}</th>
                <th>{t('Phone')}</th>
              </tr>
            </thead>
            <tbody>
              {contacts.map((c) => (
                <tr key={c.id}>
                  <td data-label={tw('person', 'Name')} className="cell-text">
                    <Link to={`/contacts/${c.id}`} state={{ fromAccountId: accountId }}>
                      {personName(c)}
                    </Link>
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
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

// The Account's Opportunities section (003 US5-1, US5-2, FR-012, FR-027, FR-038): the
// Opportunities of this Account that the user may see, open and closed, in the server's order
// (open first, each by expected close date). Its own request, its own "Loading…" and its own
// message, shown only here (003 research.md §14 (a)). Since 004 phase 6 (FR-039) Delete waits
// until this section has loaded or failed: onLoaded(list) passes the list up (an Opportunity
// shown means the refusal at once), onFailed() says it could not be loaded. The table looks like
// the Opportunities list (table box, data-label, cell-text, cell-nowrap), so on a phone each row
// is a card. A name opens the Opportunity's page with { fromAccountId } in the router state, so
// its back link and Delete return here. "New Opportunity" opens the form with this Account chosen.
function AccountOpportunities({ accountId, locked, onLoaded, onFailed }) {
  const { user } = useAuth()
  const { t, tm, tw, formatDate } = useLanguage()
  const [opportunities, setOpportunities] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    let cancelled = false
    api
      .get(`/opportunities?account_id=${accountId}`)
      .then((list) => {
        if (cancelled) return
        setOpportunities(list)
        onLoaded?.(list)
      })
      .catch((err) => {
        if (cancelled) return
        setError(err.message)
        onFailed?.()
      })
    return () => {
      cancelled = true
    }
  }, [accountId])

  return (
    <div className="related-section">
      <div className="page-header">
        <h2>
          <OpportunitiesIcon size={20} />
          {t('Opportunities')}
        </h2>
        {user?.allowed?.create?.opportunity && (
          <SectionNewLink to={`/opportunities/new?accountId=${accountId}`} locked={locked}>
            {t('New Opportunity')}
          </SectionNewLink>
        )}
      </div>

      {error && <p className="alert alert-error">{tm(error)}</p>}
      {!error && opportunities === null && <p className="muted">{t('Loading…')}</p>}
      {opportunities && opportunities.length === 0 && (
        <p className="muted empty-list">
          <OpportunitiesIcon size={24} />
          {t('No Opportunities yet.')}
        </p>
      )}

      {opportunities && opportunities.length > 0 && (
        <div className="table-box">
          <table className="data-table">
            <thead>
              <tr>
                <th>{tw('opportunity', 'Name')}</th>
                <th>{t('Stage')}</th>
                <th>{t('Amount')}</th>
                <th>{t('Expected close date')}</th>
                <th>{t('Owner')}</th>
              </tr>
            </thead>
            <tbody>
              {opportunities.map((o) => (
                <tr key={o.id}>
                  <td data-label={tw('opportunity', 'Name')} className="cell-text">
                    <Link to={`/opportunities/${o.id}`} state={{ fromAccountId: accountId }}>
                      {o.name}
                    </Link>
                  </td>
                  <td data-label={t('Stage')} className="cell-nowrap">
                    {tw('opportunity_stages', o.stage)}
                  </td>
                  <td data-label={t('Amount')} className="cell-nowrap">
                    {formatYen(o.amount)}
                  </td>
                  <td data-label={t('Expected close date')}>
                    <span className="cell-nowrap">{formatDate(o.expected_close_date)}</span>
                    {o.is_overdue && <span className="overdue-mark">{t('Overdue')}</span>}
                  </td>
                  <td data-label={t('Owner')} className="cell-text">
                    {o.owner.full_name}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

function Detail({ label, value }) {
  return (
    <>
      <dt>{label}</dt>
      <dd>{value || <span className="muted">—</span>}</dd>
    </>
  )
}
