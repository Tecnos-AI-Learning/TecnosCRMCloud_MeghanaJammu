"""Stage actions: Move (phase 4), Mark as Won, Mark as Lost, Reopen (specs/003-opportunities:
spec US2-6, US2-13, US2-17, US3, FR-013, FR-016..FR-019, FR-023; contracts/api.md endpoints
29, 30, 31, 32; research.md §2, §7, §9; data-model.md "State rules per request").

Every action:
1. reads the row with opportunity_service.get_locked(..., "edit"): the locked, fresh read
   (SELECT ... FOR UPDATE with populate_existing), so the state rules below always see the
   latest committed stage, never an older snapshot (research.md §9). It also gives 404 for
   an Opportunity the user may not see (or one deleted by someone else) and 403 when the
   central permission check refuses "edit" (move, Won, Lost and reopen count as edits,
   FR-029);
2. applies the state rules (409, each with its own code, no "fields");
3. then the rules that depend on the record or on another field (Won: an amount; Lost: the
   reason, and a note for "Other");
4. saves in the same transaction. "Today" for the closed date comes only from
   clock.today_jst() (FR-013); the expected close date is never changed (FR-011).
"""

from sqlalchemy.orm import Session

from app import clock
from app.errors import (
    ALREADY_CLOSED,
    ALREADY_LOST,
    ALREADY_OPEN,
    ALREADY_WON,
    AMOUNT_REQUIRED_FOR_WON,
    REOPEN_BEFORE_LOST,
    REOPEN_BEFORE_WON,
    VALIDATION_ERROR,
    AppError,
)
from app.models.opportunity import Opportunity
from app.models.user import User
from app.schemas import fields
from app.schemas.opportunity import OpportunityLost, OpportunityMove, OpportunityReopen
from app.services import opportunity_service


def _save(db: Session, opportunity: Opportunity) -> Opportunity:
    db.commit()
    db.refresh(opportunity)
    return opportunity


def move(db: Session, user: User, opportunity_id: int, data: OpportunityMove) -> Opportunity:
    """29: an open Opportunity -> another open stage; only the stage (and so the probability)
    changes, never the expected close date, amount or owner (US2-6, spec Edge Cases).
    Closed -> already_closed: a move never reopens (US2-13, FR-019). Between open stages only
    "open or closed" is checked; the stage the board showed is not sent or compared, so of two
    moves the later one wins (research.md §7). A move to the stage it already has saves
    nothing: no UPDATE, updated_at unchanged (US2-17)."""
    opportunity = opportunity_service.get_locked(db, user, opportunity_id, "edit")
    if opportunity_service.is_closed(opportunity.stage):
        raise AppError(409, *ALREADY_CLOSED)
    if opportunity.stage != data.stage:
        opportunity.stage = data.stage
    # The commit also ends the transaction (and its row lock) when nothing changed.
    return _save(db, opportunity)


def mark_won(db: Session, user: User, opportunity_id: int) -> Opportunity:
    """30: open with an amount (0 allowed) -> Won, closed date today (US3-1, US3-2, FR-016).
    Won -> already_won; Lost -> reopen_before_won (US3-5, US3-14); open without an amount
    -> amount_required_for_won, checked on the amount as it is now (spec Edge Cases "Won
    checks the amount at the save")."""
    opportunity = opportunity_service.get_locked(db, user, opportunity_id, "edit")
    if opportunity.stage == "Won":
        raise AppError(409, *ALREADY_WON)
    if opportunity.stage == "Lost":
        raise AppError(409, *REOPEN_BEFORE_WON)
    if opportunity.amount is None:
        raise AppError(409, *AMOUNT_REQUIRED_FOR_WON)
    opportunity.stage = "Won"
    opportunity.closed_date = clock.today_jst()
    return _save(db, opportunity)


def mark_lost(db: Session, user: User, opportunity_id: int, data: OpportunityLost) -> Opportunity:
    """31: open -> Lost, closed date today, reason and note saved (US3-3, FR-017).
    Lost -> already_lost; Won -> reopen_before_lost (US3-5, US3-14). The reason is checked
    only after these state rules, so a closed Opportunity gets the state message even
    without a reason (research.md §2). "Other" needs a note (US3-4)."""
    opportunity = opportunity_service.get_locked(db, user, opportunity_id, "edit")
    if opportunity.stage == "Lost":
        raise AppError(409, *ALREADY_LOST)
    if opportunity.stage == "Won":
        raise AppError(409, *REOPEN_BEFORE_LOST)
    if not fields.is_lost_reason(data.lost_reason):
        raise AppError(422, *VALIDATION_ERROR, fields={"lost_reason": fields.LOST_REASON_MESSAGE})
    if data.lost_reason == "Other" and not data.lost_note:
        raise AppError(
            422, *VALIDATION_ERROR, fields={"lost_note": fields.LOST_NOTE_REQUIRED_MESSAGE}
        )
    opportunity.stage = "Lost"
    opportunity.closed_date = clock.today_jst()
    opportunity.lost_reason = data.lost_reason
    opportunity.lost_note = data.lost_note
    return _save(db, opportunity)


def reopen(db: Session, user: User, opportunity_id: int, data: OpportunityReopen) -> Opportunity:
    """32: Won or Lost -> the chosen open stage; closed date, lost reason and note cleared;
    amount and expected close date unchanged (US3-6, FR-018). Open -> already_open (US3-15).
    Which closed stage the screen showed is not sent or checked (spec Edge Cases, accepted)."""
    opportunity = opportunity_service.get_locked(db, user, opportunity_id, "edit")
    if not opportunity_service.is_closed(opportunity.stage):
        raise AppError(409, *ALREADY_OPEN)
    opportunity.stage = data.stage
    opportunity.closed_date = None
    opportunity.lost_reason = None
    opportunity.lost_note = None
    return _save(db, opportunity)
