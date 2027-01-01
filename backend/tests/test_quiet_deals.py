"""The quiet rule (specs/009-activities: US3-7 to US3-11, US6-5, FR-026 to FR-028, SC-004; research.md §6).
Read through My Day (51), and once directly through services/deals.py. The last section is the panel (52, T039).

"Today" is Dec 25, 2026 in Japan, from the `clock` fixture, never the PC's real date."""

from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import event

from app import clock as app_clock
from app.services import deals

TODAY = date(2026, 12, 25)


def _noon(day: date) -> datetime:
    """12:00 in Japan on this day, in UTC."""
    return datetime(day.year, day.month, day.day, 3, 0, tzinfo=timezone.utc)


def _days_ago(days: int) -> datetime:
    return _noon(TODAY - timedelta(days=days))


@pytest.fixture(autouse=True)
def _today(clock):
    clock.now = _noon(TODAY)


@pytest.fixture
def me(make_user):
    return make_user(full_name="Ken Mori")


@pytest.fixture
def headers(me, auth_header):
    return auth_header(me)


@pytest.fixture
def deal(me, make_opportunity):
    """deal("name", changed): an own Opportunity, not overdue, last changed at this time."""

    def _deal(name, changed, **fields):
        fields.setdefault("owner", me)
        return make_opportunity(name=name, updated_at=changed, **fields)

    return _deal


@pytest.fixture
def quiet(client, headers):
    """quiet() -> [(name, days), ...] as My Day shows them."""

    def _quiet(as_headers=headers):
        response = client.get("/api/my-day", headers=as_headers)
        assert response.status_code == 200, response.text
        return [(row["name"], row["quiet_days"]) for row in response.json()["quiet_deals"]]

    return _quiet


# ---------------------------------------------------------------------------
# The rule


def test_last_contact_is_the_later_day():
    changed = _noon(date(2026, 12, 10))
    assert deals.last_contact(changed, None) == date(2026, 12, 10)
    assert deals.last_contact(changed, date(2026, 12, 9)) == date(2026, 12, 10)
    assert deals.last_contact(changed, date(2026, 12, 11)) == date(2026, 12, 11)


def test_13_14_15_and_20_days(quiet, deal):
    """US3-7: most days first; 13 days is not quiet."""
    for days in (14, 20, 13, 15):
        deal(f"{days} days", _days_ago(days))
    assert quiet() == [("20 days", 20), ("15 days", 15), ("14 days", 14)]


def test_the_date_of_the_activity_counts_not_the_day_it_was_logged(quiet, deal, make_activity):
    """US3-8."""
    awake = deal("awake", _noon(date(2026, 12, 1)))
    make_activity(opportunity=awake, activity_date=date(2026, 12, 15))
    still_quiet = deal("still quiet", _noon(date(2026, 12, 1)))
    make_activity(opportunity=still_quiet, activity_date=date(2026, 12, 3))  # logged today
    assert quiet() == [("still quiet", 22)]


def test_the_newest_of_several_activities_counts(quiet, deal, make_activity):
    one = deal("one", _days_ago(40))
    for days in (30, 16, 25):
        make_activity(opportunity=one, activity_date=TODAY - timedelta(days=days))
    assert quiet() == [("one", 16)]


def test_an_old_activity_does_not_make_a_changed_deal_quiet(quiet, deal, make_activity):
    make_activity(opportunity=deal("changed", _days_ago(2)), activity_date=date(2026, 11, 1))
    assert quiet() == []


@pytest.mark.parametrize(
    ("changed", "days"),
    [
        (datetime(2026, 12, 10, 14, 59, 59, tzinfo=timezone.utc), 15),  # 23:59:59 on Dec 10 in Japan
        (datetime(2026, 12, 10, 15, 0, tzinfo=timezone.utc), 14),  # 00:00 on Dec 11
        (datetime(2026, 12, 10, 15, 30, tzinfo=timezone.utc), 14),  # US3-11
        (datetime(2026, 12, 11, 14, 59, 59, tzinfo=timezone.utc), 14),
    ],
)
def test_the_day_of_the_change_is_the_day_in_japan(quiet, deal, changed, days):
    deal("midnight", changed)
    assert quiet() == [("midnight", days)]


def test_a_change_just_after_midnight_in_japan_is_one_day_less(quiet, deal):
    deal("13 days", datetime(2026, 12, 11, 15, 0, tzinfo=timezone.utc))
    assert quiet() == []


def test_today_changes_at_midnight_in_japan(quiet, deal, clock, me, auth_header):
    deal("one", _noon(date(2026, 12, 12)))
    clock.now = datetime(2026, 12, 25, 14, 59, tzinfo=timezone.utc)  # 23:59 on Dec 25
    late = auth_header(me)  # a new token: the old one has expired
    assert quiet(late) == []
    clock.now = datetime(2026, 12, 25, 15, 0, tzinfo=timezone.utc)  # 00:00 on Dec 26
    assert quiet(late) == [("one", 14)]


def test_equal_days_by_name_then_by_creation(quiet, deal, db, me):
    second = deal("B", _days_ago(20))
    first = deal("a", _days_ago(20))
    third = deal("B", _days_ago(20))
    longest = deal("Z", _days_ago(30))
    found = deals.quiet_deals(db, me)
    assert [d.opportunity.id for d in found] == [longest.id, first.id, second.id, third.id]
    assert quiet() == [("Z", 30), ("a", 20), ("B", 20), ("B", 20)]


def test_quiet_deals_gives_all_and_only_the_own_open_ones(deal, db, me, make_user):
    for n in range(5):
        deal(f"Deal {n}", _days_ago(20 + n))
    deal("other", _days_ago(50), owner=make_user())
    deal("won", _days_ago(50), stage="Won", amount=1, closed_date=date(2026, 11, 5))
    deal("lost", _days_ago(50), stage="Lost", lost_reason="Price", closed_date=date(2026, 11, 5))
    assert [d.opportunity.name for d in deals.quiet_deals(db, me)] == [
        "Deal 4", "Deal 3", "Deal 2", "Deal 1", "Deal 0",
    ]


# ---------------------------------------------------------------------------
# What wakes a deal, and what does not


def test_what_does_not_wake_a_quiet_deal(client, headers, quiet, deal, make_activity):
    """US3-9, FR-027, Edge Cases."""
    one = deal("one", _days_ago(20), stage="Discovery")
    make_activity(activity_date=TODAY, account=None)  # of another Account
    follow_up = make_activity(
        opportunity=one,
        activity_date=TODAY - timedelta(days=30),
        next_action="Call again",
        due_date=TODAY,
    )
    requests = [
        ("POST", "/api/activities",
         {"account_id": one.account_id, "type": "Call", "activity_date": "2026-12-25", "text": "Hi"}),
        ("POST", f"/api/activities/{follow_up.id}/done", None),
        ("POST", f"/api/activities/{follow_up.id}/not-done", None),
        ("POST", f"/api/opportunities/{one.id}/move", {"stage": "Discovery"}),
        ("PATCH", f"/api/opportunities/{one.id}", {"opened_stage": "Discovery", "name": "one"}),
    ]
    for method, path, body in requests:
        response = client.request(method, path, json=body, headers=headers)
        assert response.status_code < 300, response.text
        assert quiet() == [("one", 20)], path


@pytest.mark.parametrize(
    ("path", "method", "body"),
    [
        ("", "PATCH", {"opened_stage": "New", "amount": "1000"}),
        ("/move", "POST", {"stage": "Proposal"}),
        ("/won", "POST", None),
        ("/lost", "POST", {"lost_reason": "Price"}),
    ],
)
def test_a_real_change_wakes_it(client, headers, quiet, deal, path, method, body):
    """US3-10."""
    one = deal("one", _days_ago(20), amount=500)
    assert quiet() == [("one", 20)]
    response = client.request(method, f"/api/opportunities/{one.id}{path}", json=body, headers=headers)
    assert response.status_code == 200, response.text
    assert quiet() == []


def test_a_new_owner_wakes_it(client, headers, quiet, deal, make_user, auth_header):
    """US3-10, Edge Cases: it is not quiet for the new owner either."""
    one, yui = deal("one", _days_ago(20)), make_user()
    response = client.patch(
        f"/api/opportunities/{one.id}",
        json={"opened_stage": "New", "owner_id": yui.id},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    assert quiet() == []
    assert quiet(auth_header(yui)) == []


def test_an_activity_wakes_it_until_it_is_deleted(client, headers, quiet, deal):
    """US3-10, US6-5, FR-028."""
    one = deal("one", _days_ago(20))
    response = client.post(
        "/api/activities",
        json={"opportunity_id": one.id, "type": "Call", "activity_date": "2026-12-25", "text": "Hi"},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    assert quiet() == []
    deleted = client.delete(f"/api/activities/{response.json()['id']}", headers=headers)
    assert deleted.status_code == 204
    assert quiet() == [("one", 20)]


def test_a_new_deal_is_quiet_after_14_days(client, me, auth_header, quiet, make_account, clock):
    response = client.post(
        "/api/opportunities",
        json={"name": "new", "account_id": make_account().id, "expected_close_date": "2027-03-01"},
        headers=auth_header(me),
    )
    assert response.status_code == 201, response.text
    assert app_clock.today_jst() == TODAY
    clock.advance(days=13)
    assert quiet(auth_header(me)) == []  # a new token: the old one has expired
    clock.advance(days=1)
    assert quiet(auth_header(me)) == [("new", 14)]


# ---------------------------------------------------------------------------
# The panel, endpoint 52 (T039): US7-1, US7-3, US7-11, US7-12, FR-028, FR-029, SC-005


@pytest.fixture
def panel(client, headers):
    def _panel(as_headers=headers):
        response = client.get("/api/my-day/quiet-deals", headers=as_headers)
        assert response.status_code == 200, response.text
        return response.json()

    return _panel


def test_the_panel_has_the_first_three_of_my_day(panel, quiet, deal):
    """US7-1: the whole answer, without the Account; the same three as My Day, in the same order."""
    made = {days: deal(f"{days} days", _days_ago(days)) for days in (18, 30, 15, 22)}
    assert panel() == [
        {"id": made[days].id, "name": f"{days} days", "quiet_days": days} for days in (30, 22, 18)
    ]
    assert [(row["name"], row["quiet_days"]) for row in panel()] == quiet()[:3]


def test_the_panel_without_quiet_deals_is_an_empty_list(panel, deal):
    deal("13 days", _days_ago(13))
    assert panel() == []


def test_the_panel_shows_only_the_own_open_deals(panel, deal, make_user, auth_header):
    other = make_user()
    deal("other", _days_ago(50), owner=other)
    deal("lost", _days_ago(50), stage="Lost", lost_reason="Price", closed_date=date(2026, 11, 5))
    deal("mine", _days_ago(20))
    assert [row["name"] for row in panel()] == ["mine"]
    assert [row["name"] for row in panel(auth_header(other))] == ["other"]


def test_an_activity_takes_the_deal_out_of_the_panel(client, headers, panel, deal):
    """US7-11."""
    one = deal("one", _days_ago(20))
    assert [row["name"] for row in panel()] == ["one"]
    response = client.post(
        "/api/activities",
        json={"opportunity_id": one.id, "type": "Call", "activity_date": "2026-12-25", "text": "Hi"},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    assert panel() == []


def test_the_panel_makes_two_queries_for_any_number_of_deals(
    client, auth_header, make_user, deal, make_activity, test_engine
):
    """research.md §7: with 3 and with 30 quiet deals. Exactly 2 besides the one of the login."""

    def _statements_for(rows):
        user = make_user()
        for n in range(rows):
            one = deal(f"Deal {n}", _days_ago(20 + n), owner=user)
            make_activity(opportunity=one, activity_date=TODAY - timedelta(days=20 + n))
        as_headers = auth_header(user)  # before the counting: it reads the user of the test
        statements = []

        def _record(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement)

        event.listen(test_engine, "before_cursor_execute", _record)
        try:
            response = client.get("/api/my-day/quiet-deals", headers=as_headers)
        finally:
            event.remove(test_engine, "before_cursor_execute", _record)
        assert response.status_code == 200, response.text
        assert len(response.json()) == 3
        return statements

    small, large = _statements_for(3), _statements_for(30)
    assert (len(small), len(large)) == (1 + 2, 1 + 2), large
