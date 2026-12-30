"""SC-005 (specs/013-activities-page; tasks.md T005, research.md §7): with 500 Accounts, 1,000 Opportunities and
5,000 Activities, the first 50, the next 50 and a new filter of the Activities page (57) each answer in under
2 seconds: for a Sales Manager who sees 2,000 of them (the longest rule) and for a CEO who sees all. Run with
`-s` to see the times. The first request of a choice also counts all its visible Activities (D17).

Every time comes from the `clock` fixture ("today" is 2026-12-21), never from the PC's real date.
"""

import time
from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import func, or_, select

from app.models import (
    ROLE_CEO,
    ROLE_SALES_MANAGER,
    ROLE_SALES_REP,
    Account,
    Activity,
    Opportunity,
)

LIMIT_SECONDS = 2.0
NOW = datetime(2026, 12, 21, 0, 0, 0, tzinfo=timezone.utc)


@pytest.fixture
def sc005(db, make_user, bulk_insert, clock):
    """Save the data; return {"Sales Manager": user, "CEO": user}.

    Record number n belongs to the team of the Sales Manager (four owners, the manager is one of them) when
    n % 5 is 0 or 1. The Activities go over the records in the same order: 2,000 on Accounts and 3,000 on
    Opportunities, so 800 + 1,200 = 2,000 are on records of the team."""
    mari = make_user(role=ROLE_SALES_MANAGER)
    team = [mari] + [make_user(role=ROLE_SALES_REP, manager=mari) for _ in range(3)]
    jun = make_user(role=ROLE_SALES_MANAGER)
    others = [jun] + [make_user(role=ROLE_SALES_REP, manager=jun) for _ in range(3)]
    everyone = team + others

    def _owner(n):
        return (team if n % 5 < 2 else others)[n // 5 % 4].id

    bulk_insert(Account, [{"name": f"Company {n:04d}", "owner_id": _owner(n)} for n in range(500)])
    accounts = list(db.scalars(select(Account.id).order_by(Account.id)))
    bulk_insert(Opportunity, [
        {
            "name": f"Deal {n:04d}",
            "account_id": accounts[n % 500],
            "owner_id": _owner(n),
            "stage": "New",
            "amount": 1000,
            "currency_code": "JPY",
            "expected_close_date": date(2027, 1, 20),
        }
        for n in range(1000)
    ])
    deals = list(db.scalars(select(Opportunity.id).order_by(Opportunity.id)))

    def _activity(n):
        logged = NOW - timedelta(minutes=n * 7 % 5000)
        return {
            "type": ("Call", "Visit", "Email", "Note")[n % 4],
            "activity_date": logged.date(),
            "text": f"Activity {n:04d}. " + "Spoke about the plan. " * 10,
            "next_action": "Send the offer" if n % 3 == 0 else None,
            "due_date": date(2027, 1, 10) if n % 3 == 0 else None,
            "is_done": False,
            "owner_id": everyone[n % 8].id,
            "account_id": accounts[n % 500] if n < 2000 else None,
            "opportunity_id": None if n < 2000 else deals[n % 1000],
            "created_at": logged,
            "updated_at": logged,
        }

    bulk_insert(Activity, [_activity(n) for n in range(5000)])

    for model, count in ((Account, 500), (Opportunity, 1000), (Activity, 5000)):
        assert db.scalar(select(func.count()).select_from(model)) == count
    team_ids = [user.id for user in team]
    of_the_team = (
        select(func.count())
        .select_from(Activity)
        .outerjoin(Account, Activity.account_id == Account.id)
        .outerjoin(Opportunity, Activity.opportunity_id == Opportunity.id)
        .where(or_(Account.owner_id.in_(team_ids), Opportunity.owner_id.in_(team_ids)))
    )
    assert db.scalar(of_the_team) == 2000
    return {"Sales Manager": mari, "CEO": make_user(role=ROLE_CEO)}


@pytest.mark.parametrize("viewer", ["Sales Manager", "CEO"])
def test_sc005_every_step_is_fast(client, auth_header, sc005, viewer):
    headers = auth_header(sc005[viewer])

    def _timed(step, **params):
        start = time.perf_counter()
        response = client.get("/api/activities/recent", params=params, headers=headers)
        seconds = time.perf_counter() - start
        assert response.status_code == 200, response.text
        answer = response.json()
        print(f"\nSC-005 timing: 57 as {viewer}, {step} {seconds:.3f} s")
        assert seconds < LIMIT_SECONDS, f"57 as {viewer}, {step} took {seconds:.3f} s"
        return answer

    first = _timed("the first 50 with the total")
    second = _timed("the next 50", after=first["next"])
    visits = _timed("a new filter with its total: Visit", type="Visit")
    mine = _timed("a new filter with its total: Logged by me", view="mine")

    for answer in (first, second, visits):
        assert len(answer["activities"]) == 50 and answer["next"] is not None
    assert not {row["id"] for row in first["activities"]} & {row["id"] for row in second["activities"]}
    assert {row["type"] for row in visits["activities"]} == {"Visit"}
    assert len(mine["activities"]) == (50 if viewer == "Sales Manager" else 0)
    # By hand from `sc005`: every 4th is a Visit. The Sales Manager logged every 8th, and 2 of 5 of these are on
    # records of the team.
    totals = (2000, None, 500, 250) if viewer == "Sales Manager" else (5000, None, 1250, 0)
    assert tuple(answer["total"] for answer in (first, second, visits, mine)) == totals
