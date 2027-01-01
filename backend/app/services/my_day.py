"""My Day and the quiet panel (specs/009-activities: US3, US7, FR-017, FR-018, FR-020 to FR-025, FR-029,
FR-039; contracts/api.md endpoints 51 and 52; research.md §7).

Only records that the user OWNS, for every role. "Own" is added after visible_records.
The panel (52) makes only the queries 1 and 2. My Day (51) makes at most 4, for any number of rows:
1. the user's own open Opportunities (deals.own_open_deals), for "overdue" and "quiet";
2. the newest Activity date of each of them (deals.quiet_deals);
3. the follow-ups due, each with its record as an object. permissions.allowed needs the object, and for an
   own record it never reads the owner, so there is no query for each row;
4. the names of the Accounts that the user may see, for all three lists.
"""

from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, aliased

from app import clock, permissions
from app.models.account import Account
from app.models.activity import Activity
from app.models.opportunity import Opportunity
from app.models.user import User
from app.schemas.choices import AccountChoice
from app.schemas.my_day import (
    FollowUp,
    FollowUpRecord,
    MyDay,
    OverdueDeal,
    PanelDeal,
    QuietDealOut,
)
from app.services import deals, opportunity_service

PANEL_DEALS = 3  # the panel shows the first three quiet deals (FR-029)


def get_my_day(db: Session, user: User) -> MyDay:
    """51."""
    for kind in ("account", "opportunity", "activity"):
        permissions.require(user, "read", kind)

    today = clock.today_jst()  # read once, so the three lists mean the same day
    open_deals = deals.own_open_deals(db, user)
    overdue = sorted(  # by name and id already; sorted() keeps that order for the same date
        (deal for deal in open_deals if opportunity_service.is_overdue(deal, today)),
        key=lambda deal: deal.expected_close_date,
    )
    quiet = deals.quiet_deals(db, user, today=today, open_deals=open_deals)
    follow_ups = _follow_ups_due(db, user, today)

    shown = [*overdue, *(deal.opportunity for deal in quiet)]
    shown += [record for _, record in follow_ups if isinstance(record, Opportunity)]
    names = opportunity_service.visible_account_names(db, user, {o.account_id for o in shown})

    def account_of(record: Account | Opportunity) -> AccountChoice | None:
        if isinstance(record, Account) or record.account_id not in names:
            return None
        return AccountChoice(id=record.account_id, name=names[record.account_id])

    return MyDay(
        follow_ups=[
            FollowUp(
                id=activity.id,
                next_action=activity.next_action,
                due_date=activity.due_date,
                is_late=activity.due_date < today,
                is_done=activity.is_done,
                record=FollowUpRecord(
                    type="account" if isinstance(record, Account) else "opportunity",
                    id=record.id,
                    name=record.name,
                ),
                account=account_of(record),
                allowed=permissions.allowed(user, "activity", record),
            )
            for activity, record in follow_ups
        ],
        overdue_deals=[
            OverdueDeal(
                id=deal.id,
                name=deal.name,
                expected_close_date=deal.expected_close_date,
                account=account_of(deal),
            )
            for deal in overdue
        ],
        quiet_deals=[
            QuietDealOut(
                id=deal.opportunity.id,
                name=deal.opportunity.name,
                quiet_days=deal.days,
                account=account_of(deal.opportunity),
            )
            for deal in quiet
        ],
    )


def get_panel_deals(db: Session, user: User) -> list[PanelDeal]:
    """52: with the rule and the order of My Day. It names no Account, so it asks no right for it."""
    for kind in ("opportunity", "activity"):
        permissions.require(user, "read", kind)
    return [
        PanelDeal(id=deal.opportunity.id, name=deal.opportunity.name, quiet_days=deal.days)
        for deal in deals.quiet_deals(db, user)[:PANEL_DEALS]
    ]


def _follow_ups_due(
    db: Session, user: User, today: date
) -> list[tuple[Activity, Account | Opportunity]]:
    """The follow-ups due today or earlier on the user's own records, also on Won and Lost ones, each with
    its record: by due date, the record's name, the Activity's id. The record's owner counts, never the
    user who logged it (FR-018)."""
    # Aliases, because visible_records has subqueries on the same two tables.
    account, opportunity = aliased(Account), aliased(Opportunity)
    query = permissions.visible_records(
        user,
        "activity",
        select(Activity, account, opportunity)
        .outerjoin(account, Activity.account_id == account.id)
        .outerjoin(opportunity, Activity.opportunity_id == opportunity.id),
    ).where(
        or_(account.owner_id == user.id, opportunity.owner_id == user.id),
        Activity.next_action.is_not(None),
        Activity.is_done.is_(False),
        Activity.due_date <= today,
    )
    query = query.order_by(
        Activity.due_date, func.coalesce(account.name, opportunity.name), Activity.id
    )
    return [(row[0], row[1] or row[2]) for row in db.execute(query)]
