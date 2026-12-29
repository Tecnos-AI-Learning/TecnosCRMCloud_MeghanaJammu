"""The new owner of a record (specs/005-roles-access US4-1 to US4-8; FR-020 to FR-025; SC-006;
research.md §3 "The rule for the new owner" and "Tests for the new owner", §7).

The edits 13 (Account), 18 (Contact), 27 (Opportunity) and 38 (Lead), and the choice 21. Every
request here also changes another field, so "nothing is saved" would show a half saved edit.

Lock proof (T052), two runs of services/owners.py; each time tests here must fail:
1. the second read without the lock: the older snapshot, and the
   waiting save that must see what was saved;
2. without the first read: the refused owners whose row somebody else holds.

The sessions, the held locks and their clean-up are the ones of test_hidden_no_wait.py: no test can
hang, and every transaction that a test keeps open is rolled back and closed.
"""

import re

import pytest
from sqlalchemy import select, update

from app.models import (
    ROLE_ADMINISTRATOR,
    ROLE_CEO,
    ROLE_SALES_MANAGER,
    ROLE_SALES_REP,
    User,
)

# Fixtures are used by their name; the others are helpers.
from tests.test_hidden_no_wait import (  # noqa: F401
    CHANGED,
    CONVERTED,
    FORBIDDEN,
    LOCKED_READ,
    MODELS,
    NO_WAIT_SECONDS,
    NOT_FOUND,
    UNKNOWN_ID,
    WAITS_SECONDS,
    WON,
    _fixed_clock,
    _path,
    _row,
    _send,
    _set_user,
    headers,
    ids,
    on_an_older_session,
    other_session,
    quiet_client,
    record_of,
    statements,
    while_locked,
)

OWNER_MESSAGE = "Choose an owner from the list."
OWNER_REFUSED = {
    "error": {
        "code": "validation_error",
        "message": "Some fields are not valid.",
        "fields": {"owner_id": OWNER_MESSAGE},
    }
}

# kind of record -> its edit
EDITS = {"account": 13, "contact": 18, "opportunity": 27, "lead": 38}
KINDS = list(EDITS)

# Who may be chosen, written by hand from the table of research.md §3, sorted by name.
CHOICE = {
    "ken": ["ken"],
    "nao": ["nao"],
    "mari": ["ken", "mari", "yui"],
    "jun": ["jun", "taro"],
    "sato": [],
    "aiko": ["aiko", "jun", "ken", "mari", "nao", "taro", "yui"],
}
# (who saves, the present owner): every kind of owner of a record that this person may edit.
MAY_CHANGE_THE_OWNER = [
    ("mari", "mari"), ("mari", "ken"), ("mari", "rin"),
    ("aiko", "aiko"), ("aiko", "ken"), ("aiko", "nao"), ("aiko", "mari"), ("aiko", "sato"),
    ("aiko", "rin"), ("aiko", "ben"),
]
MAY_EDIT = [("ken", "ken"), ("nao", "nao"), *MAY_CHANGE_THE_OWNER]


@pytest.fixture
def people(make_user):
    """The people of the spec, and Rin, an inactive member of Mari's team, and Ben, an inactive
    Administrator. Mari's team: Ken, Yui, Rin. Jun's team: Taro. Nao has no manager."""
    mari = make_user(full_name="Mari", role=ROLE_SALES_MANAGER)
    jun = make_user(full_name="Jun", role=ROLE_SALES_MANAGER)
    return {
        "aiko": make_user(full_name="Aiko", role=ROLE_ADMINISTRATOR),
        "ben": make_user(full_name="Ben", role=ROLE_ADMINISTRATOR, is_active=False),
        "sato": make_user(full_name="Sato", role=ROLE_CEO),
        "mari": mari,
        "jun": jun,
        "ken": make_user(full_name="Ken", role=ROLE_SALES_REP, manager=mari),
        "yui": make_user(full_name="Yui", role=ROLE_SALES_REP, manager=mari),
        "rin": make_user(full_name="Rin", role=ROLE_SALES_REP, manager=mari, is_active=False),
        "taro": make_user(full_name="Taro", role=ROLE_SALES_REP, manager=jun),
        "nao": make_user(full_name="Nao", role=ROLE_SALES_REP),
    }


def _give(client, headers_, kind, record_id, owner_id, **changes):
    """Send the edit of this kind with another field and the owner."""
    return _send(client, headers_, EDITS[kind], record_id, {"owner_id": owner_id, **changes})


def _assert_field_saved(body, kind):
    field, value = CHANGED[EDITS[kind]]
    assert body[field] == value


# ---------------------------------------------------------------------------
# The choice and the check follow one rule (US4-2, US4-3, US4-5; SC-006)


def _choice(client, headers_):
    response = client.get("/api/choices/owners", headers=headers_)
    assert response.status_code == 200
    return response.json()


@pytest.mark.parametrize("who", CHOICE)
def test_the_choice_has_only_who_this_user_may_choose(client, ids, headers, who):
    """Sorted by name, only id and name."""
    assert _choice(client, headers[who]) == [
        {"id": ids[name], "full_name": name.capitalize()} for name in CHOICE[who]
    ]


@pytest.mark.parametrize(("who", "present"), MAY_CHANGE_THE_OWNER)
@pytest.mark.parametrize("kind", KINDS)
def test_the_server_accepts_exactly_the_choice(
    client, db, ids, headers, record_of, kind, who, present
):
    """Every user and an unknown one, each for a new record. The present owner is always accepted
    (US4-7). After a save the saver still sees the record; after a refusal nothing is changed."""
    accepted = set()
    for name, owner_id in {**ids, "unknown": UNKNOWN_ID}.items():
        record_id = record_of(EDITS[kind], present)
        before = _row(db, kind, record_id)
        response = _give(client, headers[who], kind, record_id, owner_id)
        if response.status_code == 200:
            accepted.add(name)
            body = response.json()
            _assert_field_saved(body, kind)
            assert body["owner"]["id"] == _row(db, kind, record_id).owner_id == owner_id
            seen = client.get(_path(kind, record_id), headers=headers[who])
            assert (seen.status_code, seen.json()) == (200, body)
        else:
            assert (response.status_code, response.json()) == (422, OWNER_REFUSED), name
            assert _row(db, kind, record_id) == before
    names = {id_: name for name, id_ in ids.items()}
    choice = {names[user["id"]] for user in _choice(client, headers[who])}
    assert accepted == choice | {present} == {*CHOICE[who], present}


# ---------------------------------------------------------------------------
# Who may not change an owner (US4-1, US4-4)


@pytest.mark.parametrize(("who", "present"), [("ken", "ken"), ("sato", "sato"), ("sato", "ken")])
@pytest.mark.parametrize("kind", KINDS)
def test_a_sales_rep_and_a_ceo_may_give_a_record_to_nobody(
    client, db, ids, headers, record_of, kind, who, present
):
    """403, whoever is sent, also an unknown user: the answer does not show who exists."""
    record_id = record_of(EDITS[kind], present)
    before = _row(db, kind, record_id)
    for name, owner_id in {**ids, "unknown": UNKNOWN_ID}.items():
        if name != present:
            response = _give(client, headers[who], kind, record_id, owner_id)
            assert (response.status_code, response.json()) == (403, FORBIDDEN), name
    assert _row(db, kind, record_id) == before


# ---------------------------------------------------------------------------
# The present owner may always stay (US4-6, US4-7)


@pytest.mark.parametrize("sent", [True, False], ids=["sent again", "not sent"])
@pytest.mark.parametrize(("who", "present"), MAY_EDIT)
@pytest.mark.parametrize("kind", KINDS)
def test_the_present_owner_stays(
    client, db, ids, people, headers, record_of, kind, who, present, sent
):
    """Also an inactive one, a CEO and a user outside the choice. The answer says whether the owner
    is inactive, so the screen never has to guess it (FR-024)."""
    record_id = record_of(EDITS[kind], present)
    is_active = people[present].is_active
    changes = {"owner_id": ids[present]} if sent else {}
    response = _send(client, headers[who], EDITS[kind], record_id, changes)
    assert response.status_code == 200, response.text
    _assert_field_saved(response.json(), kind)
    assert response.json()["owner"] == {
        "id": ids[present], "full_name": present.capitalize(), "is_active": is_active
    }
    assert _row(db, kind, record_id).owner_id == ids[present]


# (the owner in the old snapshot, the owner saved since then, the answer when Aiko sends Sato)
SINCE_THE_SNAPSHOT = [("ken", "sato", 200), ("sato", "ken", 422)]


@pytest.mark.parametrize(("then", "now", "status"), SINCE_THE_SNAPSHOT)
@pytest.mark.parametrize("kind", KINDS)
def test_not_changed_means_the_owner_of_the_locked_record(
    quiet_client, db, ids, headers, record_of, on_an_older_session, kind, then, now, status
):
    """Sato is a CEO, so nobody may choose Sato: only "not changed" is accepted."""
    model = MODELS[kind]
    record_id = record_of(EDITS[kind], then)
    response = on_an_older_session(
        [(model, record_id), (User, ids["ken"]), (User, ids["sato"])],
        [update(model).where(model.id == record_id).values(owner_id=ids[now])],
        lambda: _give(quiet_client, headers["aiko"], kind, record_id, ids["sato"]),
    )
    assert response.status_code == status, response.text
    assert _row(db, kind, record_id).owner_id == ids[now]


# ---------------------------------------------------------------------------
# A new record (US4-8, FR-025)


@pytest.mark.parametrize("who", ["ken", "mari", "aiko"])
@pytest.mark.parametrize("kind", KINDS)
def test_the_creator_owns_a_new_record_whatever_is_sent(
    client, db, ids, headers, record_of, kind, who
):
    body = {
        "account": lambda: {"name": "Kobe Foods"},
        "contact": lambda: {"last_name": "Tanaka"},
        "lead": lambda: {"last_name": "Tanaka", "company": "Kobe", "email": "t@example.com"},
        "opportunity": lambda: {
            "name": "Kobe renewal", "account_id": record_of(13, who),
            "expected_close_date": "2027-02-01",
        },
    }[kind]()
    for name in ("yui", "sato", "rin"):
        response = client.post(
            f"/api/{MODELS[kind].__tablename__}",
            json={**body, "owner_id": ids[name], "save_anyway": True},
            headers=headers[who],
        )
        assert response.status_code == 201, response.text
        assert response.json()["owner"]["id"] == ids[who]
        assert _row(db, kind, response.json()["id"]).owner_id == ids[who]


# ---------------------------------------------------------------------------
# contracts/api.md "Order of checks"

# (kind, state of the record, wrong values, the fields of the 422 or None for a 409)
WRONG = {
    "contact, Account": ("contact", {}, {"account_id": UNKNOWN_ID}, {"account_id"}),
    "opportunity, state": ("opportunity", WON, {}, None),
    "opportunity, fields": (
        "opportunity", {}, {"account_id": UNKNOWN_ID, "currency_code": "USD"},
        {"account_id", "amount"},
    ),
    "lead, state": ("lead", CONVERTED, {}, None),
    "lead, fields": ("lead", {}, {"email": None, "phone": None}, {"email", "phone"}),
}


@pytest.mark.parametrize("case", WRONG)
def test_the_right_to_change_the_owner_comes_before_state_and_fields(
    client, db, ids, headers, record_of, case
):
    """5 before 6 and 7: Ken gets 403 also when the state or another field is wrong."""
    kind, state, wrong, fields = WRONG[case]
    record_id = record_of(EDITS[kind], "ken", state)
    before = _row(db, kind, record_id)
    response = _give(client, headers["ken"], kind, record_id, ids["yui"], **wrong)
    assert (response.status_code, response.json()) == (403, FORBIDDEN)
    # The control: without the owner Ken gets the other answer.
    response = _send(client, headers["ken"], EDITS[kind], record_id, wrong)
    assert response.status_code == (409 if fields is None else 422)
    assert _row(db, kind, record_id) == before


@pytest.mark.parametrize("kind", KINDS)
def test_a_hidden_record_is_not_found_whatever_owner_is_sent(
    client, db, ids, headers, record_of, kind
):
    """3 and 4 before 5."""
    record_id = record_of(EDITS[kind], "taro")
    before = _row(db, kind, record_id)
    for who in ("ken", "mari"):
        response = _give(client, headers[who], kind, record_id, ids["taro"])
        assert (response.status_code, response.json()) == (404, NOT_FOUND)
    assert _row(db, kind, record_id) == before


@pytest.mark.parametrize("case", WRONG)
def test_the_new_owner_comes_after_the_state_and_together_with_the_other_fields(
    client, db, ids, headers, record_of, case
):
    """6, then 7 all together: a Contact with a wrong Account AND a wrong owner gets both errors."""
    kind, state, wrong, fields = WRONG[case]
    record_id = record_of(EDITS[kind], "ken", state)
    before = _row(db, kind, record_id)
    response = _give(client, headers["mari"], kind, record_id, ids["taro"], **wrong)
    if fields is None:
        assert response.status_code == 409
    else:
        errors = response.json()["error"]["fields"]
        assert (response.status_code, set(errors)) == (422, {*fields, "owner_id"})
        assert errors["owner_id"] == OWNER_MESSAGE
        # A right owner does not help when another field is wrong.
        response = _give(client, headers["mari"], kind, record_id, ids["yui"], **wrong)
        assert response.status_code == 422
        assert set(response.json()["error"]["fields"]) == fields
    assert _row(db, kind, record_id) == before


@pytest.mark.parametrize("owner", ["taro", "yui"])
def test_a_contact_with_a_hidden_account_and_a_new_owner(
    client, db, ids, headers, record_of, owner
):
    """A hidden Account is refused like an unknown one, also next to the owner (FR-018)."""
    account_id, contact_id = record_of(13, "taro"), record_of(18, "ken")
    before = _row(db, "contact", contact_id)
    response = _give(
        client, headers["mari"], "contact", contact_id, ids[owner], account_id=account_id
    )
    expected = {"account_id": "Choose an Account from the list."}
    if owner == "taro":
        expected["owner_id"] = OWNER_MESSAGE
    assert (response.status_code, response.json()["error"]["fields"]) == (422, expected)
    assert _row(db, "contact", contact_id) == before


# ---------------------------------------------------------------------------
# The new owner changes at the same moment (research.md §3)

# Yui, in Mari's team, may be chosen before the change and not after it.
CHANGES = {
    "is deactivated": lambda ids: {"is_active": False},
    "gets another manager": lambda ids: {"manager_id": ids["jun"]},
    "becomes CEO": lambda ids: {"role": ROLE_CEO, "manager_id": None},
}
NO_LONGER_IN_THE_CHOICE = [("mari", what) for what in CHANGES] + [
    ("aiko", "is deactivated"), ("aiko", "becomes CEO"),
]


@pytest.mark.parametrize(("who", "what"), NO_LONGER_IN_THE_CHOICE)
@pytest.mark.parametrize("kind", KINDS)
def test_the_new_owner_left_the_choice_after_the_snapshot(
    quiet_client, db, ids, headers, record_of, on_an_older_session, kind, who, what
):
    """In the old snapshot Yui may still be chosen. LOCK PROOF 1. It also fails when the rule is a
    subquery on users."""
    record_id = record_of(EDITS[kind], "ken")
    before = _row(db, kind, record_id)
    response = on_an_older_session(
        [(MODELS[kind], record_id), (User, ids["ken"]), (User, ids["yui"])],
        [_set_user(ids["yui"], **CHANGES[what](ids))],
        lambda: _give(quiet_client, headers[who], kind, record_id, ids["yui"]),
    )
    assert (response.status_code, response.json()) == (422, OWNER_REFUSED)
    assert _row(db, kind, record_id) == before


@pytest.mark.parametrize(("who", "what"), NO_LONGER_IN_THE_CHOICE)
@pytest.mark.parametrize("kind", KINDS)
def test_a_waiting_save_sees_what_was_saved_about_the_new_owner(
    quiet_client, db, ids, headers, record_of, other_session, while_locked, kind, who, what
):
    """The same with two open transactions. LOCK PROOF 1."""
    record_id = record_of(EDITS[kind], "ken")
    before = _row(db, kind, record_id)
    other_session.execute(_set_user(ids["yui"], **CHANGES[what](ids)))  # not committed
    waited, response = while_locked(
        lambda: _give(quiet_client, headers[who], kind, record_id, ids["yui"]),
        WAITS_SECONDS,
        other_session.commit,
    )
    assert waited
    assert (response.status_code, response.json()) == (422, OWNER_REFUSED)
    assert _row(db, kind, record_id) == before


# ---------------------------------------------------------------------------
# Somebody else is saving the new owner (FR-023, SC-009)


def _lock_user(session, user_id):
    query = select(User.id).where(User.id == user_id).with_for_update()
    assert session.scalar(query) == user_id


# (who saves, the user that is sent): outside the choice.
OUTSIDE = [("mari", "taro"), ("mari", "sato"), ("mari", "rin"), ("aiko", "sato"), ("aiko", "ben")]


@pytest.mark.parametrize(("who", "owner"), OUTSIDE)
@pytest.mark.parametrize("kind", KINDS)
def test_a_refused_new_owner_is_answered_without_waiting(
    quiet_client, db, ids, headers, record_of, other_session, while_locked, kind, who, owner
):
    """As an unknown user, in less than 1 second: waiting would show that the user exists.
    LOCK PROOF 2."""
    record_id = record_of(EDITS[kind], "ken")
    before = _row(db, kind, record_id)
    unknown = _give(quiet_client, headers[who], kind, record_id, UNKNOWN_ID)
    _lock_user(other_session, ids[owner])
    waited, response = while_locked(
        lambda: _give(quiet_client, headers[who], kind, record_id, ids[owner]), NO_WAIT_SECONDS
    )
    assert not waited, "the request waited for a user outside the choice"
    assert (response.status_code, response.json()) == (422, OWNER_REFUSED)
    assert (unknown.status_code, unknown.json()) == (422, OWNER_REFUSED)
    assert _row(db, kind, record_id) == before


@pytest.mark.parametrize("owner", ["yui", "mari", "taro"])
@pytest.mark.parametrize("kind", KINDS)
def test_a_sales_rep_is_refused_without_waiting(
    quiet_client, db, ids, headers, record_of, other_session, while_locked, kind, owner
):
    record_id = record_of(EDITS[kind], "ken")
    before = _row(db, kind, record_id)
    _lock_user(other_session, ids[owner])
    waited, response = while_locked(
        lambda: _give(quiet_client, headers["ken"], kind, record_id, ids[owner]), NO_WAIT_SECONDS
    )
    assert not waited, "the request waited for the user that was sent"
    assert (response.status_code, response.json()) == (403, FORBIDDEN)
    assert _row(db, kind, record_id) == before


@pytest.mark.parametrize("who", ["mari", "aiko"])
@pytest.mark.parametrize("kind", KINDS)
def test_a_new_owner_inside_the_choice_makes_the_save_wait(
    quiet_client, db, ids, headers, record_of, other_session, while_locked, kind, who
):
    """The control for the two tests above."""
    record_id = record_of(EDITS[kind], "ken")
    _lock_user(other_session, ids["yui"])
    waited, response = while_locked(
        lambda: _give(quiet_client, headers[who], kind, record_id, ids["yui"]), WAITS_SECONDS
    )
    assert waited
    assert response.status_code == 200, response.text
    assert _row(db, kind, record_id).owner_id == ids["yui"]


@pytest.mark.parametrize("kind", KINDS)
def test_the_locks_and_the_first_write(client, ids, headers, record_of, statements, kind):
    """research.md §4: the record, its present owner, the new owner (both shared). Nothing is
    written before the last check. A refused owner is never locked."""
    record_id = record_of(EDITS[kind], "ken")

    def _locked(owner):
        statements.clear()
        status = _give(client, headers["mari"], kind, record_id, ids[owner]).status_code
        locked = [s for s in statements if LOCKED_READ.search(s)]
        tables = [re.search(r"FROM (\w+)", s).group(1) for s in locked]
        assert ["FOR UPDATE" in s for s in locked] == [True] + [False] * (len(locked) - 1)
        writes = [i for i, s in enumerate(statements) if s.startswith("UPDATE")]
        return status, tables, writes, statements.index(locked[-1])

    table = MODELS[kind].__tablename__
    status, tables, writes, _ = _locked("taro")
    assert (status, tables, writes) == (422, [table, "users"], [])
    status, tables, writes, last_lock = _locked("yui")
    assert (status, tables) == (200, [table, "users", "users"])
    assert writes and min(writes) > last_lock


# ---------------------------------------------------------------------------
# owner.is_active (FR-024; contracts/api.md "Changed objects")


@pytest.mark.parametrize("present", ["ken", "sato", "rin"])
def test_only_the_full_objects_say_whether_the_owner_is_inactive(
    client, ids, people, headers, record_of, present
):
    record_ids = {kind: record_of(number, present) for kind, number in EDITS.items()}
    short = {"id": ids[present], "full_name": present.capitalize()}
    full = {**short, "is_active": people[present].is_active}

    def _get(path):
        response = client.get(f"/api/{path}", headers=headers["aiko"])
        assert response.status_code == 200, response.text
        return response.json()

    for kind, record_id in record_ids.items():
        assert _get(f"{MODELS[kind].__tablename__}/{record_id}")["owner"] == full, kind
    # The rows of Accounts and Contacts are full objects, the others are summaries.
    for path, owner in {
        "accounts": full, "contacts": full, "opportunities": short, "leads?group=all": short
    }.items():
        rows = _get(path)
        assert rows and all(row["owner"] == owner for row in rows), path
    cards = [card for column in _get("opportunities/board")["columns"] for card in column["cards"]]
    assert [card["owner"] for card in cards] == [short]
    assert _get(f"leads/{record_ids['lead']}/convert")["lead"]["owner"] == full
