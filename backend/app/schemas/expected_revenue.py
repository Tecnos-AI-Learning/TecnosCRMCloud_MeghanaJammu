"""The answer of endpoint 60 (specs/007-expected-revenue/contracts/api.md "New endpoint"). All amounts
are whole yen. Everything is always there, also when it is 0; the screen decides what it hides."""

from pydantic import BaseModel


class RevenueBar(BaseModel):
    """One bar with its three parts. total is always their sum (FR-007)."""

    won: int
    commit: int
    by_stage: int
    total: int


class RevenueMonth(RevenueBar):
    month: str  # "2027-01"


class ExpectedRevenue(BaseModel):
    """months: always six, this month first. The two numbers count open Opportunities without "Not
    counted"; one deal can be in both (D18)."""

    overdue: RevenueBar
    months: list[RevenueMonth]
    after_last_month: int
    without_amount: int
