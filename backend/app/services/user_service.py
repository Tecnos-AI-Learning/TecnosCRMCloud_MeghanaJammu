"""User management by administrators (spec FR-009 to FR-013, FR-025, FR-028).

Who may call these is decided by permissions.can_manage_users (through the
require_user_admin dependency); this module holds the data-safety rules:

- Users are never deleted: there is no delete function here (FR-011).
- Emails are trimmed and lower-cased (normalize_email) and unique in any letter case.
- token_version goes up by exactly 1 when the email changes and/or the user is
  deactivated (both together: still 1), and when an administrator sets a password
  (data-model.md State changes, research.md §2). Reactivation, a name change and a
  user type change do not touch it.
- login_attempts: setting a password deletes the row for the user's email; an email
  change deletes the row for the OLD email; deactivation and reactivation leave it
  unchanged (research.md §5).
- password_change_attempts (2026-12-23): setting a password deletes the user's row; an email
  change, deactivation and reactivation leave it unchanged (research.md §18 (b)).
- Lock order (2026-12-23, research.md §18 (b), (f) 3): login_attempts, then users, then
  password_change_attempts. update_user deletes the old email's login_attempts row before
  the users row is written at the commit (the session does not flush automatically).
- Removing administrator access: first the self-protection check
  (cannot_remove_own_access), then a simple count of active administrators
  (last_admin). No rows are locked (research.md §14).
"""

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import CANNOT_REMOVE_OWN_ACCESS, EMAIL_TAKEN, LAST_ADMIN, NOT_FOUND, AppError
from app.models.user import USER_TYPE_ADMIN, User
from app.schemas.user import UserCreate, UserUpdate
from app.security import hash_password
from app.services import login_throttle, password_change_throttle


def list_users(db: Session) -> list[User]:
    """Every user, active and inactive, sorted by full name (US5-1)."""
    return list(db.scalars(select(User).order_by(User.full_name, User.id)))


def get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise AppError(404, *NOT_FOUND)
    return user


def _email_in_use(db: Session, email: str, except_user_id: int | None = None) -> bool:
    query = select(User.id).where(User.email == email)
    if except_user_id is not None:
        query = query.where(User.id != except_user_id)
    return db.scalar(query) is not None


def _commit_or_email_taken(db: Session) -> None:
    """Commit. If the unique email index refuses it (two saves of the same email at the
    same moment), answer 409 email_taken instead of 500."""
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, *EMAIL_TAKEN) from None


def _count_active_admins(db: Session) -> int:
    return db.scalar(
        select(func.count())
        .select_from(User)
        .where(User.user_type == USER_TYPE_ADMIN, User.is_active.is_(True))
    )


def create_user(db: Session, data: UserCreate) -> User:
    """A new active user (US5-2). The email is already normalised by UserCreate."""
    if _email_in_use(db, data.email):
        raise AppError(409, *EMAIL_TAKEN)
    user = User(
        full_name=data.full_name,
        email=data.email,
        password_hash=hash_password(data.password),
        user_type=data.user_type,
        is_active=True,
    )
    db.add(user)
    _commit_or_email_taken(db)
    db.refresh(user)
    return user


def update_user(db: Session, actor: User, user_id: int, data: UserUpdate) -> User:
    """Change any of full name, email, user type and active status (US5-5 to US5-10, US5-12)."""
    user = get_user(db, user_id)
    changes = data.model_dump(exclude_unset=True)

    new_type = changes.get("user_type", user.user_type)
    new_active = changes.get("is_active", user.is_active)
    new_email = changes.get("email", user.email)

    # 1. Self-protection (FR-012): no deactivating or demoting yourself.
    if user.id == actor.id and (not new_active or new_type != USER_TYPE_ADMIN):
        raise AppError(409, *CANNOT_REMOVE_OWN_ACCESS)

    # 2. Last active administrator (FR-028): a simple count just before the change.
    was_active_admin = user.is_active and user.user_type == USER_TYPE_ADMIN
    stays_active_admin = new_active and new_type == USER_TYPE_ADMIN
    if was_active_admin and not stays_active_admin and _count_active_admins(db) <= 1:
        raise AppError(409, *LAST_ADMIN)

    # 3. Email unique in any letter case (already lower-cased by UserUpdate).
    email_changed = new_email != user.email
    if email_changed and _email_in_use(db, new_email, except_user_id=user.id):
        raise AppError(409, *EMAIL_TAKEN)

    deactivating = user.is_active and not new_active

    # End all of the user's logins once, for an email change and/or a deactivation.
    if email_changed or deactivating:
        user.token_version += 1
    if email_changed:
        login_throttle.clear(db, user.email)  # the OLD email's failed attempts and block
        user.email = new_email

    user.full_name = changes.get("full_name", user.full_name)
    user.user_type = new_type
    user.is_active = new_active

    _commit_or_email_taken(db)
    db.refresh(user)
    return user


def set_password(db: Session, user_id: int, new_password: str) -> None:
    """An administrator sets a user's password (US5-7, US1-6). Ends all of the user's
    logins, lifts any login block on their email and (2026-12-23, US6-6) any block on
    changing their own password on My Password."""
    user = get_user(db, user_id)
    new_hash = hash_password(new_password)  # the slow part, before the first lock
    # One lock order everywhere: login_attempts, then users, then password_change_attempts
    # (research.md §18 (b) lock order, (f) 3), so this never deadlocks with an email change,
    # a login or My Password.
    login_throttle.clear(db, user.email)
    user.password_hash = new_hash
    user.token_version += 1
    db.flush()  # writes (and so locks) the users row
    password_change_throttle.clear(db, user.id)
    db.commit()
