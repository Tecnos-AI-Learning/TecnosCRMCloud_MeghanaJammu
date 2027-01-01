"""Opportunity shapes for the API (specs/003-opportunities/contracts/api.md "Objects" and
"Board", request bodies 24, 27, 29, 31 and 32; research.md §2, §4, §8, §12; data-model.md
"Messages"). Mark as Won (30) has no body.

Fields whose spec message must replace Pydantic's own text (name, account_id, stage,
opened_stage, forecast, amount, expected_close_date) are declared with type Any and checked by a
mode="before" validator from app/schemas/fields.py, which accepts any JSON value and raises
ValueError with the spec's message. description and lost_note stay `str | None` with a
normal validator, as 002's text fields (Pydantic checks their type first).

currency_code and lost_reason are Any and checked in the service (research.md §2): their
errors depend on the record or must land on another field (currency -> `amount`).
"""

from datetime import date
from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.models.opportunity import DEFAULT_FORECAST
from app.schemas import fields
from app.schemas.choices import AccountChoice, OwnerChoice, RecordOwner
from app.schemas.user import NOT_EMPTY_MESSAGE, ApiDateTime


def _before(field_name: str, check):
    """A mode="before" validator that runs `check` on the raw JSON value."""
    return field_validator(field_name, mode="before")(check)


class OpportunityCreate(BaseModel):
    """POST /api/opportunities (24). Required: name, account_id, expected_close_date (missing
    gives the spec's message, through validate_default). stage missing -> New. forecast missing ->
    "By stage" (007 FR-001). owner_id and closed_date are not fields here, so they are ignored
    (FR-013, FR-028)."""

    name: Any = Field(default=None, validate_default=True)
    account_id: Any = Field(default=None, validate_default=True)
    stage: Any = "New"
    forecast: Any = DEFAULT_FORECAST
    amount: Any = None
    currency_code: Any = None  # checked in the service, only when sent
    expected_close_date: Any = Field(default=None, validate_default=True)
    description: str | None = None

    _name = _before("name", fields.opportunity_name)
    _account_id = _before("account_id", fields.account_id)
    _stage = _before("stage", fields.open_stage)
    _forecast = _before("forecast", fields.forecast)
    _amount = _before("amount", fields.amount)
    _expected_close_date = _before("expected_close_date", fields.expected_close_date)
    _description = field_validator("description")(fields.description)


class OpportunityUpdate(BaseModel):
    """PATCH /api/opportunities/{id} (27). opened_stage is required (missing -> "This field
    is required."). Every other field is optional: only the fields sent change ("not sent"
    is told apart from null with model_fields_set). name, account_id, stage,
    forecast, expected_close_date and owner_id cannot be null (their checks refuse null).
    lost_reason / lost_note are used only for a Lost Opportunity (service). A valid forecast is
    ignored for a closed one (service, 007 D21)."""

    opened_stage: Any
    name: Any = None
    account_id: Any = None
    stage: Any = None
    forecast: Any = None
    amount: Any = None
    currency_code: Any = None
    expected_close_date: Any = None
    description: str | None = None
    owner_id: int | None = None
    lost_reason: Any = None
    lost_note: str | None = None

    _opened_stage = _before("opened_stage", fields.any_stage)
    _name = _before("name", fields.opportunity_name)
    _account_id = _before("account_id", fields.account_id)
    _stage = _before("stage", fields.open_stage)
    _forecast = _before("forecast", fields.forecast)
    _amount = _before("amount", fields.amount)
    _expected_close_date = _before("expected_close_date", fields.expected_close_date)
    _description = field_validator("description")(fields.description)
    _lost_note = field_validator("lost_note")(fields.lost_note)

    @field_validator("owner_id", mode="before")
    @classmethod
    def _owner_not_null(cls, value):
        if value is None:
            raise ValueError(NOT_EMPTY_MESSAGE)
        return value


class OpportunityLost(BaseModel):
    """POST /api/opportunities/{id}/lost (31). lost_reason is Any and checked in the service,
    AFTER the state rules, so an already closed Opportunity gets the state message, not
    "Choose a lost reason." (research.md §2). lost_note is `str | None` with the normal note
    check (trim, empty -> None, at most 1,000): its length is a simple field rule (step 2).
    A closed_date in the body is not a field here, so it is ignored (FR-013)."""

    lost_reason: Any = None
    lost_note: str | None = None

    _lost_note = field_validator("lost_note")(fields.lost_note)


class OpportunityReopen(BaseModel):
    """POST /api/opportunities/{id}/reopen (32). stage must be an open stage; missing, null,
    Won, Lost or unknown -> "Choose an open stage." (validate_default, so "missing" reaches
    the check; FR-008, US3-7). A closed_date in the body is ignored (FR-013)."""

    stage: Any = Field(default=None, validate_default=True)

    _stage = _before("stage", fields.open_stage)


class OpportunityMove(BaseModel):
    """POST /api/opportunities/{id}/move (29). stage must be an open stage; missing, null,
    Won, Lost or unknown -> "Choose an open stage." (FR-008). The stage the board showed is
    not sent: between open stages only open / closed is checked (research.md §7)."""

    stage: Any = Field(default=None, validate_default=True)

    _stage = _before("stage", fields.open_stage)


class OpportunityAllowed(BaseModel):
    """What the user may do with this Opportunity, made by permissions.allowed (005 FR-027). Also on
    the board cards, because they can be dragged."""

    edit: bool
    delete: bool
    change_owner: bool
    log_activity: bool


class OpportunitySummary(BaseModel):
    """One row of the list (23) and one board card (25).

    account is null only when the user may not see the Account. amount is a whole JSON
    number or null. probability, is_closed and is_overdue are worked out by the service
    (data-model.md "Derived values")."""

    id: int
    name: str
    account: AccountChoice | None
    stage: str
    probability: int
    is_closed: bool
    amount: int | None
    expected_close_date: date
    closed_date: date | None
    is_overdue: bool
    owner: OwnerChoice
    allowed: OpportunityAllowed


class OpportunityOut(OpportunitySummary):
    """The Opportunity object (24, 26, 27, 29-32). Times in UTC with a Z, as AccountOut. Unlike a
    list row or a card, it says whether the owner is active (005 FR-024), and it has the Forecast
    (007 FR-021)."""

    owner: RecordOwner
    forecast: str
    currency_code: str
    lost_reason: str | None
    lost_note: str | None
    description: str | None
    created_at: ApiDateTime
    updated_at: ApiDateTime


class BoardColumn(BaseModel):
    """One column of the board (25): a stage, its probability, and its cards. count and total
    are worked out from exactly these cards (empty amounts count as 0; SC-004)."""

    stage: str
    probability: int
    is_closed: bool
    count: int
    total: int
    cards: list[OpportunitySummary]


class Board(BaseModel):
    """GET /api/opportunities/board (25): the view asked for and always six columns, in stage
    order (contracts/api.md "Board")."""

    view: str
    columns: list[BoardColumn]
