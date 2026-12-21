"""User shapes returned by the API (contracts/api.md, User object)."""

from datetime import datetime, timezone
from typing import Annotated

from pydantic import BaseModel, ConfigDict, PlainSerializer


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
