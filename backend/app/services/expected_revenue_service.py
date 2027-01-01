"""The expected revenue by month (specs/007-expected-revenue: FR-006 to FR-013, FR-019; research.md §4
to §6). Worked out for each request, never stored.

1. require(read, opportunity) -> 403;
2. ONE query: visible_records(opportunity) FIRST, then only the deals that can count. The bars and both
   numbers come from these rows, so none of them can count a hidden deal;
3. the calculation, only with whole numbers: each deal is rounded before anything is added up.
"""

from datetime import date

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app import clock, permissions
from app.models.opportunity import FORECASTS, OPEN_STAGES, PROBABILITY, Opportunity
from app.models.user import User
from app.schemas.expected_revenue import ExpectedRevenue, RevenueBar, RevenueMonth

MONTHS = 6  # this month and the next five (FR-008)
BY_STAGE, COMMIT, NOT_COUNTED = FORECASTS


def get_expected_revenue(db: Session, user: User) -> ExpectedRevenue:
    permissions.require(user, "read", "opportunity")

    today = clock.today_jst()
    query = permissions.visible_records(
        user,
        "opportunity",
        select(
            Opportunity.stage,
            Opportunity.forecast,
            Opportunity.amount,
            Opportunity.expected_close_date,
            Opportunity.closed_date,
        ),
    ).where(
        or_(
            and_(Opportunity.stage.in_(OPEN_STAGES), Opportunity.forecast != NOT_COUNTED),
            and_(Opportunity.stage == "Won", Opportunity.closed_date >= today.replace(day=1)),
        )
    )
    return _calculate(db.execute(query), today)


def _calculate(rows, today: date) -> ExpectedRevenue:
    overdue = _empty_bar()
    months = [_empty_bar() for _ in range(MONTHS)]
    after_last_month = 0
    without_amount = 0

    for row in rows:
        # The database gives Decimal(18, 2): whole yen from here on.
        amount = None if row.amount is None else int(row.amount)
        if row.stage == "Won":
            # Closed in this month: a closed date is never in the future.
            months[0]["won"] += amount
            continue

        distance = _months_between(today, row.expected_close_date)
        if distance >= MONTHS:
            after_last_month += 1
        if amount is None:  # ¥0 is an amount
            without_amount += 1
            continue
        if distance >= MONTHS:
            continue

        bar = overdue if row.expected_close_date < today else months[distance]
        if row.forecast == COMMIT:
            bar["commit"] += amount
        else:
            bar["by_stage"] += _share(amount, PROBABILITY[row.stage])

    return ExpectedRevenue(
        overdue=RevenueBar(**overdue, total=sum(overdue.values())),
        months=[
            RevenueMonth(month=_month_name(today, distance), **bar, total=sum(bar.values()))
            for distance, bar in enumerate(months)
        ],
        after_last_month=after_last_month,
        without_amount=without_amount,
    )


def _empty_bar() -> dict[str, int]:
    return {"won": 0, "commit": 0, "by_stage": 0}


def _share(amount: int, probability: int) -> int:
    """amount x probability in whole yen, half a yen up (FR-007). Never round(): round(2.5) is 2."""
    return (amount * probability + 50) // 100


def _months_between(today: date, day: date) -> int:
    """0 = this month, 1 = the next one; below 0 for an earlier month."""
    return (day.year - today.year) * 12 + day.month - today.month


def _month_name(today: date, distance: int) -> str:
    """The month that is `distance` months after this one: "2027-01"."""
    years, month = divmod(today.month - 1 + distance, 12)
    return date(today.year + years, month + 1, 1).isoformat()[:7]
