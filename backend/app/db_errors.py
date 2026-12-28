"""MySQL errors that mean "someone else held these rows at the same moment" (004 research.md §5,
009 research.md §3).

is_lock_conflict and its numbers were in services/lead_convert.py until 009. Lead Convert keeps
its own answer (409 convert_try_again). Every other save uses try_again_on_lock_conflict (409
try_again): from 009 the Activities (47-50, 53) and the deletes of an Account (14) and an Opportunity
(28); from 005 (FR-049, research.md §4) also My Password (4), create user (6), edit user (8), set
password (9), and the creates and changes of an Account (11, 13), a Contact (16, 18, 19), an
Opportunity (24, 27, 29-32) and a Lead (36, 38-41).
"""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.errors import TRY_AGAIN, AppError

MYSQL_DEADLOCK = 1213
MYSQL_LOCK_WAIT_TIMEOUT = 1205
LOCK_CONFLICT_ERRORS = frozenset({MYSQL_DEADLOCK, MYSQL_LOCK_WAIT_TIMEOUT})


def is_lock_conflict(exc: DBAPIError) -> bool:
    """True only for MySQL 1213 or 1205."""
    args = getattr(exc.orig, "args", ())
    return bool(args) and args[0] in LOCK_CONFLICT_ERRORS


@contextmanager
def try_again_on_lock_conflict(db: Session) -> Iterator[None]:
    """Put a WHOLE action inside: its reads, its flush and its commit, because each of them can
    get 1213 or 1205. Those two roll back (MySQL itself undoes only the statement after 1205)
    and become 409 try_again. Every other error goes through unchanged. No automatic retry."""
    try:
        yield
    except DBAPIError as exc:
        if not is_lock_conflict(exc):
            raise
        db.rollback()
        raise AppError(409, *TRY_AGAIN) from None
