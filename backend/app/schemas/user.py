"""User shapes for the API (contracts/api.md, User object and endpoints 6, 8, 9; since 005
specs/005-roles-access/contracts/api.md: role, manager, `allowed` and endpoints 54 and 55)."""

from datetime import datetime, timezone
from typing import Annotated, Any

from email_validator import EmailNotValidError, validate_email
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PlainSerializer,
    field_validator,
    model_serializer,
)

from app.errors import INVALID_EMAIL_MESSAGE
from app.models.user import ROLES, normalize_email
from app.schemas.fields import saveable_text
from app.security import validate_password

FULL_NAME_MAX = 100
EMAIL_MAX = 254
FULL_NAME_MESSAGE = "Full name must be 1 to 100 characters."
ROLE_MESSAGE = "Choose a role."
NOT_EMPTY_MESSAGE = "This field cannot be empty."


def _to_api_time(value: datetime) -> str:
    """UTC, whole seconds, with a Z: "2026-12-21T09:00:00Z"."""
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


ApiDateTime = Annotated[datetime, PlainSerializer(_to_api_time, return_type=str)]


class ManagerChoice(BaseModel):
    """A Sales Manager as `manager` of a user and in the manager choice (54)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str


class UserOut(BaseModel):
    """The public user object. Never includes the password hash or token_version."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    role: str
    # null for every role except Sales Rep, and for a Sales Rep from before 005.
    manager: ManagerChoice | None
    is_active: bool
    created_at: ApiDateTime
    updated_at: ApiDateTime


class CreateAllowed(BaseModel):
    lead: bool
    account: bool
    contact: bool
    opportunity: bool


class UserAllowed(BaseModel):
    """What the logged-in user may do, made by permissions.allowed_for_user (005 FR-027)."""

    manage_users: bool
    create: CreateAllowed


class LoggedInUser(UserOut):
    """`user` of the login (2) and GET /api/me (3)."""

    allowed: UserAllowed
    # True only when the AI can be used (008 FR-035, D28). Else the key is not in the answer at all.
    ai: bool = False

    # No return type here: with one, the description of the API would lose the fields. Only `ai` is taken out;
    # "manager": null stays.
    @model_serializer(mode="wrap")
    def _without_a_false_ai(self, handler):
        values = handler(self)
        if not self.ai:
            values.pop("ai", None)
        return values


class RoleChoice(BaseModel):
    name: str
    needs_manager: bool


class UserFormChoices(BaseModel):
    """GET /api/users/form-choices (54): what the user form offers, so the form itself does not
    know which role has a manager."""

    roles: list[RoleChoice]
    managers: list[ManagerChoice]


class RightsRow(BaseModel):
    """One row of the table: `values` has one word for each role, in the order of `roles`."""

    record: str
    action: str
    values: list[str]


class TeamPerson(BaseModel):
    """A user in the team tree: no email."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    is_active: bool


class Team(BaseModel):
    manager: TeamPerson
    sales_reps: list[TeamPerson]


class AccessOverview(BaseModel):
    """GET /api/users/access-overview (55), the page "Who can do what" (005 US7): the rights from
    permissions.rights_overview and the team tree, every list in the order of the page."""

    roles: list[str]
    rights: list[RightsRow]
    teams: list[Team]
    no_manager: list[TeamPerson]
    ceos: list[TeamPerson]
    administrators: list[TeamPerson]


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


def _check_role(value: Any) -> str:
    """One of ROLES. Anything else, also a missing role, null, a value that is not text or an old
    user type -> "Choose a role." (005 FR-001, US1-10)."""
    if isinstance(value, str) and value in ROLES:
        return value
    raise ValueError(ROLE_MESSAGE)


class UserCreate(BaseModel):
    """POST /api/users. The "type it twice" check happens on the screen only.

    manager_id takes any value here: what is right depends on the role, so services/user_service
    checks it after the field rules (data-model.md "Rules when a user is saved", rule 3)."""

    full_name: str
    email: str
    password: str  # used exactly as sent, never trimmed
    # validate_default: a missing role also gets "Choose a role.".
    role: Any = Field(default=None, validate_default=True)
    manager_id: Any = None

    _full_name = field_validator("full_name")(_check_full_name)
    _email = field_validator("email")(_check_email)
    _password = field_validator("password")(validate_password)
    _role = field_validator("role")(_check_role)


class UserUpdate(BaseModel):
    """PATCH /api/users/{id}: any of the fields; only the ones sent are changed.

    A field that is sent must have a value: null is refused, except for manager_id, which is
    checked in services/user_service as in UserCreate.
    """

    full_name: str | None = None
    email: str | None = None
    role: Any = None
    manager_id: Any = None
    is_active: bool | None = None

    @field_validator("full_name", "email", "is_active", mode="before")
    @classmethod
    def _not_null(cls, value):
        # Only runs for fields that were sent (defaults are not validated).
        if value is None:
            raise ValueError(NOT_EMPTY_MESSAGE)
        return value

    _full_name = field_validator("full_name")(_check_full_name)
    _email = field_validator("email")(_check_email)
    _role = field_validator("role")(_check_role)


class SetPassword(BaseModel):
    """PUT /api/users/{id}/password. The "type it twice" check happens on the screen only."""

    new_password: str  # used exactly as sent, never trimmed

    _new_password = field_validator("new_password")(validate_password)
