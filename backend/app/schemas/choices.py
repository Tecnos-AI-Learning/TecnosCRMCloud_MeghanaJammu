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
