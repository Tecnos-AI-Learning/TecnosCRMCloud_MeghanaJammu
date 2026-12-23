"""Counting wrong attempts in a fixed window, with a block (research.md §5, §18).

The rules exist once, here, for both tables with the AttemptWindowMixin columns:
- login_attempts, keyed by the normalised email (login, spec FR-003), via login_throttle;
- password_change_attempts, keyed by the user id (My Password, FR-016), via
  password_change_throttle.

Rules (settings LOGIN_MAX_FAILURES, LOGIN_WINDOW_MINUTES, LOGIN_BLOCK_MINUTES):
1. While blocked_until is in the future, every try is refused without checking the password,
   and the row is not changed (no count, no longer block).
2. The window is fixed: LOGIN_WINDOW_MINUTES from the first failure. When it has passed, or a
   block has ended, the next failure starts a new window.
3. A failure adds 1; at LOGIN_MAX_FAILURES the key is blocked for LOGIN_BLOCK_MINUTES.
4. Counting and the re-check after the password check read the row with
   SELECT ... FOR UPDATE and populate_existing, so tries at the same moment wait for each
   other: no lost count, and never more than the limit (research.md §18 (a)).

These functions do not commit: the caller does. delete_expired is the exception: it runs its
own transaction after the caller's commit (research.md §18 (e)).
"""

import logging
from datetime import datetime, timedelta

from sqlalchemy import and_, delete, inspect, or_, select
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.orm import Session

from app import clock
from app.config import get_settings
from app.models.login_attempt import LoginAttempt
from app.models.password_change_attempt import PasswordChangeAttempt

logger = logging.getLogger("app.attempt_limits")

# The tables these rules apply to (both are cleaned by delete_expired).
ATTEMPT_MODELS = (LoginAttempt, PasswordChangeAttempt)

# At most this many expired rows per table are deleted after one counted failure.
CLEANUP_BATCH_SIZE = 100


def _key_column(model):
    """The one primary-key column: login_attempts.email or password_change_attempts.user_id."""
    return inspect(model).primary_key[0]


def _is_blocked(row, now: datetime) -> bool:
    return row is not None and row.blocked_until is not None and row.blocked_until > now


def check_blocked(db: Session, model, key) -> bool:
    """The first check, before the password is checked: a plain read without a lock.
    True while the key is blocked. Changes nothing."""
    return _is_blocked(db.get(model, key), clock.utcnow())


def _locked_row(db: Session, model, key):
    """The row as committed now, locked until the caller's commit or rollback.
    populate_existing: the session may already hold an older copy (from check_blocked)."""
    return db.scalars(
        select(model)
        .where(_key_column(model) == key)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).first()


def blocked_after_check(db: Session, model, key) -> bool:
    """The re-check after a CORRECT password: read the row with the lock (no row is made).
    True if the key has become blocked in the meantime; the lock is then still held, so the
    caller must roll back."""
    return _is_blocked(_locked_row(db, model, key), clock.utcnow())


def record_failure(db: Session, model, key) -> bool:
    """Count one failure (after a WRONG password), blocking the key at the limit.

    Returns True if it was counted. Returns False, without counting or extending the block,
    if the key has become blocked while the password was being checked; the caller then
    answers 429 and rolls back.
    """
    settings = get_settings()
    now = clock.utcnow()
    key_column = _key_column(model)

    # 1. Make sure the row exists, without changing an existing one: two first failures at the
    #    same moment never both insert (no 500). The UPDATE part sets a column to itself.
    insert_row = mysql_insert(model).values(
        {key_column.name: key, "failed_count": 0, "window_started_at": now, "blocked_until": None}
    )
    db.execute(insert_row.on_duplicate_key_update(failed_count=insert_row.table.c.failed_count))

    # 2. Read it with the lock; tries at the same moment wait here for each other.
    row = _locked_row(db, model, key)
    if _is_blocked(row, now):
        return False

    # 3. The window rules (rule 2) and the count (rule 3).
    block_ended = row.blocked_until is not None and row.blocked_until <= now
    window_passed = now >= row.window_started_at + timedelta(minutes=settings.login_window_minutes)
    if block_ended or window_passed:
        row.failed_count = 0
        row.window_started_at = now
        row.blocked_until = None

    row.failed_count += 1
    if row.failed_count >= settings.login_max_failures:
        row.blocked_until = now + timedelta(minutes=settings.login_block_minutes)
    return True


def clear(db: Session, model, key) -> None:
    """Forget all failures and any block for the key."""
    db.execute(delete(model).where(_key_column(model) == key))


# ---------------------------------------------------------------------------
# Deleting expired rows (research.md §18 (e))


def _expired(model, now: datetime):
    """Expired = the window has passed AND there is no block or the block has ended. Such a
    row has no effect any more: the next failure would start a new window anyway."""
    window = timedelta(minutes=get_settings().login_window_minutes)
    return and_(
        model.window_started_at <= now - window,
        or_(model.blocked_until.is_(None), model.blocked_until <= now),
    )


def _delete_expired_rows(db: Session, model, now: datetime) -> None:
    """Read the keys of at most CLEANUP_BATCH_SIZE expired rows without a lock, then delete
    those keys with the expiry condition repeated, so a row that got a new failure in between
    is kept. No range of the table is locked."""
    key_column = _key_column(model)
    keys = list(
        db.scalars(select(key_column).where(_expired(model, now)).limit(CLEANUP_BATCH_SIZE))
    )
    if keys:
        db.execute(
            delete(model)
            .where(key_column.in_(keys), _expired(model, now))
            .execution_options(synchronize_session=False)
        )


def delete_expired(db: Session) -> None:
    """Delete expired rows in both tables, in a transaction of its own. Called only after a
    failure has been counted AND committed. If it fails, it is rolled back and logged without
    any email or user id, and the caller still gives its normal answer."""
    now = clock.utcnow()
    try:
        for model in ATTEMPT_MODELS:
            _delete_expired_rows(db, model, now)
        db.commit()
    except Exception as exc:  # the cleanup must never change the answer
        db.rollback()
        logger.warning(
            "Deleting expired attempt rows failed (%s); nothing was deleted.", type(exc).__name__
        )
