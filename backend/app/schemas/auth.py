"""Login request and response (contracts/api.md, endpoint 2) and the own-password change
(endpoint 4)."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.user import ApiDateTime, UserOut
from app.security import validate_password


class LoginRequest(BaseModel):
    # No email-format or password-length checks here: every wrong login gets the same
    # "Email or password is incorrect." (research.md §13). The password is never trimmed.
    email: str = Field(max_length=254)
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_at: ApiDateTime
    user: UserOut


class ChangeOwnPassword(BaseModel):
    """PUT /api/me/password. The "type it twice" check happens on the screen only.

    Both passwords are used exactly as sent, never trimmed. The current password is only
    compared with the stored hash (in the service), so it gets no length rule here.
    """

    current_password: str
    new_password: str

    _new_password = field_validator("new_password")(validate_password)
