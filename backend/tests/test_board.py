"""The pipeline board, endpoint 25 (003 US2-1..US2-5, US2-15, US3-16, FR-012, FR-020..FR-022,
FR-025, SC-003, SC-004; contracts/api.md "Board"; research.md §6, §12). Phase 4, T055.

"Today", overdue and the 30-day window come only from clock.today_jst(): every test that
depends on them uses the `clock` fixture (today = 2026-12-21 in Japan) and counts dates from
clock.today_jst(), never from the PC's real date.
"""

import time
from datetime import timedelta

import pytest
from sqlalchemy import select

from app import clock as app_clock
from app.models import Account, Opportunity

STAGES = [
    ("New", 10, False),
    ("Discovery", 25, False),
    ("Proposal", 50, False),
    ("Negotiation", 75, False),
    ("Won", 100, True),
    ("Lost", 0, True),
]
VIEW_MESSAGE = "Choose All or My Opportunities."
SUMMARY_KEYS = {
    "id", "name", "account", "stage", "probability", "is_closed", "amount",
    "expected_close_date", "closed_date", "is_overdue", "owner", "allowed",
}


@pytest.fixture
def me(make_user):
    return make_user(full_name="Aiko Tanaka")


@pytest.fixture
def headers(me, auth_header):
    return auth_header(me)


def _board(client, headers, view=None):
    path = "/api/opportunities/board" if view is None else f"/api/opportunities/board?view={view}"
    response = client.get(path, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def _column(board, stage):
    return next(column for column in board["columns"] if column["stage"] == stage)


def _ids(column):
    return [card["id"] for card in column["cards"]]


def _days_ago(days):
    return app_clock.today_jst() - timedelta(days=days)


# ---------------------------------------------------------------------------
# Columns and cards (US2-1..US2-4, FR-020, FR-021)


def test_six_columns_in_stage_order(client, headers):
    board = _board(client, headers)
    assert board["view"] == "all"
    assert [(c["stage"], c["probability"], c["is_closed"]) for c in board["columns"]] == STAGES
    for column in board["columns"]:  # an empty column: 0 / 0 (US2-4)
        assert (column["count"], column["total"], column["cards"]) == (0, 0, [])


def test_the_board_path_is_not_read_as_an_id(client, headers):
    """research.md §12: GET /board is declared before /{opportunity_id}."""
    response = client.get("/api/opportunities/board", headers=headers)
    assert response.status_code == 200
    assert set(response.json()) == {"view", "columns"}


def test_cards_are_opportunity_summaries(client, headers, me, make_account, make_opportunity, clock):
    account = make_account(name="Kobe Steel Works")
    opportunity = make_opportunity(
        owner=me, account=account, name="Kobe renewal", stage="Proposal", amount=1200000,
        expected_close_date=_days_ago(-30),
    )
    card = _column(_board(client, headers), "Proposal")["cards"][0]
    assert set(card) == SUMMARY_KEYS
    assert card == {
        "id": opportunity.id,
        "name": "Kobe renewal",
        "account": {"id": account.id, "name": "Kobe Steel Works"},
        "stage": "Proposal",
        "probability": 50,
        "is_closed": False,
        "amount": 1200000,
        "expected_close_date": _days_ago(-30).isoformat(),
        "closed_date": None,
        "is_overdue": False,
        "owner": {"id": me.id, "full_name": "Aiko Tanaka"},
        "allowed": {"edit": True, "delete": True, "change_owner": True, "log_activity": True},
    }


def test_cards_are_sorted_by_date_then_name_then_id(client, headers, make_opportunity, clock):
    later = _days_ago(-20)
    sooner = _days_ago(-10)
    b_first = make_opportunity(name="beta", expected_close_date=later)
    a_upper = make_opportunity(name="Alpha", expected_close_date=later)
    soonest = make_opportunity(name="zeta", expected_close_date=sooner)
    a_lower = make_opportunity(name="alpha", expected_close_date=later)  # same name, any case
    column = _column(_board(client, headers), "New")
    # date first; then name ignoring case; equal names in the order they were created (id)
    assert _ids(column) == [soonest.id, a_upper.id, a_lower.id, b_first.id]


def test_count_and_total(client, headers, make_opportunity):
    """US2-4: ¥1,000,000 + ¥250,000 + empty -> 3 Opportunities, ¥1,250,000."""
    make_opportunity(stage="Discovery", amount=1000000)
    make_opportunity(stage="Discovery", amount=250000)
    make_opportunity(stage="Discovery", amount=None)
    board = _board(client, headers)
    discovery = _column(board, "Discovery")
    assert (discovery["count"], discovery["total"]) == (3, 1250000)
    assert [card["amount"] for card in discovery["cards"]].count(None) == 1
    negotiation = _column(board, "Negotiation")
    assert (negotiation["count"], negotiation["total"], negotiation["cards"]) == (0, 0, [])


def test_a_column_total_above_the_largest_amount_comes_back_in_full(
    client, headers, make_opportunity
):
    """spec Edge Cases: a total may be larger than 999,999,999,999."""
    for _ in range(3):
        make_opportunity(stage="Negotiation", amount=999_999_999_999)
    negotiation = _column(_board(client, headers), "Negotiation")
    assert negotiation["total"] == 2_999_999_999_997


# ---------------------------------------------------------------------------
# Won and Lost: the last 30 days only (US2-5, FR-022, spec Edge Cases "30 days inclusive")


@pytest.mark.parametrize("stage", ["Won", "Lost"])
def test_closed_columns_show_the_last_30_days_only(
    client, headers, make_opportunity, clock, stage
):
    extra = {"lost_reason": "Price"} if stage == "Lost" else {}
    today = make_opportunity(stage=stage, amount=100, closed_date=_days_ago(0), **extra)
    thirty = make_opportunity(stage=stage, amount=20, closed_date=_days_ago(30), **extra)
    older = make_opportunity(stage=stage, amount=3, closed_date=_days_ago(31), **extra)

    column = _column(_board(client, headers), stage)
    assert sorted(_ids(column)) == sorted([today.id, thirty.id])
    assert (column["count"], column["total"]) == (2, 120)  # only the shown cards

    # The older one is not changed: still in the list, still closed on that date.
    listed = {o["id"]: o for o in client.get("/api/opportunities", headers=headers).json()}
    assert set(listed) == {today.id, thirty.id, older.id}
    assert listed[older.id]["stage"] == stage
    assert listed[older.id]["closed_date"] == _days_ago(31).isoformat()


def test_the_window_moves_with_today(client, headers, make_opportunity, clock):
    won = make_opportunity(stage="Won", amount=1, closed_date=_days_ago(30))
    assert _ids(_column(_board(client, headers), "Won")) == [won.id]
    clock.advance(days=1)  # one day later in Japan, it is 31 days ago
    assert _ids(_column(_board(client, headers), "Won")) == []


# ---------------------------------------------------------------------------
# Overdue on cards (FR-012, US3-16)


def test_overdue_on_cards(client, headers, make_opportunity, clock):
    yesterday = make_opportunity(stage="New", expected_close_date=_days_ago(1))
    today = make_opportunity(stage="New", expected_close_date=_days_ago(0))
    closed = make_opportunity(
        stage="Won", amount=1, expected_close_date=_days_ago(40), closed_date=_days_ago(0)
    )
    board = _board(client, headers)
    new = {card["id"]: card["is_overdue"] for card in _column(board, "New")["cards"]}
    assert new == {yesterday.id: True, today.id: False}
    assert _column(board, "Won")["cards"][0]["id"] == closed.id
    assert _column(board, "Won")["cards"][0]["is_overdue"] is False  # closed: never overdue


# ---------------------------------------------------------------------------
# All / My Opportunities (US2-15, FR-025)


def test_mine_shows_only_the_callers(client, headers, me, make_user, make_opportunity):
    other = make_user()
    mine = make_opportunity(owner=me, stage="Proposal", amount=500)
    theirs = make_opportunity(owner=other, stage="Proposal", amount=7000)

    everything = _column(_board(client, headers), "Proposal")
    assert sorted(_ids(everything)) == sorted([mine.id, theirs.id])
    assert (everything["count"], everything["total"]) == (2, 7500)

    only_mine_board = _board(client, headers, "mine")
    assert only_mine_board["view"] == "mine"
    only_mine = _column(only_mine_board, "Proposal")
    assert _ids(only_mine) == [mine.id]
    assert (only_mine["count"], only_mine["total"]) == (1, 500)

    assert _board(client, headers, "all") == _board(client, headers)  # no view = all


@pytest.mark.parametrize("view", ["other", "", "ALL", "Mine", "all ", "1"])
def test_an_unknown_view_is_refused(client, headers, view):
    response = client.get("/api/opportunities/board", params={"view": view}, headers=headers)
    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "validation_error",
            "message": "Some fields are not valid.",
            "fields": {"view": VIEW_MESSAGE},
        }
    }


# ---------------------------------------------------------------------------
# SC-004: counts and totals always equal the shown cards, in both views


def test_sc004_counts_and_totals_equal_the_cards(
    client, headers, me, make_user, make_opportunity, clock
):
    other = make_user()
    amounts = [None, 0, 1, 250000, 1000000, 999_999_999_999]
    for repeat in range(3):
        for n, (stage, _, closed) in enumerate(STAGES):
            for owner in (me, other):
                fields = {"amount": amounts[(n + repeat) % len(amounts)]}
                if stage == "Won":
                    fields["amount"] = 10 * (n + repeat)  # a Won one always has an amount
                if stage == "Lost":
                    fields["lost_reason"] = "Price"
                if closed:
                    # in the window, on its edge, and older than 30 days (left out)
                    fields["closed_date"] = _days_ago([0, 30, 31][repeat])
                make_opportunity(owner=owner, stage=stage, **fields)

    for view in ("all", "mine"):
        board = _board(client, headers, view)
        shown = 0
        for column in board["columns"]:
            cards = column["cards"]
            assert column["count"] == len(cards)
            assert column["total"] == sum(card["amount"] or 0 for card in cards)
            assert all(card["stage"] == column["stage"] for card in cards)
            if view == "mine":
                assert all(card["owner"]["id"] == me.id for card in cards)
            if column["is_closed"]:
                assert all(card["closed_date"] >= _days_ago(30).isoformat() for card in cards)
            shown += len(cards)
        # 4 open stages x 3 + 2 closed stages x 2 (of 3, the older one is left out), per owner
        assert shown == (4 * 3 + 2 * 2) * (2 if view == "all" else 1)


# ---------------------------------------------------------------------------
# SC-003: 500 Accounts and 1,000 Opportunities, the board and a search under 2 seconds

SC003_LIMIT_SECONDS = 2.0


def test_sc003_board_and_search_are_fast(client, db, headers, me, make_user, bulk_insert, clock):
    owners = [me] + [make_user() for _ in range(4)]
    bulk_insert(
        Account,
        [{"name": f"Company {n:04d}", "owner_id": owners[n % 5].id} for n in range(500)],
    )
    account_ids = list(db.scalars(select(Account.id).order_by(Account.id)))
    assert len(account_ids) == 500

    # 600 open (150 per open stage), 300 closed in the last 30 days (150 Won, 150 Lost) and
    # 100 closed earlier (left off the board). Every 10th name contains "Kobe".
    rows = []
    for n in range(1000):
        if n < 600:
            stage, closed_date = ("New", "Discovery", "Proposal", "Negotiation")[n % 4], None
        elif n < 900:
            stage, closed_date = ("Won", "Lost")[n % 2], _days_ago(n % 31)
        else:
            stage, closed_date = ("Won", "Lost")[n % 2], _days_ago(31 + n % 60)
        rows.append(
            {
                "name": f"{'Kobe' if n % 10 == 0 else 'Osaka'} deal {n:04d}",
                "account_id": account_ids[n % 500],
                "owner_id": owners[n % 5].id,
                "stage": stage,
                "amount": None if n % 7 == 0 else 1000 * n,
                "currency_code": "JPY",
                "expected_close_date": _days_ago(-(n % 90)),
                "closed_date": closed_date,
                "lost_reason": "Price" if stage == "Lost" else None,
            }
        )
    bulk_insert(Opportunity, rows)

    timings = {}
    for label, path, params, check in [
        ("board, All", "/api/opportunities/board", None,
         lambda body: sum(c["count"] for c in body["columns"]) == 900),
        ("board, My Opportunities", "/api/opportunities/board", {"view": "mine"},
         lambda body: sum(c["count"] for c in body["columns"]) == 180),
        ("list ?q=kobe", "/api/opportunities", {"q": "kobe"}, lambda body: len(body) == 100),
    ]:
        start = time.perf_counter()
        response = client.get(path, params=params, headers=headers)
        timings[label] = time.perf_counter() - start
        assert response.status_code == 200
        assert check(response.json()), label

    print("\nSC-003 timings: " + ", ".join(f"{k} {v:.3f} s" for k, v in timings.items()))
    for label, seconds in timings.items():
        assert seconds < SC003_LIMIT_SECONDS, f"{label} took {seconds:.3f} s"
