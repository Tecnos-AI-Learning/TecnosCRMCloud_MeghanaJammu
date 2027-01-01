"""Removes the old data and adds the demo data, in a session that the caller gives (specs/010-demo-data:
FR-006, FR-009 to FR-023; research.md R6 to R8; data-model.md, sections 1 and 11).

Nothing here commits, and nothing here checks which database it is: only fill.replace_all may call it.

- All times come from the one value `now`. A time later than `now` becomes `now`.
- created_at and updated_at are given for every record, and nothing is changed after its insert: an update
  would set updated_at to now, and the quiet days would be wrong. So the records are sent to the database kind
  by kind, and each link is there in the first insert.
- There is no logged-in user here, so permissions.py is asked about the owner of every record (D16).
"""

import re
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import delete, update
from sqlalchemy.orm import Session

from app import clock, permissions
from app.models import (
    Account,
    Activity,
    Contact,
    Lead,
    LoginAttempt,
    Opportunity,
    PasswordChangeAttempt,
    User,
)
from demo import notes, records
from demo.target import Refused

_JST = timezone(clock.JST_OFFSET)
_USERS_CREATED = 400  # days ago
# The hours of a day in Japan (data-model.md, section 1).
_CREATED, _CHANGED, _LOGGED, _DONE = time(10), time(15), time(17), time(18)

_REMOVE_IN_THIS_ORDER = (
    Activity,
    Lead,
    Opportunity,
    Contact,
    Account,
    PasswordChangeAttempt,
    LoginAttempt,
    User,
)
_ACTIVITY = re.compile(r"([CVEN])(\d+)(\*?)")


def remove_all(db: Session) -> None:
    """Every user and record, and the counted login attempts. app_locks and alembic_version stay. DELETE, never
    TRUNCATE: MySQL saves a TRUNCATE at once."""
    # MySQL refuses to delete a manager before the team.
    db.execute(
        update(User).values(manager_id=None), execution_options={"synchronize_session": False}
    )
    for model in _REMOVE_IN_THIS_ORDER:
        db.execute(delete(model), execution_options={"synchronize_session": False})
    # No old object may stay, or the new data could be linked to a deleted record.
    db.expunge_all()


def add_all(
    db: Session, now: datetime, password_hash: str, users_only: bool = False
) -> dict[str, int]:
    """Add the users and the records, and return how many of each kind. Refused when the data is not right."""
    return _Builder(db, now).add_all(password_hash, users_only)


def _not_right(number: str, reason: str) -> Refused:
    return Refused(
        f"The demo data is not right: {number}, {reason}. The old data is still there."
    )


class _Builder:
    def __init__(self, db: Session, now: datetime):
        self.db = db
        self.now = now
        self.today = now.astimezone(_JST).date()
        # By their names in records.py. `records` has the Accounts (A01, ...) and Opportunities (O01, ...).
        self.users: dict[str, User] = {}
        self.records: dict[str, Account | Opportunity] = {}
        self.contacts: dict[str, Contact] = {}

    def add_all(self, password_hash: str, users_only: bool) -> dict[str, int]:
        counts = {"users": self._add_users(password_hash)}
        for kind, add in (
            ("accounts", self._add_accounts),
            ("contacts", self._add_contacts),
            ("opportunities", self._add_opportunities),
            ("leads", self._add_leads),
            ("activities", self._add_activities),
        ):
            counts[kind] = 0 if users_only else add()
        return counts

    # -----------------------------------------------------------------------
    # Days and times

    def _day(self, rule: records.Today | records.InMonth) -> date:
        month_start = self.today.replace(day=1)
        if isinstance(rule, records.InMonth):
            years, month = divmod(self.today.month - 1 + rule.months, 12)
            return date(self.today.year + years, month + 1, rule.day)
        day = self.today + timedelta(days=rule.days)
        if rule.keep == "E":
            next_month = (month_start + timedelta(days=31)).replace(day=1)
            return min(day, next_month - timedelta(days=1))
        if rule.keep == "S":
            return max(day, month_start)
        return day

    def _at(self, day: date, hour: time) -> datetime:
        return min(datetime.combine(day, hour, tzinfo=_JST), self.now)

    def _times(self, created: int, changed: int | None = None) -> dict[str, datetime]:
        """created_at and updated_at from "days ago". The same day, or no second day: the same time."""
        created_at = self._at(self.today - timedelta(days=created), _CREATED)
        if changed is None or changed == created:
            return {"created_at": created_at, "updated_at": created_at}
        changed_at = self._at(self.today - timedelta(days=changed), _CHANGED)
        return {"created_at": created_at, "updated_at": changed_at}

    # -----------------------------------------------------------------------
    # Checks before a record is sent to the database (R8)

    def _owner(self, number: str, kind: str, name: str) -> User:
        owner = self.users[name]
        if not permissions.may_own_new(owner, [kind]):
            raise _not_right(number, "this user may not own it")
        return owner

    def _add(self, number: str, record) -> None:
        moments = (record.created_at, record.updated_at, getattr(record, "converted_at", None))
        days = (getattr(record, "closed_date", None), getattr(record, "activity_date", None))
        if any(moment is not None and moment > self.now for moment in moments) or any(
            day is not None and day > self.today for day in days
        ):
            raise _not_right(number, "a date or time is in the future")
        self.db.add(record)

    # -----------------------------------------------------------------------
    # The kinds, in the order in which they need each other

    def _add_users(self, password_hash: str) -> int:
        # The managers first: a Sales Rep needs the id of the manager.
        for row in sorted(records.USERS, key=lambda row: row.manager is not None):
            if row.manager is not None:
                self.db.flush()
            user = User(
                full_name=row.full_name,
                email=f"{row.name.lower()}@example.com",
                password_hash=password_hash,
                role=row.role,
                manager_id=self.users[row.manager].id if row.manager else None,
                # The default comes only with the insert, but permissions.py asks before it.
                is_active=True,
                **self._times(_USERS_CREATED),
            )
            self._add(row.name, user)
            self.users[row.name] = user
        self.db.flush()
        return len(records.USERS)

    def _add_accounts(self) -> int:
        for place, row in enumerate(records.ACCOUNTS, start=1):
            account = Account(
                name=row.name,
                industry=row.industry,
                phone=f"03-0000-{place:04}",
                website=f"https://example.com/{row.site}",
                city=row.city,
                country="日本",
                description=row.description,
                owner=self._owner(row.number, "account", row.owner),
                **self._times(row.created),
            )
            self._add(row.number, account)
            self.records[row.number] = account
        self.db.flush()
        return len(records.ACCOUNTS)

    def _add_contacts(self) -> int:
        # A Contact made from a Lead has the phone of the Lead.
        from_lead = {
            lead.converted_to[1]: place
            for place, lead in enumerate(records.LEADS, start=1)
            if lead.converted_to
        }
        owners = {row.number: row.owner for row in records.ACCOUNTS}
        for place, row in enumerate(records.CONTACTS, start=1):
            phone = 200 + from_lead[row.number] if row.number in from_lead else 100 + place
            contact = Contact(
                last_name=row.last_name,
                first_name=row.first_name,
                email=f"{row.mail_name}@example.com",
                phone=f"03-0000-{phone:04}",
                job_title=row.job_title,
                account=self.records[row.account],
                owner=self._owner(row.number, "contact", owners[row.account]),
                **self._times(row.created),
            )
            self._add(row.number, contact)
            self.contacts[row.number] = contact
        self.db.flush()
        return len(records.CONTACTS)

    def _add_opportunities(self) -> int:
        # As Convert does it: the Opportunity has the description of its Lead.
        from_lead = {
            lead.converted_to[2]: lead.description for lead in records.LEADS if lead.converted_to
        }
        for row in records.OPPORTUNITIES:
            closed = self._day(row.closed) if row.closed else None
            if row.stage == "Won" and (row.amount is None or closed is None):
                raise _not_right(row.number, "a Won deal needs an amount and a closed date")
            times = self._times(row.created, row.changed)
            if closed is not None:
                times["updated_at"] = self._at(closed, _CHANGED)
            deal = Opportunity(
                name=row.name,
                account_id=self.records[row.account].id,
                stage=row.stage,
                forecast=row.forecast,
                amount=row.amount,
                currency_code="JPY",
                expected_close_date=closed or self._day(row.expected),
                closed_date=closed,
                lost_reason=row.lost_reason,
                lost_note=row.lost_note,
                description=row.description or from_lead[row.number],
                owner=self._owner(row.number, "opportunity", row.owner),
                **times,
            )
            self._add(row.number, deal)
            self.records[row.number] = deal
        self.db.flush()
        return len(records.OPPORTUNITIES)

    def _add_leads(self) -> int:
        for place, row in enumerate(records.LEADS, start=1):
            owner = self._owner(row.number, "lead", row.owner)
            times = self._times(row.created, row.changed)
            converted = {}
            if row.converted_to:
                account, contact, deal = row.converted_to
                # The one moment of the Convert: also the created time of the three records.
                times["updated_at"] = self.records[account].created_at
                converted = {
                    "converted_at": times["updated_at"],
                    "converted_by_id": owner.id,
                    "converted_account_id": self.records[account].id,
                    "converted_contact_id": self.contacts[contact].id,
                    "converted_opportunity_id": self.records[deal].id,
                }
            lead = Lead(
                last_name=row.last_name,
                first_name=row.first_name,
                company=row.company,
                job_title=row.job_title,
                email=f"{row.mail_name}@example.com",
                phone=f"03-0000-{200 + place:04}",
                source=row.source,
                description=row.description,
                stage=row.stage,
                not_a_fit_reason=row.not_a_fit_reason,
                not_a_fit_note=row.not_a_fit_note,
                owner=owner,
                **converted,
                **times,
            )
            self._add(row.number, lead)
        self.db.flush()
        return len(records.LEADS)

    def _add_activities(self) -> int:
        made = 0
        for number, line in records.ACTIVITIES.items():
            for letter, days_ago, by_manager in _ACTIVITY.findall(line):
                self._add_activity(number, letter, int(days_ago), bool(by_manager))
                made += 1
        self.db.flush()
        return made

    def _add_activity(self, number: str, letter: str, days_ago: int, by_manager: bool) -> None:
        record = self.records[number]
        logged_by = record.owner.manager if by_manager else record.owner
        if not permissions.can(logged_by, "create", "activity", record):
            raise _not_right(number, "this user may not log an Activity on it")

        day = self.today - timedelta(days=days_ago)
        logged_at = self._at(day, _LOGGED)
        changed_at = logged_at
        follow_up = records.FOLLOW_UPS.get(number)
        next_action = {}
        if follow_up and follow_up.day == days_ago:
            due = self.today + timedelta(days=follow_up.due)
            next_action = {
                "next_action": notes.NEXT_ACTIONS[number],
                "due_date": due,
                "is_done": follow_up.done,
            }
            if follow_up.done:  # marked as Done on the day it was due
                changed_at = self._at(due, _DONE)

        activity = Activity(
            type=records.ACTIVITY_TYPES[letter],
            activity_date=day,
            text=notes.NOTES[number][days_ago],
            account=record if isinstance(record, Account) else None,
            opportunity=record if isinstance(record, Opportunity) else None,
            owner=logged_by,
            created_at=logged_at,
            updated_at=changed_at,
            **next_action,
        )
        # The database does not check this (009), so the command does (FR-023).
        if (activity.account is None) == (activity.opportunity is None):
            raise _not_right(number, "an Activity needs exactly one Account or one Opportunity")
        self._add(number, activity)
