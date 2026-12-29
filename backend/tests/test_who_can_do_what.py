"""The page "Who can do what", GET /api/users/access-overview (55) (specs/005-roles-access US7-1 to US7-5,
FR-030, SC-011; data-model.md "Orders"; contracts/api.md 55).

Part 1: the whole table, written BY HAND from User Story 3 and research.md §2, never read from
app/permissions.py. Part 2: the team tree. Part 3 (US7-5, SC-011): every cell of the answer is compared
with what the server does with real requests, not with permissions.can().

Proof that part 3 can fail: with one cell of the answer of rights_overview() changed, and not the table of
rights, test_every_cell_is_what_the_server_does fails.
"""

import pytest
from sqlalchemy import event

from app.models import (
    ROLE_ADMINISTRATOR,
    ROLE_CEO,
    ROLE_SALES_MANAGER,
    ROLE_SALES_REP,
    Account,
    Opportunity,
)

# Fixtures, used by their names, and requests that are already written there.
from tests.test_allowed import (  # noqa: F401
    FOLLOW_UP,
    FORBIDDEN,
    _fixed_clock,
    _request,
    ask,
    ken,
    mari,
    new_record,
    people,
)
from tests.test_role_matrix import ACTIONS as REQUESTS

PATH = "users/access-overview"

ROLES = ["Sales Rep", "Sales Manager", "CEO", "Administrator"]

EDIT_LEAD = "Edit, Not a fit, Reopen and Convert"
EDIT_OPPORTUNITY = "Edit, Move, Won, Lost and Reopen"

_SEE = ["Own", "Own and team", "All", "All"]
_CREATE = ["Yes", "Yes", "No", "Yes"]
_CHANGE = ["Own", "Own and team", "No", "All"]
_NOT_A_SALES_REP = ["No", "Own and team", "No", "All"]
_ON_CHANGE = ["On own records", "On own and team records", "No", "On all records"]

# (record, action, values in the order of ROLES), in the order of the page.
TABLE = [
    ("Lead", "See", _SEE),
    ("Lead", "Create", _CREATE),
    ("Lead", EDIT_LEAD, _CHANGE),
    ("Lead", "Change owner", _NOT_A_SALES_REP),
    ("Lead", "Delete", _CHANGE),
    ("Account", "See", _SEE),
    ("Account", "Create", _CREATE),
    ("Account", "Edit", _CHANGE),
    ("Account", "Change owner", _NOT_A_SALES_REP),
    ("Account", "Delete", _NOT_A_SALES_REP),
    ("Contact", "See", _SEE),
    ("Contact", "Create", _CREATE),
    ("Contact", "Edit", _CHANGE),
    ("Contact", "Change owner", _NOT_A_SALES_REP),
    ("Contact", "Delete", _CHANGE),
    ("Opportunity", "See", _SEE),
    ("Opportunity", "Create", _CREATE),
    ("Opportunity", EDIT_OPPORTUNITY, _CHANGE),
    ("Opportunity", "Change owner", _NOT_A_SALES_REP),
    ("Opportunity", "Delete", _NOT_A_SALES_REP),
    ("Activity", "See",
     ["On own records", "On own and team records", "On all records", "On all records"]),
    ("Activity", "Log", _ON_CHANGE),
    ("Activity", "Done and Not done", _ON_CHANGE),
    ("Activity", "Delete", _ON_CHANGE),
]


# ---------------------------------------------------------------------------
# Part 1: the table, and who may ask for it


def test_the_whole_table(ask, make_user):  # noqa: F811
    """US7-1: rows, columns and words in the order of data-model.md "Orders"."""
    status, body = ask(make_user(role=ROLE_ADMINISTRATOR), "GET", PATH)
    assert status == 200, body
    assert set(body) == {"roles", "rights", "teams", "no_manager", "ceos", "administrators"}
    assert body["roles"] == ROLES
    assert body["rights"] == [
        {"record": record, "action": action, "values": values} for record, action, values in TABLE
    ]


@pytest.mark.parametrize("role", [ROLE_SALES_REP, ROLE_SALES_MANAGER, ROLE_CEO])
def test_every_other_role_is_refused(ask, make_user, role):  # noqa: F811
    """US7-4."""
    assert ask(make_user(role=role), "GET", PATH) == (403, FORBIDDEN)


# ---------------------------------------------------------------------------
# Part 2: the team tree (US7-2, US7-3)


@pytest.fixture
def tree(ask):  # noqa: F811
    """tree(administrator) -> the four groups of the answer."""

    def _tree(user):
        status, body = ask(user, "GET", PATH)
        assert status == 200, body
        return {name: body[name] for name in ("teams", "no_manager", "ceos", "administrators")}

    return _tree


def _person(user):
    return {"id": user.id, "full_name": user.full_name, "is_active": user.is_active}


def test_the_example_people(tree, make_user):
    """US7-2, with the people of the spec, made in another order than the one of the page."""
    aiko = make_user(full_name="Aiko", role=ROLE_ADMINISTRATOR)
    mari = make_user(full_name="Mari", role=ROLE_SALES_MANAGER)  # noqa: F811
    yui = make_user(full_name="Yui", role=ROLE_SALES_REP, manager=mari)
    jun = make_user(full_name="Jun", role=ROLE_SALES_MANAGER)
    nao = make_user(full_name="Nao", role=ROLE_SALES_REP)
    sato = make_user(full_name="Sato", role=ROLE_CEO)
    taro = make_user(full_name="Taro", role=ROLE_SALES_REP, manager=jun)
    ken = make_user(full_name="Ken", role=ROLE_SALES_REP, manager=mari)  # noqa: F811
    assert tree(aiko) == {
        "teams": [
            {"manager": _person(jun), "sales_reps": [_person(taro)]},
            {"manager": _person(mari), "sales_reps": [_person(ken), _person(yui)]},
        ],
        "no_manager": [_person(nao)],
        "ceos": [_person(sato)],
        "administrators": [_person(aiko)],
    }


def test_inactive_users_and_the_order_in_every_group(tree, make_user):
    """US7-3, data-model.md "Orders": by full name, then id; inactive users in their place, with
    `is_active` false; a Sales Manager without a team."""
    me = make_user(full_name="M", role=ROLE_ADMINISTRATOR)

    def three(role, manager=None):
        """B, an inactive A and another B -> in the order of the page."""
        first, inactive, second = (
            make_user(full_name=name, role=role, manager=manager, is_active=is_active)
            for name, is_active in (("B", True), ("A", False), ("B", True))
        )
        return [inactive, first, second]

    managers = three(ROLE_SALES_MANAGER)
    team = three(ROLE_SALES_REP, managers[1])
    alone, ceos, administrators = (
        three(role) for role in (ROLE_SALES_REP, ROLE_CEO, ROLE_ADMINISTRATOR)
    )
    assert tree(me) == {
        "teams": [
            {"manager": _person(managers[0]), "sales_reps": []},
            {"manager": _person(managers[1]), "sales_reps": [_person(user) for user in team]},
            {"manager": _person(managers[2]), "sales_reps": []},
        ],
        "no_manager": [_person(user) for user in alone],
        "ceos": [_person(user) for user in ceos],
        "administrators": [_person(user) for user in (*administrators, me)],
    }
    assert [_person(user)["is_active"] for user in managers] == [False, True, True]


def test_empty_groups(tree, make_user):
    me = make_user(role=ROLE_ADMINISTRATOR)
    assert tree(me) == {
        "teams": [], "no_manager": [], "ceos": [], "administrators": [_person(me)]
    }


def test_one_query_for_all_users(tree, make_user, test_engine):
    """The login check reads the user who asks; the tree needs one more query, for any number of
    teams, and reads no email and no password hash."""
    me = make_user(role=ROLE_ADMINISTRATOR)
    for _ in range(3):
        manager = make_user(role=ROLE_SALES_MANAGER)
        for _ in range(2):
            make_user(role=ROLE_SALES_REP, manager=manager)
    _person(me)  # loads the user for the token now, not between the statements below
    statements = []

    def _record(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(test_engine, "before_cursor_execute", _record)
    try:
        answer = tree(me)
    finally:
        event.remove(test_engine, "before_cursor_execute", _record)
    assert [len(team["sales_reps"]) for team in answer["teams"]] == [2, 2, 2]
    _, for_the_tree = [s for s in statements if "FROM users" in s]
    assert "email" not in for_the_tree and "password_hash" not in for_the_tree


# ---------------------------------------------------------------------------
# Part 3: every cell is what the server does (US7-5, SC-011)

# The column of a role -> one person of it (the fixture `people`).
VIEWERS = {"Sales Rep": "ken", "Sales Manager": "mari", "CEO": "sato", "Administrator": "aiko"}
# Whose record: the user's own, one of Mari's team (for Ken: of a colleague), of another team.
OWNERS = {"own": None, "team": "yui", "outside": "taro"}
# What a word in a cell promises: the records on which the action works.
MEANS = {
    "No": set(),
    "Own": {"own"},
    "Own and team": {"own", "team"},
    "All": {"own", "team", "outside"},
    "On own records": {"own"},
    "On own and team records": {"own", "team"},
    "On all records": {"own", "team", "outside"},
}

# The requests behind each row, by their names in test_role_matrix.ACTIONS. "Create" and "Change
# owner" are below.
ROW_REQUESTS = {
    ("Lead", "See"): ["read a Lead"],
    ("Lead", EDIT_LEAD): [
        "edit a Lead", "mark as Not a fit", "reopen a Lead", "open the Convert page",
        "ask for the Contacts of the Convert page", "convert a Lead",
    ],
    ("Lead", "Delete"): ["delete a Lead"],
    ("Account", "See"): ["read an Account"],
    ("Account", "Edit"): ["edit an Account"],
    ("Account", "Delete"): ["delete an Account"],
    ("Contact", "See"): ["read a Contact"],
    ("Contact", "Edit"): ["edit a Contact"],
    ("Contact", "Delete"): ["delete a Contact"],
    ("Opportunity", "See"): ["read an Opportunity"],
    ("Opportunity", EDIT_OPPORTUNITY): [
        "edit an Opportunity", "move an Opportunity", "mark as Won", "mark as Lost",
        "reopen an Opportunity",
    ],
    ("Opportunity", "Delete"): ["delete an Opportunity"],
    ("Activity", "See"): [
        "read the Activities of an Account", "read the Activities of an Opportunity"],
    ("Activity", "Log"): ["log on an Account", "log on an Opportunity"],
    ("Activity", "Done and Not done"): [
        "Done on an Account", "Done on an Opportunity",
        "Not done on an Account", "Not done on an Opportunity",
    ],
    ("Activity", "Delete"): [
        "delete an Activity of an Account", "delete an Activity of an Opportunity"],
}
# The stage that the edits of test_role_matrix.ACTIONS expect; Won needs an amount.
FIELDS = {"lead": {"stage": "Qualified"}, "opportunity": {"stage": "Proposal", "amount": 1000}}


def test_every_row_and_every_request_is_compared():
    """A new row, or a new action of the app, cannot be forgotten in the comparison."""
    others = {(record, action) for record, action, _ in TABLE if action in ("Create", "Change owner")}
    assert set(ROW_REQUESTS) | others == {(record, action) for record, action, _ in TABLE}
    assert sorted(name for names in ROW_REQUESTS.values() for name in names) == sorted(REQUESTS)


@pytest.fixture
def works_on(ask, db, people, new_record, make_activity):  # noqa: F811
    """works_on(me, request, kind, success, **state) -> on whose records (OWNERS) this request works:
    each with its own fresh record. Everywhere else it must be refused with 403 or 404."""

    def _new(kind, owner, state):
        record_kind, _, activity = kind.partition(" ")
        if not activity:
            return new_record(kind, owner, **FIELDS.get(kind, {}) | state)
        model = {"account": Account, "opportunity": Opportunity}[record_kind]
        record = db.get(model, new_record(record_kind, owner))
        return make_activity(**{record_kind: record}, **FOLLOW_UP, **state).id

    def _works_on(me, request, kind, success, **state):
        found = set()
        for whose, name in OWNERS.items():
            owner = people[name] if name else me
            status, body = ask(me, *request(_new(kind, owner, state), owner))
            assert status in (success, 403, 404), (whose, status, body)
            if status == success:
                found.add(whose)
        return found

    return _works_on


@pytest.mark.parametrize("record", ["Lead", "Account", "Contact", "Opportunity", "Activity"])
@pytest.mark.parametrize("role", VIEWERS)
def test_every_cell_is_what_the_server_does(ask, people, new_record, works_on, role, record):  # noqa: F811
    """US7-5, SC-011: the words come from the answer of 55, the truth from the requests."""
    _, overview = ask(people["aiko"], "GET", PATH)
    column = overview["roles"].index(role)
    cells = {
        row["action"]: row["values"][column]
        for row in overview["rights"] if row["record"] == record
    }
    assert cells
    me, kind = people[VIEWERS[role]], record.lower()

    for action, word in cells.items():
        if action == "Create":
            account_id = new_record("account", me)
            body = {
                "lead": {"last_name": "New", "company": "New KK", "email": "new@example.com"},
                "account": {"name": "New"},
                "contact": {"last_name": "New", "account_id": account_id},
                "opportunity": {
                    "name": "New", "account_id": account_id, "expected_close_date": "2027-01-20"},
            }[kind]
            path = "opportunities" if kind == "opportunity" else f"{kind}s"
            status, _ = ask(me, "POST", path, body)
            assert status == {"Yes": 201, "No": 403}[word], action
        elif action == "Change owner":
            def change_owner(record_id, owner):
                # Somebody whom Mari and Aiko may choose, and never the present owner.
                new_owner = me if owner is people["yui"] else people["yui"]
                stage = FIELDS.get(kind, {}).get("stage")
                return _request(kind, "change_owner", record_id, stage, new_owner)

            assert works_on(me, change_owner, kind, 200) == MEANS[word], action
        else:
            for name in ROW_REQUESTS[record, action]:
                of, state, request, success = REQUESTS[name]
                reached = works_on(
                    me, lambda record_id, _, request=request: request(record_id), of, success, **state
                )
                assert reached == MEANS[word], (action, name)
