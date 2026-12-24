"""THE central permission check (constitution III, spec FR-022, research.md §7).

Every decision about what a user may do lives here:
  (a) can / require: may this user read, create, edit or delete this kind of record?
  (b) visible_records: which records of this kind may this user see in lists?
  (c) can_manage_users: may this user manage users?

In feature 001 every active user may do everything with business records and see all of
them; only active administrators may manage users. Profiles (005) and Roles (006) change
only this file. Every later list endpoint MUST pass its query through visible_records.
"""

from sqlalchemy import false, select

from app import matching
from app.errors import FORBIDDEN, AppError
from app.models.account import Account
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


def hidden_account_named(db, user: User | None, name) -> bool:
    """Is there an Account with this name (matching.match_key) that the user may NOT see?
    (004 FR-028, research.md §9.) Answers only yes or no: never a count, id, owner or name.

    The one written exception to "every read goes through visible_records": it reads the id
    and name of ALL Accounts, keeps those with the same key, then asks visible_records which
    of them the user may see. Used only by the Account create (11, phase 5) and the Convert
    page (42), each after the permission checks. visible_records is called through this
    module's own name, so 005 (and the test fixtures) change it here too."""
    key = matching.match_key(name)
    if not key:
        return False
    same_name = {
        row.id
        for row in db.execute(select(Account.id, Account.name))
        if matching.match_key(row.name) == key
    }
    if not same_name:
        return False
    visible = set(
        db.scalars(
            visible_records(user, "account", select(Account.id).where(Account.id.in_(same_name)))
        )
    )
    return not same_name <= visible
