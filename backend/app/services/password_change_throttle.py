"""The limit on wrong current passwords on "My Password" (spec FR-016 note, US6-5, US6-6;
research.md §18 (b); added 2026-12-23).

The same rules and settings as login blocking (attempt_limits), applied to
password_change_attempts, keyed by the user id. Separate from login blocking in both
directions. A successful change and an administrator's new password delete the row (clear).

These functions do not commit: the caller does.
"""

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.password_change_attempt import PasswordChangeAttempt
from app.services import attempt_limits


def blocked_message() -> str:
    """The password_change_blocked message, built from the configured block length."""
    minutes = get_settings().login_block_minutes
    return (
        f"Too many wrong attempts. Changing your password is blocked for {minutes} minutes; "
        "please try again later."
    )


def check_blocked(db: Session, user_id: int) -> bool:
    """True while the user may not change their password (first check, no lock)."""
    return attempt_limits.check_blocked(db, PasswordChangeAttempt, user_id)


def blocked_after_check(db: Session, user_id: int) -> bool:
    """The locked re-check after a correct current password."""
    return attempt_limits.blocked_after_check(db, PasswordChangeAttempt, user_id)


def record_failure(db: Session, user_id: int) -> bool:
    """Count one wrong current password; False (not counted) if blocked by now."""
    return attempt_limits.record_failure(db, PasswordChangeAttempt, user_id)


def clear(db: Session, user_id: int) -> None:
    """Forget all wrong tries and any block for the user."""
    attempt_limits.clear(db, PasswordChangeAttempt, user_id)
