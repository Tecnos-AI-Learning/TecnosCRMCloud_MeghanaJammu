"""Contact shapes for the API (contracts/api.md Contact object and endpoints 15-18).

The field rules come from app/schemas/fields.py (spec FR-022, data-model.md "Messages").
"""

from pydantic import BaseModel, StrictBool, field_validator

from app.schemas import fields
from app.schemas.choices import AccountChoice, RecordOwner
from app.schemas.user import NOT_EMPTY_MESSAGE, ApiDateTime


class _ContactFields(BaseModel):
    """The editable Contact fields and their rules. Every field accepts null or "" (stored
    as null), except last_name: null or empty -> "Last name is required."
    account_id: null means "no Account".

    Validators only run for fields that were sent (defaults are not validated).
    """

    first_name: str | None = None
    last_name: str | None = None
    email: str | None = None
    phone: str | None = None
    job_title: str | None = None
    account_id: int | None = None

    _first_name = field_validator("first_name")(fields.first_name)
    _last_name = field_validator("last_name")(fields.last_name)
    _email = field_validator("email")(fields.email)
    _phone = field_validator("phone")(fields.phone)
    _job_title = field_validator("job_title")(fields.job_title)


class ContactCreate(_ContactFields):
    """POST /api/contacts. Only last_name is required; missing -> "This field is required."
    (001's message). Unknown fields, such as owner_id, are ignored: the owner is always
    the caller (FR-014, US6-1)."""

    last_name: str | None  # no default: required, but null reaches the rule above
    # 004 (T057, research.md §8): skip the duplicate check. A real JSON true / false only
    # ("yes", "true", 1 and null give 422). Never stored: create_contact leaves it out.
    save_anyway: StrictBool = False


class ContactUpdate(_ContactFields):
    """PATCH /api/contacts/{id}: only the fields sent change. account_id: null removes the
    Account. owner_id may be sent to change the owner; null is refused as in 001."""

    owner_id: int | None = None

    @field_validator("owner_id", mode="before")
    @classmethod
    def _owner_not_null(cls, value):
        if value is None:
            raise ValueError(NOT_EMPTY_MESSAGE)
        return value


class ContactAllowed(BaseModel):
    """What the user may do with this Contact, made by permissions.allowed (005 FR-027)."""

    edit: bool
    delete: bool
    change_owner: bool


class ContactOut(BaseModel):
    """The Contact object. `account` is built by contact_service from what
    permissions.visible_records(user, "account", ...) returns: null when the Contact has no
    Account or the user may not see it (research.md §1). `account_hidden` tells the two apart:
    true only when there is an Account the user may not see (005 FR-017 no. 6, FR-018); it never
    says which one. Only here, never in the matches (lead.py ContactMatch, ContactOfAccount).
    Times as in AccountOut."""

    id: int
    first_name: str | None
    last_name: str
    email: str | None
    phone: str | None
    job_title: str | None
    account: AccountChoice | None
    account_hidden: bool
    owner: RecordOwner
    allowed: ContactAllowed
    created_at: ApiDateTime
    updated_at: ApiDateTime
