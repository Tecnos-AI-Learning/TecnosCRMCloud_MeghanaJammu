"""Lead stage actions: Mark as Not a fit and Reopen (specs/004-leads: spec US3-1..US3-3, US3-6,
FR-008..FR-010, FR-019; contracts/api.md endpoints 40, 41, "Order of checks"; research.md §2,
§3). Phase 3 (T032). Built as 003's services/opportunity_stages.py.

Every action:
1. reads the row with lead_service.get_locked(..., "edit"): locked and fresh, so the state
   rules below always see the latest committed stage, never an older snapshot (research.md §3).
   Before that, without waiting, it gives 404 for a Lead the user may not see and 403 when the
   central permission check refuses "edit" (Not a fit and Reopen count as edits, FR-010), and
   it asks both again after the lock (005 FR-036);
2. applies the state rules (409, each with its own code, no "fields");
3. then the rules that depend on another field (Not a fit: the reason, and a note for
   "Other");
4. saves in the same transaction (_save), with the answer built before the commit. Nothing else
   of the Lead changes.
The whole action is inside try_again_on_lock_conflict: MySQL 1213 or 1205 -> 409 try_again (005
FR-049).
The Reopen stage ("Choose an open stage.") and the note's type and length are simple field
rules of the request models (step 2 of "Order of checks", before the 404).
"""

from sqlalchemy.orm import Session

from app.db_errors import try_again_on_lock_conflict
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
from app.schemas.lead import LeadNotAFit, LeadOut, LeadReopen
from app.services import lead_service


def _save(db: Session, user: User, lead: Lead) -> LeadOut:
    """Write, build the answer while nobody else can change the Lead, then commit (005
    research.md §3)."""
    db.flush()
    answer = lead_service.to_out(db, user, lead)
    db.commit()
    return answer


def mark_not_a_fit(db: Session, user: User, lead_id: int, data: LeadNotAFit) -> LeadOut:
    """40: open -> Not a fit, with the reason and note saved (US3-1, FR-008).
    Converted -> lead_converted; Not a fit -> lead_already_not_a_fit, its reason and note kept
    (FR-019). The reason is checked only after these state rules, so a Lead that is already
    Not a fit or converted gets the state message even without a reason. A missing or unknown
    reason -> "Choose a reason."; "Other" needs a note (US3-2)."""
    with try_again_on_lock_conflict(db):
        lead = lead_service.get_locked(db, user, lead_id, "edit")
        if lead.stage == CONVERTED:
            raise AppError(409, *LEAD_CONVERTED)
        if lead.stage == NOT_A_FIT:
            raise AppError(409, *LEAD_ALREADY_NOT_A_FIT)
        if not fields.is_not_a_fit_reason(data.not_a_fit_reason):
            raise AppError(
                422,
                *VALIDATION_ERROR,
                fields={"not_a_fit_reason": fields.NOT_A_FIT_REASON_MESSAGE},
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
        return _save(db, user, lead)


def reopen(db: Session, user: User, lead_id: int, data: LeadReopen) -> LeadOut:
    """41: Not a fit -> the chosen open stage; the reason and note are cleared, nothing else
    changes (US3-3, FR-009). Converted -> lead_converted; open -> lead_already_open, its stage
    unchanged (FR-019)."""
    with try_again_on_lock_conflict(db):
        lead = lead_service.get_locked(db, user, lead_id, "edit")
        if lead.stage == CONVERTED:
            raise AppError(409, *LEAD_CONVERTED)
        if lead.stage != NOT_A_FIT:
            raise AppError(409, *LEAD_ALREADY_OPEN)
        lead.stage = data.stage
        lead.not_a_fit_reason = None
        lead.not_a_fit_note = None
        return _save(db, user, lead)
