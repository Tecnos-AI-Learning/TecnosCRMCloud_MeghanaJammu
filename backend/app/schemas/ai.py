"""Shapes for the AI (specs/008-ai-assistant/contracts/api.md, endpoints 58 and 59; data-model.md §3 to §5).

- The request: every field is Any with our own check, as in schemas/activity.py, so any JSON value gives our
  message and never a server error.
- The answer of the AI: each of these models is also the JSON schema that the service gets. So it has no
  docstring (it would be sent as a description) and never data of a customer. A ValueError in them has no text:
  only a short code is ever written down (research.md §11).
- The answers of 58 and 59. ai_service turns them into JSON itself, so an error in it is guarded too.
"""

from datetime import date
from typing import Annotated, Any

from pydantic import AfterValidator, BaseModel, Field, ValidationInfo, field_validator, model_validator

from app.schemas import fields
from app.schemas.activity import RecordChoice, one_record
from app.schemas.fields import saveable_text
from app.services.ai_data import LANGUAGES

LANGUAGE_MESSAGE = "Choose English or Japanese."
PART_MAX = 4000

NOTE_MAX = 2000
NOTE_REQUIRED_MESSAGE = "Rough note is required."
# A whole sentence, not length_message: "Rough note" is no field that is saved (research.md §18).
NOTE_LENGTH_MESSAGE = "Rough note must be at most 2,000 characters."


# ---------------------------------------------------------------------------
# 58: the request


class VisitSummaryRequest(BaseModel):
    """`record` is not sent; it is worked out from the two ids, which are declared above it on purpose, so an
    error lands on the field `record` (as in ActivityCreate)."""

    account_id: Any = None
    opportunity_id: Any = None
    record: Any = Field(default=None, validate_default=True)
    language: Any = Field(default=None, validate_default=True)

    @field_validator("record", mode="before")
    @classmethod
    def _record(cls, value, info: ValidationInfo) -> RecordChoice:
        return one_record(info.data.get("account_id"), info.data.get("opportunity_id"))

    @field_validator("language", mode="before")
    @classmethod
    def _language(cls, value) -> str:
        if not isinstance(value, str) or value not in LANGUAGES:
            raise ValueError(LANGUAGE_MESSAGE)
        return value


# ---------------------------------------------------------------------------
# The answer of the AI for a summary


def _part(value: str) -> str:
    """One part of the summary: 1 to 4,000 characters that can be turned into bytes."""
    value = saveable_text(value.strip())
    if not 1 <= len(value) <= PART_MAX:
        raise ValueError
    return value


Part = Annotated[str, AfterValidator(_part)]


class VisitSummaryParts(BaseModel):
    situation: Part
    last_events: Part
    suggestions: Part


# Without a visible Activity the app writes "What happened last" (FR-003): the AI is not asked for it, and it is
# not looked at when it comes.
class VisitSummaryNoActivityParts(BaseModel):
    situation: Part
    suggestions: Part


# ---------------------------------------------------------------------------
# 58: the answer


class OpenNextAction(BaseModel):
    """One line of "Open next actions": made by the app from what a user typed (FR-046)."""

    next_action: str
    due_date: date | None
    late: bool
    opportunity: str | None  # its name, only on the summary of an Account


class VisitSummary(BaseModel):
    """`last_events` is null without a visible Activity: the page then writes its own sentence (FR-003)."""

    language: str
    situation: str
    last_events: str | None
    open_next_actions: list[OpenNextAction]
    suggestions: str
    left_out: bool


# ---------------------------------------------------------------------------
# 59: the request


class RoughNoteRequest(BaseModel):
    """`record` as in VisitSummaryRequest."""

    account_id: Any = None
    opportunity_id: Any = None
    record: Any = Field(default=None, validate_default=True)
    note: Any = Field(default=None, validate_default=True)

    @field_validator("record", mode="before")
    @classmethod
    def _record(cls, value, info: ValidationInfo) -> RecordChoice:
        return one_record(info.data.get("account_id"), info.data.get("opportunity_id"))

    @field_validator("note", mode="before")
    @classmethod
    def _note(cls, value) -> str:
        """Without spaces at both ends, 1 to 2,000 characters (data-model.md §5)."""
        if not isinstance(value, str):
            raise ValueError(NOTE_REQUIRED_MESSAGE)
        value = saveable_text(value.strip())
        if not value:
            raise ValueError(NOTE_REQUIRED_MESSAGE)
        if len(value) > NOTE_MAX:
            raise ValueError(NOTE_LENGTH_MESSAGE)
        return value


# ---------------------------------------------------------------------------
# The answer of the AI for a rough note, and the answer of 59


def _checked(name: str, check):
    """A validator for one value of the AI: the value as a text, or None when it cannot be used. `check` is the
    function for a typed value. Only a text gets to it: fields.next_action raises no ValueError for a number or a
    list, and one wrong value must never spoil the others (data-model.md §4)."""

    def value_or_none(value: Any) -> str | None:
        if not isinstance(value, str):
            return None
        try:
            value = check(value)
        except ValueError:
            return None
        return value.isoformat() if isinstance(value, date) else value

    return field_validator(name, mode="before")(value_or_none)


# The schema for the AI says "text or null" for each value, all of them required and nothing else. The rules with two
# values are in the browser, which knows what is typed (contracts/functions.md, section A).
class RoughNoteValues(BaseModel):
    type: str | None
    activity_date: str | None
    text: str | None
    next_action: str | None
    due_date: str | None

    _type = _checked("type", fields.activity_type)
    _activity_date = _checked("activity_date", fields.activity_date)
    _text = _checked("text", fields.activity_text)
    _next_action = _checked("next_action", fields.next_action)
    _due_date = _checked("due_date", fields.due_date)

    @model_validator(mode="before")
    @classmethod
    def _missing_is_null(cls, values: Any) -> Any:
        """A key that is not there counts as null. An answer that is no JSON object stays an error."""
        return {**dict.fromkeys(cls.model_fields), **values} if isinstance(values, dict) else values
