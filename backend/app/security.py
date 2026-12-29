"""Password hashing, login tokens and the password rule.

- bcrypt hashes (constitution III); passwords are used exactly as typed, never trimmed.
- JWT (HS256) with claims sub, tv, iat, exp (research.md §1, §2).
- validate_password: a text that can be saved (005 FR-040), at least 8 characters, at most 72 UTF-8
  bytes (research.md §13, FR-015).
"""

from datetime import datetime, timedelta

import bcrypt
import jwt

from app import clock
from app.config import get_settings
from app.schemas.fields import saveable_text

JWT_ALGORITHM = "HS256"
BCRYPT_ROUNDS = 12
BCRYPT_MAX_BYTES = 72

PASSWORD_MIN_CHARACTERS = 8
PASSWORD_TOO_SHORT_MESSAGE = "Password must be at least 8 characters."
PASSWORD_TOO_LONG_MESSAGE = (
    "Password must be at most 72 bytes (fewer if it has non-English characters)."
)

# A fixed bcrypt hash of a random password that was thrown away, so it matches nothing.
# Checked against when the email is unknown, so the answer takes about as long as for a
# real user (FR-002, SC-004).
DUMMY_PASSWORD_HASH = "$2b$12$oQTGrykLkdi5diZH9al9kei/rygi0nC1xIu.gOKOoXILb93An8MDy"


# ---------------------------------------------------------------------------
# Passwords


def validate_password(password: str) -> str:
    """Return the password unchanged, or raise ValueError with the user-facing message.

    Usable directly as a Pydantic validator and by the setup command.
    """
    saveable_text(password)  # first: the length in bytes below needs a UTF-8 form
    if len(password) < PASSWORD_MIN_CHARACTERS:
        raise ValueError(PASSWORD_TOO_SHORT_MESSAGE)
    if len(password.encode("utf-8")) > BCRYPT_MAX_BYTES:
        raise ValueError(PASSWORD_TOO_LONG_MESSAGE)
    return password


def hash_password(password: str) -> str:
    """bcrypt hash of the password exactly as typed. Call validate_password first."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(BCRYPT_ROUNDS)).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    """True if the password matches the hash. Always runs one bcrypt check."""
    encoded = password.encode("utf-8")
    if len(encoded) > BCRYPT_MAX_BYTES:
        # No stored password can be this long. Still do one check, for equal timing.
        bcrypt.checkpw(b"x", password_hash.encode("ascii"))
        return False
    try:
        return bcrypt.checkpw(encoded, password_hash.encode("ascii"))
    except ValueError:
        return False


# ---------------------------------------------------------------------------
# Login tokens


class TokenInvalid(Exception):
    """Missing claims, bad signature, or not a token at all (-> not_authenticated)."""


class TokenExpired(Exception):
    """A valid token past its exp time (-> session_expired)."""


def create_token(user) -> tuple[str, datetime]:
    """A signed login token for the user, and the time it expires."""
    settings = get_settings()
    now = clock.utcnow()
    expires_at = now + timedelta(minutes=settings.jwt_expire_minutes)
    claims = {
        "sub": str(user.id),
        "tv": user.token_version,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(claims, settings.jwt_secret, algorithm=JWT_ALGORITHM)
    return token, expires_at.replace(microsecond=0)


def decode_token(token: str) -> dict:
    """Check the signature and claims; raise TokenInvalid or TokenExpired.

    Expiry is checked against clock.utcnow() (not PyJWT's own clock), so tests can
    move time forward.
    """
    settings = get_settings()
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[JWT_ALGORITHM],
            options={
                "require": ["sub", "tv", "iat", "exp"],
                "verify_exp": False,
                "verify_iat": False,
            },
        )
    except jwt.PyJWTError:
        raise TokenInvalid() from None

    sub, tv, exp = claims.get("sub"), claims.get("tv"), claims.get("exp")
    if not (isinstance(sub, str) and sub.isdigit()):
        raise TokenInvalid()
    if not isinstance(tv, int) or isinstance(tv, bool):
        raise TokenInvalid()
    if not isinstance(exp, (int, float)) or isinstance(exp, bool):
        raise TokenInvalid()

    if clock.utcnow().timestamp() >= exp:
        raise TokenExpired()
    return claims
