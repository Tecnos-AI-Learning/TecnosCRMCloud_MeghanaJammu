"""Logging in (spec FR-001 to FR-004) and changing one's own password (FR-016)."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import (
    CURRENT_PASSWORD_INCORRECT_MESSAGE,
    INVALID_CREDENTIALS,
    LOGIN_BLOCKED_CODE,
    PASSWORD_CHANGE_BLOCKED_CODE,
    VALIDATION_ERROR,
    AppError,
)
from app.models.user import User, normalize_email
from app.security import DUMMY_PASSWORD_HASH, create_token, hash_password, verify_password
from app.services import attempt_limits, login_throttle, password_change_throttle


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
    db.commit()
    token, expires_at = create_token(user)
    return token, expires_at, user


def _lock_user_row(db: Session, user_id: int) -> None:
    """Lock the users row before the user's password_change_attempts row, always in this
    order (research.md §18 (b), lock order): inserting that row checks its foreign key on
    users, so a correct and a wrong try at the same moment could otherwise deadlock."""
    db.execute(select(User.id).where(User.id == user_id).with_for_update())


def change_own_password(db: Session, user: User, current_password: str, new_password: str) -> None:
    """The logged-in user changes their own password on "My Password" (US6, FR-016).

    429 password_change_blocked: the user is blocked after LOGIN_MAX_FAILURES wrong current
        passwords (checked first, the password is not checked), or became blocked while it was
        being checked (locked re-check; not counted). Research.md §18 (b).
    422 validation_error (field current_password): the current password is wrong; counted in
        password_change_attempts (never in login_attempts), also on the try that reaches the
        limit.
    token_version is NOT changed, so the user's current login (and any other) keeps working,
    also while blocked. new_password has already passed validate_password (ChangeOwnPassword
    schema), so a refused new password never gets here and never counts.
    """
    user_id = user.id

    # 1. First check, without a lock.
    if password_change_throttle.check_blocked(db, user_id):
        raise _password_change_blocked()

    # 2. The (slow) checks outside any lock; the new hash too.
    if not verify_password(current_password, user.password_hash):
        # 3. Wrong: count it under the locks, unless the user is blocked by now.
        _lock_user_row(db, user_id)
        if not password_change_throttle.record_failure(db, user_id):
            db.rollback()
            raise _password_change_blocked()
        db.commit()
        attempt_limits.delete_expired(db)  # its own transaction; never changes the answer
        raise AppError(
            422,
            *VALIDATION_ERROR,
            fields={"current_password": CURRENT_PASSWORD_INCORRECT_MESSAGE},
        )
    new_hash = hash_password(new_password)

    # 4. Correct: check the block again under the locks, then save and clear the count.
    _lock_user_row(db, user_id)
    if password_change_throttle.blocked_after_check(db, user_id):
        db.rollback()
        raise _password_change_blocked()
    user.password_hash = new_hash
    password_change_throttle.clear(db, user_id)
    db.commit()
