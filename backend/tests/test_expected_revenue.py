"""The expected revenue, endpoint 60 (specs/007-expected-revenue: US2, US3, FR-006 to FR-013, FR-019;
contracts/api.md "New endpoint"; research.md §4 to §6). Every expected number is written by hand.
"""

from datetime import date, datetime, timezone

import pytest

from app.models import ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SALES_MANAGER, ROLE_SALES_REP

PATH = "/api/expected-revenue"
MONTHS = ["2027-01", "2027-02", "2027-03", "2027-04", "2027-05", "2027-06"]


@pytest.fixture(autouse=True)
def _today(clock):
    """January 15, 2027, noon in Japan, as in the example of the spec."""
    clock.now = datetime(2027, 1, 15, 3, 0, tzinfo=timezone.utc)


def _bar(won=0, commit=0, by_stage=0, total=0):
    return {"won": won, "commit": commit, "by_stage": by_stage, "total": total}


def _answer(*, overdue=None, bars=None, after=0, without=0, months=MONTHS):
    """The whole answer. bars: {"2027-01": _bar(...)}; everything that is not given is 0."""
    return {
        "overdue": overdue or _bar(),
        "months": [{"month": month, **(bars or {}).get(month, _bar())} for month in months],
        "after_last_month": after,
        "without_amount": without,
    }


# ---------------------------------------------------------------------------
# The example of the spec with every role (T013)


def test_the_example(client, auth_header, make_user, make_account, make_opportunity):
    """US2-1, US2-2, US3-1 to US3-3, SC-001, SC-002."""
    mari = make_user(full_name="Mari Abe", role=ROLE_SALES_MANAGER)
    other_manager = make_user(full_name="Jun Oka", role=ROLE_SALES_MANAGER)
    ken = make_user(full_name="Ken Mori", role=ROLE_SALES_REP, manager=mari)
    rin = make_user(full_name="Rin Kato", role=ROLE_SALES_REP, manager=mari)
    taro = make_user(full_name="Taro Ueda", role=ROLE_SALES_REP, manager=other_manager)
    sato = make_user(full_name="Sato Ito", role=ROLE_CEO)
    admin = make_user(full_name="Emi Noda", role=ROLE_ADMINISTRATOR)
    account = make_account(owner=admin)

    def deal(name, owner, stage, amount, expected, forecast="By stage", closed=None):
        return make_opportunity(
            owner=owner,
            account=account,
            name=name,
            stage=stage,
            amount=amount,
            expected_close_date=expected,
            forecast=forecast,
            closed_date=closed,
        )

    deal("A", ken, "Proposal", 1_000_000, date(2027, 1, 29))
    deal("B", ken, "Negotiation", 2_000_000, date(2027, 1, 20), "Commit")
    deal("C", ken, "Won", 800_000, date(2027, 3, 31), closed=date(2027, 1, 8))
    deal("D", ken, "Discovery", 600_000, date(2027, 1, 10))
    deal("E", ken, "Proposal", 5_000_000, date(2027, 2, 10), "Not counted")
    deal("F", ken, "New", 400_000, date(2027, 7, 1))
    deal("G", ken, "New", None, date(2027, 3, 5))
    h = deal("H", rin, "Discovery", 1_000_000, date(2027, 2, 12), "Commit")
    deal("I", taro, "Proposal", 3_000_000, date(2027, 2, 20))
    # US3-2: these two are not counted in Ken's lines.
    deal("Taro without an amount", taro, "New", None, date(2027, 3, 10))
    deal("Taro after June", taro, "New", 700_000, date(2027, 8, 3))

    def seen_by(user):
        response = client.get(PATH, headers=auth_header(user))
        assert response.status_code == 200, response.text
        return response.json()

    overdue = _bar(by_stage=150_000, total=150_000)
    january = _bar(won=800_000, commit=2_000_000, by_stage=500_000, total=3_300_000)
    rins_february = _bar(commit=1_000_000, total=1_000_000)
    taros_february = _bar(by_stage=1_500_000, total=1_500_000)
    whole_february = _bar(commit=1_000_000, by_stage=1_500_000, total=2_500_000)

    assert seen_by(ken) == _answer(overdue=overdue, bars={"2027-01": january}, after=1, without=1)
    assert seen_by(mari) == _answer(
        overdue=overdue, bars={"2027-01": january, "2027-02": rins_february}, after=1, without=1
    )
    assert seen_by(taro) == _answer(bars={"2027-02": taros_february}, after=1, without=1)
    for user in (sato, admin):
        assert seen_by(user) == _answer(
            overdue=overdue, bars={"2027-01": january, "2027-02": whole_february}, after=2, without=2
        )

    # US3-3: H goes from Rin to Taro.
    response = client.patch(
        f"/api/opportunities/{h.id}",
        headers=auth_header(admin),
        json={"opened_stage": "Discovery", "owner_id": taro.id},
    )
    assert response.status_code == 200, response.text
    assert seen_by(mari) == _answer(overdue=overdue, bars={"2027-01": january}, after=1, without=1)
    assert seen_by(taro) == _answer(bars={"2027-02": whole_february}, after=1, without=1)


# ---------------------------------------------------------------------------
# Rounding, borders, what counts nowhere, rights (T014)


@pytest.fixture
def ken(make_user):
    return make_user(full_name="Ken Mori", role=ROLE_SALES_REP)


@pytest.fixture
def deal(ken, make_account, make_opportunity):
    """deal(stage=..., amount=..., expected_close_date=...) -> a deal of Ken; today by default."""
    account = make_account(owner=ken)

    def _deal(**values):
        values = {"stage": "Proposal", "amount": 1000, "expected_close_date": date(2027, 1, 15)} | values
        return make_opportunity(owner=ken, account=account, **values)

    return _deal


@pytest.fixture
def revenue(client, ken, auth_header):
    """revenue() -> the answer for Ken."""

    def _revenue():
        response = client.get(PATH, headers=auth_header(ken))
        assert response.status_code == 200, response.text
        return response.json()

    return _revenue


def test_no_deals(revenue):
    """US2-6: everything is there, and everything is 0."""
    assert revenue() == _answer()


def test_half_a_yen_goes_up_for_each_deal(deal, revenue):
    """FR-007: ¥5 at 50% = ¥3, and two such deals = ¥6, not ¥5."""
    deal(amount=5)
    assert revenue() == _answer(bars={"2027-01": _bar(by_stage=3, total=3)})
    deal(amount=5)
    assert revenue() == _answer(bars={"2027-01": _bar(by_stage=6, total=6)})


@pytest.mark.parametrize(
    ("stage", "forecast", "expected"),
    [
        ("New", "By stage", 100_000_000_000),  # 99,999,999,999.9
        ("Negotiation", "By stage", 749_999_999_999),  # 749,999,999,999.25
        ("New", "Commit", 999_999_999_999),
    ],
)
def test_twelve_digits_stay_exact(deal, revenue, stage, forecast, expected):
    deal(stage=stage, forecast=forecast, amount=999_999_999_999)
    part = "commit" if forecast == "Commit" else "by_stage"
    assert revenue() == _answer(bars={"2027-01": _bar(**{part: expected}, total=expected)})


@pytest.mark.parametrize(
    ("expected_close_date", "place"),
    [
        (date(2026, 12, 31), "overdue"),
        (date(2027, 1, 1), "overdue"),
        (date(2027, 1, 14), "overdue"),  # yesterday
        (date(2027, 1, 15), "2027-01"),  # today
        (date(2027, 1, 31), "2027-01"),
        (date(2027, 2, 1), "2027-02"),
        (date(2027, 2, 28), "2027-02"),
        (date(2027, 6, 1), "2027-06"),
        (date(2027, 6, 30), "2027-06"),
        (date(2027, 7, 1), "after"),
        (date(2028, 1, 15), "after"),  # the same month, a year later
    ],
)
def test_the_borders(deal, revenue, expected_close_date, place):
    """US2-3, US2-4, FR-008, FR-009."""
    deal(expected_close_date=expected_close_date)
    bar = _bar(by_stage=500, total=500)
    if place == "after":
        assert revenue() == _answer(after=1)
    elif place == "overdue":
        assert revenue() == _answer(overdue=bar)
    else:
        assert revenue() == _answer(bars={place: bar})


def test_the_change_of_the_year(clock, deal, revenue):
    """The six months of November 30, 2026 are in two years."""
    clock.now = datetime(2026, 11, 30, 3, 0, tzinfo=timezone.utc)
    deal(amount=100, expected_close_date=date(2026, 11, 30))
    deal(amount=200, expected_close_date=date(2026, 12, 31))
    deal(amount=400, expected_close_date=date(2027, 1, 1))
    deal(amount=800, expected_close_date=date(2027, 4, 30))
    deal(amount=1600, expected_close_date=date(2027, 5, 1))
    assert revenue() == _answer(
        months=["2026-11", "2026-12", "2027-01", "2027-02", "2027-03", "2027-04"],
        bars={
            "2026-11": _bar(by_stage=50, total=50),
            "2026-12": _bar(by_stage=100, total=100),
            "2027-01": _bar(by_stage=200, total=200),
            "2027-04": _bar(by_stage=400, total=400),
        },
        after=1,
    )


def test_midnight_in_japan(clock, deal, revenue):
    """At 15:00 UTC the new day, here also the new month, begins in Japan."""
    deal(expected_close_date=date(2027, 1, 31))
    deal(expected_close_date=date(2027, 7, 1), forecast="Commit")
    deal(stage="Won", amount=70, closed_date=date(2027, 1, 31))

    clock.now = datetime(2027, 1, 31, 14, 59, 59, tzinfo=timezone.utc)
    assert revenue() == _answer(bars={"2027-01": _bar(won=70, by_stage=500, total=570)}, after=1)

    clock.now = datetime(2027, 1, 31, 15, 0, 0, tzinfo=timezone.utc)
    assert revenue() == _answer(
        months=["2027-02", "2027-03", "2027-04", "2027-05", "2027-06", "2027-07"],
        overdue=_bar(by_stage=500, total=500),
        bars={"2027-07": _bar(commit=1000, total=1000)},
    )


@pytest.mark.parametrize("forecast", ["By stage", "Commit", "Not counted"])
def test_won_counts_in_the_month_it_was_closed(deal, revenue, forecast):
    """US2-5, FR-006, FR-009: 100%, whatever its Forecast and its expected close date are."""
    values = {"stage": "Won", "forecast": forecast, "expected_close_date": date(2027, 9, 1)}
    deal(**values, closed_date=date(2026, 12, 31))
    assert revenue() == _answer()
    deal(**values, closed_date=date(2027, 1, 1))
    assert revenue() == _answer(bars={"2027-01": _bar(won=1000, total=1000)})


@pytest.mark.parametrize(
    "values",
    [
        {"stage": "Lost", "closed_date": date(2027, 1, 10)},
        {"stage": "Lost", "closed_date": date(2027, 1, 10), "forecast": "Commit"},
        {"forecast": "Not counted"},
    ],
)
@pytest.mark.parametrize("amount", [1000, None])
def test_lost_and_not_counted_are_nowhere(deal, revenue, values, amount):
    """FR-006, FR-013: in no bar and in neither line, whatever the date is."""
    for expected_close_date in (date(2027, 1, 10), date(2027, 2, 10), date(2027, 8, 10)):
        deal(**values, amount=amount, expected_close_date=expected_close_date)
    assert revenue() == _answer()


@pytest.mark.parametrize("forecast", ["By stage", "Commit"])
@pytest.mark.parametrize(
    ("amount", "expected_close_date", "after", "without"),
    [
        (None, date(2027, 2, 10), 0, 1),
        (None, date(2027, 1, 10), 0, 1),  # overdue: only in the line
        (None, date(2027, 7, 1), 1, 1),  # in both lines (D18)
        (0, date(2027, 2, 10), 0, 0),  # ¥0 is an amount
        (0, date(2027, 7, 1), 1, 0),
    ],
)
def test_without_an_amount(deal, revenue, forecast, amount, expected_close_date, after, without):
    """FR-011, FR-012."""
    deal(amount=amount, expected_close_date=expected_close_date, forecast=forecast)
    assert revenue() == _answer(after=after, without=without)


def test_refused_by_the_central_check(client, ken, auth_header, refuse):
    """FR-019."""
    refuse("opportunity", "read")
    response = client.get(PATH, headers=auth_header(ken))
    assert (response.status_code, response.json()["error"]["code"]) == (403, "forbidden")


def test_the_calls_of_the_central_check(revenue, spy):
    """FR-019: first the right, then only the visible records."""
    revenue()
    assert [call for call in spy if call[0] != "can"] == [
        ("require", "read", "opportunity"),
        ("visible_records", None, "opportunity"),
    ]
