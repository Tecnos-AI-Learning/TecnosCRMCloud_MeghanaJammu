"""Login blocking per email (spec FR-003, research.md §5).

Rules:
1. While blocked_until is in the future, every attempt is refused without checking the
   password, and the row is not changed (no count, no longer block).
2. The window is fixed: LOGIN_WINDOW_MINUTES from the first failure. When it has passed,
   or a block has ended, the next failure starts a new window.
3. A failure (unknown email, wrong password, inactive user) adds 1; at LOGIN_MAX_FAILURES
   the email is blocked for LOGIN_BLOCK_MINUTES.
4. A successful login deletes the row (clear).

Emails here are already normalised. These functions do not commit: the caller does.
"""

from datetime import timedelta

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app import clock
from app.config import get_settings
from app.models.login_attempt import LoginAttempt


def blocked_message() -> str:
    """The login_blocked message, built from the configured block length."""
    minutes = get_settings().login_block_minutes
    return f"Too many failed attempts. Login is blocked for {minutes} minutes; please try again later."


def check_blocked(db: Session, email: str) -> bool:
    """True while the email is blocked. Does not change anything."""
    row = db.get(LoginAttempt, email)
    return bool(row and row.blocked_until is not None and row.blocked_until > clock.utcnow())


def record_failure(db: Session, email: str) -> None:
    """Count one failed attempt for the email, blocking it at the limit."""
    settings = get_settings()
    now = clock.utcnow()
    row = db.get(LoginAttempt, email)

    if row is None:
        row = LoginAttempt(email=email, failed_count=0, window_started_at=now, blocked_until=None)
        db.add(row)
    else:
        block_ended = row.blocked_until is not None and row.blocked_until <= now
        window_passed = now >= row.window_started_at + timedelta(minutes=settings.login_window_minutes)
        if block_ended or window_passed:
            row.failed_count = 0
            row.window_started_at = now
            row.blocked_until = None

    row.failed_count += 1
    if row.failed_count >= settings.login_max_failures:
        row.blocked_until = now + timedelta(minutes=settings.login_block_minutes)


def clear(db: Session, email: str) -> None:
    """Forget all failures and any block for the email."""
    db.execute(delete(LoginAttempt).where(LoginAttempt.email == email))
