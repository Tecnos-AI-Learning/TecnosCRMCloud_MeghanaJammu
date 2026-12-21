"""THE central permission check (constitution III, spec FR-022, research.md §7).

Every decision about what a user may do lives here:
  (a) can / require: may this user read, create, edit or delete this kind of record?
  (b) visible_records: which records of this kind may this user see in lists?
  (c) can_manage_users: may this user manage users?

In feature 001 every active user may do everything with business records and see all of
them; only active administrators may manage users. Profiles (005) and Roles (006) change
only this file. Every later list endpoint MUST pass its query through visible_records.
"""

from sqlalchemy import false

from app.errors import FORBIDDEN, AppError
from app.models.user import USER_TYPE_ADMIN, User

ACTIONS = frozenset({"read", "create", "edit", "delete"})


def can(user: User | None, action: str, object_type: str, record=None) -> bool:
    """May the user perform the action on this kind of record (or this record)?"""
    if action not in ACTIONS:
        raise ValueError(f"Unknown action: {action!r}")
    return bool(user is not None and user.is_active)


def require(user: User | None, action: str, object_type: str, record=None) -> None:
    """Like can(), but raise 403 forbidden when the answer is no."""
    if not can(user, action, object_type, record):
        raise AppError(403, *FORBIDDEN)


def visible_records(user: User | None, object_type: str, query):
    """Limit a SQLAlchemy select to the records the user may see in lists.

    001: active users see everything (the query unchanged); anyone else sees nothing.
    """
    if user is None or not user.is_active:
        return query.where(false())
    return query


def can_manage_users(user: User | None) -> bool:
    """May the user list, create and edit users? Only active administrators in 001."""
    return bool(user is not None and user.is_active and user.user_type == USER_TYPE_ADMIN)
