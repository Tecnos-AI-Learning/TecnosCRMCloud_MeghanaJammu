"""Lead shapes for the API (specs/004-leads/contracts/api.md "Objects", request bodies 36 and
38; data-model.md leads.*, "Messages"; research.md §2, §3, §10). Phase 2 (T015); the bodies
of 40 and 41 in phase 3 (T031).

Two kinds of fields, as in 002 and 003:
- the text fields with 002 rules (first_name, last_name, job_title, email, phone,
  description, not_a_fit_note) are `str | None` with a normal validator, as
  schemas/contact.py: those rules cannot take a number, so Pydantic checks the type first and
  a wrong type is a 422, never a 500;
- company, source, stage and opened_stage are `Any` with a mode="before" validator from
  app/schemas/fields.py, as schemas/opportunity.py: each check accepts any JSON value and
  raises ValueError with the spec's message.

"Enter an email or a phone number." needs two fields (and on edit the saved values), so it is
checked in lead_service, not here (research.md §2). not_a_fit_reason is Any and checked in
the service after the state rules, as 003's lost reason.
"""

from typing import Any, Literal

from pydantic import BaseModel, Field, StrictBool, ValidationInfo, field_validator

from app.schemas import fields
from app.schemas.choices import AccountChoice, OwnerChoice, RecordOwner
from app.schemas.user import NOT_EMPTY_MESSAGE, ApiDateTime


def _before(field_name: str, check):
    """A mode="before" validator that runs `check` on the raw JSON value."""
    return field_validator(field_name, mode="before")(check)


class LeadCreate(BaseModel):
    """POST /api/leads (36). Required: last_name and company; a missing one gives the spec's
    message ("Last name is required." / "Company is required.") through validate_default.
    stage, owner_id and the converted_* fields are not fields here, so they are ignored: a
    new Lead is always New and owned by the caller (FR-001, FR-029, US6-1)."""

    first_name: str | None = None
    last_name: str | None = Field(default=None, validate_default=True)
    company: Any = Field(default=None, validate_default=True)
    job_title: str | None = None
    email: str | None = None
    phone: str | None = None
    source: Any = None
    description: str | None = None
    # Phase 5 (T057, research.md §8): skip the duplicate check. A real JSON true / false only
    # ("yes", "true", 1 and null give 422). Never stored: create_lead builds the row field by
    # field. Only on this create body, never on the edit or Convert bodies.
    save_anyway: StrictBool = False

    _first_name = field_validator("first_name")(fields.first_name)
    _last_name = field_validator("last_name")(fields.last_name)
    _company = _before("company", fields.company)
    _job_title = field_validator("job_title")(fields.job_title)
    _email = field_validator("email")(fields.email)
    _phone = field_validator("phone")(fields.phone)
    _source = _before("source", fields.lead_source)
    _description = field_validator("description")(fields.description)


class LeadUpdate(BaseModel):
    """PATCH /api/leads/{id} (38). opened_stage is required (missing -> "This field is
    required."): the stage the form showed (research.md §3). Every other field is optional:
    only the fields sent change ("not sent" is told apart from null with model_fields_set).
    last_name and company sent as null or empty get their "... is required." message; stage
    and owner_id cannot be null. not_a_fit_reason / not_a_fit_note are used only for a Not a
    fit Lead (service) and ignored otherwise."""

    opened_stage: Any
    first_name: str | None = None
    last_name: str | None = None
    company: Any = None
    job_title: str | None = None
    email: str | None = None
    phone: str | None = None
    source: Any = None
    description: str | None = None
    stage: Any = None
    owner_id: int | None = None
    not_a_fit_reason: Any = None
    not_a_fit_note: str | None = None

    _opened_stage = _before("opened_stage", fields.lead_any_stage)
    _first_name = field_validator("first_name")(fields.first_name)
    _last_name = field_validator("last_name")(fields.last_name)
    _company = _before("company", fields.company)
    _job_title = field_validator("job_title")(fields.job_title)
    _email = field_validator("email")(fields.email)
    _phone = field_validator("phone")(fields.phone)
    _source = _before("source", fields.lead_source)
    _description = field_validator("description")(fields.description)
    _stage = _before("stage", fields.lead_open_stage)
    _not_a_fit_note = field_validator("not_a_fit_note")(fields.lost_note)

    @field_validator("owner_id", mode="before")
    @classmethod
    def _owner_not_null(cls, value):
        if value is None:
            raise ValueError(NOT_EMPTY_MESSAGE)
        return value


class LeadNotAFit(BaseModel):
    """POST /api/leads/{id}/not-a-fit (40; phase 3, T031). not_a_fit_reason is Any and checked
    in the service, AFTER the state rules, so a Lead that is already Not a fit or converted
    gets its state message even without a reason (as 003's OpportunityLost; research.md §2).
    not_a_fit_note is `str | None` with the normal note check (trim, empty -> None, at most
    1,000): a number, true, a list or an object is a 422 from Pydantic, never a 500; its
    length is a simple field rule (contracts "Order of checks" step 2). Whether a note is
    needed ("Other") is checked in the service."""

    not_a_fit_reason: Any = None
    not_a_fit_note: str | None = None

    _not_a_fit_note = field_validator("not_a_fit_note")(fields.lost_note)


class LeadReopen(BaseModel):
    """POST /api/leads/{id}/reopen (41; phase 3, T031). stage must be an open stage (New,
    Contacted, Qualified); missing, null, Converted, Not a fit, unknown or not text -> 422 field
    `stage` "Choose an open stage." (validate_default, so "missing" reaches the check; FR-009,
    as 003's OpportunityReopen)."""

    stage: Any = Field(default=None, validate_default=True)

    _stage = _before("stage", fields.lead_open_stage)


# ---------------------------------------------------------------------------
# Convert (42-44; phase 4, T047)

ACCOUNT_CHOICE_REQUIRED_MESSAGE = "Choose an Account."
CONTACT_CHOICE_REQUIRED_MESSAGE = "Choose a Contact."
CONTACT_FROM_LIST_MESSAGE = "Choose a Contact from the list."
_CHOICES = ("new", "existing")


def _chosen_id(value: Any, message: str) -> int:
    """A record id from the list: a JSON whole number (true, "5", 5.0, null, a list or an object
    refused), with the given message. A number that cannot be an id, such as a too large one, is
    refused in the service exactly as an unknown id (005 FR-038): for an unknown Account that
    also refuses the chosen Contact (research.md §4)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(message)
    return value


class ConvertOpportunity(BaseModel):
    """The Opportunity part of the Convert body (44). Only sent when the box is ticked
    (`opportunity: null` = not ticked, nothing of it checked, FR-014). The same field rules
    and messages as 003's OpportunityCreate, so they are not written twice (research.md §4).
    The errors come back as opportunity.name, opportunity.expected_close_date and
    opportunity.amount (nested location, 001's handler)."""

    name: Any = Field(default=None, validate_default=True)
    expected_close_date: Any = Field(default=None, validate_default=True)
    amount: Any = None

    _name = _before("name", fields.opportunity_name)
    _expected_close_date = _before("expected_close_date", fields.expected_close_date)
    _amount = _before("amount", fields.amount)


class LeadConvert(BaseModel):
    """POST /api/leads/{id}/convert (44; contracts/api.md "44 convert"; data-model.md
    "Messages"; 2026-12-24, analyze A10).

    Every rule here is a field rule, so each error keeps its field name (a check on the whole
    model would only give "body"). The fields are declared in this order on purpose: a
    field's validator sees the fields above it in `info.data` (only those that passed).
    - account_choice: "new" or "existing", else "Choose an Account.";
    - account_id: used only with "existing"; then a missing or wrong id -> "Choose an Account
      from the list."; with "new" (or no valid choice) it is ignored completely, whatever its
      type;
    - contact_choice: "new" or "existing", else "Choose a Contact.";
    - contact_id: used only with "existing"; then, with a new Account, or a missing or wrong
      id -> "Choose a Contact from the list."; otherwise ignored completely;
    - opportunity: null / missing = no Opportunity; an object -> ConvertOpportunity.
    Whether the chosen Account and Contact exist and may be seen is checked in the service,
    under the lock (lead_convert.py)."""

    account_choice: Any = Field(default=None, validate_default=True)
    account_id: Any = Field(default=None, validate_default=True)
    contact_choice: Any = Field(default=None, validate_default=True)
    contact_id: Any = Field(default=None, validate_default=True)
    opportunity: ConvertOpportunity | None = None

    @field_validator("account_choice", mode="before")
    @classmethod
    def _account_choice(cls, value):
        if isinstance(value, str) and value in _CHOICES:
            return value
        raise ValueError(ACCOUNT_CHOICE_REQUIRED_MESSAGE)

    @field_validator("account_id", mode="before")
    @classmethod
    def _account_id(cls, value, info: ValidationInfo):
        if info.data.get("account_choice") != "existing":
            return None  # ignored with "new"
        return _chosen_id(value, fields.ACCOUNT_CHOICE_MESSAGE)

    @field_validator("contact_choice", mode="before")
    @classmethod
    def _contact_choice(cls, value):
        if isinstance(value, str) and value in _CHOICES:
            return value
        raise ValueError(CONTACT_CHOICE_REQUIRED_MESSAGE)

    @field_validator("contact_id", mode="before")
    @classmethod
    def _contact_id(cls, value, info: ValidationInfo):
        if info.data.get("contact_choice") != "existing":
            return None  # ignored with "new"
        account_choice = info.data.get("account_choice")
        if account_choice is None:
            return None  # the Account choice has its own error already
        if account_choice != "existing":
            raise ValueError(CONTACT_FROM_LIST_MESSAGE)  # an existing Contact, a new Account
        return _chosen_id(value, CONTACT_FROM_LIST_MESSAGE)


class AccountMatch(BaseModel):
    """A visible Account whose name matches (42; later possible_duplicate on 11)."""

    id: int
    name: str
    city: str | None
    owner: OwnerChoice


class ContactMatch(BaseModel):
    """A visible Contact (43 email_elsewhere; later possible_duplicate on 16). `account` only
    when the user may see that Account, else null (FR-013, FR-027)."""

    id: int
    first_name: str | None
    last_name: str
    email: str | None
    account: AccountChoice | None


class LeadMatch(BaseModel):
    """A visible open Lead that matches (possible_duplicate on 36; phase 5, T058)."""

    id: int
    first_name: str | None
    last_name: str
    company: str
    email: str | None


class ContactOfAccount(BaseModel):
    """One Contact of the chosen Account (43 `contacts`), with is_match instead of account."""

    id: int
    first_name: str | None
    last_name: str
    email: str | None
    is_match: bool


class ContactPart(BaseModel):
    """GET /api/leads/{id}/convert/contacts (43)."""

    contacts: list[ContactOfAccount]
    email_elsewhere: list[ContactMatch]


class LeadSummary(BaseModel):
    """One row of the Leads list (35)."""

    id: int
    first_name: str | None
    last_name: str
    company: str
    stage: str
    email: str | None
    phone: str | None
    owner: OwnerChoice
    not_a_fit_reason: str | None
    created_at: ApiDateTime
    converted_at: ApiDateTime | None


class LinkShown(BaseModel):
    """A linked record the user may see: its name as a link (FR-022)."""

    available: Literal[True] = True
    id: int
    name: str


class LinkHidden(BaseModel):
    """A linked record that exists but the user may not see: exactly {"available": false},
    with no id and no name key (research.md §10)."""

    available: Literal[False] = False


class LeadAllowed(BaseModel):
    """What the user may do with this Lead, made by permissions.allowed (005 FR-027): only rights,
    so also true for a Lead that is already converted."""

    edit: bool
    delete: bool
    change_owner: bool
    convert: bool


class LeadOut(BaseModel):
    """The Lead object (36, 37, 38, 40, 41; later 44). Each converted_* is null ("—"),
    LinkHidden ("Not available") or LinkShown (a link). For a Lead that is not converted,
    converted_at, converted_by and the three links are null (contracts/api.md "Objects")."""

    id: int
    first_name: str | None
    last_name: str
    company: str
    job_title: str | None
    email: str | None
    phone: str | None
    source: str | None
    description: str | None
    stage: str
    is_open: bool
    not_a_fit_reason: str | None
    not_a_fit_note: str | None
    owner: RecordOwner
    allowed: LeadAllowed
    created_at: ApiDateTime
    updated_at: ApiDateTime
    converted_at: ApiDateTime | None
    converted_by: OwnerChoice | None
    converted_account: LinkShown | LinkHidden | None
    converted_contact: LinkShown | LinkHidden | None
    converted_opportunity: LinkShown | LinkHidden | None


class ConvertData(BaseModel):
    """GET /api/leads/{id}/convert (42): the Lead, the visible Accounts whose name matches its
    company, every visible Account (for "Use existing"), and whether a same-name Account
    exists that the user may not see (yes / no only, FR-028)."""

    lead: LeadOut
    account_matches: list[AccountMatch]
    accounts: list[AccountChoice]
    hidden_account: bool
