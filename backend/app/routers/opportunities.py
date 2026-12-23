"""Opportunities (specs/003-opportunities/contracts/api.md endpoints 23, 24, 26, 27, 28 and,
from phase 3, 30, 31, 32). Every route needs a login; the permission checks are made in
opportunity_service and opportunity_stages through app/permissions.py.

IMPORTANT for phase 4: the board route (25, GET /api/opportunities/board) must be declared
BEFORE "/{opportunity_id}", so "board" is never read as an id (research.md §12).
"""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.schemas.opportunity import (
    OpportunityCreate,
    OpportunityLost,
    OpportunityOut,
    OpportunityReopen,
    OpportunitySummary,
    OpportunityUpdate,
)
from app.services import opportunity_service, opportunity_stages

router = APIRouter(prefix="/opportunities", dependencies=[Depends(get_current_user)])


@router.get("", response_model=list[OpportunitySummary])
def list_opportunities(
    q: str | None = None,
    account_id: int | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[OpportunitySummary]:
    """23: the Opportunities the user may see, open first, then closed, each by expected
    close date; ?q= only names containing the text; ?account_id= only that Account's."""
    return opportunity_service.list_opportunities(db, user, q, account_id)


@router.post("", response_model=OpportunityOut, status_code=status.HTTP_201_CREATED)
def create_opportunity(
    body: OpportunityCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OpportunityOut:
    """24: a new Opportunity, owned by the caller."""
    opportunity = opportunity_service.create_opportunity(db, user, body)
    return opportunity_service.to_out(db, user, opportunity)


# Phase 4: declare GET /board (endpoint 25) here, before /{opportunity_id}.


@router.get("/{opportunity_id}", response_model=OpportunityOut)
def get_opportunity(
    opportunity_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> OpportunityOut:
    """26: one Opportunity."""
    opportunity = opportunity_service.get_opportunity(db, user, opportunity_id, "read")
    return opportunity_service.to_out(db, user, opportunity)


@router.patch("/{opportunity_id}", response_model=OpportunityOut)
def update_opportunity(
    opportunity_id: int,
    body: OpportunityUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OpportunityOut:
    """27: change the fields sent; opened_stage is the stage the form showed (FR-019)."""
    opportunity = opportunity_service.update_opportunity(db, user, opportunity_id, body)
    return opportunity_service.to_out(db, user, opportunity)


@router.delete("/{opportunity_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_opportunity(
    opportunity_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Response:
    """28: delete the Opportunity. Empty answer."""
    opportunity_service.delete_opportunity(db, user, opportunity_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Phase 4: POST /{opportunity_id}/move (endpoint 29) goes here.


@router.post("/{opportunity_id}/won", response_model=OpportunityOut)
def mark_won(
    opportunity_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> OpportunityOut:
    """30: Mark as Won. No body (an empty body or {}; anything sent is ignored)."""
    opportunity = opportunity_stages.mark_won(db, user, opportunity_id)
    return opportunity_service.to_out(db, user, opportunity)


@router.post("/{opportunity_id}/lost", response_model=OpportunityOut)
def mark_lost(
    opportunity_id: int,
    body: OpportunityLost,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OpportunityOut:
    """31: Mark as Lost with {lost_reason, lost_note}."""
    opportunity = opportunity_stages.mark_lost(db, user, opportunity_id, body)
    return opportunity_service.to_out(db, user, opportunity)


@router.post("/{opportunity_id}/reopen", response_model=OpportunityOut)
def reopen(
    opportunity_id: int,
    body: OpportunityReopen,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OpportunityOut:
    """32: Reopen in the open stage {stage}."""
    opportunity = opportunity_stages.reopen(db, user, opportunity_id, body)
    return opportunity_service.to_out(db, user, opportunity)
