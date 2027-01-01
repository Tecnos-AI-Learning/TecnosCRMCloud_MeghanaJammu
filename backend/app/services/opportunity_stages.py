"""Stage actions: Move (phase 4), Mark as Won, Mark as Lost, Reopen (specs/003-opportunities:
spec US2-6, US2-13, US2-17, US3, FR-013, FR-016..FR-019, FR-023; contracts/api.md endpoints
29, 30, 31, 32; research.md §2, §7, §9; data-model.md "State rules per request").

Every action:
1. reads the row with opportunity_service.get_locked(..., "edit"): locked and fresh, so the
   state rules below always see the latest committed stage, never an older snapshot
   (research.md §9). Before that, without waiting, it gives 404 for an Opportunity the user may
   not see and 403 when the central permission check refuses "edit" (move, Won, Lost and
   reopen count as edits, FR-029), and it asks both again after the lock (005 FR-036);
2. applies the state rules (409, each with its own code, no "fields");
3. then the rules that depend on the record or on another field (Won: an amount; Lost: the
   reason, and a note for "Other");
4. saves in the same transaction (_save), with the answer built before the commit. "Today" for
   the closed date comes only from clock.today_jst() (FR-013); the expected close date is
   never changed (FR-011).
The whole action is inside try_again_on_lock_conflict: MySQL 1213 or 1205 -> 409 try_again (005
FR-049).
"""

from sqlalchemy.orm import Session

from app import clock
from app.db_errors import try_again_on_lock_conflict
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
from app.models.opportunity import DEFAULT_FORECAST, Opportunity
from app.models.user import User
from app.schemas import fields
from app.schemas.opportunity import (
    OpportunityLost,
    OpportunityMove,
    OpportunityOut,
    OpportunityReopen,
)
from app.services import opportunity_service


def _save(db: Session, user: User, opportunity: Opportunity) -> OpportunityOut:
    """Write, build the answer while nobody else can change the Opportunity, then commit (005
    research.md §3). Without a change the flush writes nothing."""
    db.flush()
    answer = opportunity_service.to_out(db, user, opportunity)
    db.commit()
    return answer


def move(db: Session, user: User, opportunity_id: int, data: OpportunityMove) -> OpportunityOut:
    """29: an open Opportunity -> another open stage; only the stage (and so the probability)
    changes, never the expected close date, amount or owner (US2-6, spec Edge Cases).
    Closed -> already_closed: a move never reopens (US2-13, FR-019). Between open stages only
    "open or closed" is checked; the stage the board showed is not sent or compared, so of two
    moves the later one wins (research.md §7). A move to the stage it already has saves
    nothing: no UPDATE, updated_at unchanged (US2-17)."""
    with try_again_on_lock_conflict(db):
        opportunity = opportunity_service.get_locked(db, user, opportunity_id, "edit")
        if opportunity_service.is_closed(opportunity.stage):
            raise AppError(409, *ALREADY_CLOSED)
        if opportunity.stage != data.stage:
            opportunity.stage = data.stage
        # The commit also ends the transaction (and its row lock) when nothing changed.
        return _save(db, user, opportunity)


def mark_won(db: Session, user: User, opportunity_id: int) -> OpportunityOut:
    """30: open with an amount (0 allowed) -> Won, closed date today (US3-1, US3-2, FR-016).
    Won -> already_won; Lost -> reopen_before_won (US3-5, US3-14); open without an amount
    -> amount_required_for_won, checked on the amount as it is now (spec Edge Cases "Won
    checks the amount at the save")."""
    with try_again_on_lock_conflict(db):
        opportunity = opportunity_service.get_locked(db, user, opportunity_id, "edit")
        if opportunity.stage == "Won":
            raise AppError(409, *ALREADY_WON)
        if opportunity.stage == "Lost":
            raise AppError(409, *REOPEN_BEFORE_WON)
        if opportunity.amount is None:
            raise AppError(409, *AMOUNT_REQUIRED_FOR_WON)
        opportunity.stage = "Won"
        opportunity.closed_date = clock.today_jst()
        return _save(db, user, opportunity)


def mark_lost(
    db: Session, user: User, opportunity_id: int, data: OpportunityLost
) -> OpportunityOut:
    """31: open -> Lost, closed date today, reason and note saved (US3-3, FR-017).
    Lost -> already_lost; Won -> reopen_before_lost (US3-5, US3-14). The reason is checked
    only after these state rules, so a closed Opportunity gets the state message even
    without a reason (research.md §2). "Other" needs a note (US3-4)."""
    with try_again_on_lock_conflict(db):
        opportunity = opportunity_service.get_locked(db, user, opportunity_id, "edit")
        if opportunity.stage == "Lost":
            raise AppError(409, *ALREADY_LOST)
        if opportunity.stage == "Won":
            raise AppError(409, *REOPEN_BEFORE_LOST)
        if not fields.is_lost_reason(data.lost_reason):
            raise AppError(
                422, *VALIDATION_ERROR, fields={"lost_reason": fields.LOST_REASON_MESSAGE}
            )
        if data.lost_reason == "Other" and not data.lost_note:
            raise AppError(
                422, *VALIDATION_ERROR, fields={"lost_note": fields.LOST_NOTE_REQUIRED_MESSAGE}
            )
        opportunity.stage = "Lost"
        opportunity.closed_date = clock.today_jst()
        opportunity.lost_reason = data.lost_reason
        opportunity.lost_note = data.lost_note
        return _save(db, user, opportunity)


def reopen(db: Session, user: User, opportunity_id: int, data: OpportunityReopen) -> OpportunityOut:
    """32: Won or Lost -> the chosen open stage; closed date, lost reason and note cleared;
    amount and expected close date unchanged (US3-6, FR-018); Forecast back to "By stage" (007
    FR-004). Open -> already_open (US3-15).
    Which closed stage the screen showed is not sent or checked (spec Edge Cases, accepted)."""
    with try_again_on_lock_conflict(db):
        opportunity = opportunity_service.get_locked(db, user, opportunity_id, "edit")
        if not opportunity_service.is_closed(opportunity.stage):
            raise AppError(409, *ALREADY_OPEN)
        opportunity.stage = data.stage
        opportunity.closed_date = None
        opportunity.lost_reason = None
        opportunity.lost_note = None
        opportunity.forecast = DEFAULT_FORECAST
        return _save(db, user, opportunity)
