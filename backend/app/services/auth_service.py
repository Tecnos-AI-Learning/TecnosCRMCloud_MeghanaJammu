"""Logging in (spec FR-001 to FR-004) and changing one's own password (FR-016)."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import permissions
from app.db_errors import try_again_on_lock_conflict
from app.errors import (
    CURRENT_PASSWORD_INCORRECT_MESSAGE,
    INVALID_CREDENTIALS,
    LOGIN_BLOCKED_CODE,
    PASSWORD_CHANGE_BLOCKED_CODE,
    SESSION_ENDED,
    VALIDATION_ERROR,
    AppError,
)
from app.models.user import User, normalize_email
from app.schemas.user import LoggedInUser, UserOut
from app.security import DUMMY_PASSWORD_HASH, create_token, hash_password, verify_password
from app.services import ai_client, attempt_limits, login_throttle, password_change_throttle


def _login_blocked() -> AppError:
    return AppError(429, LOGIN_BLOCKED_CODE, login_throttle.blocked_message())


def _password_change_blocked() -> AppError:
    return AppError(429, PASSWORD_CHANGE_BLOCKED_CODE, password_change_throttle.blocked_message())


def login(db: Session, email: str, password: str) -> tuple[str, datetime, User]:
    """Check the login and return (token, expires_at, user).

    429 login_blocked:       the email is blocked (checked first; the password is not checked),
                             or it became blocked while the password was being checked (the
                             locked re-check, research.md §18 (a); not counted).
    401 invalid_credentials: unknown email, wrong password, or inactive user. All three run
                             exactly one bcrypt check, so they take about the same time.
    """
    email = normalize_email(email)

    # 1. First check, without a lock.
    if login_throttle.check_blocked(db, email):
        raise _login_blocked()

    # 2. The (slow) password check, outside any lock.
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        verify_password(password, DUMMY_PASSWORD_HASH)
        succeeded = False
    else:
        # The password is checked even for inactive users, so timing reveals nothing.
        password_ok = verify_password(password, user.password_hash)
        succeeded = password_ok and user.is_active

    # 3. Wrong: count it under the row lock, unless the email is blocked by now.
    if not succeeded:
        if not login_throttle.record_failure(db, email):
            db.rollback()
            raise _login_blocked()
        db.commit()
        attempt_limits.delete_expired(db)  # its own transaction; never changes the answer
        raise AppError(401, *INVALID_CREDENTIALS)

    # 4. Correct: check the block again under the row lock, then clear the row.
    if login_throttle.blocked_after_check(db, email):
        db.rollback()
        raise _login_blocked()
    login_throttle.clear(db, email)
    # The token is made before the commit, from the values read before the password check. After
    # the commit the user is loaded again: a login with the OLD password would get the token_version
    # of an administrator's change made meanwhile, and would stay valid. Like this, that change has
    # already ended it (research.md §18 F4, (i) A).
    token, expires_at = create_token(user)
    db.commit()
    return token, expires_at, user


def logged_in_user(user: User) -> LoggedInUser:
    """The User object with `allowed` (005 FR-027) and `ai` (008 FR-035), for the login (2) and
    GET /api/me (3)."""
    return LoggedInUser(
        **dict(UserOut.model_validate(user)),
        allowed=permissions.allowed_for_user(user),
        ai=ai_client.can_be_used(),
    )


def _lock_user_row(db: Session, user_id: int) -> None:
    """Lock the users row before the user's password_change_attempts row, always in this
    order (research.md §18 (b), lock order): inserting that row checks its foreign key on
    users, so a correct and a wrong try at the same moment could otherwise deadlock."""
    db.execute(select(User.id).where(User.id == user_id).with_for_update())


def _locked_fresh_user(db: Session, user_id: int) -> User:
    """Lock the users row (the same lock order as _lock_user_row) and read it as committed
    now. populate_existing: the session holds the copy loaded for the login check, which may
    be older (research.md §18 (f) 2)."""
    return db.scalars(
        select(User)
        .where(User.id == user_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).one()


def _current_password_incorrect() -> AppError:
    return AppError(
        422,
        *VALIDATION_ERROR,
        fields={"current_password": CURRENT_PASSWORD_INCORRECT_MESSAGE},
    )


def change_own_password(db: Session, user: User, current_password: str, new_password: str) -> None:
    """The logged-in user changes their own password on "My Password" (US6, FR-016).

    429 password_change_blocked: the user is blocked after LOGIN_MAX_FAILURES wrong current
        passwords (checked first, the password is not checked), or became blocked while it was
        being checked (locked re-check; not counted). Research.md §18 (b).
    422 validation_error (field current_password): the current password is wrong; counted in
        password_change_attempts (never in login_attempts), also on the try that reaches the
        limit. Also, not counted, when the password was changed in another window while it was
        being checked (research.md §18 (f) 2).
    401 session_ended: an administrator set a new password, changed the email or deactivated
        the user while the current password was being checked; nothing is saved, the
        administrator's change wins (research.md §18 (f) 2).
    token_version is NOT changed, so the user's current login (and any other) keeps working,
    also while blocked. new_password has already passed validate_password (ChangeOwnPassword
    schema), so a refused new password never gets here and never counts.
    409 try_again: MySQL stopped it because of another save at the same moment (1213 or 1205);
        nothing is saved, also not the count (005 FR-049).
    """
    with try_again_on_lock_conflict(db):
        _change_own_password(db, user, current_password, new_password)


def _change_own_password(
    db: Session, user: User, current_password: str, new_password: str
) -> None:
    """The whole action of change_own_password, which has the description."""
    user_id = user.id
    # What the current password is checked against; compared again under the lock.
    checked_hash = user.password_hash
    checked_token_version = user.token_version

    # 1. First check, without a lock.
    if password_change_throttle.check_blocked(db, user_id):
        raise _password_change_blocked()

    # 2. The (slow) check of the current password, outside any lock.
    if not verify_password(current_password, checked_hash):
        # 3. Wrong: count it under the locks, unless the user is blocked by now.
        _lock_user_row(db, user_id)
        if not password_change_throttle.record_failure(db, user_id):
            db.rollback()
            raise _password_change_blocked()
        db.commit()
        attempt_limits.delete_expired(db)  # its own transaction; never changes the answer
        raise _current_password_incorrect()

    # 4. Correct: lock the users row and read it fresh. Nothing is saved if it changed while
    #    the password was being checked (research.md §18 (f) 2).
    fresh = _locked_fresh_user(db, user_id)
    if fresh.token_version != checked_token_version or not fresh.is_active:
        db.rollback()  # an administrator's change: it wins, and this login has ended
        raise AppError(401, *SESSION_ENDED)
    if fresh.password_hash != checked_hash:
        db.rollback()  # changed in another window: the checked password is no longer current
        raise _current_password_incorrect()

    # 5. Check the block again under the locks. Only then, inside the lock, make the new
    #    (slow) hash, so a correct guess during a block takes no longer than a wrong one
    #    (research.md §18 (f) 1). Then save and clear the count.
    if password_change_throttle.blocked_after_check(db, user_id):
        db.rollback()
        raise _password_change_blocked()
    fresh.password_hash = hash_password(new_password)
    password_change_throttle.clear(db, user_id)
    db.commit()
