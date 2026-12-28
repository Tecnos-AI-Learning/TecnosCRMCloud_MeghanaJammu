"""Login request and response (contracts/api.md, endpoint 2) and the own-password change
(endpoint 4)."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator
from pydantic_core import PydanticCustomError

from app.models.user import normalize_email
from app.schemas.fields import saveable_text
from app.schemas.user import EMAIL_MAX, ApiDateTime, LoggedInUser
from app.security import validate_password


class LoginRequest(BaseModel):
    # No email-format or password-length checks here: every wrong login gets the same
    # "Email or password is incorrect." (research.md §13). The password is never trimmed.
    # 2026-12-28 (research.md §18 (h)): a password with half of a character pair is a 422 here,
    # before the login starts, so it is never a 500 and never counted.
    email: str = Field(max_length=EMAIL_MAX)
    password: str

    _password = field_validator("password")(saveable_text)

    @field_validator("email")
    @classmethod
    def _email_not_too_long_after_normalising(cls, value: str) -> str:
        # 2026-12-23, T069 (research.md §18 (f) 6): some characters become two when
        # lower-cased (e.g. "İ"), so an email within max_length can still be too long for the
        # 254-character columns after normalize_email. Refused with the same error type and
        # message as max_length gives, never a 500. The value itself is kept unchanged.
        if len(normalize_email(value)) > EMAIL_MAX:
            raise PydanticCustomError(
                "string_too_long",
                "String should have at most {max_length} characters",
                {"max_length": EMAIL_MAX},
            )
        return value


class LoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_at: ApiDateTime
    user: LoggedInUser


class ChangeOwnPassword(BaseModel):
    """PUT /api/me/password. The "type it twice" check happens on the screen only.

    Both passwords are used exactly as sent, never trimmed. The current password is only
    compared with the stored hash (in the service), so it gets no length rule here. Half of a
    character pair in it is refused here, so it is not counted (research.md §18 (h)).
    """

    current_password: str
    new_password: str

    _current_password = field_validator("current_password")(saveable_text)
    _new_password = field_validator("new_password")(validate_password)
