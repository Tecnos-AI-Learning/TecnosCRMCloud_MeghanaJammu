// One Activity as a card, only to read (013 FR-003, research.md §8). Used by the Activities section of
// an Account's and an Opportunity's page (ActivitiesSection.jsx) and by the Activities page.
// - headId: the id of the head, for the aria-describedby of the section's buttons. The page has none.
// - showRecord: with the line "Account: <name>" or "Opportunity: <name>" and its link.
// - fromAccountId: the Account whose page has the link, for "← Back" on the Opportunity's page.
// - children: what the section adds below, its message and buttons.
// tabIndex -1: "Show all" and "Show more" put the focus on the first new one.

import { Link } from 'react-router-dom'
import { useLanguage } from '../i18n/language.jsx'
import { CallIcon, EmailIcon, NoteIcon, VisitIcon } from './Icons.jsx'

// The icon before the type (001 research.md §19). A type without one shows only its name.
const TYPE_ICONS = { Call: CallIcon, Visit: VisitIcon, Email: EmailIcon, Note: NoteIcon }

export default function ActivityCard({
  activity,
  headId,
  showRecord = false,
  fromAccountId,
  children,
}) {
  const { t, tw, formatDate } = useLanguage()
  const TypeIcon = TYPE_ICONS[activity.type]
  const { record } = activity
  const isAccount = record.type === 'account'
  return (
    <li className="activity" data-activity-id={activity.id} tabIndex={-1}>
      <p className="activity__head" id={headId}>
        {TypeIcon && <TypeIcon />}
        <strong>{tw('activity_types', activity.type)}</strong>{' '}
        <span className="cell-nowrap">{formatDate(activity.activity_date)}</span>
      </p>
      {showRecord && (
        <p className="activity__line">
          {isAccount ? t('Account:') : t('Opportunity:')}{' '}
          <Link
            to={isAccount ? `/accounts/${record.id}` : `/opportunities/${record.id}`}
            state={fromAccountId === undefined ? undefined : { fromAccountId }}
          >
            {activity.record.name}
          </Link>
        </p>
      )}
      <p className="activity__text">{activity.text}</p>
      {activity.next_action && (
        <p className="activity__line">
          <strong>{t('Next action:')}</strong> {activity.next_action}{' '}
          <span className="cell-nowrap">
            {t('(due {date})', { date: formatDate(activity.due_date) })}
          </span>
          {activity.is_done && <span className="done-mark">{t('Done')}</span>}
        </p>
      )}
      <p className="activity__line muted">
        {t('Logged by {name}', { name: activity.logged_by.full_name })}
      </p>
      {children}
    </li>
  )
}
