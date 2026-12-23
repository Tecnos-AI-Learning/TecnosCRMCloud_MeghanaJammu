"""Opportunity stages (003 US1-10, US3, FR-003, FR-013, FR-017, FR-019; research.md §8).

Edit-rules part (phase 2, T020): what an edit (PATCH, endpoint 27) may change on open, Won and
Lost Opportunities, and the 409 answers when the stage changed since the form was opened. Won
and Lost ones are made directly with make_opportunity. Phase 3 adds Won, Lost and reopen.

Rows are read again after db.rollback() (MySQL REPEATABLE READ, research.md §9).
"""

from datetime import date

import pytest

from app.models import Opportunity

OPEN_STAGE = "Choose an open stage."
WON_AMOUNT = "A Won Opportunity must have an amount."
LOST_REASON = "Choose a lost reason."
LOST_NOTE = "Write a note to explain the reason."
ALREADY_CLOSED = {
    "error": {
        "code": "already_closed",
        "message": "This Opportunity is already closed. Reopen it to change its stage.",
    }
}
REOPENED = {
    "error": {
        "code": "reopened_by_someone_else",
        "message": "This Opportunity was reopened by someone else. Open it again to edit it.",
    }
}
CLOSED_ON = date(2026, 12, 1)


@pytest.fixture
def headers(make_user, auth_header):
    return auth_header(make_user())


@pytest.fixture
def make_won(make_opportunity):
    def _make_won(**fields):
        fields.setdefault("amount", 1200000)
        return make_opportunity(stage="Won", closed_date=CLOSED_ON, **fields)

    return _make_won


@pytest.fixture
def make_lost(make_opportunity):
    def _make_lost(**fields):
        fields.setdefault("lost_reason", "Price")
        return make_opportunity(stage="Lost", closed_date=CLOSED_ON, **fields)

    return _make_lost


def _patch(client, headers, opportunity, **body):
    return client.patch(f"/api/opportunities/{opportunity.id}", json=body, headers=headers)


def _saved(db, opportunity):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.get(Opportunity, opportunity.id)


def _field_errors(response):
    assert response.status_code == 422, response.text
    body = response.json()["error"]
    assert body["code"] == "validation_error"
    return body["fields"]


def _values(row):
    """Every value an edit could change, to check that nothing was saved."""
    return (
        row.name, row.account_id, row.stage, row.amount, row.expected_close_date,
        row.description, row.owner_id, row.closed_date, row.lost_reason, row.lost_note,
    )


# ---------------------------------------------------------------------------
# An open one (US1-10)


@pytest.mark.parametrize("stage", ["Won", "Lost"])
def test_an_edit_cannot_close(client, db, headers, make_opportunity, stage):
    opportunity = make_opportunity()
    response = _patch(client, headers, opportunity, opened_stage="New", stage=stage)
    assert _field_errors(response) == {"stage": OPEN_STAGE}
    assert _saved(db, opportunity).stage == "New"


def test_an_open_one_moves_between_open_stages(client, db, headers, make_opportunity):
    opportunity = make_opportunity(stage="Discovery")
    response = _patch(client, headers, opportunity, opened_stage="Discovery", stage="New")
    assert response.status_code == 200
    assert response.json()["probability"] == 10
    assert _saved(db, opportunity).stage == "New"


# ---------------------------------------------------------------------------
# A closed one: every other field can be edited (US3-9, US3-8)


@pytest.mark.parametrize("stage", ["Won", "Lost"])
def test_a_closed_one_keeps_its_stage_and_closed_date(
    client, db, headers, make_won, make_lost, make_account, make_user, stage
):
    opportunity = make_won() if stage == "Won" else make_lost()
    account = make_account()
    owner = make_user()
    response = _patch(
        client,
        headers,
        opportunity,
        opened_stage=stage,
        name="Renamed",
        account_id=account.id,
        amount="300,000",
        expected_close_date="2027-02-14",
        description="Edited after closing.",
        owner_id=owner.id,
        closed_date="2027-01-01",  # ignored
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["stage"], body["is_closed"], body["closed_date"]) == (stage, True, "2026-12-01")
    saved = _saved(db, opportunity)
    assert saved.name == "Renamed"
    assert saved.account_id == account.id
    assert saved.amount == 300000
    assert saved.expected_close_date == date(2027, 2, 14)
    assert saved.description == "Edited after closing."
    assert saved.owner_id == owner.id
    assert (saved.stage, saved.closed_date) == (stage, CLOSED_ON)


# ---------------------------------------------------------------------------
# Lost: reason and note, checked on the values after the edit (US3-10, FR-017)


def test_lost_reason_and_note_are_edited(client, db, headers, make_lost):
    lost = make_lost(lost_reason="Price")
    response = _patch(
        client, headers, lost, opened_stage="Lost", lost_reason="Other", lost_note="  Moved.  "
    )
    assert response.status_code == 200
    assert (response.json()["lost_reason"], response.json()["lost_note"]) == ("Other", "Moved.")
    saved = _saved(db, lost)
    assert (saved.lost_reason, saved.lost_note) == ("Other", "Moved.")


def test_only_other_sent_while_the_saved_note_is_empty(client, db, headers, make_lost):
    lost = make_lost(lost_reason="Price", lost_note=None)
    before = _values(lost)
    response = _patch(client, headers, lost, opened_stage="Lost", lost_reason="Other")
    assert _field_errors(response) == {"lost_note": LOST_NOTE}
    assert _values(_saved(db, lost)) == before


@pytest.mark.parametrize("empty", ["", "   ", None])
def test_only_the_note_emptied_while_the_saved_reason_is_other(
    client, db, headers, make_lost, empty
):
    lost = make_lost(lost_reason="Other", lost_note="Moved to a local supplier.")
    before = _values(lost)
    response = _patch(client, headers, lost, opened_stage="Lost", lost_note=empty)
    assert _field_errors(response) == {"lost_note": LOST_NOTE}
    assert _values(_saved(db, lost)) == before


def test_note_emptied_with_another_reason_is_saved_empty(client, db, headers, make_lost):
    lost = make_lost(lost_reason="Other", lost_note="Old note")
    response = _patch(
        client, headers, lost, opened_stage="Lost", lost_reason="Competitor", lost_note=""
    )
    assert response.status_code == 200
    saved = _saved(db, lost)
    assert (saved.lost_reason, saved.lost_note) == ("Competitor", None)


@pytest.mark.parametrize("reason", ["Unknown", "price", "", None, 5])
def test_unknown_lost_reason(client, db, headers, make_lost, reason):
    lost = make_lost()
    before = _values(lost)
    response = _patch(client, headers, lost, opened_stage="Lost", lost_reason=reason)
    assert _field_errors(response) == {"lost_reason": LOST_REASON}
    assert _values(_saved(db, lost)) == before


def test_lost_fields_for_an_open_or_won_one_are_ignored(
    client, db, headers, make_opportunity, make_won
):
    for opportunity, stage in ((make_opportunity(), "New"), (make_won(), "Won")):
        response = _patch(
            client,
            headers,
            opportunity,
            opened_stage=stage,
            lost_reason="Unknown",
            lost_note="Ignored",
            description="Saved",
        )
        assert response.status_code == 200, response.text
        saved = _saved(db, opportunity)
        assert (saved.lost_reason, saved.lost_note, saved.description) == (None, None, "Saved")


# ---------------------------------------------------------------------------
# Amount of a closed one (US3-11, US1-15, FR-003)


@pytest.mark.parametrize("empty", [None, ""])
def test_a_won_one_must_keep_an_amount(client, db, headers, make_won, empty):
    won = make_won(amount=500)
    response = _patch(client, headers, won, opened_stage="Won", amount=empty)
    assert _field_errors(response) == {"amount": WON_AMOUNT}
    assert _saved(db, won).amount == 500


def test_a_won_one_may_have_amount_zero(client, db, headers, make_won):
    won = make_won(amount=500)
    response = _patch(client, headers, won, opened_stage="Won", amount=0)
    assert response.status_code == 200
    assert response.json()["amount"] == 0
    assert _saved(db, won).amount == 0


def test_a_lost_one_may_have_no_amount(client, db, headers, make_lost):
    lost = make_lost(amount=500)
    response = _patch(client, headers, lost, opened_stage="Lost", amount=None)
    assert response.status_code == 200
    assert _saved(db, lost).amount is None


# ---------------------------------------------------------------------------
# Stage changed since the form was opened (US3-12, US3-13, US3-17, US3-18, FR-019)


def _assert_conflict(response, expected):
    assert response.status_code == 409, response.text
    assert response.json() == expected  # no "fields"


@pytest.mark.parametrize("opened", ["Won", "Lost"])
def test_stage_sent_for_a_closed_one(client, db, headers, make_won, make_lost, opened):
    opportunity = make_won() if opened == "Won" else make_lost()
    before = _values(opportunity)
    response = _patch(
        client, headers, opportunity, opened_stage=opened, stage="Negotiation", name="Changed"
    )
    _assert_conflict(response, ALREADY_CLOSED)
    assert _values(_saved(db, opportunity)) == before


@pytest.mark.parametrize("now", ["Won", "Lost"])
@pytest.mark.parametrize("with_stage", [True, False], ids=["with-stage", "without-stage"])
def test_opened_open_but_now_closed(
    client, db, headers, make_won, make_lost, now, with_stage
):
    opportunity = make_won() if now == "Won" else make_lost()
    before = _values(opportunity)
    body = {"opened_stage": "Proposal", "name": "Changed", "amount": 1}
    if with_stage:
        body["stage"] = "Negotiation"
    response = _patch(client, headers, opportunity, **body)
    _assert_conflict(response, ALREADY_CLOSED)
    assert _values(_saved(db, opportunity)) == before


@pytest.mark.parametrize(
    ("opened", "now"),
    [("Won", "New"), ("Won", "Negotiation"), ("Won", "Lost"), ("Lost", "Won"), ("Lost", "New")],
)
def test_opened_closed_but_now_different(
    client, db, headers, make_opportunity, make_won, make_lost, opened, now
):
    if now == "Won":
        opportunity = make_won()
    elif now == "Lost":
        opportunity = make_lost()
    else:
        opportunity = make_opportunity(stage=now)
    before = _values(opportunity)
    response = _patch(client, headers, opportunity, opened_stage=opened, name="Changed")
    _assert_conflict(response, REOPENED)
    assert _values(_saved(db, opportunity)) == before


def test_opened_won_and_still_won_last_save_wins(client, db, headers, make_won):
    won = make_won(description="First")
    for text in ("Second", "Third"):
        response = _patch(client, headers, won, opened_stage="Won", description=text)
        assert response.status_code == 200
    assert _saved(db, won).description == "Third"


# ---------------------------------------------------------------------------
# Last save wins, field by field (spec Edge Cases)


def test_fields_not_sent_keep_a_colleagues_changes(
    client, db, headers, make_opportunity, make_account, make_user
):
    opportunity = make_opportunity(stage="New")
    colleague_account = make_account()
    colleague_owner = make_user()
    # A colleague saves stage, Account and owner while this user's form is open.
    row = db.get(Opportunity, opportunity.id)
    row.stage = "Proposal"
    row.account_id = colleague_account.id
    row.owner_id = colleague_owner.id
    db.commit()

    response = _patch(
        client,
        headers,
        opportunity,
        opened_stage="New",
        name="Mine",
        amount=700000,
        expected_close_date="2027-04-01",
        description="My text",
    )
    assert response.status_code == 200, response.text
    saved = _saved(db, opportunity)
    assert (saved.stage, saved.account_id, saved.owner_id) == (
        "Proposal",
        colleague_account.id,
        colleague_owner.id,
    )
    assert (saved.name, saved.amount, saved.expected_close_date, saved.description) == (
        "Mine",
        700000,
        date(2027, 4, 1),
        "My text",
    )


# ---------------------------------------------------------------------------
# updated_at


def test_updated_at_changes_on_a_save(client, headers, make_account, clock):
    created = client.post(
        "/api/opportunities",
        json={
            "name": "Kobe",
            "account_id": make_account().id,
            "expected_close_date": "2027-01-20",
        },
        headers=headers,
    ).json()
    assert created["updated_at"] == "2026-12-21T09:00:00Z"
    clock.advance(minutes=5)
    response = client.patch(
        f"/api/opportunities/{created['id']}",
        json={"opened_stage": "New", "description": "Later"},
        headers=headers,
    )
    body = response.json()
    assert body["created_at"] == "2026-12-21T09:00:00Z"
    assert body["updated_at"] == "2026-12-21T09:05:00Z"
