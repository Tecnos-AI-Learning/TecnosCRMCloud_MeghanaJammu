"""Activity shapes for the API (specs/009-activities/contracts/api.md "Objects", request body 47;
data-model.md "Messages"; research.md §4, §5).

type, activity_date, text and due_date are Any with a mode="before" validator from
app/schemas/fields.py, as schemas/opportunity.py: each check accepts any JSON value and raises
ValueError with the spec's message. next_action is `str | None` with a normal validator, as
lost_note. The rules with two fields (next action and due date) are in activity_service.
"""

from datetime import date
from typing import Any, NamedTuple

from pydantic import BaseModel, Field, ValidationInfo, field_validator

from app.schemas import fields
from app.schemas.choices import OwnerChoice, RecordOwner
from app.schemas.user import ApiDateTime

RECORD_MESSAGE = "Choose one Account or one Opportunity."


class RecordChoice(NamedTuple):
    """The one record an Activity is asked for or logged on."""

    kind: str  # "account" or "opportunity"
    id: int


def one_record(account_id: Any, opportunity_id: Any) -> RecordChoice:
    """Exactly one of the two ids (FR-001); null counts as not sent. Both, none, or an id that is
    not a JSON whole number (true, "5", 5.0, a list, an object) -> ValueError. Any whole number
    is accepted here: one that is no existing id is a 404 in the service (contracts "Errors")."""
    given = [
        RecordChoice(kind, value)
        for kind, value in (("account", account_id), ("opportunity", opportunity_id))
        if value is not None
    ]
    if len(given) != 1 or isinstance(given[0].id, bool) or not isinstance(given[0].id, int):
        raise ValueError(RECORD_MESSAGE)
    return given[0]


def _before(field_name: str, check):
    """A mode="before" validator that runs `check` on the raw JSON value."""
    return field_validator(field_name, mode="before")(check)


class ActivityCreate(BaseModel):
    """POST /api/activities (47). type, activity_date, text and exactly one id are required; a
    missing one gives the spec's message (validate_default). owner_id and is_done are not fields
    here, so they are ignored: the owner is always the caller, and a new Activity is not done
    (FR-007, US4-1).

    `record` is not sent by the client (a value sent is ignored). It is worked out from the two
    ids, which are declared above it on purpose, so an error lands on the field `record`."""

    account_id: Any = None
    opportunity_id: Any = None
    record: Any = Field(default=None, validate_default=True)
    type: Any = Field(default=None, validate_default=True)
    activity_date: Any = Field(default=None, validate_default=True)
    text: Any = Field(default=None, validate_default=True)
    next_action: str | None = None
    due_date: Any = None

    _type = _before("type", fields.activity_type)
    _activity_date = _before("activity_date", fields.activity_date)
    _text = _before("text", fields.activity_text)
    _next_action = field_validator("next_action")(fields.next_action)
    _due_date = _before("due_date", fields.due_date)

    @field_validator("record", mode="before")
    @classmethod
    def _record(cls, value, info: ValidationInfo) -> RecordChoice:
        return one_record(info.data.get("account_id"), info.data.get("opportunity_id"))


class ActivityRecord(BaseModel):
    """The one Account or Opportunity an Activity belongs to."""

    type: str  # "account" or "opportunity"
    id: int
    name: str
    owner: RecordOwner


class ActivityAllowed(BaseModel):
    """What the user may do with this Activity, made by permissions.allowed from the rights of its
    record (005 FR-027). edit is Done and Not done."""

    edit: bool
    delete: bool


class ActivityValues(BaseModel):
    """The Activity itself, the same for every user. logged_by is its owner."""

    id: int
    type: str
    activity_date: date
    text: str
    next_action: str | None
    due_date: date | None
    is_done: bool
    logged_by: OwnerChoice
    record: ActivityRecord
    created_at: ApiDateTime
    updated_at: ApiDateTime


class ActivityOut(ActivityValues):
    """The Activity object (46, 47, 49, 50; later 53), as one user gets it."""

    allowed: ActivityAllowed


class RecordActivities(BaseModel):
    """GET /api/activities (46): the record with its owner, also without Activities, and every
    Activity the user may see, newest first."""

    record: ActivityRecord
    activities: list[ActivityOut]


class RecentActivities(BaseModel):
    """GET /api/activities/recent (57, 013): a part of all Activities the user may see, newest first.
    Without `allowed`: the page has no buttons (013 research.md §6). `next` is the place where the next
    part starts, or null when nothing follows. `total` is the number of all visible Activities that match the
    filters, and null in a next part, which does not count again (013 FR-013, FR-014; D17, D18)."""

    activities: list[ActivityValues]
    next: str | None
    total: int | None
