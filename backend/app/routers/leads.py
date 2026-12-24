"""Leads (specs/004-leads/contracts/api.md endpoints 35-39, phase 2, T017; 40 Not a fit and
41 Reopen, phase 3, T033). Every route needs a login; the permission checks are made in
lead_service and lead_stages through app/permissions.py.

Phase 4 adds Convert (42-44). All of 40-44 are below /{lead_id}, so no route order matters
(contracts/api.md).
"""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.schemas.lead import (
    LeadCreate,
    LeadNotAFit,
    LeadOut,
    LeadReopen,
    LeadSummary,
    LeadUpdate,
)
from app.services import lead_service, lead_stages

router = APIRouter(prefix="/leads", dependencies=[Depends(get_current_user)])


@router.get("", response_model=list[LeadSummary])
def list_leads(
    group: str = "open",
    q: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[LeadSummary]:
    """35: the Leads of one group (open by default; not_a_fit, converted, all) in its order;
    ?q= only names or companies containing the text. Any other group -> 422 field `group`
    "Choose a group from the list.": declared as plain text, so the service gives the spec's
    message, never Pydantic's."""
    return lead_service.list_leads(db, user, group, q)


@router.post("", response_model=LeadOut, status_code=status.HTTP_201_CREATED)
def create_lead(
    body: LeadCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LeadOut:
    """36: a new Lead in stage New, owned by the caller."""
    lead = lead_service.create_lead(db, user, body)
    return lead_service.to_out(db, user, lead)


@router.get("/{lead_id}", response_model=LeadOut)
def get_lead(
    lead_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> LeadOut:
    """37: one Lead, with the three links of a converted Lead."""
    lead = lead_service.get_lead(db, user, lead_id, "read")
    return lead_service.to_out(db, user, lead)


@router.patch("/{lead_id}", response_model=LeadOut)
def update_lead(
    lead_id: int,
    body: LeadUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LeadOut:
    """38: change the fields sent; opened_stage is the stage the form showed (FR-019)."""
    lead = lead_service.update_lead(db, user, lead_id, body)
    return lead_service.to_out(db, user, lead)


@router.delete("/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lead(
    lead_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Response:
    """39: delete an open or Not a fit Lead. Empty answer."""
    lead_service.delete_lead(db, user, lead_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{lead_id}/not-a-fit", response_model=LeadOut)
def mark_not_a_fit(
    lead_id: int,
    body: LeadNotAFit,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LeadOut:
    """40: Mark as Not a fit with {not_a_fit_reason, not_a_fit_note}."""
    lead = lead_stages.mark_not_a_fit(db, user, lead_id, body)
    return lead_service.to_out(db, user, lead)


@router.post("/{lead_id}/reopen", response_model=LeadOut)
def reopen(
    lead_id: int,
    body: LeadReopen,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LeadOut:
    """41: Reopen in the open stage {stage}; the reason and note are cleared."""
    lead = lead_stages.reopen(db, user, lead_id, body)
    return lead_service.to_out(db, user, lead)
