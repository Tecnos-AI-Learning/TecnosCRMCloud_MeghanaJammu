"""Login request and response (contracts/api.md, endpoint 2)."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.user import ApiDateTime, UserOut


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
