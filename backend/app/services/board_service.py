"""The pipeline board (specs/003-opportunities: spec US2-1..US2-5, US2-15, FR-020..FR-022,
FR-025, FR-030, SC-003, SC-004; contracts/api.md endpoint 25 and "Board"; research.md §1, §6,
§12).

Every decision about who may see what is asked of the central module (app/permissions.py)
through `permissions.<function>`, never decided here:
1. the view is checked first (a simple field rule: 422 field `view`, research.md §2);
2. require(read, opportunity) -> 403;
3. ONE query for the cards: visible_records(opportunity) FIRST, then the 30-day window for
   Won and Lost (from clock.today_jst(), never the PC's date), then "mine", owner loaded with
   joinedload, sorted by expected close date, name (any case; collation), id;
4. ONE query for the Account names of all cards (opportunity_service.visible_account_names).
The cards are then grouped into the six columns in stage order, and each column's count and
total are worked out from exactly the cards it returns, so they can never disagree (SC-004).
"""

from datetime import timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app import clock, permissions
from app.errors import VALIDATION_ERROR, AppError
from app.models.opportunity import OPEN_STAGES, STAGES, Opportunity
from app.models.user import User
from app.schemas import fields
from app.schemas.opportunity import Board, BoardColumn
from app.services import opportunity_service

VIEWS = ("all", "mine")  # "all" is the default (FR-025)
CLOSED_WINDOW_DAYS = 30  # Won and Lost: closed today or in the 30 days before (FR-022)


def get_board(db: Session, user: User, view: str = "all") -> Board:
    if view not in VIEWS:
        raise AppError(422, *VALIDATION_ERROR, fields={"view": fields.BOARD_VIEW_MESSAGE})
    permissions.require(user, "read", "opportunity")

    today = clock.today_jst()
    query = permissions.visible_records(user, "opportunity", select(Opportunity))
    query = query.where(
        or_(
            Opportunity.stage.in_(OPEN_STAGES),
            Opportunity.closed_date >= today - timedelta(days=CLOSED_WINDOW_DAYS),
        )
    )
    if view == "mine":
        query = query.where(Opportunity.owner_id == user.id)
    query = query.options(joinedload(Opportunity.owner)).order_by(
        Opportunity.expected_close_date, Opportunity.name, Opportunity.id
    )
    opportunities = list(db.scalars(query))

    account_names = opportunity_service.visible_account_names(
        db, user, {o.account_id for o in opportunities}
    )
    cards_by_stage = {stage.name: [] for stage in STAGES}
    for opportunity in opportunities:
        cards_by_stage[opportunity.stage].append(
            opportunity_service.to_summary(user, opportunity, account_names, today)
        )

    columns = []
    for stage in STAGES:
        cards = cards_by_stage[stage.name]
        columns.append(
            BoardColumn(
                stage=stage.name,
                probability=stage.probability,
                is_closed=stage.is_closed,
                count=len(cards),
                total=sum(card.amount or 0 for card in cards),  # Python integers, never float
                cards=cards,
            )
        )
    return Board(view=view, columns=columns)
