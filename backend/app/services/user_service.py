"""User management by administrators (spec FR-009 to FR-013, FR-025, FR-028).

Who may call these is decided by permissions.can_manage_users (through the
require_user_admin dependency); this module holds the data-safety rules:

- Users are never deleted: there is no delete function here (FR-011).
- Emails are trimmed and lower-cased (normalize_email) and unique in any letter case.
- token_version goes up by exactly 1 when the email changes and/or the user is
  deactivated (both together: still 1), and when an administrator sets a password
  (data-model.md State changes, research.md §2). Reactivation, a name change and a changed
  role or manager do not touch it (005 FR-005). The database adds the 1 itself (2026-12-29,
  research.md §18 (i) B): set_password does not wait for the lock of the other user changes, so a
  number read earlier could lose the increase of a change made meanwhile.
- login_attempts: setting a password deletes the row for the user's email; an email
  change deletes the row for the OLD email; deactivation and reactivation leave it
  unchanged (research.md §5).
- password_change_attempts (2026-12-23): setting a password deletes the user's row; an email
  change, deactivation and reactivation leave it unchanged (research.md §18 (b)).
- Lock order (2026-12-23, research.md §18 (b), (f) 3): login_attempts, then users, then
  password_change_attempts. update_user deletes the old email's login_attempts row before
  the users row is written at the flush (the session does not flush automatically).

005 (specs/005-roles-access: data-model.md "Rules when a user is saved", research.md §4):

- Every user has a role; a Sales Rep has a manager, who is an active Sales Manager. The rules
  look at the RESULT of the whole request, and the first broken one gives the answer.
- Create (6) and edit (8) take the one lock of user_lock.py before their first read, so all
  rules also hold when two Administrators save at the same moment. This replaces the simple
  count without a lock of 001 research.md §14. In the lock order it comes before login_attempts.
- An answer is built after the flush and BEFORE the commit. Afterwards the lock is gone, and
  someone else may already have changed the user again.
- Each whole action is inside try_again_on_lock_conflict: MySQL 1213 or 1205 -> 409 try_again.
"""

from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app import permissions
from app.db_errors import try_again_on_lock_conflict
from app.errors import (
    CANNOT_REMOVE_OWN_ACCESS,
    EMAIL_TAKEN,
    LAST_ADMIN,
    MANAGER_HAS_TEAM,
    NOT_FOUND,
    VALIDATION_ERROR,
    AppError,
)
from app.models.user import (
    ROLE_ADMINISTRATOR,
    ROLE_CEO,
    ROLE_SALES_MANAGER,
    ROLE_SALES_REP,
    ROLES,
    User,
)
from app.schemas.fields import is_id
from app.schemas.user import (
    AccessOverview,
    ManagerChoice,
    RoleChoice,
    Team,
    TeamPerson,
    UserCreate,
    UserFormChoices,
    UserOut,
    UserUpdate,
)
from app.security import hash_password
from app.services import login_throttle, password_change_throttle, user_lock

MANAGER_REQUIRED_MESSAGE = "Choose an active Sales Manager as manager."
NO_MANAGER_MESSAGE = "Only a Sales Rep has a manager."

# A request with one of these saves the user's details and so needs a correct manager. Only
# is_active, or a new password, does not (005 FR-009).
DETAIL_FIELDS = frozenset({"full_name", "email", "role", "manager_id"})


def list_users(db: Session) -> list[User]:
    """Every user, active and inactive, sorted by full name (US5-1), each one loaded together
    with their manager."""
    query = select(User).options(joinedload(User.manager)).order_by(User.full_name, User.id)
    return list(db.scalars(query))


def get_user(db: Session, user_id: int) -> User:
    """7, 8 and 9: 404 for an unknown id, also for a number too large for an id (005 FR-038)."""
    user = db.get(User, user_id) if is_id(user_id) else None
    if user is None:
        raise AppError(404, *NOT_FOUND)
    return user


def _active_sales_managers() -> Select:
    """The users who may be chosen as manager: the one rule for the choice (54) and the check."""
    return select(User).where(User.role == ROLE_SALES_MANAGER, User.is_active.is_(True))


def form_choices(db: Session) -> UserFormChoices:
    """What the user form offers (54): the roles, and the active Sales Managers by name."""
    managers = db.scalars(_active_sales_managers().order_by(User.full_name, User.id))
    return UserFormChoices(
        roles=[RoleChoice(name=role, needs_manager=role == ROLE_SALES_REP) for role in ROLES],
        managers=[ManagerChoice.model_validate(manager) for manager in managers],
    )


def access_overview(db: Session) -> AccessOverview:
    """The page "Who can do what" (55): the table of rights, and the team tree with one query for all users,
    active and inactive, each group by full name, id (005 data-model.md "Orders")."""
    teams: dict[int, Team] = {}
    sales_reps: list[tuple[int | None, TeamPerson]] = []
    ceos: list[TeamPerson] = []
    administrators: list[TeamPerson] = []
    # Only these columns: the page needs no email.
    users = select(User.id, User.full_name, User.is_active, User.role, User.manager_id)
    for row in db.execute(users.order_by(User.full_name, User.id)):
        person = TeamPerson.model_validate(row)
        if row.role == ROLE_SALES_MANAGER:
            teams[person.id] = Team(manager=person, sales_reps=[])
        elif row.role == ROLE_SALES_REP:
            sales_reps.append((row.manager_id, person))
        elif row.role == ROLE_CEO:
            ceos.append(person)
        elif row.role == ROLE_ADMINISTRATOR:
            administrators.append(person)

    no_manager = []
    for manager_id, person in sales_reps:
        team = teams.get(manager_id)
        (no_manager if team is None else team.sales_reps).append(person)
    return AccessOverview(
        **permissions.rights_overview(),
        teams=list(teams.values()),
        no_manager=no_manager,
        ceos=ceos,
        administrators=administrators,
    )


def _email_in_use(db: Session, email: str, except_user_id: int | None = None) -> bool:
    query = select(User.id).where(User.email == email)
    if except_user_id is not None:
        query = query.where(User.id != except_user_id)
    return db.scalar(query) is not None


def _is_active_sales_manager(db: Session, user_id: Any) -> bool:
    """user_id is the value as it was sent: true / false (a kind of int in Python), text, a list,
    null or a number that cannot be an id is no Sales Manager."""
    if not is_id(user_id):
        return False
    return db.scalar(_active_sales_managers().where(User.id == user_id)) is not None


def _manager_error(message: str) -> AppError:
    return AppError(422, *VALIDATION_ERROR, fields={"manager_id": message})


def _checked_manager_id(
    db: Session, role: str, manager_id: Any, user_id: int | None = None
) -> int | None:
    """Rule 3 (005 FR-006, FR-007): the manager_id to save, or 422 next to the manager. user_id
    is the user who is edited, who cannot be their own manager."""
    if role != ROLE_SALES_REP:
        if manager_id is not None:
            raise _manager_error(NO_MANAGER_MESSAGE)
        return None
    if not _is_active_sales_manager(db, manager_id) or manager_id == user_id:
        raise _manager_error(MANAGER_REQUIRED_MESSAGE)
    return manager_id


def _count_active_admins(db: Session) -> int:
    return db.scalar(
        select(func.count())
        .select_from(User)
        .where(User.role == ROLE_ADMINISTRATOR, User.is_active.is_(True))
    )


def _has_team(db: Session, user_id: int) -> bool:
    """Does any Sales Rep, active or not, have this user as manager?"""
    return db.scalar(select(User.id).where(User.manager_id == user_id).limit(1)) is not None


def _save(db: Session, user: User) -> UserOut:
    """Flush, build the answer, commit. If the unique email index refuses the user, answer 409
    email_taken instead of 500: normally at the flush already."""
    try:
        db.flush()
        db.refresh(user)  # also the manager of now
        answer = UserOut.model_validate(user)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, *EMAIL_TAKEN) from None
    return answer


def create_user(db: Session, data: UserCreate) -> UserOut:
    """A new active user (US5-2). The email is already normalised by UserCreate."""
    with try_again_on_lock_conflict(db):
        password_hash = hash_password(data.password)  # the slow part, before the lock
        user_lock.start_user_change(db)

        manager_id = _checked_manager_id(db, data.role, data.manager_id)
        if _email_in_use(db, data.email):
            raise AppError(409, *EMAIL_TAKEN)

        user = User(
            full_name=data.full_name,
            email=data.email,
            password_hash=password_hash,
            role=data.role,
            manager_id=manager_id,
            is_active=True,
        )
        db.add(user)
        return _save(db, user)


def update_user(db: Session, actor: User, user_id: int, data: UserUpdate) -> UserOut:
    """Change any of full name, email, role, manager and active status (US5-5 to US5-10, US5-12;
    005 US1-6 to US1-16). The numbers are those of data-model.md "Rules when a user is saved"."""
    with try_again_on_lock_conflict(db):
        # Only this number of the acting user may be used from here on: after the rollback
        # inside start_user_change, any attribute of them would be loaded again. Their role is
        # not checked again, on purpose (research.md §4): of two Administrators who take each
        # other's role away, the second gets the message of rule 5, not "You do not have
        # permission to do this.".
        actor_id = actor.id
        user_lock.start_user_change(db)

        user = get_user(db, user_id)  # rule 2
        changes = data.model_dump(exclude_unset=True)
        new_role = changes.get("role", user.role)
        new_active = changes.get("is_active", user.is_active)
        new_email = changes.get("email", user.email)

        # 3. The manager, when the details are saved. Another role loses the manager by itself.
        new_manager_id = user.manager_id
        if DETAIL_FIELDS & changes.keys():
            present = user.manager_id if new_role == ROLE_SALES_REP else None
            new_manager_id = _checked_manager_id(
                db, new_role, changes.get("manager_id", present), user.id
            )

        # 4. Self-protection (001 FR-012): no deactivating yourself, no other role.
        if user.id == actor_id and (not new_active or new_role != ROLE_ADMINISTRATOR):
            raise AppError(409, *CANNOT_REMOVE_OWN_ACCESS)

        # 5. The last active Administrator stays (001 FR-028).
        was_active_admin = user.is_active and user.role == ROLE_ADMINISTRATOR
        stays_active_admin = new_active and new_role == ROLE_ADMINISTRATOR
        if was_active_admin and not stays_active_admin and _count_active_admins(db) <= 1:
            raise AppError(409, *LAST_ADMIN)

        # 6. A Sales Manager with a team stays an active Sales Manager (005 FR-008).
        deactivating = user.is_active and not new_active
        stops_managing = deactivating or new_role != ROLE_SALES_MANAGER
        if user.role == ROLE_SALES_MANAGER and stops_managing and _has_team(db, user.id):
            raise AppError(409, *MANAGER_HAS_TEAM)

        # 7. Email unique in any letter case (already lower-cased by UserUpdate).
        email_changed = new_email != user.email
        if email_changed and _email_in_use(db, new_email, except_user_id=user.id):
            raise AppError(409, *EMAIL_TAKEN)

        # End all of the user's logins once, for an email change and/or a deactivation.
        if email_changed or deactivating:
            user.token_version = User.token_version + 1  # added by the database, see the top
        if email_changed:
            login_throttle.clear(db, user.email)  # the OLD email's failed attempts and block
            user.email = new_email

        user.full_name = changes.get("full_name", user.full_name)
        user.role = new_role
        user.manager_id = new_manager_id
        user.is_active = new_active
        return _save(db, user)


def set_password(db: Session, user_id: int, new_password: str) -> None:
    """An administrator sets a user's password (US5-7, US1-6). Ends all of the user's
    logins, lifts any login block on their email and (2026-12-23, US6-6) any block on
    changing their own password on My Password."""
    with try_again_on_lock_conflict(db):
        user = get_user(db, user_id)
        new_hash = hash_password(new_password)  # the slow part, before the first lock
        # One lock order everywhere: login_attempts, then users, then password_change_attempts
        # (research.md §18 (b) lock order, (f) 3), so this never deadlocks with an email change,
        # a login or My Password.
        login_throttle.clear(db, user.email)
        user.password_hash = new_hash
        user.token_version = User.token_version + 1  # added by the database, see the top
        db.flush()  # writes (and so locks) the users row
        password_change_throttle.clear(db, user.id)
        db.commit()
