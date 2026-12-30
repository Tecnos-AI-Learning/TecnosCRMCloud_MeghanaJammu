"""The Activities page: endpoint 57, GET /api/activities/recent (specs/013-activities-page US1, US2, US3;
FR-002 to FR-004, FR-007, FR-008, FR-010 to FR-014, FR-021; contracts/api.md; research.md §1 to §6).

Part 1: the list. Part 2: "Show more". Part 3: the filters. Part 4: refusals. Part 5: the total number (D17, D18).

The expected order is always worked out here, in Python, from the saved rows (`_in_order`), never taken from
an answer. "Today" is 2026-12-21 (the `clock` fixture), never the PC's date. Every role with every filter is
in test_role_matrix.py, the time in test_recent_activities_timing.py.
"""

import random
from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import delete, event, select

from app.models import (
    ROLE_ADMINISTRATOR,
    ROLE_CEO,
    ROLE_SALES_MANAGER,
    ROLE_SALES_REP,
    Activity,
    Opportunity,
)

URL = "/api/activities/recent"
TODAY = date(2026, 12, 21)
SIX = datetime(2026, 12, 21, 6, 0, 0, tzinfo=timezone.utc)
TYPES = ("Call", "Visit", "Email", "Note")
NOTHING = {"activities": [], "next": None, "total": 0}
NOTHING_MORE = {"activities": [], "next": None, "total": None}  # the same with `after`
FORBIDDEN = {"error": {"code": "forbidden", "message": "You do not have permission to do this."}}

VIEW_MESSAGE = "Choose a group from the list."
TYPE_MESSAGE = "Choose a type from the list."
AFTER_MESSAGE = "This place in the list is not valid. Please open this page again."


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    return clock


@pytest.fixture
def mari(make_user):
    return make_user(full_name="Mari Sun", role=ROLE_SALES_MANAGER)


@pytest.fixture
def ken(make_user, mari):
    return make_user(full_name="Ken Sun", role=ROLE_SALES_REP, manager=mari)


@pytest.fixture
def taro(make_user):
    """A Sales Rep of nobody's team: Ken and Mari never see Taro's records."""
    return make_user(full_name="Taro Sun", role=ROLE_SALES_REP)


@pytest.fixture
def get(client, auth_header):
    """get(user, **params) -> the answer, after the checks that every answer must pass."""

    def _get(user, **params):
        response = client.get(URL, params=params, headers=auth_header(user))
        assert response.status_code == 200, response.text
        answer = response.json()
        assert set(answer) == {"activities", "next", "total"}
        assert len(answer["activities"]) <= 50
        assert answer["next"] is None or len(answer["activities"]) == 50
        if "after" in params:
            assert answer["total"] is None  # D18: "Show more" does not count again
        else:
            assert type(answer["total"]) is int
            if answer["next"] is None:
                assert answer["total"] == len(answer["activities"])
            else:
                assert answer["total"] > 50
        return answer

    return _get


@pytest.fixture
def walk(get):
    """walk(user, **params) -> every answer from the first (or from `after`) to the last one, as "Show more"
    asks for them: `next` is sent back unchanged."""

    def _walk(user, **params):
        answers = [get(user, **params)]
        while answers[-1]["next"] is not None:
            assert len(answers) < 10, "the list does not end"
            answers.append(get(user, **{**params, "after": answers[-1]["next"]}))
        return answers

    return _walk


def _ids(*answers):
    return [row["id"] for answer in answers for row in answer["activities"]]


def _row(record, logger, *, day=TODAY, at=SIX, type="Call", text="x"):
    """One row for bulk_insert, on an Account or an Opportunity."""
    is_opportunity = isinstance(record, Opportunity)
    return {
        "type": type,
        "activity_date": day,
        "text": text,
        "owner_id": logger.id,
        "account_id": None if is_opportunity else record.id,
        "opportunity_id": record.id if is_opportunity else None,
        "created_at": at,
        "updated_at": at,
    }


def _in_order(db, *conditions):
    """The saved Activities in the order of FR-002, sorted here and not by the database."""
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    rows = db.execute(
        select(
            Activity.id, Activity.activity_date, Activity.created_at, Activity.text, Activity.account_id
        ).where(*conditions)
    ).all()
    return sorted(rows, key=_key, reverse=True)


def _key(row):
    return (row.activity_date, row.created_at, row.id)


def _delete(db, ids):
    db.execute(delete(Activity).where(Activity.id.in_(list(ids))))
    db.commit()


# ===========================================================================
# Part 1: the list (US1)


def test_newest_first_in_one_list(get, ken, make_account, make_opportunity, make_activity):
    """US1-2, FR-002: by date, then by the time of logging with its microseconds, then by id. They are saved
    in another order, so the id alone gives a wrong list."""
    account, other = make_account(owner=ken), make_account(owner=ken)
    opportunity = make_opportunity(owner=ken, account=account)
    for text, record, day, at in [
        ("2: later by microseconds", {"account": other}, 21, SIX.replace(microsecond=2)),
        ("1: logged later", {"opportunity": opportunity}, 21, SIX + timedelta(hours=1)),
        ("4: the same time, lower id", {"account": account}, 21, SIX.replace(microsecond=1)),
        ("3: the same time, higher id", {"opportunity": opportunity}, 21, SIX.replace(microsecond=1)),
        ("6: an old date, logged last", {"account": account}, 10, SIX + timedelta(hours=2)),
        ("5: the day before", {"account": other}, 20, SIX - timedelta(days=1)),
    ]:
        make_activity(owner=ken, **record, text=text, activity_date=date(2026, 12, day), created_at=at)
    texts = [row["text"] for row in get(ken)["activities"]]
    assert [text[0] for text in texts] == ["1", "2", "3", "4", "5", "6"]


def test_the_exact_answer(get, ken, mari, make_account, make_opportunity, make_activity):
    """US1-3, US1-5, FR-003, FR-004: the Activity of 009 without `allowed`. The Account of the Opportunity is
    Taro's and hidden from Ken: every value of the answer is named here, so nothing about it can be in it."""
    own = make_account(owner=ken, name="Kobe Steel")
    hidden = make_account(name="Secret Works")
    deal = make_opportunity(owner=ken, account=hidden, name="Renewal")
    first = make_activity(
        owner=mari, opportunity=deal, type="Visit", text="Showed the plan.\nAgain.",
        next_action="Send the offer", due_date=date(2026, 12, 28), is_done=True,
        created_at=SIX.replace(microsecond=123456), updated_at=SIX + timedelta(hours=1),
    )
    second = make_activity(
        owner=ken, account=own, type="Note", text="Quiet.", activity_date=date(2026, 12, 20),
        created_at=SIX, updated_at=SIX,
    )
    kens = {"id": ken.id, "full_name": "Ken Sun", "is_active": True}
    assert get(ken) == {
        "activities": [
            {
                "id": first.id,
                "type": "Visit",
                "activity_date": "2026-12-21",
                "text": "Showed the plan.\nAgain.",
                "next_action": "Send the offer",
                "due_date": "2026-12-28",
                "is_done": True,
                "logged_by": {"id": mari.id, "full_name": "Mari Sun"},
                "record": {"type": "opportunity", "id": deal.id, "name": "Renewal", "owner": kens},
                "created_at": "2026-12-21T06:00:00Z",
                "updated_at": "2026-12-21T07:00:00Z",
            },
            {
                "id": second.id,
                "type": "Note",
                "activity_date": "2026-12-20",
                "text": "Quiet.",
                "next_action": None,
                "due_date": None,
                "is_done": False,
                "logged_by": {"id": ken.id, "full_name": "Ken Sun"},
                "record": {"type": "account", "id": own.id, "name": "Kobe Steel", "owner": kens},
                "created_at": "2026-12-21T06:00:00Z",
                "updated_at": "2026-12-21T06:00:00Z",
            },
        ],
        "next": None,
        "total": 2,
    }


def test_an_inactive_person_who_logged_is_still_named(
    get, db, ken, mari, make_account, make_activity
):
    """US1-8."""
    make_activity(owner=mari, account=make_account(owner=ken))
    mari.is_active = False
    db.commit()
    (row,) = get(ken)["activities"]
    assert row["logged_by"] == {"id": mari.id, "full_name": "Mari Sun"}


def test_nothing_to_show(get, ken, taro, make_account, make_opportunity, make_activity):
    """US1-10, FR-008: the same answer without any Activity and with hidden ones only, also with one that Ken
    logged himself."""
    assert get(ken) == NOTHING
    account = make_account(owner=taro)
    make_activity(owner=ken, account=account)
    make_activity(owner=taro, opportunity=make_opportunity(owner=taro, account=account))
    assert get(ken) == get(ken, view="mine") == get(ken, type="Call") == NOTHING
    assert len(get(taro)["activities"]) == get(taro)["total"] == 2


def test_the_number_of_queries_does_not_grow(
    get, mari, make_user, make_account, make_opportunity, make_activity, test_engine
):
    """research.md §5: 3 entries, then 50 (of 60) on more records, with more owners and people who logged. The
    total number is one of these queries; a request with `after` does not count (D18), so it needs one less."""

    def _log(number):
        owner = make_user(role=ROLE_SALES_REP, manager=mari)
        account = make_account(owner=owner)
        for n in range(number):
            record = {"opportunity": make_opportunity(owner=owner, account=account)} if n % 2 else {
                "account": account}
            make_activity(owner=make_user(), **record)

    def _statements(expected, **params):
        statements = []

        def _record(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement)

        event.listen(test_engine, "before_cursor_execute", _record)
        try:
            answer = get(mari, **params)
        finally:
            event.remove(test_engine, "before_cursor_execute", _record)
        assert len(answer["activities"]) == expected
        return len(statements)

    _log(3)
    few = _statements(3)
    for _ in range(19):
        _log(3)
    assert _statements(50) == few
    # Both right after another request: a commit in between would make the session read Mari once more.
    place = get(mari)["next"]
    assert _statements(10, after=place) == _statements(50) - 1


# ===========================================================================
# Part 2: "Show more" (US3)

# Two lists of (date, time), each in the order of FR-002. In both the first 107 have the same date and the same
# second, so `created_at` of the answers is the same for all of them.
_OLDER = [(date(2026, 12, 20), SIX + timedelta(hours=n)) for n in range(13, 0, -1)]
TRAPS = {
    # The 46th to the 57th and the 98th to the 107th have exactly the same time.
    "the same time": [(TODAY, SIX.replace(microsecond=m)) for m in (
        *range(999_999, 999_954, -1), *[500_000] * 12, *range(400_000, 399_960, -1), *[0] * 10)] + _OLDER,
    # Only the microseconds tell the 50th from the 51st.
    "other microseconds": [
        (TODAY, SIX.replace(microsecond=m)) for m in range(999_999, 999_892, -1)] + _OLDER,
}


@pytest.mark.parametrize("trap", TRAPS)
def test_entries_of_the_same_second(walk, db, ken, make_account, bulk_insert, trap):
    """SC-003, EC "same time", research.md §2: nothing twice and nothing missing on both sides of the 50th and
    the 100th entry. Saved in a mixed order, so the ids do not follow the times."""
    account = make_account(owner=ken)
    rows = [_row(account, ken, day=day, at=at) for day, at in TRAPS[trap]]
    random.Random(13).shuffle(rows)
    bulk_insert(Activity, rows)

    expected = _in_order(db)
    # The trap is really there.
    assert len(expected) == 120
    for last, following in ((expected[49], expected[50]), (expected[99], expected[100])):
        assert (last.created_at == following.created_at) is (trap == "the same time")
        assert last.created_at.replace(microsecond=0) == following.created_at.replace(microsecond=0)

    answers = walk(ken)
    assert _ids(*answers) == [row.id for row in expected]
    assert [len(answer["activities"]) for answer in answers] == [50, 50, 20]
    assert answers[0]["total"] == 120
    assert {row["created_at"] for row in answers[0]["activities"]} == {"2026-12-21T06:00:00Z"}


def test_next_is_the_exact_place_of_the_last_entry(get, db, ken, make_account, bulk_insert):
    """contracts/api.md: date, time in UTC with all six digits of the microseconds, id."""
    account = make_account(owner=ken)
    bulk_insert(Activity, [
        _row(account, ken, day=date(2026, 12, 9), at=SIX.replace(microsecond=45)) for _ in range(51)
    ])
    last = _in_order(db)[49]
    assert get(ken)["next"] == f"2026-12-09.20261221060000000045.{last.id}"


@pytest.mark.parametrize("params", [{}, {"type": "Visit"}, {"view": "mine"}, {"view": "mine", "type": "Visit"}],
                         ids=["no filter", "Visit", "mine", "mine and Visit"])
@pytest.mark.parametrize(
    ("number", "sizes"),
    [(0, [0]), (1, [1]), (50, [50]), (51, [50, 1]), (100, [50, 50]), (120, [50, 50, 20])],
)
def test_the_size_of_every_step(walk, db, ken, mari, make_account, bulk_insert, number, sizes, params):
    """US3-1, US3-2, US3-4, FR-013: with a filter, others that do not match are before, between and after. The
    first answer has the number of all that match, every later one has none (D17, D18)."""
    account = make_account(owner=ken)
    rows = []
    for n in range(number):
        at = SIX - timedelta(minutes=n)
        rows.append(_row(account, ken, type="Visit", at=at, text="match"))
        if "type" in params:
            rows.append(_row(account, ken, type="Call", at=at, text="another type"))
        if "view" in params:
            rows.append(_row(account, mari, type="Visit", at=at, text="logged by Mari"))
    if params:
        rows += [_row(account, mari, type="Note", day=day, text="no match")
                 for day in (date(2026, 12, 22), date(2026, 12, 1))]
    if rows:
        bulk_insert(Activity, rows)
    answers = walk(ken, **params)
    assert [len(answer["activities"]) for answer in answers] == sizes
    assert [answer["total"] for answer in answers] == [number] + [None] * (len(sizes) - 1)
    assert _ids(*answers) == [row.id for row in _in_order(db, Activity.text == "match")]


@pytest.mark.parametrize("number", [50, 120])
def test_hidden_ones_change_nothing(
    walk, db, ken, taro, make_account, make_opportunity, bulk_insert, number
):
    """US3-3, FR-008, SC-002: hidden ones before, between (also with the same time) and after the visible ones.
    Every answer, with `next`, is the same after they are deleted. Ken logged half of the hidden ones."""
    own, hidden = make_account(owner=ken), make_account(owner=taro)
    hidden_deal = make_opportunity(owner=taro, account=own)  # Ken sees its Account, but not the Opportunity
    rows = []
    for n in range(number):
        at = SIX - timedelta(minutes=n)
        rows.append(_row(own, ken if n % 3 else taro, at=at, type=TYPES[n % 4]))
        rows.append(_row(hidden if n % 2 else hidden_deal, ken if n % 4 < 2 else taro, at=at,
                         type=TYPES[n % 4], text="hidden"))
    for day in (date(2026, 12, 22), date(2026, 12, 1)):
        rows += [_row(record, ken, day=day, type=type_, text="hidden")
                 for record in (hidden, hidden_deal) for type_ in TYPES for _ in range(8)]
    random.Random(13).shuffle(rows)
    bulk_insert(Activity, rows)

    choices = [{}, {"view": "mine"}, {"type": "Visit"}, {"view": "mine", "type": "Visit"}]
    with_hidden = [walk(ken, **params) for params in choices]
    assert len(with_hidden[0]) == (1 if number == 50 else 3)
    assert with_hidden[0][0]["total"] == number  # and the same without the hidden ones, below
    assert _ids(*with_hidden[0]) == [row.id for row in _in_order(db, Activity.text != "hidden")]

    _delete(db, [row.id for row in _in_order(db, Activity.text == "hidden")])
    assert [walk(ken, **params) for params in choices] == with_hidden


# Changes between two steps ---------------------------------------------------


@pytest.fixture
def long_list(db, ken, make_account, bulk_insert):
    """120 Activities of Ken, always three with the same time; the 49th to the 51st are such a group. The 50th is
    alone on the Account "last"; some before and after it are on "some"; all others are on "main"."""
    accounts = {name: make_account(owner=ken, name=name) for name in ("main", "some", "last")}
    bulk_insert(Activity, [
        _row(accounts["main"], ken, at=SIX - timedelta(microseconds=n // 3)) for n in range(120)
    ])
    ordered = [row.id for row in _in_order(db)]
    for name, places in (("last", [50]), ("some", [3, 49, 51, 52, 70, 101, 120])):
        for place in places:
            db.get(Activity, ordered[place - 1]).account_id = accounts[name].id
    db.commit()
    return accounts


@pytest.mark.parametrize(
    "change", ["logged", "some deleted", "some hidden", "last deleted", "last hidden"]
)
def test_a_change_between_two_steps(
    get, walk, db, ken, taro, bulk_insert, long_list, change
):
    """US3-5, US3-6, FR-014, SC-003: no entry twice, and every one that was visible the whole time is there, at
    its right place. A new one that belongs above is not in the next step."""
    before = _in_order(db)
    first = get(ken)
    assert _ids(first) == [row.id for row in before[:50]]
    last = before[49]

    gone = set()
    if change == "logged":
        bulk_insert(Activity, [
            _row(long_list["main"], ken, at=SIX + timedelta(hours=1), text="above"),
            _row(long_list["main"], ken, day=date(2026, 12, 1), at=SIX + timedelta(hours=1), text="below"),
        ])
    elif change == "some deleted":
        gone = {before[n].id for n in (0, 20, 50, 51, 80, 119)}
        _delete(db, gone)
    elif change == "last deleted":
        gone = {last.id}
        _delete(db, gone)
    else:
        account = long_list[change.split()[0]]
        gone = {row.id for row in before if row.account_id == account.id}
        account.owner_id = taro.id
        db.commit()
    assert (last.id in gone) is change.startswith("last")

    rest = _ids(*walk(ken, after=first["next"]))
    expected = [row for row in _in_order(db) if row.id not in gone and _key(row) < _key(last)]
    assert rest == [row.id for row in expected]
    assert not set(rest) & set(_ids(first))
    assert {row.id for row in before} - gone <= {*_ids(first), *rest}
    if change == "logged":
        assert expected[-1].text == "below" and len(rest) == 71


@pytest.mark.parametrize("how", ["deleted", "hidden"])
def test_all_older_ones_are_gone(get, db, ken, taro, make_account, bulk_insert, how):
    """EC "all older ones gone", D13: the next step is empty and says nothing about them."""
    new, old = make_account(owner=ken), make_account(owner=ken)
    bulk_insert(Activity, [_row(new, ken) for _ in range(50)])
    bulk_insert(Activity, [_row(old, ken, day=date(2026, 12, 1)) for _ in range(10)])
    place = get(ken)["next"]
    assert len(get(ken, after=place)["activities"]) == 10
    if how == "deleted":
        _delete(db, [row.id for row in _in_order(db, Activity.account_id == old.id)])
    else:
        old.owner_id = taro.id
        db.commit()
    assert get(ken, after=place) == NOTHING_MORE


# ===========================================================================
# Part 3: the filters (US2)


@pytest.mark.parametrize("type_", [None, *TYPES])
@pytest.mark.parametrize("view", [None, "all", "mine"])
def test_each_view_with_each_type(
    get, db, ken, mari, make_account, make_opportunity, bulk_insert, view, type_
):
    """US2-2, US2-3, US2-7, FR-010, FR-011: logged by Ken and by Mari, on an Account and on an Opportunity. A
    filter that is not sent is "all"."""
    account = make_account(owner=ken)
    records = {"account": account, "opportunity": make_opportunity(owner=ken, account=account)}
    everyone = {
        f"{of} by {who} on {kind}": (of, who)
        for of in TYPES for who in ("Ken", "Mari") for kind in records
    }
    people = {"Ken": ken, "Mari": mari}
    bulk_insert(Activity, [
        _row(records[text.split()[-1]], people[who], type=of, text=text)
        for text, (of, who) in everyone.items()
    ])
    params = {name: value for name, value in (("view", view), ("type", type_)) if value is not None}
    answer = get(ken, **params)
    texts = [row["text"] for row in answer["activities"]]
    assert sorted(texts) == sorted(
        text for text, (of, who) in everyone.items()
        if (view != "mine" or who == "Ken") and type_ in (None, of)
    )
    assert len(texts) == (8 if view == "mine" else 16) // (4 if type_ else 1)
    assert answer["total"] == len(texts)


def test_no_match(get, ken, make_account, make_activity):
    """US2-7: visible ones exist, but none of this type."""
    make_activity(owner=ken, account=make_account(owner=ken))
    assert get(ken, type="Visit") == NOTHING


def test_logged_by_me_after_a_new_owner(
    client, get, auth_header, ken, taro, make_user, make_account, make_activity
):
    """US2-5, FR-007, FR-011: who logged it gives no right to see it."""
    account = make_account(owner=ken)
    activity_id = make_activity(owner=ken, account=account).id
    assert _ids(get(ken)) == _ids(get(ken, view="mine")) == [activity_id]
    response = client.patch(
        f"/api/accounts/{account.id}", json={"owner_id": taro.id},
        headers=auth_header(make_user(role=ROLE_ADMINISTRATOR)),
    )
    assert response.status_code == 200, response.text
    assert get(ken) == get(ken, view="mine") == NOTHING
    assert _ids(get(taro)) == [activity_id]
    assert get(taro, view="mine") == NOTHING


def test_logged_by_me_of_a_ceo(get, ken, make_user, make_account, make_activity):
    """US2-6."""
    sato = make_user(role=ROLE_CEO)
    activity_id = make_activity(owner=ken, account=make_account(owner=ken)).id
    assert _ids(get(sato)) == [activity_id]
    assert get(sato, view="mine") == NOTHING


def test_unknown_parameters_are_ignored(get, ken, make_account, bulk_insert):
    """contracts/api.md: also a number of entries, which cannot be changed."""
    bulk_insert(Activity, [_row(make_account(owner=ken), ken) for _ in range(60)])
    assert get(ken, limit="5", offset="x", account_id="x", owner_id="1") == get(ken)


# ===========================================================================
# Part 4: refusals (FR-021)


def _refused(response, fields):
    assert response.status_code == 422, response.text
    assert response.json() == {"error": {
        "code": "validation_error", "message": "Some fields are not valid.", "fields": fields,
    }}


@pytest.fixture
def ask(client, auth_header, ken):
    """ask(**params) -> the response for Ken, whatever it is."""

    def _ask(**params):
        return client.get(URL, params=params, headers=auth_header(ken))

    return _ask


@pytest.mark.parametrize("kind", ["account", "opportunity"])
def test_refused_by_the_central_check(ask, ken, make_account, make_activity, refuse, kind):
    """US1-11: the right to read both kinds of record is needed."""
    make_activity(owner=ken, account=make_account(owner=ken))
    refuse(kind, "read")
    for params in ({}, {"view": "mine", "type": "Call"}):
        response = ask(**params)
        assert (response.status_code, response.json()) == (403, FORBIDDEN)


@pytest.mark.parametrize("params", [{}, {"view": "mine", "type": "Call"}], ids=["no filter", "filters"])
def test_what_is_asked_of_the_central_check(ask, spy, params):
    """FR-007: the right first, then the visible records; nothing else is asked."""
    assert ask(**params).status_code == 200
    assert spy == [
        ("require", "read", "activity"),
        ("can", "read", "activity"),
        ("can", "read", "account"),
        ("can", "read", "opportunity"),
        ("visible_records", None, "activity"),
        ("visible_records", None, "account"),
        ("visible_records", None, "opportunity"),
    ]


def test_the_login_comes_first(client, db, ken, auth_header):
    """401 without a login and for an inactive user, also with wrong values."""
    headers = auth_header(ken)
    assert client.get(URL, headers=headers).status_code == 200
    ken.is_active = False
    db.commit()
    for params in ({}, {"view": "x", "type": "x", "after": "x"}):
        response = client.get(URL, params=params, headers=headers)
        assert (response.status_code, response.json()["error"]["code"]) == (401, "session_ended")
        response = client.get(URL, params=params)
        assert (response.status_code, response.json()["error"]["code"]) == (401, "not_authenticated")


@pytest.mark.parametrize("view", ["", " ", "Mine", "all ", "team", "open", "全員", "\x00"])
def test_a_wrong_view(ask, view):
    _refused(ask(view=view), {"view": VIEW_MESSAGE})


@pytest.mark.parametrize("type_", ["", " ", "call", "Visit ", "Meeting", "All types", "Call,Visit", "電話", "\x00"])
def test_a_wrong_type(ask, type_):
    _refused(ask(type=type_), {"type": TYPE_MESSAGE})


DAY, TIME, ID = "2026-12-24", "20261224060000123456", "51"
PLACE = f"{DAY}.{TIME}.{ID}"

WRONG_PLACES = {
    "empty": "",
    "a space": " ",
    "a word": "x",
    "only dots": "..",
    "only an id": ID,
    "two parts": f"{DAY}.{TIME}",
    "four parts": f"{PLACE}.1",
    "another order": f"{ID}.{TIME}.{DAY}",
    "other marks": f"{DAY}_{TIME}_{ID}",
    "a space before": f" {PLACE}",
    "a space after": f"{PLACE} ",
    "a line break after": f"{PLACE}\n",
    "a null character": f"{PLACE}\x00",
    "very long": "9" * 5000,
    "very long, right start": PLACE + "1" * 5000,
    "not ASCII": "活動履歴",
    # The date
    "date: empty": f".{TIME}.{ID}",
    "date: no dashes": f"20261224.{TIME}.{ID}",
    "date: slashes": f"2026/12/24.{TIME}.{ID}",
    "date: short": f"2026-12-4.{TIME}.{ID}",
    "date: long year": f"12026-12-24.{TIME}.{ID}",
    "date: a week": f"2026-W52-4.{TIME}.{ID}",
    "date: full-width digits": f"２０２６-12-24.{TIME}.{ID}",
    "date: Feb 30": f"2026-02-30.{TIME}.{ID}",
    "date: month 13": f"2026-13-01.{TIME}.{ID}",
    "date: day 0": f"2026-12-00.{TIME}.{ID}",
    "date: year 0": f"0000-01-01.{TIME}.{ID}",
    # The time
    "time: empty": f"{DAY}..{ID}",
    "time: whole seconds": f"{DAY}.20261224060000.{ID}",
    "time: 19 digits": f"{DAY}.{TIME[:-1]}.{ID}",
    "time: 21 digits": f"{DAY}.{TIME}7.{ID}",
    "time: as in the answer": f"{DAY}.2026-12-24T06:00:00Z.{ID}",
    "time: a sign": f"{DAY}.+{TIME[1:]}.{ID}",
    "time: a letter": f"{DAY}.{TIME[:-1]}x.{ID}",
    "time: Arabic digits": f"{DAY}.{TIME[:-1]}٦.{ID}",
    "time: Feb 30": f"{DAY}.20260230060000123456.{ID}",
    "time: month 0": f"{DAY}.20260024060000123456.{ID}",
    "time: year 0": f"{DAY}.00000101060000123456.{ID}",
    "time: hour 25": f"{DAY}.20261224250000123456.{ID}",
    "time: hour 24": f"{DAY}.20261224240000000000.{ID}",
    "time: minute 60": f"{DAY}.20261224066000123456.{ID}",
    "time: second 60": f"{DAY}.20261224060060123456.{ID}",
    # The id
    "id: empty": f"{DAY}.{TIME}.",
    "id: 0": f"{DAY}.{TIME}.0",
    "id: ten zeros": f"{DAY}.{TIME}.0000000000",
    "id: too large": f"{DAY}.{TIME}.2147483648",
    "id: the largest of 10 digits": f"{DAY}.{TIME}.9999999999",
    "id: 11 digits": f"{DAY}.{TIME}.00000000051",
    "id: negative": f"{DAY}.{TIME}.-1",
    "id: a sign": f"{DAY}.{TIME}.+51",
    "id: an underscore": f"{DAY}.{TIME}.5_1",
    "id: a letter": f"{DAY}.{TIME}.5e1",
    "id: full-width digits": f"{DAY}.{TIME}.５１",
}


def test_the_place_that_the_wrong_ones_are_made_of_is_right(ask):
    """Without this, every case below could be refused for another reason."""
    assert ask(after=PLACE).status_code == 200


@pytest.mark.parametrize("after", WRONG_PLACES.values(), ids=WRONG_PLACES)
def test_a_wrong_place(ask, after):
    _refused(ask(after=after), {"after": AFTER_MESSAGE})


def test_all_wrong_values_together_and_before_the_right(ask, refuse):
    """contracts/api.md "Errors, in this order": 422 before 403, and every wrong value is named."""
    refuse("account")
    assert ask().status_code == 403
    _refused(ask(view="x"), {"view": VIEW_MESSAGE})
    _refused(ask(type="x"), {"type": TYPE_MESSAGE})
    _refused(ask(after="x"), {"after": AFTER_MESSAGE})
    _refused(ask(view="", type="", after=""),
             {"view": VIEW_MESSAGE, "type": TYPE_MESSAGE, "after": AFTER_MESSAGE})
    _refused(ask(view="mine", type="x", after="2026-02-30"),
             {"type": TYPE_MESSAGE, "after": AFTER_MESSAGE})


def test_the_earliest_and_the_latest_place(get, ken, make_account, make_activity):
    """Never a server error: nothing is after the earliest place, everything after the latest."""
    activity_id = make_activity(owner=ken, account=make_account(owner=ken)).id
    assert get(ken, after="0001-01-01.00010101000000000000.1") == NOTHING_MORE
    assert _ids(get(ken, after="9999-12-31.99991231235959999999.2147483647")) == [activity_id]
    # The date is that of an entry, so the time is compared too.
    assert get(ken, after="2026-12-21.00010101000000000000.1") == NOTHING_MORE
    assert _ids(get(ken, after="2026-12-21.99991231235959999999.1")) == [activity_id]


def test_a_changed_place_shows_only_visible_entries(
    walk, db, ken, taro, make_account, bulk_insert
):
    """D15: a place that Ken never got, also the exact place of a hidden entry, only starts somewhere else in
    Ken's own list. The answers are the same when no hidden ones exist."""
    own, hidden = make_account(owner=ken), make_account(owner=taro)
    bulk_insert(Activity, [
        _row(record, ken, day=TODAY - timedelta(days=n // 40), at=SIX - timedelta(seconds=n // 4), text=text)
        for n in range(80) for record, text in ((own, "own"), (hidden, "hidden"))
    ])
    rows = _in_order(db)
    places = [row for row in rows if row.text == "hidden"][::20] + [rows[1], rows[-1]]

    def _answers():
        return [
            walk(ken, after=f"{row.activity_date}.{row.created_at:%Y%m%d%H%M%S%f}.{row.id}") for row in places
        ]

    with_hidden = _answers()
    for place, answers in zip(places, with_hidden, strict=True):
        assert _ids(*answers) == [
            row.id for row in rows if row.text == "own" and _key(row) < _key(place)
        ]
    assert len(_ids(*with_hidden[0])) > 50  # so one of them also has a `next`
    _delete(db, [row.id for row in rows if row.text == "hidden"])
    assert _answers() == with_hidden


# ===========================================================================
# Part 5: the total number (D17, D18). Also in the checks of `get`, and in the parts 1 to 3.

# How many Ken and Mari logged of each type, all on Ken's Account; the sums below are worked out by hand.
LOGGED = {"Ken": {"Call": 51, "Visit": 3, "Email": 0, "Note": 1},
          "Mari": {"Call": 2, "Visit": 52, "Email": 5, "Note": 0}}
TOTALS = {
    "all": {None: 114, "Call": 53, "Visit": 55, "Email": 5, "Note": 1},
    "mine": {None: 55, "Call": 51, "Visit": 3, "Email": 0, "Note": 1},
}


@pytest.mark.parametrize("type_", [None, *TYPES])
@pytest.mark.parametrize("view", TOTALS)
def test_the_total_of_each_view_with_each_type(get, ken, mari, make_account, bulk_insert, view, type_):
    """FR-012, FR-013: over the whole list, also when it is longer than what is sent."""
    account = make_account(owner=ken)
    bulk_insert(Activity, [
        _row(account, person, type=of)
        for person, numbers in ((ken, LOGGED["Ken"]), (mari, LOGGED["Mari"]))
        for of, number in numbers.items() for _ in range(number)
    ])
    params = {"view": view} | ({"type": type_} if type_ else {})
    answer = get(ken, **params)
    assert answer["total"] == TOTALS[view][type_]
    assert len(answer["activities"]) == min(50, TOTALS[view][type_])


@pytest.mark.parametrize("kind", ["account", "opportunity"])
def test_hidden_ones_are_not_counted(
    get, db, ken, taro, make_account, make_opportunity, bulk_insert, kind
):
    """FR-008, SC-002: 60 hidden ones that Ken logged, on an Account or on an Opportunity of Ken's own Account.
    Ken gets 3, and then, when all are hidden, the same answer as for an empty list."""
    own = make_account(owner=ken)
    hidden = make_account(owner=taro) if kind == "account" else make_opportunity(owner=taro, account=own)
    bulk_insert(Activity, [_row(hidden, ken, text="hidden") for _ in range(60)])
    bulk_insert(Activity, [_row(own, ken, text="visible") for _ in range(3)])
    choices = ({}, {"view": "mine"}, {"type": "Call"}, {"view": "mine", "type": "Call"})
    assert [get(ken, **params)["total"] for params in choices] == [3, 3, 3, 3]
    assert get(taro)["total"] == 60
    _delete(db, [row.id for row in _in_order(db, Activity.text == "visible")])
    assert [get(ken, **params) for params in choices] == [NOTHING] * 4


def test_the_total_after_a_new_owner(
    client, get, auth_header, ken, taro, make_user, make_account, bulk_insert
):
    """US2-5, FR-008: the Activities of the Account that was given away count for the new owner only."""
    kept, given = make_account(owner=ken), make_account(owner=ken)
    bulk_insert(Activity, [_row(kept, ken) for _ in range(51)] + [_row(given, ken) for _ in range(9)])

    def _totals():
        return [get(user, view=view)["total"] for user in (ken, taro) for view in ("all", "mine")]

    assert _totals() == [60, 60, 0, 0]
    response = client.patch(
        f"/api/accounts/{given.id}", json={"owner_id": taro.id},
        headers=auth_header(make_user(role=ROLE_ADMINISTRATOR)),
    )
    assert response.status_code == 200, response.text
    assert _totals() == [51, 51, 9, 0]


def test_the_total_is_only_in_the_first_answer(get, db, ken, make_account, bulk_insert):
    """D18: null with `after`, with every filter and also when nothing follows; a new first request counts what
    is there now."""
    account = make_account(owner=ken)
    bulk_insert(Activity, [_row(account, ken) for _ in range(60)])
    for params in ({}, {"view": "mine"}, {"type": "Call"}, {"view": "mine", "type": "Call"}):
        first = get(ken, **params)
        more = get(ken, **params, after=first["next"])
        assert (first["total"], more["total"], len(more["activities"])) == (60, None, 10)
    assert get(ken, after="0001-01-01.00010101000000000000.1") == NOTHING_MORE
    _delete(db, _ids(more))
    assert get(ken)["total"] == 50
