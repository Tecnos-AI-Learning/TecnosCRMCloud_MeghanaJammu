"""THE central permission check (constitution III, 001 FR-022, 005 FR-047).

Every decision about what a user may do lives here:
  (a) can / require: may this user do this action with this kind of record, or this record?
  (b) visible_records: which records of this kind may this user see?
  (c) can_manage_users: may this user manage users?
  (d) allowed_for_user / allowed: the yes / no values the screens get (005 FR-027).
  (e) rights_overview: the table of the page "Who can do what" (005 FR-030).

005 (specs/005-roles-access/research.md §2): the rights of the four roles are written once, in
_TABLE. (a), (b), (d) and (e) only read it, so "may read" and "is in the list" always agree. Every
later list endpoint MUST pass its query through visible_records.

009: an Activity has no rule of its own. Its rights follow the Account or Opportunity it
belongs to (specs/009-activities/research.md §2).
"""

from sqlalchemy import and_, false, or_, select

from app import matching
from app.errors import FORBIDDEN, AppError
from app.models.account import Account
from app.models.activity import Activity
from app.models.contact import Contact
from app.models.lead import Lead
from app.models.opportunity import Opportunity
from app.models.user import (
    ROLE_ADMINISTRATOR,
    ROLE_CEO,
    ROLE_SALES_MANAGER,
    ROLE_SALES_REP,
    User,
)

ACTIONS = frozenset({"read", "create", "edit", "delete", "change_owner"})
# The kinds of business record with a "New ..." button.
RECORD_KINDS = ("lead", "account", "contact", "opportunity")
_MODELS = {"lead": Lead, "account": Account, "contact": Contact, "opportunity": Opportunity}

# How far a right reaches: no record; the user's own; own and those of the team; every record.
NONE, OWN, TEAM, ALL = "none", "own", "team", "all"

# The one table of rights (005 FR-002, FR-003, FR-013). "create" only asks "NONE or not", because
# a new record always belongs to its creator.
_COLUMNS = (ROLE_SALES_REP, ROLE_SALES_MANAGER, ROLE_CEO, ROLE_ADMINISTRATOR)
_TABLE = (
    ("read", RECORD_KINDS, (OWN, TEAM, ALL, ALL)),
    ("create", RECORD_KINDS, (OWN, OWN, NONE, OWN)),
    ("edit", RECORD_KINDS, (OWN, TEAM, NONE, ALL)),
    ("delete", ("lead", "contact"), (OWN, TEAM, NONE, ALL)),
    ("delete", ("account", "opportunity"), (NONE, TEAM, NONE, ALL)),
    ("change_owner", RECORD_KINDS, (NONE, TEAM, NONE, ALL)),
)
_RIGHTS = {
    (action, kind): dict(zip(_COLUMNS, reaches, strict=True))
    for action, kinds, reaches in _TABLE
    for kind in kinds
}


def _reach(user: User | None, action: str, kind: str) -> str:
    """How far the user's right reaches. No user, an inactive one, or an unknown role: NONE."""
    if user is None or not user.is_active:
        return NONE
    return _RIGHTS[action, kind].get(user.role, NONE)


def _check_kind(kind: str, *others: str) -> None:
    """An unknown kind is a programming mistake, never silently allowed (005 research.md §2).
    `others`: the kinds besides the four records that the calling function knows."""
    if kind not in _MODELS and kind not in others:
        raise ValueError(f"Unknown kind of record: {kind!r}")


def can(user: User | None, action: str, object_type: str, record=None) -> bool:
    """May the user perform the action on this record? Without a record: on any record at all
    (a list, "New ...")?

    For "activity", record is the Account or Opportunity the Activity belongs to, never the
    Activity itself (009 research.md §2). "user" is a kind only of visible_records."""
    _check_kind(object_type, "activity")
    if action not in ACTIONS or (object_type == "activity" and action == "change_owner"):
        raise ValueError(f"Unknown action: {action!r} for {object_type!r}")
    if object_type == "activity":
        return _can_activity(user, action, record)
    reach = _reach(user, action, object_type)
    if record is None or action == "create" or reach in (NONE, ALL):
        return reach != NONE
    if record.owner_id == user.id:
        return True
    return reach == TEAM and _in_team(user, record.owner)


def _in_team(manager: User, owner: User) -> bool:
    """Is the owner a Sales Rep of this Sales Manager, active or not (005 FR-013)? The same rule
    as SQL: visible_records."""
    return owner.role == ROLE_SALES_REP and owner.manager_id == manager.id


def _right_for_activity(action: str) -> str:
    """009 FR-037: reading an Activity needs the right to read its record; logging, editing,
    marking and deleting it each need the right to EDIT its record."""
    return "read" if action == "read" else "edit"


def _can_activity(user: User | None, action: str, record) -> bool:
    """The right to the Activity's record that _right_for_activity names.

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
    return can(user, _right_for_activity(action), record_type, record)


def require(user: User | None, action: str, object_type: str, record=None) -> None:
    """Like can(), but raise 403 forbidden when the answer is no."""
    if not can(user, action, object_type, record):
        raise AppError(403, *FORBIDDEN)


def may_own_new(owner: User | None, kinds) -> bool:
    """May this user be the owner of new records of all these kinds? Exactly when they could create
    them: so not an inactive user and not a CEO. Convert asks this about the Lead's owner (005
    FR-032), after the owner was locked and read fresh."""
    return all(can(owner, "create", kind) for kind in kinds)


def visible_records(user: User | None, object_type: str, query):
    """Limit a SQLAlchemy select to the records the user may see: the reach of "read" as an SQL
    condition, the same rule as can(read) (005 FR-016).

    009: an Activity is visible exactly when its Account or Opportunity is (FR-037). The inner
    calls go through this module's own name, as in _can_activity.
    "user" means only "who may be chosen as a new owner" (005 FR-021 to FR-023), never whose name
    may be shown (FR-019).
    """
    _check_kind(object_type, "activity", "user")
    if object_type == "activity":
        accounts = visible_records(user, "account", select(Account.id))
        opportunities = visible_records(user, "opportunity", select(Opportunity.id))
        return query.where(
            or_(Activity.account_id.in_(accounts), Activity.opportunity_id.in_(opportunities))
        )
    if object_type == "user":
        return _possible_owners(user, query)
    reach = _reach(user, "read", object_type)
    if reach == ALL:
        return query
    if reach == NONE:
        return query.where(false())
    owner_id = _MODELS[object_type].owner_id
    if reach == OWN:
        return query.where(owner_id == user.id)
    team = select(User.id).where(User.role == ROLE_SALES_REP, User.manager_id == user.id)
    return query.where(or_(owner_id == user.id, owner_id.in_(team)))


def _possible_owners(user: User | None, query):
    """The users whom this user may choose as a new owner: themselves and those within the reach of
    "change_owner"; of these only active users who are not a CEO. Nobody for a user who may not
    edit records.

    Only conditions on the row of `users` that is read, NEVER a subquery on users: owners.py reads
    the row locked and fresh, but a subquery would still be answered from the old snapshot (005
    research.md §3)."""
    kind = RECORD_KINDS[0]  # both rights are the same for all four kinds (test_permissions.py)
    if _reach(user, "edit", kind) == NONE:
        return query.where(false())
    query = query.where(User.is_active.is_(True), User.role != ROLE_CEO)
    reach = _reach(user, "change_owner", kind)
    if reach == ALL:
        return query
    if reach == TEAM:
        in_team = and_(User.role == ROLE_SALES_REP, User.manager_id == user.id)
        return query.where(or_(User.id == user.id, in_team))
    return query.where(User.id == user.id)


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


def allowed(user: User | None, kind: str, record) -> dict[str, bool]:
    """`allowed` of one record in an answer (005 FR-027, research.md §6): only rights, never the
    state of the record. Like allowed_for_user it has no rule of its own, only answers of can().
    For "activity", record is the Activity's Account or Opportunity, as in can().

    can() needs only the user and the owner of the record, so load the owner with a list."""
    _check_kind(kind, "activity")
    if kind == "activity":
        return {action: can(user, action, kind, record) for action in ("edit", "delete")}
    values = {
        action: can(user, action, kind, record) for action in ("edit", "delete", "change_owner")
    }
    if kind == "lead":
        # Converting edits the Lead and creates the three others (005 FR-002).
        values["convert"] = values["edit"] and all(
            can(user, "create", new) for new in ("account", "contact", "opportunity")
        )
    elif kind in ("account", "opportunity"):
        values["log_activity"] = can(user, "create", "activity", record)
    return values


# The words of the page "Who can do what" (005 data-model.md "Orders", contracts 55).
_OVERVIEW_ACTIONS = (
    ("read", "See"),
    ("create", "Create"),
    ("edit", "Edit"),
    ("change_owner", "Change owner"),
    ("delete", "Delete"),
)
# What else needs the right to edit, with the words of the buttons (005 FR-002).
_OVERVIEW_EDIT = {
    "lead": "Edit, Not a fit, Reopen and Convert",
    "opportunity": "Edit, Move, Won, Lost and Reopen",
}
_OVERVIEW_ACTIVITY = (
    ("read", "See"),
    ("create", "Log"),
    ("edit", "Done and Not done"),
    ("delete", "Delete"),
)
_REACH_WORDS = {NONE: "No", OWN: "Own", TEAM: "Own and team", ALL: "All"}
_ACTIVITY_REACH_WORDS = {
    NONE: "No",
    OWN: "On own records",
    TEAM: "On own and team records",
    ALL: "On all records",
}


def rights_overview() -> dict:
    """The table of the page "Who can do what" (55): only words for the reaches in _RIGHTS, so the
    page and the checks cannot differ (005 FR-030, SC-011). The rows of an Activity are the rights to
    its record; they are the same for an Account and an Opportunity (test_role_matrix.py)."""

    def row(record: str, action: str, reaches: dict, words: dict) -> dict:
        values = [words[reaches[role]] for role in _COLUMNS]
        return {"record": record, "action": action, "values": values}

    rights = []
    for kind in RECORD_KINDS:
        for action, name in _OVERVIEW_ACTIONS:
            if action == "edit":
                name = _OVERVIEW_EDIT.get(kind, name)
            words = _REACH_WORDS
            if action == "create":  # asks only "NONE or not", see _TABLE
                words = {reach: "No" if reach == NONE else "Yes" for reach in _REACH_WORDS}
            rights.append(row(kind.capitalize(), name, _RIGHTS[action, kind], words))
    for action, name in _OVERVIEW_ACTIVITY:
        of_the_record = _RIGHTS[_right_for_activity(action), "account"]
        rights.append(row("Activity", name, of_the_record, _ACTIVITY_REACH_WORDS))
    return {"roles": list(_COLUMNS), "rights": rights}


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
