"""Account shapes for the API (contracts/api.md Account object and endpoints 10-13).

The field rules come from app/schemas/fields.py (spec FR-022, data-model.md "Messages").
"""

from pydantic import BaseModel, StrictBool, field_validator

from app.schemas import fields
from app.schemas.choices import RecordOwner
from app.schemas.user import NOT_EMPTY_MESSAGE, ApiDateTime


class _AccountFields(BaseModel):
    """The editable Account fields and their rules. Every field accepts null or "" (stored
    as null), except name: null or empty -> "Account name is required."

    Validators only run for fields that were sent (defaults are not validated).
    """

    name: str | None = None
    industry: str | None = None
    phone: str | None = None
    website: str | None = None
    street: str | None = None
    city: str | None = None
    prefecture_state: str | None = None
    postal_code: str | None = None
    country: str | None = None
    description: str | None = None

    _name = field_validator("name")(fields.account_name)
    _industry = field_validator("industry")(fields.industry)
    _phone = field_validator("phone")(fields.phone)
    _website = field_validator("website")(fields.website)
    _street = field_validator("street")(fields.street)
    _city = field_validator("city")(fields.city)
    _prefecture_state = field_validator("prefecture_state")(fields.prefecture_state)
    _postal_code = field_validator("postal_code")(fields.postal_code)
    _country = field_validator("country")(fields.country)
    _description = field_validator("description")(fields.description)


class AccountCreate(_AccountFields):
    """POST /api/accounts. Only name is required; missing -> "This field is required."
    (001's message). Unknown fields, such as owner_id, are ignored: the owner is always
    the caller (FR-014, US6-1)."""

    name: str | None  # no default: required, but null reaches the rule above
    # 004 (T057, research.md §8): skip the duplicate check. A real JSON true / false only
    # ("yes", "true", 1 and null give 422). Never stored: create_account leaves it out.
    save_anyway: StrictBool = False


class AccountUpdate(_AccountFields):
    """PATCH /api/accounts/{id}: only the fields sent change. owner_id may be sent to
    change the owner; null is refused as in 001's user edit."""

    owner_id: int | None = None

    @field_validator("owner_id", mode="before")
    @classmethod
    def _owner_not_null(cls, value):
        if value is None:
            raise ValueError(NOT_EMPTY_MESSAGE)
        return value


class AccountAllowed(BaseModel):
    """What the user may do with this Account, made by permissions.allowed (005 FR-027)."""

    edit: bool
    delete: bool
    change_owner: bool
    log_activity: bool


class AccountOut(BaseModel):
    """The Account object, built by account_service.to_out. Times in UTC with a Z (001's format,
    research.md §10)."""

    id: int
    name: str
    industry: str | None
    phone: str | None
    website: str | None
    street: str | None
    city: str | None
    prefecture_state: str | None
    postal_code: str | None
    country: str | None
    description: str | None
    owner: RecordOwner
    allowed: AccountAllowed
    created_at: ApiDateTime
    updated_at: ApiDateTime
