"""Logging in (spec FR-001 to FR-004) and changing one's own password (FR-016)."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import (
    CURRENT_PASSWORD_INCORRECT_MESSAGE,
    INVALID_CREDENTIALS,
    LOGIN_BLOCKED_CODE,
    VALIDATION_ERROR,
    AppError,
)
from app.models.user import User, normalize_email
from app.security import DUMMY_PASSWORD_HASH, create_token, hash_password, verify_password
from app.services import login_throttle


def login(db: Session, email: str, password: str) -> tuple[str, datetime, User]:
    """Check the login and return (token, expires_at, user).

    429 login_blocked:       the email is blocked (checked first; the password is not checked).
    401 invalid_credentials: unknown email, wrong password, or inactive user. All three run
                             exactly one bcrypt check, so they take about the same time.
    """
    email = normalize_email(email)

    if login_throttle.check_blocked(db, email):
        raise AppError(429, LOGIN_BLOCKED_CODE, login_throttle.blocked_message())

    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        verify_password(password, DUMMY_PASSWORD_HASH)
        succeeded = False
    else:
        # The password is checked even for inactive users, so timing reveals nothing.
        password_ok = verify_password(password, user.password_hash)
        succeeded = password_ok and user.is_active

    if not succeeded:
        login_throttle.record_failure(db, email)
        db.commit()
        raise AppError(401, *INVALID_CREDENTIALS)

    login_throttle.clear(db, email)
    db.commit()
    token, expires_at = create_token(user)
    return token, expires_at, user


def change_own_password(db: Session, user: User, current_password: str, new_password: str) -> None:
    """The logged-in user changes their own password on "My Password" (US6, FR-016).

    422 validation_error (field current_password) if the current password is wrong. That is
    not a failed login: login_attempts is not read or changed.
    token_version is NOT changed, so the user's current login (and any other) keeps working.
    new_password has already passed validate_password (ChangeOwnPassword schema).
    """
    if not verify_password(current_password, user.password_hash):
        raise AppError(
            422,
            *VALIDATION_ERROR,
            fields={"current_password": CURRENT_PASSWORD_INCORRECT_MESSAGE},
        )
    user.password_hash = hash_password(new_password)
    db.commit()
