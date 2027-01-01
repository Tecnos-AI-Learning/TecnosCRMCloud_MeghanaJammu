"""SC-002 and SC-003 (specs/009-activities; tasks.md T017, T034, T039, research.md §7): with the data of SC-002 (500 Accounts,
1,000 Opportunities, 5,000 Activities, and a user who owns 300 open Opportunities, 100 of them
overdue and 100 quiet, with 100 follow-ups due), the Activities of an Account with 10
Opportunities and 200 Activities (46) answer in under 2 seconds. Run with `-s` to see the time.

Every time comes from the `clock` fixture ("today" is 2026-12-21), never from the PC's real date.
Phase 4 added My Day (51) on the same data, the first part of SC-002; phase 5 added the panel (52).
"""

import time
from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select

from app.models import Account, Activity, Opportunity

LIMIT_SECONDS = 2.0
TODAY = date(2026, 12, 21)
RECENT = datetime(2026, 12, 18, 0, 0, 0, tzinfo=timezone.utc)
LONG_AGO = datetime(2026, 11, 1, 0, 0, 0, tzinfo=timezone.utc)


@pytest.fixture
def sc002(db, make_user, bulk_insert, clock):
    """Save the data; return (the user, the id of the big Account).

    The user (number 0 of 5) owns Opportunities 0-299, all open: 0-99 are overdue, 100-199 are
    quiet (changed long ago, only old Activities). The big Account is the last one: it has
    Opportunities 990-999, with 18 Activities each, and 20 of its own."""
    users = [make_user(full_name="Aiko Sato")] + [make_user() for _ in range(4)]
    me = users[0]
    bulk_insert(
        Account, [{"name": f"Company {n:04d}", "owner_id": users[n % 5].id} for n in range(500)]
    )
    accounts = list(db.scalars(select(Account.id).order_by(Account.id)))

    def _opportunity(n):
        changed = LONG_AGO if 100 <= n < 200 else RECENT
        won = n >= 300 and n % 2 == 0
        return {
            "name": f"Deal {n:04d}",
            "account_id": accounts[499] if n >= 990 else accounts[n % 499],
            "owner_id": me.id if n < 300 else users[1 + n % 4].id,
            "stage": "Won" if won else "New",
            "amount": 1000,
            "currency_code": "JPY",
            "closed_date": date(2026, 12, 1) if won else None,
            "expected_close_date": TODAY + timedelta(days=-10 if n < 100 else 30),
            "created_at": changed,
            "updated_at": changed,
        }

    bulk_insert(Opportunity, [_opportunity(n) for n in range(1000)])
    deals = list(db.scalars(select(Opportunity.id).order_by(Opportunity.id)))

    def _activity(n, account_id=None, opportunity_id=None, old=False, due=False):
        logged = (LONG_AGO if old else RECENT) + timedelta(minutes=n % 600)
        return {
            "type": ("Call", "Visit", "Email", "Note")[n % 4],
            "activity_date": logged.date(),
            "text": f"Activity {n:04d}. " + "Spoke about the plan. " * 10,
            "next_action": "Send the offer" if due else None,
            "due_date": TODAY if due else None,
            "is_done": False,
            "owner_id": users[n % 5].id,
            "account_id": account_id,
            "opportunity_id": opportunity_id,
            "created_at": logged,
            "updated_at": logged,
        }

    rows = [_activity(n, account_id=accounts[499]) for n in range(20)]
    rows += [_activity(n, opportunity_id=deals[990 + n % 10]) for n in range(180)]
    for n in range(4800):
        deal = n % 990
        rows.append(_activity(n, opportunity_id=deals[deal], old=100 <= deal < 200,
                              due=200 <= n < 300))
    bulk_insert(Activity, rows)

    for model, count in ((Account, 500), (Opportunity, 1000), (Activity, 5000)):
        assert db.scalar(select(func.count()).select_from(model)) == count
    return me, accounts[499]


def test_sc003_the_activities_of_a_big_account_are_fast(client, auth_header, sc002):
    me, account_id = sc002
    headers = auth_header(me)
    start = time.perf_counter()
    response = client.get(f"/api/activities?account_id={account_id}", headers=headers)
    seconds = time.perf_counter() - start
    assert response.status_code == 200, response.text
    activities = response.json()["activities"]
    assert len(activities) == 200
    assert len({row["record"]["id"] for row in activities if
                row["record"]["type"] == "opportunity"}) == 10
    print(f"\nSC-003 timing: 46 Account with 10 Opportunities, 200 Activities {seconds:.3f} s")
    assert seconds < LIMIT_SECONDS, f"46 took {seconds:.3f} s"


def test_sc002_my_day_is_fast(client, auth_header, sc002):
    me, _ = sc002
    headers = auth_header(me)
    start = time.perf_counter()
    response = client.get("/api/my-day", headers=headers)
    seconds = time.perf_counter() - start
    assert response.status_code == 200, response.text
    assert [len(rows) for rows in response.json().values()] == [100, 100, 100]
    print(f"\nSC-002 timing: 51 My Day with 300 open Opportunities {seconds:.3f} s")
    assert seconds < LIMIT_SECONDS, f"51 took {seconds:.3f} s"


def test_sc002_the_panel_is_fast(client, auth_header, sc002):
    me, _ = sc002
    headers = auth_header(me)
    start = time.perf_counter()
    response = client.get("/api/my-day/quiet-deals", headers=headers)
    seconds = time.perf_counter() - start
    assert response.status_code == 200, response.text
    assert len(response.json()) == 3
    print(f"\nSC-002 timing: 52 panel with 300 open Opportunities {seconds:.3f} s")
    assert seconds < LIMIT_SECONDS, f"52 took {seconds:.3f} s"
