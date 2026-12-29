"""The one lock for user changes (specs/005-roles-access FR-012, research.md §4).

Create user (6) and edit user (8) compare a user with OTHER users (last Administrator, team,
manager), so locking only the changed user is not enough. Both take this one row first, also for
a changed name only. It belongs to the transaction: a commit or a rollback frees it. Only user
changes wait for it, never a change of a record.

Set password (9) and My Password (4) change nothing the rules look at and do not use it.
"""

from sqlalchemy import select
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.orm import Session

from app.models.app_lock import USER_CHANGES_LOCK, AppLock


def _lock_the_row(db: Session) -> bool:
    """Wait for the row and lock it. False when it does not exist. A locking read makes no
    snapshot, so the first normal read afterwards sees everything saved before the lock."""
    query = select(AppLock.name).where(AppLock.name == USER_CHANGES_LOCK).with_for_update()
    return db.scalar(query) is not None


def start_user_change(db: Session) -> None:
    """Steps 2 and 3 of research.md §4: end the snapshot of the login check, then take the lock.

    A TRAP for the caller: the rollback empties every object of this session. The next use of ANY
    attribute of the acting user would load it again. So keep what you need of them (only the id)
    before this call, and use nothing else of them afterwards.
    """
    db.rollback()
    if _lock_the_row(db):
        return
    # The row is missing (the tests empty all tables): make it again. The rollback first gives
    # back the gap lock of the read above; two requests that both held it would deadlock at
    # their INSERT. The INSERT itself locks the row too, and changes nothing if someone else was
    # faster.
    db.rollback()
    row = mysql_insert(AppLock).values(name=USER_CHANGES_LOCK)
    db.execute(row.on_duplicate_key_update(name=row.table.c.name))
    _lock_the_row(db)
