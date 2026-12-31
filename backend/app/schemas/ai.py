"""Shapes for the AI (specs/008-ai-assistant/contracts/api.md, endpoint 58; data-model.md §3).

- The request: every field is Any with our own check, as in schemas/activity.py, so any JSON value gives our
  message and never a server error.
- The answer of the AI: each of these models is also the JSON schema that the service gets. So it has no
  docstring (it would be sent as a description) and never data of a customer. A ValueError in them has no text:
  only a short code is ever written down (research.md §11).
- The answer of 58. ai_service turns it into JSON itself, so an error in it is guarded too.
"""

from datetime import date
from typing import Annotated, Any

from pydantic import AfterValidator, BaseModel, Field, ValidationInfo, field_validator

from app.schemas.activity import RECORD_MESSAGE, RecordChoice, one_record
from app.schemas.fields import saveable_text
from app.services.ai_data import LANGUAGES

LANGUAGE_MESSAGE = "Choose English or Japanese."
PART_MAX = 4000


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
        record = one_record(info.data.get("account_id"), info.data.get("opportunity_id"))
        if record.kind == "account":  # phase 2 of 008 allows it
            raise ValueError(RECORD_MESSAGE)
        return record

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
