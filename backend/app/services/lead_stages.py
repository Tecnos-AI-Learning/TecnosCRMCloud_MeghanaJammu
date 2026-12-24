"""Lead stage actions: Mark as Not a fit and Reopen (specs/004-leads: spec US3-1..US3-3, US3-6,
FR-008..FR-010, FR-019; contracts/api.md endpoints 40, 41, "Order of checks"; research.md §2,
§3). Phase 3 (T032). Built as 003's services/opportunity_stages.py.

Every action:
1. reads the row with lead_service.get_locked(..., "edit"): the locked, fresh read
   (SELECT ... FOR UPDATE with populate_existing), so the state rules below always see the
   latest committed stage, never an older snapshot (research.md §3). It also gives 404 for a
   Lead the user may not see (or one deleted by someone else) and 403 when the central
   permission check refuses "edit" (Not a fit and Reopen count as edits, FR-010);
2. applies the state rules (409, each with its own code, no "fields");
3. then the rules that depend on another field (Not a fit: the reason, and a note for
   "Other");
4. saves in the same transaction. Nothing else of the Lead changes.
The Reopen stage ("Choose an open stage.") and the note's type and length are simple field
rules of the request models (step 2 of "Order of checks", before the 404).
"""

from sqlalchemy.orm import Session

from app.errors import (
    LEAD_ALREADY_NOT_A_FIT,
    LEAD_ALREADY_OPEN,
    LEAD_CONVERTED,
    VALIDATION_ERROR,
    AppError,
)
from app.models.lead import CONVERTED, NOT_A_FIT, Lead
from app.models.user import User
from app.schemas import fields
from app.schemas.lead import LeadNotAFit, LeadReopen
from app.services import lead_service


def _save(db: Session, lead: Lead) -> Lead:
    db.commit()
    db.refresh(lead)
    return lead


def mark_not_a_fit(db: Session, user: User, lead_id: int, data: LeadNotAFit) -> Lead:
    """40: open -> Not a fit, with the reason and note saved (US3-1, FR-008).
    Converted -> lead_converted; Not a fit -> lead_already_not_a_fit, its reason and note kept
    (FR-019). The reason is checked only after these state rules, so a Lead that is already
    Not a fit or converted gets the state message even without a reason. A missing or unknown
    reason -> "Choose a reason."; "Other" needs a note (US3-2)."""
    lead = lead_service.get_locked(db, user, lead_id, "edit")
    if lead.stage == CONVERTED:
        raise AppError(409, *LEAD_CONVERTED)
    if lead.stage == NOT_A_FIT:
        raise AppError(409, *LEAD_ALREADY_NOT_A_FIT)
    if not fields.is_not_a_fit_reason(data.not_a_fit_reason):
        raise AppError(
            422, *VALIDATION_ERROR, fields={"not_a_fit_reason": fields.NOT_A_FIT_REASON_MESSAGE}
        )
    if data.not_a_fit_reason == "Other" and not data.not_a_fit_note:
        raise AppError(
            422,
            *VALIDATION_ERROR,
            fields={"not_a_fit_note": fields.NOT_A_FIT_NOTE_REQUIRED_MESSAGE},
        )
    lead.stage = NOT_A_FIT
    lead.not_a_fit_reason = data.not_a_fit_reason
    lead.not_a_fit_note = data.not_a_fit_note
    return _save(db, lead)


def reopen(db: Session, user: User, lead_id: int, data: LeadReopen) -> Lead:
    """41: Not a fit -> the chosen open stage; the reason and note are cleared, nothing else
    changes (US3-3, FR-009). Converted -> lead_converted; open -> lead_already_open, its stage
    unchanged (FR-019)."""
    lead = lead_service.get_locked(db, user, lead_id, "edit")
    if lead.stage == CONVERTED:
        raise AppError(409, *LEAD_CONVERTED)
    if lead.stage != NOT_A_FIT:
        raise AppError(409, *LEAD_ALREADY_OPEN)
    lead.stage = data.stage
    lead.not_a_fit_reason = None
    lead.not_a_fit_note = None
    return _save(db, lead)
