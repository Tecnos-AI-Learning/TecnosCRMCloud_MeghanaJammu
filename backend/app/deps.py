"""Request dependencies: the logged-in user and the user-management check.

Every endpoint except POST /api/auth/login and GET /api/health depends on
get_current_user (constitution III, spec FR-020).
"""

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app import permissions
from app.database import get_db
from app.errors import FORBIDDEN, NOT_AUTHENTICATED, SESSION_ENDED, SESSION_EXPIRED, AppError
from app.models.user import User
from app.security import TokenExpired, TokenInvalid, decode_token

# auto_error=False: we raise our own error in the standard format instead.
_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    """The active user the Bearer token belongs to (research.md §2).

    401 not_authenticated: no token, or a broken one.
    401 session_expired:   the token is past its expiry time.
    401 session_ended:     the user is missing or inactive, or token_version changed.
    """
    if credentials is None or not credentials.credentials:
        raise AppError(401, *NOT_AUTHENTICATED)

    try:
        claims = decode_token(credentials.credentials)
    except TokenExpired:
        raise AppError(401, *SESSION_EXPIRED) from None
    except TokenInvalid:
        raise AppError(401, *NOT_AUTHENTICATED) from None

    user = db.get(User, int(claims["sub"]))
    if user is None or not user.is_active or user.token_version != claims["tv"]:
        raise AppError(401, *SESSION_ENDED)
    return user


def require_user_admin(user: User = Depends(get_current_user)) -> User:
    """Only users the permission module lets manage users (spec FR-013, FR-022)."""
    if not permissions.can_manage_users(user):
        raise AppError(403, *FORBIDDEN)
    return user
