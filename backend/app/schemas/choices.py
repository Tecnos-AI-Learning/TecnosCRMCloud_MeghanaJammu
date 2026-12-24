"""Small objects for drop-downs (contracts/api.md "Objects", endpoints 20 and 21).

OwnerChoice is also the `owner` object inside Account and Contact responses, and
AccountChoice is a Contact's `account` object. No email or other user data.
"""

from pydantic import BaseModel, ConfigDict


class OwnerChoice(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str


class AccountChoice(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class StageChoice(BaseModel):
    """One stage of GET /api/choices/stages (003 contracts/api.md endpoint 33)."""

    name: str
    probability: int
    is_closed: bool


class LeadStageChoice(BaseModel):
    """One Lead stage of GET /api/choices/lead-lists (004 contracts/api.md endpoint 45)."""

    name: str
    is_open: bool


class LeadLists(BaseModel):
    """GET /api/choices/lead-lists (004 endpoint 45): the three fixed Lead lists in the
    spec's order, in one answer (004 research.md §2)."""

    stages: list[LeadStageChoice]
    sources: list[str]
    not_a_fit_reasons: list[str]
