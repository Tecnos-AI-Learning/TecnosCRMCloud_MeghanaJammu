"""The quiet rule, written once (specs/009-activities: FR-026 to FR-028; research.md §6; data-model.md
"Worked out, never stored" and "Orders"). My Day shows all quiet deals, the panel the first three.

- Last contact = the later of the day in Japan of the last saved change and the newest DATE of an
  Activity on this Opportunity (not the day it was logged). Activities of the Account do not count.
- Quiet = open, and the last contact was QUIET_AFTER_DAYS or more days before today in Japan.
- Worked out for each request, so a deleted Activity can make a deal quiet again.
"""

from datetime import date, datetime
from typing import NamedTuple

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import clock, permissions
from app.models.activity import Activity
from app.models.opportunity import OPEN_STAGES, Opportunity
from app.models.user import User

QUIET_AFTER_DAYS = 14


class QuietDeal(NamedTuple):
    opportunity: Opportunity
    days: int


def last_contact(updated_at: datetime, newest_activity_date: date | None) -> date:
    changed = clock.jst_date(updated_at)
    return changed if newest_activity_date is None else max(changed, newest_activity_date)


def own_open_deals(db: Session, user: User) -> list[Opportunity]:
    """The open Opportunities that the user owns and may see, by name and id. "Own" comes after
    visible_records: it is not a right, it only makes the list shorter (FR-020). ONE query."""
    query = permissions.visible_records(user, "opportunity", select(Opportunity))
    query = query.where(Opportunity.owner_id == user.id, Opportunity.stage.in_(OPEN_STAGES))
    return list(db.scalars(query.order_by(Opportunity.name, Opportunity.id)))


def quiet_deals(
    db: Session,
    user: User,
    *,
    today: date | None = None,
    open_deals: list[Opportunity] | None = None,
) -> list[QuietDeal]:
    """ALL quiet deals of the user: most days first, then by name and id. My Day gives its "today"
    and its own_open_deals, so neither is read twice in one request (research.md §7)."""
    if today is None:
        today = clock.today_jst()
    if open_deals is None:
        open_deals = own_open_deals(db, user)
    newest = _newest_activity_dates(db, user, [deal.id for deal in open_deals])
    found = [
        QuietDeal(deal, (today - last_contact(deal.updated_at, newest.get(deal.id))).days)
        for deal in open_deals
    ]
    quiet = [deal for deal in found if deal.days >= QUIET_AFTER_DAYS]
    # sorted() keeps the order of the database (name, id) for the same number of days.
    return sorted(quiet, key=lambda deal: -deal.days)


def _newest_activity_dates(db: Session, user: User, deal_ids: list[int]) -> dict[int, date]:
    """{Opportunity id: the newest date of its Activities}, in ONE query."""
    if not deal_ids:
        return {}
    query = permissions.visible_records(
        user,
        "activity",
        select(Activity.opportunity_id, func.max(Activity.activity_date)).where(
            Activity.opportunity_id.in_(deal_ids)
        ),
    )
    return dict(db.execute(query.group_by(Activity.opportunity_id)).tuples().all())
