"""User shapes for the API (contracts/api.md, User object and endpoints 6, 8, 9)."""

from datetime import datetime, timezone
from typing import Annotated

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, ConfigDict, PlainSerializer, field_validator

from app.errors import INVALID_EMAIL_MESSAGE
from app.models.user import USER_TYPES, normalize_email
from app.schemas.fields import saveable_text
from app.security import validate_password

FULL_NAME_MAX = 100
EMAIL_MAX = 254
FULL_NAME_MESSAGE = "Full name must be 1 to 100 characters."
USER_TYPE_MESSAGE = "Choose Administrator or Standard User."
NOT_EMPTY_MESSAGE = "This field cannot be empty."


def _to_api_time(value: datetime) -> str:
    """UTC, whole seconds, with a Z: "2026-12-21T09:00:00Z"."""
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


ApiDateTime = Annotated[datetime, PlainSerializer(_to_api_time, return_type=str)]


class UserOut(BaseModel):
    """The public user object. Never includes the password hash or token_version."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    user_type: str
    is_active: bool
    created_at: ApiDateTime
    updated_at: ApiDateTime


# ---------------------------------------------------------------------------
# Field rules (data-model.md users). Each raises ValueError with the message shown next
# to the field; the error handler never echoes the value that was sent.


def _check_full_name(value: str) -> str:
    value = saveable_text(value.strip())
    if not 1 <= len(value) <= FULL_NAME_MAX:
        raise ValueError(FULL_NAME_MESSAGE)
    return value


def _check_email(value: str) -> str:
    """Trimmed and lower-cased (normalize_email), then checked as an email address."""
    value = normalize_email(value)
    if not value or len(value) > EMAIL_MAX:
        raise ValueError(INVALID_EMAIL_MESSAGE)
    try:
        validate_email(value, check_deliverability=False)
    except EmailNotValidError:
        raise ValueError(INVALID_EMAIL_MESSAGE) from None
    return value


def _check_user_type(value: str) -> str:
    if value not in USER_TYPES:
        raise ValueError(USER_TYPE_MESSAGE)
    return value


class UserCreate(BaseModel):
    """POST /api/users. The "type it twice" check happens on the screen only."""

    full_name: str
    email: str
    password: str  # used exactly as sent, never trimmed
    user_type: str

    _full_name = field_validator("full_name")(_check_full_name)
    _email = field_validator("email")(_check_email)
    _password = field_validator("password")(validate_password)
    _user_type = field_validator("user_type")(_check_user_type)


class UserUpdate(BaseModel):
    """PATCH /api/users/{id}: any of the fields; only the ones sent are changed.

    A field that is sent must have a value: null is refused.
    """

    full_name: str | None = None
    email: str | None = None
    user_type: str | None = None
    is_active: bool | None = None

    @field_validator("full_name", "email", "user_type", "is_active", mode="before")
    @classmethod
    def _not_null(cls, value):
        # Only runs for fields that were sent (defaults are not validated).
        if value is None:
            raise ValueError(NOT_EMPTY_MESSAGE)
        return value

    _full_name = field_validator("full_name")(_check_full_name)
    _email = field_validator("email")(_check_email)
    _user_type = field_validator("user_type")(_check_user_type)


class SetPassword(BaseModel):
    """PUT /api/users/{id}/password. The "type it twice" check happens on the screen only."""

    new_password: str  # used exactly as sent, never trimmed

    _new_password = field_validator("new_password")(validate_password)
