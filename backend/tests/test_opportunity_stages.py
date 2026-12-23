"""Opportunity stages (003 US1-10, US3, US4-7, FR-003, FR-011..FR-013, FR-016..FR-019;
research.md §2, §7, §8).

Edit-rules part (phase 2, T020): what an edit (PATCH, endpoint 27) may change on open, Won and
Lost Opportunities, and the 409 answers when the stage changed since the form was opened. Won
and Lost ones are made directly with make_opportunity.
Won, Lost and reopen part (phase 3, T043): endpoints 30, 31, 32.
Move part (phase 4, T056): endpoint 29, at the end of this file.

Rows are read again after db.rollback() (MySQL REPEATABLE READ, research.md §9). Tests that
check closed_date or is_overdue use the `clock` fixture (today = 2026-12-21 in Japan), never
the PC's real date.
"""

from datetime import date, datetime, timezone

import pytest

from app import clock as app_clock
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


# ===========================================================================
# Won, Lost, reopen: endpoints 30, 31, 32 (phase 3, T043)

NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}
ALREADY_WON = {"error": {"code": "already_won", "message": "This Opportunity is already Won."}}
ALREADY_LOST = {"error": {"code": "already_lost", "message": "This Opportunity is already Lost."}}
ALREADY_OPEN = {"error": {"code": "already_open", "message": "This Opportunity is already open."}}
REOPEN_BEFORE_WON = {
    "error": {
        "code": "reopen_before_won",
        "message": "Reopen this Opportunity before marking it as Won.",
    }
}
REOPEN_BEFORE_LOST = {
    "error": {
        "code": "reopen_before_lost",
        "message": "Reopen this Opportunity before marking it as Lost.",
    }
}
AMOUNT_REQUIRED = {
    "error": {
        "code": "amount_required_for_won",
        "message": "Enter an amount before marking this Opportunity as Won.",
    }
}
NOTE_TOO_LONG = "Note must be at most 1,000 characters."


def _won(client, headers, opportunity, body=None):
    return client.post(
        f"/api/opportunities/{opportunity.id}/won", json=body, headers=headers
    )


def _lost(client, headers, opportunity, **body):
    return client.post(f"/api/opportunities/{opportunity.id}/lost", json=body, headers=headers)


def _reopen(client, headers, opportunity, **body):
    return client.post(
        f"/api/opportunities/{opportunity.id}/reopen", json=body, headers=headers
    )


# ---------------------------------------------------------------------------
# Mark as Won (US3-1, US3-2, FR-016)


def test_won_with_an_amount(client, db, headers, make_opportunity, clock):
    opportunity = make_opportunity(
        stage="Proposal", amount=1200000, expected_close_date=date(2027, 1, 20)
    )
    clock.advance(minutes=5)
    response = _won(client, headers, opportunity)
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["stage"], body["probability"], body["is_closed"]) == ("Won", 100, True)
    assert body["closed_date"] == app_clock.today_jst().isoformat() == "2026-12-21"
    assert body["expected_close_date"] == "2027-01-20"  # unchanged (FR-011)
    assert body["amount"] == 1200000
    assert body["created_at"] == "2026-12-21T09:00:00Z"
    assert body["updated_at"] == "2026-12-21T09:05:00Z"  # changed
    saved = _saved(db, opportunity)
    assert (saved.stage, saved.closed_date) == ("Won", date(2026, 12, 21))
    assert saved.expected_close_date == date(2027, 1, 20)


def test_won_without_an_amount_is_refused(client, db, headers, make_opportunity):
    opportunity = make_opportunity(stage="Negotiation", amount=None)
    before = _values(opportunity)
    response = _won(client, headers, opportunity)
    _assert_conflict(response, AMOUNT_REQUIRED)  # no "fields": a top-level message
    assert _values(_saved(db, opportunity)) == before


def test_won_with_amount_zero(client, db, headers, make_opportunity, clock):
    opportunity = make_opportunity(amount=0)
    response = _won(client, headers, opportunity, {})  # {} works as well as no body
    assert response.status_code == 200, response.text
    assert (response.json()["stage"], response.json()["amount"]) == ("Won", 0)
    assert _saved(db, opportunity).stage == "Won"


def test_won_checks_the_amount_at_the_save(client, db, headers, make_opportunity):
    """spec Edge Cases: the amount emptied by an edit in the meantime -> refused."""
    opportunity = make_opportunity(amount=500)
    response = _patch(client, headers, opportunity, opened_stage="New", amount="")
    assert response.status_code == 200
    _assert_conflict(_won(client, headers, opportunity), AMOUNT_REQUIRED)
    assert _saved(db, opportunity).stage == "New"


# ---------------------------------------------------------------------------
# Mark as Lost (US3-3, US3-4, FR-017)


def test_lost_with_a_reason_and_a_note(client, db, headers, make_opportunity, clock):
    opportunity = make_opportunity(
        stage="Discovery", amount=300, expected_close_date=date(2027, 1, 20)
    )
    response = _lost(
        client, headers, opportunity, lost_reason="Competitor", lost_note="  Chose another.  "
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["stage"], body["probability"], body["is_closed"]) == ("Lost", 0, True)
    assert body["closed_date"] == "2026-12-21"
    assert (body["lost_reason"], body["lost_note"]) == ("Competitor", "Chose another.")
    assert body["expected_close_date"] == "2027-01-20"
    saved = _saved(db, opportunity)
    assert (saved.stage, saved.closed_date) == ("Lost", date(2026, 12, 21))
    assert (saved.lost_reason, saved.lost_note) == ("Competitor", "Chose another.")


@pytest.mark.parametrize("reason", ["Price", "No budget", "Not a good fit"])
def test_lost_note_is_optional_except_for_other(client, db, headers, make_opportunity, reason):
    opportunity = make_opportunity()
    response = _lost(client, headers, opportunity, lost_reason=reason, lost_note="")
    assert response.status_code == 200, response.text
    saved = _saved(db, opportunity)
    assert (saved.stage, saved.lost_reason, saved.lost_note) == ("Lost", reason, None)


@pytest.mark.parametrize(
    "body",
    [{}, {"lost_reason": None}, {"lost_reason": "Unknown"}, {"lost_reason": "price"},
     {"lost_reason": ""}, {"lost_reason": 5}, {"lost_reason": ["Price"]}],
    ids=["missing", "null", "unknown", "lower-case", "empty", "number", "list"],
)
def test_lost_without_a_known_reason(client, db, headers, make_opportunity, body):
    opportunity = make_opportunity()
    before = _values(opportunity)
    response = _lost(client, headers, opportunity, **body)
    assert _field_errors(response) == {"lost_reason": LOST_REASON}
    assert _values(_saved(db, opportunity)) == before


@pytest.mark.parametrize("note", ["", "   ", None, "missing"])
def test_lost_other_needs_a_note(client, db, headers, make_opportunity, note):
    opportunity = make_opportunity()
    before = _values(opportunity)
    body = {"lost_reason": "Other"}
    if note != "missing":
        body["lost_note"] = note
    response = _lost(client, headers, opportunity, **body)
    assert _field_errors(response) == {"lost_note": LOST_NOTE}
    assert _values(_saved(db, opportunity)) == before


def test_lost_note_length(client, db, headers, make_opportunity):
    too_long = make_opportunity()
    before = _values(too_long)
    response = _lost(client, headers, too_long, lost_reason="Price", lost_note="x" * 1001)
    assert _field_errors(response) == {"lost_note": NOTE_TOO_LONG}
    assert _values(_saved(db, too_long)) == before

    just_fits = make_opportunity()
    response = _lost(client, headers, just_fits, lost_reason="Other", lost_note="x" * 1000)
    assert response.status_code == 200
    assert len(_saved(db, just_fits).lost_note) == 1000


# ---------------------------------------------------------------------------
# Won <-> Lost directly, and already Won / Lost / open (US3-5, US3-14, US3-15, FR-019)


def test_won_on_a_lost_one(client, db, headers, make_lost):
    lost = make_lost(amount=500, lost_note="Too expensive")
    before = _values(lost)
    _assert_conflict(_won(client, headers, lost), REOPEN_BEFORE_WON)
    assert _values(_saved(db, lost)) == before


def test_lost_on_a_won_one(client, db, headers, make_won):
    won = make_won()
    before = _values(won)
    _assert_conflict(_lost(client, headers, won, lost_reason="Price"), REOPEN_BEFORE_LOST)
    assert _values(_saved(db, won)) == before


def test_won_on_a_won_one(client, db, headers, make_won):
    won = make_won()
    before = _values(won)
    _assert_conflict(_won(client, headers, won), ALREADY_WON)
    saved = _saved(db, won)
    assert saved.closed_date == CLOSED_ON  # unchanged
    assert _values(saved) == before


def test_lost_on_a_lost_one(client, db, headers, make_lost):
    lost = make_lost(lost_reason="Other", lost_note="Budget moved to next year.")
    before = _values(lost)
    response = _lost(client, headers, lost, lost_reason="Price", lost_note="New note")
    _assert_conflict(response, ALREADY_LOST)
    saved = _saved(db, lost)
    assert (saved.lost_reason, saved.lost_note, saved.closed_date) == (
        "Other",
        "Budget moved to next year.",
        CLOSED_ON,
    )
    assert _values(saved) == before


@pytest.mark.parametrize("now", ["Won", "Lost"])
def test_lost_on_a_closed_one_gives_the_state_message_without_a_reason(
    client, headers, make_won, make_lost, now
):
    """research.md §2: the reason is checked after the state rules."""
    opportunity = make_won() if now == "Won" else make_lost()
    expected = REOPEN_BEFORE_LOST if now == "Won" else ALREADY_LOST
    _assert_conflict(_lost(client, headers, opportunity), expected)


def test_reopen_on_an_open_one(client, db, headers, make_opportunity):
    opportunity = make_opportunity(stage="Discovery")
    before = _values(opportunity)
    _assert_conflict(_reopen(client, headers, opportunity, stage="Proposal"), ALREADY_OPEN)
    assert _saved(db, opportunity).stage == "Discovery"
    assert _values(_saved(db, opportunity)) == before


# ---------------------------------------------------------------------------
# Reopen (US3-6, US3-7, FR-018)


def test_reopen_a_won_one(client, db, headers, make_won, clock):
    past = app_clock.today_jst().replace(day=1)  # Dec 1, before today (Dec 21)
    won = make_won(amount=800000, expected_close_date=past)
    response = _reopen(client, headers, won, stage="Proposal")
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["stage"], body["probability"], body["is_closed"]) == ("Proposal", 50, False)
    assert (body["closed_date"], body["lost_reason"], body["lost_note"]) == (None, None, None)
    assert body["amount"] == 800000  # unchanged
    assert body["expected_close_date"] == past.isoformat()  # unchanged
    assert body["is_overdue"] is True  # open again with a past date
    saved = _saved(db, won)
    assert (saved.stage, saved.closed_date, saved.amount) == ("Proposal", None, 800000)


def test_reopen_a_lost_one_clears_reason_and_note(client, db, headers, make_lost):
    """Also when the screen showed Won (the reopen does not say which closed stage it
    showed; spec Edge Cases, accepted)."""
    lost = make_lost(lost_reason="Other", lost_note="Went quiet.", amount=None)
    response = _reopen(client, headers, lost, stage="New")
    assert response.status_code == 200, response.text
    saved = _saved(db, lost)
    assert (saved.stage, saved.closed_date, saved.lost_reason, saved.lost_note) == (
        "New",
        None,
        None,
        None,
    )
    assert saved.amount is None


@pytest.mark.parametrize(
    "body",
    [{}, {"stage": None}, {"stage": "Won"}, {"stage": "Lost"}, {"stage": "Closed"},
     {"stage": 5}],
    ids=["missing", "null", "won", "lost", "unknown", "number"],
)
def test_reopen_needs_an_open_stage(client, db, headers, make_won, body):
    won = make_won()
    before = _values(won)
    response = _reopen(client, headers, won, **body)
    assert _field_errors(response) == {"stage": OPEN_STAGE}
    assert _values(_saved(db, won)) == before


# ---------------------------------------------------------------------------
# The closed date is set by the app only (US3-8, FR-013)


def test_closed_date_in_a_body_is_ignored(
    client, db, headers, make_opportunity, make_won, clock
):
    won = make_opportunity(amount=1)
    response = _won(client, headers, won, {"closed_date": "2020-01-01"})
    assert response.json()["closed_date"] == "2026-12-21"

    lost = make_opportunity()
    response = _lost(client, headers, lost, lost_reason="Price", closed_date="2020-01-01")
    assert response.json()["closed_date"] == "2026-12-21"

    reopened = make_won()
    response = _reopen(client, headers, reopened, stage="New", closed_date="2020-01-01")
    assert response.json()["closed_date"] is None

    assert _saved(db, won).closed_date == date(2026, 12, 21)
    assert _saved(db, lost).closed_date == date(2026, 12, 21)
    assert _saved(db, reopened).closed_date is None


@pytest.mark.parametrize("action", ["won", "lost"])
def test_closed_date_is_the_date_in_japan(client, db, headers, make_opportunity, clock, action):
    """spec Edge Cases: 00:30 JST on Dec 23 is still Dec 22 in UTC -> closed date Dec 23."""
    clock.now = datetime(2026, 12, 22, 15, 30, tzinfo=timezone.utc)
    opportunity = make_opportunity(amount=1)
    if action == "won":
        response = _won(client, headers, opportunity)
    else:
        response = _lost(client, headers, opportunity, lost_reason="Price")
    assert response.status_code == 200, response.text
    assert response.json()["closed_date"] == "2026-12-23"
    assert _saved(db, opportunity).closed_date == date(2026, 12, 23)


@pytest.mark.parametrize("action", ["won", "lost"])
def test_a_closed_one_is_never_overdue(client, headers, make_opportunity, clock, action):
    """US3-16: an expected close date in the past does not make a closed one overdue."""
    past = app_clock.today_jst().replace(day=1)
    opportunity = make_opportunity(amount=1, expected_close_date=past)
    page = client.get(f"/api/opportunities/{opportunity.id}", headers=headers).json()
    assert page["is_overdue"] is True  # still open
    if action == "won":
        response = _won(client, headers, opportunity)
    else:
        response = _lost(client, headers, opportunity, lost_reason="Price")
    assert response.json()["is_overdue"] is False
    listed = client.get("/api/opportunities", headers=headers).json()
    assert [item["is_overdue"] for item in listed] == [False]


# ---------------------------------------------------------------------------
# Deleted by someone else (US4-7)


@pytest.mark.parametrize("action", ["won", "lost", "reopen"])
def test_actions_on_a_deleted_one(client, headers, make_opportunity, action):
    stage = "Won" if action == "reopen" else "New"
    opportunity = make_opportunity(stage=stage, amount=1)
    assert client.delete(f"/api/opportunities/{opportunity.id}", headers=headers).status_code == 204
    body = {"lost": {"lost_reason": "Price"}, "reopen": {"stage": "New"}}.get(action)
    response = client.post(
        f"/api/opportunities/{opportunity.id}/{action}", json=body, headers=headers
    )
    assert response.status_code == 404
    assert response.json() == NOT_FOUND
    # Nothing created again: still not found, and the list is empty.
    assert client.get(f"/api/opportunities/{opportunity.id}", headers=headers).status_code == 404
    assert client.get("/api/opportunities", headers=headers).json() == []


# ===========================================================================
# Move: endpoint 29 (phase 4, T056; US2-6, US2-13, US2-17, US4-7, FR-019, FR-023;
# research.md §7). Only "open or closed" is checked; the stage the board showed is not sent.


def _move(client, headers, opportunity, **body):
    return client.post(f"/api/opportunities/{opportunity.id}/move", json=body, headers=headers)


def test_move_changes_only_the_stage(client, db, headers, make_opportunity, make_user, clock):
    """US2-6 (API) and spec Edge Cases: the date, amount and owner do not change."""
    owner = make_user()
    opportunity = make_opportunity(
        owner=owner, stage="New", amount=1200000, expected_close_date=date(2027, 1, 20)
    )
    clock.advance(minutes=5)
    response = _move(client, headers, opportunity, stage="Proposal")
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["stage"], body["probability"], body["is_closed"]) == ("Proposal", 50, False)
    assert (body["amount"], body["expected_close_date"]) == (1200000, "2027-01-20")
    assert body["owner"]["id"] == owner.id
    assert body["closed_date"] is None
    assert body["updated_at"] == "2026-12-21T09:05:00Z"
    saved = _saved(db, opportunity)
    assert (saved.stage, saved.amount, saved.expected_close_date, saved.owner_id) == (
        "Proposal",
        1200000,
        date(2027, 1, 20),
        owner.id,
    )


def test_move_to_the_same_stage_saves_nothing(client, db, headers, make_opportunity, clock):
    """US2-17 (API), research.md §7: 200, nothing saved, updated_at unchanged."""
    opportunity = make_opportunity(stage="Discovery")
    before = _values(opportunity)
    updated_before = opportunity.updated_at
    clock.advance(minutes=5)
    response = _move(client, headers, opportunity, stage="Discovery")
    assert response.status_code == 200, response.text
    assert response.json()["stage"] == "Discovery"
    assert response.json()["updated_at"] == "2026-12-21T09:00:00Z"
    saved = _saved(db, opportunity)
    assert _values(saved) == before
    assert saved.updated_at == updated_before


@pytest.mark.parametrize("closed", ["Won", "Lost"])
def test_move_of_a_closed_one_is_refused(
    client, db, headers, make_won, make_lost, closed
):
    """US2-13 (API), FR-019: a move never reopens; only an explicit reopen does."""
    opportunity = make_won() if closed == "Won" else make_lost()
    before = _values(opportunity)
    _assert_conflict(_move(client, headers, opportunity, stage="Discovery"), ALREADY_CLOSED)
    assert _values(_saved(db, opportunity)) == before


@pytest.mark.parametrize(
    "body",
    [{}, {"stage": None}, {"stage": "Won"}, {"stage": "Lost"}, {"stage": "Closed"},
     {"stage": 5}, {"stage": ["New"]}],
    ids=["missing", "null", "won", "lost", "unknown", "number", "list"],
)
def test_move_needs_an_open_stage(client, db, headers, make_opportunity, body):
    opportunity = make_opportunity(stage="New")
    before = _values(opportunity)
    response = _move(client, headers, opportunity, **body)
    assert _field_errors(response) == {"stage": OPEN_STAGE}
    assert _values(_saved(db, opportunity)) == before


def test_two_moves_between_open_stages_the_later_wins(client, db, headers, make_opportunity):
    """spec Edge Cases "Between open stages": B moves the card to Proposal; A, whose board
    still shows it in New, moves it to Discovery. Both are accepted; the later one wins."""
    opportunity = make_opportunity(stage="New")
    first = _move(client, headers, opportunity, stage="Proposal")
    second = _move(client, headers, opportunity, stage="Discovery")
    assert (first.status_code, second.status_code) == (200, 200)
    assert second.json()["stage"] == "Discovery"
    assert _saved(db, opportunity).stage == "Discovery"


def test_move_of_a_deleted_one(client, headers, make_opportunity):
    """US4-7: 404, and nothing is created again."""
    opportunity = make_opportunity(stage="New")
    assert client.delete(f"/api/opportunities/{opportunity.id}", headers=headers).status_code == 204
    response = _move(client, headers, opportunity, stage="Discovery")
    assert response.status_code == 404
    assert response.json() == NOT_FOUND
    assert client.get("/api/opportunities", headers=headers).json() == []
