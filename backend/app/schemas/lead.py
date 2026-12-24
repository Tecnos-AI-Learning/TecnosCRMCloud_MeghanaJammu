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

from pydantic import BaseModel, Field, field_validator

from app.schemas import fields
from app.schemas.choices import OwnerChoice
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
    owner: OwnerChoice
    created_at: ApiDateTime
    updated_at: ApiDateTime
    converted_at: ApiDateTime | None
    converted_by: OwnerChoice | None
    converted_account: LinkShown | LinkHidden | None
    converted_contact: LinkShown | LinkHidden | None
    converted_opportunity: LinkShown | LinkHidden | None
