"""Small lists for the drop-downs (contracts/api.md endpoints 20, 21, 22; research.md §2-§4;
003 endpoints 33 and 34; 004 endpoint 45).

Every route needs a login (router-level get_current_user). Every list of records goes
through permissions.visible_records before it is sorted. The fixed lists (industries,
stages, lost reasons, the Lead lists) are not records: login only, no permission function.
The Lead lists come from app.models.lead under LEAD_* names, so they never replace the
Opportunity's STAGES here.
"""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import permissions
from app.database import get_db
from app.deps import get_current_user
from app.models.account import INDUSTRIES, Account
from app.models.lead import NOT_A_FIT_REASONS
from app.models.lead import SOURCES as LEAD_SOURCES
from app.models.lead import STAGES as LEAD_STAGES
from app.models.opportunity import LOST_REASONS, STAGES
from app.models.user import User
from app.schemas.choices import (
    AccountChoice,
    LeadLists,
    LeadStageChoice,
    OwnerChoice,
    StageChoice,
)

router = APIRouter(prefix="/choices", dependencies=[Depends(get_current_user)])


@router.get("/accounts", response_model=list[AccountChoice])
def account_choices(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[AccountChoice]:
    """20: the Accounts the user may see, as {id, name}, sorted by name (FR-012)."""
    permissions.require(user, "read", "account")
    query = permissions.visible_records(user, "account", select(Account.id, Account.name))
    query = query.order_by(Account.name, Account.id)
    return [AccountChoice(id=row.id, name=row.name) for row in db.execute(query)]


@router.get("/owners", response_model=list[OwnerChoice])
def owner_choices(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[OwnerChoice]:
    """21: the users whom this user may choose as a new owner (005 FR-021 to FR-023), as {id,
    full_name}, sorted by full name; no email. A Sales Rep gets only themselves, a CEO nobody.

    The save asks permissions.visible_records the same question (services/owners.py), so the
    choice and the check cannot differ. No require() call: a user without the right to change
    owners simply gets fewer users.
    """
    query = permissions.visible_records(
        user, "user", select(User.id, User.full_name).where(User.is_active.is_(True))
    )
    query = query.order_by(User.full_name, User.id)
    return [OwnerChoice(id=row.id, full_name=row.full_name) for row in db.execute(query)]


@router.get("/industries", response_model=list[str])
def industry_choices() -> list[str]:
    """22: the fixed industry list in the spec's order (FR-022). Login only."""
    return list(INDUSTRIES)


@router.get("/stages", response_model=list[StageChoice])
def stage_choices() -> list[StageChoice]:
    """33: the six stages in stage order, with probability and open / closed (003 FR-007).
    Login only, like 22."""
    return [
        StageChoice(name=stage.name, probability=stage.probability, is_closed=stage.is_closed)
        for stage in STAGES
    ]


@router.get("/lost-reasons", response_model=list[str])
def lost_reason_choices() -> list[str]:
    """34: the six lost reasons in the spec's order (003 FR-017). Login only, like 22."""
    return list(LOST_REASONS)


@router.get("/lead-lists", response_model=LeadLists)
def lead_lists() -> LeadLists:
    """45: the Lead stages (with open / closed), sources and Not a fit reasons, each in the
    spec's order (004 FR-002, FR-008). Login only, no permission function, like 33."""
    return LeadLists(
        stages=[LeadStageChoice(name=stage.name, is_open=stage.is_open) for stage in LEAD_STAGES],
        sources=list(LEAD_SOURCES),
        not_a_fit_reasons=list(NOT_A_FIT_REASONS),
    )
