"""THE central permission check (constitution III, spec FR-022, research.md §7).

Every decision about what a user may do lives here:
  (a) can / require: may this user read, create, edit or delete this kind of record?
  (b) visible_records: which records of this kind may this user see in lists?
  (c) can_manage_users: may this user manage users?
  (d) allowed_for_user: the yes / no values the screens get for the logged-in user (005 FR-027).

Since 001 every active user may do everything with business records and see all of them. 005
phase 1 changes only (c), which asks for the role Administrator, and adds (d); the rules about
records by role come in its phase 2, only in this file. Every later list endpoint MUST pass its
query through visible_records.

009: an Activity has no rule of its own. Its rights follow the Account or Opportunity it
belongs to (specs/009-activities/research.md §2), so 005 changes only the rules of those two.
"""

from sqlalchemy import false, or_, select

from app import matching
from app.errors import FORBIDDEN, AppError
from app.models.account import Account
from app.models.activity import Activity
from app.models.opportunity import Opportunity
from app.models.user import ROLE_ADMINISTRATOR, User

ACTIONS = frozenset({"read", "create", "edit", "delete"})
# The kinds of business record with a "New ..." button.
RECORD_KINDS = ("lead", "account", "contact", "opportunity")


def can(user: User | None, action: str, object_type: str, record=None) -> bool:
    """May the user perform the action on this kind of record (or this record)?

    For "activity", record is the Account or Opportunity the Activity belongs to, never the
    Activity itself (009 research.md §2)."""
    if action not in ACTIONS:
        raise ValueError(f"Unknown action: {action!r}")
    if object_type == "activity":
        return _can_activity(user, action, record)
    return bool(user is not None and user.is_active)


def _can_activity(user: User | None, action: str, record) -> bool:
    """009 FR-037: reading an Activity needs the right to read its record; logging, editing,
    marking and deleting it each need the right to EDIT its record.

    Without a record only "read" can be allowed (My Day, the panel): the user must be allowed
    to read both kinds. can() is called through this module's own name, so 005 (and the test
    fixtures) change it here too."""
    if record is None:
        return action == "read" and all(can(user, "read", t) for t in ("account", "opportunity"))
    if isinstance(record, Account):
        record_type = "account"
    elif isinstance(record, Opportunity):
        record_type = "opportunity"
    else:
        raise ValueError(f"Not the record of an Activity: {record!r}")
    return can(user, "read" if action == "read" else "edit", record_type, record)


def require(user: User | None, action: str, object_type: str, record=None) -> None:
    """Like can(), but raise 403 forbidden when the answer is no."""
    if not can(user, action, object_type, record):
        raise AppError(403, *FORBIDDEN)


def visible_records(user: User | None, object_type: str, query):
    """Limit a SQLAlchemy select to the records the user may see in lists.

    001: active users see everything (the query unchanged); anyone else sees nothing.
    009: an Activity is visible exactly when its Account or Opportunity is (FR-037). The inner
    calls go through this module's own name, as in _can_activity.
    """
    if object_type == "activity":
        accounts = visible_records(user, "account", select(Account.id))
        opportunities = visible_records(user, "opportunity", select(Opportunity.id))
        return query.where(
            or_(Activity.account_id.in_(accounts), Activity.opportunity_id.in_(opportunities))
        )
    if user is None or not user.is_active:
        return query.where(false())
    return query


def can_manage_users(user: User | None) -> bool:
    """May the user see the Users pages and use any user action? Only active Administrators
    (005 FR-004)."""
    return bool(user is not None and user.is_active and user.role == ROLE_ADMINISTRATOR)


def allowed_for_user(user: User | None) -> dict:
    """`allowed` of the logged-in user (005 FR-027, research.md §6): what the menu and the
    "New ..." buttons ask for. It has no rule of its own, only the answers of the functions
    above, called through this module's own name."""
    return {
        "manage_users": can_manage_users(user),
        "create": {kind: can(user, "create", kind) for kind in RECORD_KINDS},
    }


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
