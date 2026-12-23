"""Login blocking per email (spec FR-003, research.md §5, §18 (a)).

The rules (fixed window, block, locked re-check) are in attempt_limits, shared with the
My Password limit; this module applies them to login_attempts, keyed by the email. A
successful login deletes the row (clear).

Emails here are already normalised. These functions do not commit: the caller does.
"""

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.login_attempt import LoginAttempt
from app.services import attempt_limits


def blocked_message() -> str:
    """The login_blocked message, built from the configured block length."""
    minutes = get_settings().login_block_minutes
    return f"Too many failed attempts. Login is blocked for {minutes} minutes; please try again later."


def check_blocked(db: Session, email: str) -> bool:
    """True while the email is blocked (first check, no lock). Does not change anything."""
    return attempt_limits.check_blocked(db, LoginAttempt, email)


def blocked_after_check(db: Session, email: str) -> bool:
    """The locked re-check after a correct password: True if the email is blocked by now."""
    return attempt_limits.blocked_after_check(db, LoginAttempt, email)


def record_failure(db: Session, email: str) -> bool:
    """Count one failed attempt for the email, blocking it at the limit. False (not counted)
    if the email has become blocked while the password was being checked."""
    return attempt_limits.record_failure(db, LoginAttempt, email)


def clear(db: Session, email: str) -> None:
    """Forget all failures and any block for the email."""
    attempt_limits.clear(db, LoginAttempt, email)
