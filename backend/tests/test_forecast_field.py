"""The field Forecast of an Opportunity (specs/007-expected-revenue: US1, FR-001, FR-003 to FR-005, FR-021;
contracts/api.md "Changed endpoints of 003"; research.md §3). The calculation is in test_expected_revenue.py.
"""

from datetime import date

import pytest

from app.models import ROLE_CEO, ROLE_SALES_MANAGER, ROLE_SALES_REP
from app.models.opportunity import DEFAULT_FORECAST, FORECASTS, Opportunity

MESSAGE = "Choose a Forecast from the list."
WRONG = ["Best Case", "commit", "Commit ", "", None, 1, True, ["Commit"], {"a": 1}]
CLOSED = {
    "Won": {"stage": "Won", "amount": 1000, "closed_date": date(2026, 12, 20)},
    "Lost": {"stage": "Lost", "closed_date": date(2026, 12, 20), "lost_reason": "Price"},
}


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    return clock


@pytest.fixture
def ken(make_user):
    mari = make_user(full_name="Mari Abe", role=ROLE_SALES_MANAGER)
    return make_user(full_name="Ken Mori", role=ROLE_SALES_REP, manager=mari)


@pytest.fixture
def headers(ken, auth_header):
    return auth_header(ken)


@pytest.fixture
def account(ken, make_account):
    return make_account(owner=ken)


@pytest.fixture
def deal(ken, account, make_opportunity):
    """deal(stage="Won", ...) -> a deal of Ken."""
    return lambda **values: make_opportunity(owner=ken, account=account, **values)


@pytest.fixture
def saved(db):
    """saved(id) -> every column of the Opportunity as it is in the database now."""

    def _saved(opportunity_id: int) -> dict:
        db.rollback()  # a new transaction, so it reads what the request has saved
        row = db.get(Opportunity, opportunity_id)
        return {column.name: getattr(row, column.name) for column in Opportunity.__table__.columns}

    return _saved


def _refused(response):
    assert response.status_code == 422, response.text
    error = response.json()["error"]
    assert (error["code"], error["fields"]) == ("validation_error", {"forecast": MESSAGE})


def _new(account, **values):
    return {"name": "Kobe renewal", "account_id": account.id, "expected_close_date": "2027-01-20"} | values


# ---------------------------------------------------------------------------
# Create and edit (T004)


def test_the_list():
    assert FORECASTS == ("By stage", "Commit", "Not counted")
    assert DEFAULT_FORECAST == "By stage"


@pytest.mark.parametrize("sent", [*FORECASTS, "missing"])
def test_create(client, headers, account, saved, sent):
    """US1-1, US1-3, FR-001."""
    values = {} if sent == "missing" else {"forecast": sent}
    response = client.post("/api/opportunities", headers=headers, json=_new(account, **values))
    assert response.status_code == 201, response.text
    expected = "By stage" if sent == "missing" else sent
    body = response.json()
    assert body["forecast"] == expected
    assert saved(body["id"])["forecast"] == expected
    page = client.get(f"/api/opportunities/{body['id']}", headers=headers)
    assert page.json()["forecast"] == expected


@pytest.mark.parametrize("value", WRONG)
def test_create_with_a_wrong_value(client, headers, account, db, value):
    """US1-4, FR-003."""
    _refused(client.post("/api/opportunities", headers=headers, json=_new(account, forecast=value)))
    db.rollback()
    assert db.query(Opportunity).count() == 0


@pytest.mark.parametrize("value", FORECASTS)
def test_edit_only_the_forecast(client, headers, deal, saved, value):
    """US1-2: nothing else changes."""
    start = "By stage" if value == "Commit" else "Commit"
    opportunity_id = deal(stage="Proposal", amount=500, description="Pilot", forecast=start).id
    before = saved(opportunity_id)
    response = client.patch(
        f"/api/opportunities/{opportunity_id}",
        headers=headers,
        json={"opened_stage": "Proposal", "forecast": value},
    )
    assert response.status_code == 200, response.text
    assert response.json()["forecast"] == value
    after = saved(opportunity_id)
    assert after == before | {"forecast": value, "updated_at": after["updated_at"]}


def test_edit_without_a_forecast(client, headers, deal, saved):
    """US1-3."""
    opportunity_id = deal(forecast="Commit").id
    response = client.patch(
        f"/api/opportunities/{opportunity_id}",
        headers=headers,
        json={"opened_stage": "New", "name": "New name"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["forecast"] == "Commit"
    assert (saved(opportunity_id)["name"], saved(opportunity_id)["forecast"]) == ("New name", "Commit")


@pytest.mark.parametrize("stage", ["New", "Won", "Lost"])
@pytest.mark.parametrize("value", WRONG)
def test_edit_with_a_wrong_value(client, headers, deal, saved, stage, value):
    """US1-4, US1-10, FR-003: the same for an open and a closed deal."""
    opportunity_id = deal(**CLOSED.get(stage, {"stage": stage}), forecast="Commit").id
    before = saved(opportunity_id)
    _refused(
        client.patch(
            f"/api/opportunities/{opportunity_id}",
            headers=headers,
            json={"opened_stage": stage, "name": "New name", "forecast": value},
        )
    )
    assert saved(opportunity_id) == before


# ---------------------------------------------------------------------------
# Closed deals, actions, Convert, rights, lists (T005)


@pytest.mark.parametrize("stage", ["Won", "Lost"])
def test_edit_of_a_closed_deal_ignores_a_valid_forecast(client, headers, deal, saved, stage):
    """US1-10, FR-004, D21."""
    opportunity_id = deal(**CLOSED[stage], forecast="Not counted").id
    response = client.patch(
        f"/api/opportunities/{opportunity_id}",
        headers=headers,
        json={"opened_stage": stage, "name": "New name", "forecast": "Commit"},
    )
    assert response.status_code == 200, response.text
    assert (response.json()["name"], response.json()["forecast"]) == ("New name", "Not counted")
    after = saved(opportunity_id)
    assert (after["name"], after["forecast"]) == ("New name", "Not counted")


def test_a_form_that_is_older_than_the_close(client, headers, deal, saved):
    """US1-6: opened as open, closed at the save."""
    opportunity_id = deal(**CLOSED["Won"]).id
    before = saved(opportunity_id)
    response = client.patch(
        f"/api/opportunities/{opportunity_id}",
        headers=headers,
        json={"opened_stage": "New", "forecast": "Commit"},
    )
    assert (response.status_code, response.json()["error"]["code"]) == (409, "already_closed")
    assert saved(opportunity_id) == before


@pytest.mark.parametrize(
    ("action", "body"),
    [("move", {"stage": "Proposal"}), ("won", None), ("lost", {"lost_reason": "Price"})],
)
def test_move_won_and_lost_keep_it(client, headers, deal, saved, action, body):
    """FR-004, D11."""
    opportunity_id = deal(amount=1000, forecast="Commit").id
    response = client.post(f"/api/opportunities/{opportunity_id}/{action}", headers=headers, json=body)
    assert response.status_code == 200, response.text
    assert response.json()["forecast"] == "Commit"
    assert saved(opportunity_id)["forecast"] == "Commit"


@pytest.mark.parametrize("stage", ["Won", "Lost"])
def test_reopen_sets_by_stage(client, headers, deal, saved, stage):
    """US1-5, FR-004."""
    opportunity_id = deal(**CLOSED[stage], forecast="Commit").id
    response = client.post(
        f"/api/opportunities/{opportunity_id}/reopen", headers=headers, json={"stage": "Negotiation"}
    )
    assert response.status_code == 200, response.text
    assert response.json()["forecast"] == "By stage"
    assert saved(opportunity_id)["forecast"] == "By stage"


def test_convert_gives_by_stage(client, headers, ken, make_lead, db):
    """US1-7, FR-001."""
    lead = make_lead(owner=ken)
    response = client.post(
        f"/api/leads/{lead.id}/convert",
        headers=headers,
        json={
            "account_choice": "new",
            "contact_choice": "new",
            "opportunity": {"name": "Kobe renewal", "expected_close_date": "2027-02-15"},
        },
    )
    assert response.status_code == 200, response.text
    db.rollback()
    assert db.query(Opportunity).one().forecast == "By stage"


def test_a_ceo_reads_it_and_may_not_change_it(client, auth_header, make_user, deal, saved):
    """US1-9, FR-005."""
    sato = auth_header(make_user(full_name="Sato Ito", role=ROLE_CEO))
    opportunity_id = deal(forecast="Commit").id
    path = f"/api/opportunities/{opportunity_id}"
    assert client.get(path, headers=sato).json()["forecast"] == "Commit"
    response = client.patch(path, headers=sato, json={"opened_stage": "New", "forecast": "Not counted"})
    assert (response.status_code, response.json()["error"]["code"]) == (403, "forbidden")
    assert saved(opportunity_id)["forecast"] == "Commit"


def test_the_list_and_the_board_do_not_have_it(client, headers, deal):
    """FR-021, D16."""
    opportunity_id = deal(forecast="Commit").id
    (row,) = client.get("/api/opportunities", headers=headers).json()
    board = client.get("/api/opportunities/board", headers=headers).json()
    (card,) = [card for column in board["columns"] for card in column["cards"]]
    assert row["id"] == card["id"] == opportunity_id
    assert "forecast" not in row
    assert "forecast" not in card
