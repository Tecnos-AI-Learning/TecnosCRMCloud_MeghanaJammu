"""The app_locks table (specs/005-roles-access/data-model.md, research.md §4).

One row, USER_CHANGES_LOCK. It is only locked, never changed, and holds no business data. Used
only by app/services/user_lock.py.
"""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

# Every create and edit of a user locks this row. Migration 0007 makes it, with the name
# written out there.
USER_CHANGES_LOCK = "user_changes"


class AppLock(Base):
    __tablename__ = "app_locks"

    name: Mapped[str] = mapped_column(String(50), primary_key=True)
