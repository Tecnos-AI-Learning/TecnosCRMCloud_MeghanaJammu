"""The answers of My Day and the quiet panel (specs/009-activities/contracts/api.md "Objects", endpoints 51
and 52).

`account` is the Account of an Opportunity; null = the user may not see it ("Account not available").
For a follow-up on an Account it is always null, and the screen shows nothing for it."""

from datetime import date

from pydantic import BaseModel

from app.schemas.activity import ActivityAllowed
from app.schemas.choices import AccountChoice


class FollowUpRecord(BaseModel):
    """The Account or Opportunity the follow-up belongs to."""

    type: str  # "account" or "opportunity"
    id: int
    name: str


class FollowUp(BaseModel):
    """id is the Activity. allowed.edit is Done and Not done (E8)."""

    id: int
    next_action: str
    due_date: date
    is_late: bool
    is_done: bool
    record: FollowUpRecord
    account: AccountChoice | None
    allowed: ActivityAllowed


class OverdueDeal(BaseModel):
    id: int
    name: str
    expected_close_date: date
    account: AccountChoice | None


class QuietDealOut(BaseModel):
    id: int
    name: str
    quiet_days: int
    account: AccountChoice | None


class MyDay(BaseModel):
    follow_ups: list[FollowUp]
    overdue_deals: list[OverdueDeal]
    quiet_deals: list[QuietDealOut]


class PanelDeal(BaseModel):
    """A quiet deal in the panel (52): without the Account (FR-029)."""

    id: int
    name: str
    quiet_days: int
