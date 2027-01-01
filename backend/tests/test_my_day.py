"""My Day, endpoint 51 (specs/009-activities: US3, US6-6, FR-017, FR-018, FR-020 to FR-025, SC-004;
contracts/api.md; research.md §7). The quiet rule itself is in test_quiet_deals.py, hidden and refused
records in test_activity_permissions.py.

"Today" is Dec 25, 2026 in Japan, from the `clock` fixture, never the PC's real date."""

from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import event

from app.models.user import ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SALES_MANAGER, ROLE_SALES_REP

TODAY = date(2026, 12, 25)
LONG_AGO = datetime(2026, 12, 5, 3, 0, tzinfo=timezone.utc)  # 20 days
ROLES = [ROLE_SALES_REP, ROLE_SALES_MANAGER, ROLE_CEO, ROLE_ADMINISTRATOR]


@pytest.fixture(autouse=True)
def _today(clock):
    clock.now = datetime(2026, 12, 25, 3, 0, tzinfo=timezone.utc)  # 12:00 in Japan


@pytest.fixture
def me(make_user):
    return make_user(full_name="Ken Mori")


@pytest.fixture
def my_day(client, auth_header):
    def _my_day(user):
        response = client.get("/api/my-day", headers=auth_header(user))
        assert response.status_code == 200, response.text
        return response.json()

    return _my_day


@pytest.fixture
def follow_up(make_activity):
    def _follow_up(action, due=TODAY, **fields):
        return make_activity(next_action=action, due_date=due, **fields)

    return _follow_up


def _names(answer):
    """The three lists, short: next actions, overdue names, quiet names."""
    return (
        [row["next_action"] for row in answer["follow_ups"]],
        [row["name"] for row in answer["overdue_deals"]],
        [row["name"] for row in answer["quiet_deals"]],
    )


NOTHING = {"follow_ups": [], "overdue_deals": [], "quiet_deals": []}


def test_the_whole_answer(me, my_day, make_account, make_opportunity, follow_up):
    """US3-2, US3-3, US3-6, US3-7: every field of the contract."""
    account = make_account(owner=me, name="Kobe Steel Works")
    deal = make_opportunity(
        owner=me, account=account, name="Kobe renewal", updated_at=LONG_AGO,
        expected_close_date=date(2026, 12, 10),
    )
    on_deal = follow_up("Send the offer", date(2026, 12, 20), opportunity=deal)
    on_account = follow_up("Call the buyer", account=account)
    follow_up("Later", date(2026, 12, 26), account=account)
    link = {"id": account.id, "name": "Kobe Steel Works"}
    both = {"edit": True, "delete": True}
    # The Activities are dated Dec 21, so the deal is not quiet.
    assert my_day(me) == {
        "follow_ups": [
            {
                "id": on_deal.id, "next_action": "Send the offer", "due_date": "2026-12-20",
                "is_late": True, "is_done": False,
                "record": {"type": "opportunity", "id": deal.id, "name": "Kobe renewal"},
                "account": link, "allowed": both,
            },
            {
                "id": on_account.id, "next_action": "Call the buyer", "due_date": "2026-12-25",
                "is_late": False, "is_done": False,
                "record": {"type": "account", "id": account.id, "name": "Kobe Steel Works"},
                "account": None, "allowed": both,
            },
        ],
        "overdue_deals": [
            {"id": deal.id, "name": "Kobe renewal", "expected_close_date": "2026-12-10",
             "account": link},
        ],
        "quiet_deals": [],
    }


def test_a_quiet_deal_in_the_answer(me, my_day, make_account, make_opportunity):
    account = make_account(name="Osaka Lines")
    deal = make_opportunity(owner=me, account=account, name="Osaka line 2", updated_at=LONG_AGO)
    assert my_day(me)["quiet_deals"] == [
        {"id": deal.id, "name": "Osaka line 2", "quiet_days": 20,
         "account": {"id": account.id, "name": "Osaka Lines"}},
    ]


def test_nothing_to_do(me, my_day):
    assert my_day(me) == NOTHING


def test_done_and_not_done(client, me, my_day, auth_header, make_account, follow_up):
    """US3-4: a done one is gone at the next load, and back after Not done."""
    activity = follow_up("Call", account=make_account(owner=me))
    for action, expected in (("done", []), ("not-done", ["Call"])):
        response = client.post(f"/api/activities/{activity.id}/{action}", headers=auth_header(me))
        assert response.status_code == 200, response.text
        assert _names(my_day(me))[0] == expected


def test_a_follow_up_belongs_to_the_owner_of_the_record(
    client, my_day, make_user, auth_header, make_opportunity, follow_up
):
    """US3-5, FR-018: not to the user who logged it; it moves with the record."""
    aiko, ken, yui = make_user(), make_user(), make_user()
    deal = make_opportunity(owner=ken)
    follow_up("Send", owner=aiko, opportunity=deal)
    follow_up("Finished", owner=aiko, opportunity=deal, is_done=True)
    assert [_names(my_day(user))[0] for user in (aiko, ken, yui)] == [[], ["Send"], []]
    response = client.patch(
        f"/api/opportunities/{deal.id}",
        json={"opened_stage": "New", "owner_id": yui.id},
        headers=auth_header(aiko),
    )
    assert response.status_code == 200, response.text
    assert [_names(my_day(user))[0] for user in (aiko, ken, yui)] == [[], [], ["Send"]]


def test_an_opportunity_on_an_own_account_of_another_owner(
    me, my_day, make_user, make_account, make_opportunity, follow_up
):
    """Edge Cases: each follow-up goes to the owner of its own record."""
    ken, account = make_user(), make_account(owner=me)
    follow_up("On the deal", opportunity=make_opportunity(owner=ken, account=account))
    follow_up("On the Account", account=account)
    assert _names(my_day(me))[0] == ["On the Account"]
    assert _names(my_day(ken))[0] == ["On the deal"]


def test_an_activity_without_a_next_action_is_no_follow_up(me, my_day, make_account, make_activity):
    make_activity(account=make_account(owner=me))
    assert my_day(me) == NOTHING


def test_overdue_deals(me, my_day, make_opportunity):
    """US3-6: today is not overdue, a closed one never."""
    won = {"stage": "Won", "amount": 1, "closed_date": date(2026, 12, 1)}
    for name, day, fields in [
        ("Dec 24", 24, {}), ("Dec 25", 25, {}), ("Dec 10", 10, {}), ("Dec 1, Won", 1, won),
    ]:
        make_opportunity(owner=me, name=name, expected_close_date=date(2026, 12, day), **fields)
    assert _names(my_day(me)) == ([], ["Dec 10", "Dec 24"], [])


def test_a_deal_in_two_lists(me, my_day, make_opportunity):
    """US3-12."""
    make_opportunity(
        owner=me, name="Both", updated_at=LONG_AGO, expected_close_date=date(2026, 12, 10)
    )
    assert _names(my_day(me)) == ([], ["Both"], ["Both"])


def test_a_follow_up_on_a_closed_opportunity_stays(me, my_day, make_opportunity, follow_up):
    """US3-17, FR-017."""
    closed = {"closed_date": date(2026, 12, 1), "updated_at": LONG_AGO}
    won = make_opportunity(owner=me, name="A", stage="Won", amount=1, **closed)
    lost = make_opportunity(owner=me, name="B", stage="Lost", lost_reason="Price", **closed)
    follow_up("Thank them", opportunity=won)
    follow_up("Ask again", opportunity=lost)
    assert _names(my_day(me)) == (["Thank them", "Ask again"], [], [])


def test_the_order_of_follow_ups_and_overdue_deals(
    me, my_day, make_account, make_opportunity, follow_up
):
    """FR-025, data-model.md "Orders": the date, then the name of the record in ONE list of both kinds
    (upper and lower case are the same), then the id."""
    early, late = date(2026, 12, 10), date(2026, 12, 11)
    deal_b = make_opportunity(owner=me, name="b", expected_close_date=late)
    make_opportunity(owner=me, name="C", expected_close_date=late)
    make_opportunity(owner=me, name="Z", expected_close_date=early)
    account_a = make_account(owner=me, name="A")
    account_c = make_account(owner=me, name="C")
    follow_up("5", late, account=account_c)
    follow_up("3", late, opportunity=deal_b)
    follow_up("4", late, opportunity=deal_b)
    follow_up("2", late, account=account_a)
    follow_up("1", early, account=account_c)
    assert _names(my_day(me))[:2] == (["1", "2", "3", "4", "5"], ["Z", "b", "C"])


@pytest.mark.parametrize("role", ROLES)
def test_only_own_records_for_every_role(
    my_day, make_user, make_account, make_opportunity, make_lead, follow_up, role
):
    """US3-14, FR-020: also an Administrator, a CEO and the Sales Manager of the owner."""
    viewer = make_user(role=role, manager=make_user(role=ROLE_SALES_MANAGER)
                       if role == ROLE_SALES_REP else None)
    manager = viewer if role == ROLE_SALES_MANAGER else make_user(role=ROLE_SALES_MANAGER)
    rep = make_user(role=ROLE_SALES_REP, manager=manager)
    old = {"updated_at": LONG_AGO, "expected_close_date": date(2026, 12, 10)}
    for owner in (viewer, rep):
        make_opportunity(owner=owner, name=f"Deal of {owner.id}", **old)
        follow_up(f"Call for {owner.id}", account=make_account(owner=owner))
        make_lead(owner=owner)
    for user in (viewer, rep):
        deal = f"Deal of {user.id}"
        assert _names(my_day(user)) == ([f"Call for {user.id}"], [deal], [deal])


@pytest.mark.parametrize("role", ROLES)
def test_allowed_of_a_follow_up(my_day, make_user, make_account, make_opportunity, follow_up, role):
    """US3-20, E8: a CEO may not change anything, also not on an own record."""
    user = make_user(role=role, manager=make_user(role=ROLE_SALES_MANAGER)
                     if role == ROLE_SALES_REP else None)
    follow_up("Account", account=make_account(owner=user))
    follow_up("Deal", opportunity=make_opportunity(owner=user))
    may = role != ROLE_CEO
    rows = my_day(user)["follow_ups"]
    assert [row["allowed"] for row in rows] == [{"edit": may, "delete": may}] * 2


def test_the_records_of_an_inactive_owner_are_on_nobodys_screen(
    my_day, make_user, make_opportunity, follow_up
):
    """Edge Cases."""
    gone = make_user(is_active=False)
    deal = make_opportunity(
        owner=gone, updated_at=LONG_AGO, expected_close_date=date(2026, 12, 10)
    )
    logger = make_user()
    follow_up("Call", owner=logger, opportunity=deal)
    assert my_day(logger) == NOTHING


def test_a_deleted_activity_is_gone(client, me, my_day, auth_header, make_account, follow_up):
    """US6-6."""
    activity = follow_up("Call", account=make_account(owner=me))
    assert _names(my_day(me))[0] == ["Call"]
    response = client.delete(f"/api/activities/{activity.id}", headers=auth_header(me))
    assert response.status_code == 204
    assert my_day(me) == NOTHING


@pytest.mark.parametrize("role", [ROLE_ADMINISTRATOR, ROLE_SALES_MANAGER])
def test_four_queries_for_any_number_of_rows(
    client, auth_header, make_user, make_account, make_opportunity, follow_up, test_engine, role
):
    """research.md §7: with 3 and with 30 rows in each list, each on its own record, Account and person who
    logged it. Exactly 4 besides the one of the login, also with `allowed`."""

    def _statements_for(rows):
        user = make_user(role=role)
        for n in range(rows):
            account = make_account(owner=user)
            make_opportunity(
                owner=user, account=make_account(), updated_at=LONG_AGO,
                expected_close_date=TODAY - timedelta(days=n + 1),
            )
            closed = make_opportunity(
                owner=user, account=make_account(), stage="Won", amount=1, closed_date=TODAY
            )
            follow_up("Call", **({"account": account} if n % 2 else {"opportunity": closed}))
        headers = auth_header(user)  # before the counting: it reads the user of the test
        statements = []

        def _record(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement)

        event.listen(test_engine, "before_cursor_execute", _record)
        try:
            response = client.get("/api/my-day", headers=headers)
        finally:
            event.remove(test_engine, "before_cursor_execute", _record)
        assert response.status_code == 200, response.text
        assert [len(part) for part in response.json().values()] == [rows] * 3
        return statements

    small, large = _statements_for(3), _statements_for(30)
    # All statements count, so an owner that is read for each row is found too.
    assert (len(small), len(large)) == (1 + 4, 1 + 4), large
