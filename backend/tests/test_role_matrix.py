"""Who sees and does what (specs/005-roles-access User Stories 2 and 3; FR-002, FR-003, FR-005,
FR-013 to FR-019; SC-001 to SC-003, SC-005; research.md §2).

IMPORTANT: every expected result here is written BY HAND from the tables of the spec (SEES, TEAM,
CELLS and CREATES below). Never read or work them out from app/permissions.py: a wrong table there
would then pass.

Part 1: who sees what (US2). Part 2: who does what (US3). Part 3: changes of role, manager and owner,
links between records, names of people.
Not here: US4 (new owner), US6 (Convert and duplicates by role), saves at the same moment (US8).

Tests that change a role with a request keep to the seats of phase 8: at most 4 active users with
Administrator, CEO or Sales Manager and 5 active Sales Reps.
"""

from datetime import date
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app import permissions
from app.models import (
    ROLE_ADMINISTRATOR,
    ROLE_CEO,
    ROLE_SALES_MANAGER,
    ROLE_SALES_REP,
    Account,
    Activity,
    Base,
    Contact,
    Lead,
    Opportunity,
)

FORBIDDEN = {"error": {"code": "forbidden", "message": "You do not have permission to do this."}}
NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}
UNKNOWN_ID = 999_999


def _field_error(field, message):
    return {
        "error": {
            "code": "validation_error",
            "message": "Some fields are not valid.",
            "fields": {field: message},
        }
    }


CHOOSE_ACCOUNT = _field_error("account_id", "Choose an Account from the list.")

# ---------------------------------------------------------------------------
# The people and the tables of the spec

# name: (role, manager, active). Rei is "Yui, also when inactive" of the table in User Story 2.
PEOPLE = {
    "Mari": (ROLE_SALES_MANAGER, None, True),
    "Jun": (ROLE_SALES_MANAGER, None, True),
    "Ken": (ROLE_SALES_REP, "Mari", True),
    "Yui": (ROLE_SALES_REP, "Mari", True),
    "Rei": (ROLE_SALES_REP, "Mari", False),
    "Taro": (ROLE_SALES_REP, "Jun", True),
    "Nao": (ROLE_SALES_REP, None, True),
    "Sato": (ROLE_CEO, None, True),
    "Aiko": (ROLE_ADMINISTRATOR, None, True),
}
EVERYONE = {"Mari", "Jun", "Ken", "Yui", "Rei", "Taro", "Nao", "Sato", "Aiko"}

# User Story 2: whose records each person sees.
SEES = {
    "Ken": {"Ken"},
    "Taro": {"Taro"},
    "Nao": {"Nao"},
    "Mari": {"Mari", "Ken", "Yui", "Rei"},
    "Jun": {"Jun", "Taro"},
    "Sato": EVERYONE,
    "Aiko": EVERYONE,
}
TEAM = {"Mari": {"Ken", "Yui", "Rei"}}

# One person for each role, in the order of the columns of User Story 3.
VIEWERS = ("Ken", "Mari", "Sato", "Aiko")

_OWN_TEAM_ALL = ("own", "own and team", "no", "all")
# User Story 3 (the first four rows: User Story 2): Sales Rep, Sales Manager, CEO, Administrator.
CELLS = {
    "read a Lead": ("own", "own and team", "all", "all"),
    "read an Account": ("own", "own and team", "all", "all"),
    "read a Contact": ("own", "own and team", "all", "all"),
    "read an Opportunity": ("own", "own and team", "all", "all"),
    "read the Activities of an Account": ("own", "own and team", "all", "all"),
    "read the Activities of an Opportunity": ("own", "own and team", "all", "all"),
    "edit a Lead": _OWN_TEAM_ALL,
    "edit an Account": _OWN_TEAM_ALL,
    "edit a Contact": _OWN_TEAM_ALL,
    "edit an Opportunity": _OWN_TEAM_ALL,
    "move an Opportunity": _OWN_TEAM_ALL,
    "mark as Won": _OWN_TEAM_ALL,
    "mark as Lost": _OWN_TEAM_ALL,
    "reopen an Opportunity": _OWN_TEAM_ALL,
    "mark as Not a fit": _OWN_TEAM_ALL,
    "reopen a Lead": _OWN_TEAM_ALL,
    "open the Convert page": _OWN_TEAM_ALL,
    "ask for the Contacts of the Convert page": _OWN_TEAM_ALL,
    "convert a Lead": _OWN_TEAM_ALL,
    "delete a Lead": _OWN_TEAM_ALL,
    "delete a Contact": _OWN_TEAM_ALL,
    "delete an Account": ("no", "own and team", "no", "all"),
    "delete an Opportunity": ("no", "own and team", "no", "all"),
    "log on an Account": _OWN_TEAM_ALL,
    "log on an Opportunity": _OWN_TEAM_ALL,
    "delete an Activity of an Account": _OWN_TEAM_ALL,
    "delete an Activity of an Opportunity": _OWN_TEAM_ALL,
    "Done on an Account": _OWN_TEAM_ALL,
    "Done on an Opportunity": _OWN_TEAM_ALL,
    "Not done on an Account": _OWN_TEAM_ALL,
    "Not done on an Opportunity": _OWN_TEAM_ALL,
}
CREATES = {"Ken": True, "Mari": True, "Sato": False, "Aiko": True}

NEW_ACTIVITY = {"type": "Call", "activity_date": "2026-12-21", "text": "Called."}
NEW_NEW = {
    "account_choice": "new",
    "contact_choice": "new",
    "opportunity": {"name": "Renewal", "expected_close_date": "2027-02-15"},
}

# action: (kind of record, its state, the request, the status when it works)
ACTIONS = {
    "read a Lead": ("lead", {}, lambda i: ("GET", f"leads/{i}", None), 200),
    "read an Account": ("account", {}, lambda i: ("GET", f"accounts/{i}", None), 200),
    "read a Contact": ("contact", {}, lambda i: ("GET", f"contacts/{i}", None), 200),
    "read an Opportunity": ("opportunity", {}, lambda i: ("GET", f"opportunities/{i}", None), 200),
    "read the Activities of an Account": (
        "account", {}, lambda i: ("GET", f"activities?account_id={i}", None), 200),
    "read the Activities of an Opportunity": (
        "opportunity", {}, lambda i: ("GET", f"activities?opportunity_id={i}", None), 200),
    "edit a Lead": (
        "lead", {},
        lambda i: ("PATCH", f"leads/{i}", {"opened_stage": "Qualified", "job_title": "New"}), 200),
    "edit an Account": ("account", {}, lambda i: ("PATCH", f"accounts/{i}", {"city": "New"}), 200),
    "edit a Contact": (
        "contact", {}, lambda i: ("PATCH", f"contacts/{i}", {"job_title": "New"}), 200),
    "edit an Opportunity": (
        "opportunity", {},
        lambda i: ("PATCH", f"opportunities/{i}", {"opened_stage": "Proposal", "amount": 5}), 200),
    "move an Opportunity": (
        "opportunity", {},
        lambda i: ("POST", f"opportunities/{i}/move", {"stage": "Discovery"}), 200),
    "mark as Won": ("opportunity", {}, lambda i: ("POST", f"opportunities/{i}/won", None), 200),
    "mark as Lost": (
        "opportunity", {},
        lambda i: ("POST", f"opportunities/{i}/lost", {"lost_reason": "Price"}), 200),
    "reopen an Opportunity": (
        "opportunity", {"stage": "Won", "closed_date": date(2026, 12, 20)},
        lambda i: ("POST", f"opportunities/{i}/reopen", {"stage": "New"}), 200),
    "mark as Not a fit": (
        "lead", {},
        lambda i: ("POST", f"leads/{i}/not-a-fit", {"not_a_fit_reason": "No need"}), 200),
    "reopen a Lead": (
        "lead", {"stage": "Not a fit", "not_a_fit_reason": "No need"},
        lambda i: ("POST", f"leads/{i}/reopen", {"stage": "New"}), 200),
    "open the Convert page": ("lead", {}, lambda i: ("GET", f"leads/{i}/convert", None), 200),
    "ask for the Contacts of the Convert page": (
        "lead", {}, lambda i: ("GET", f"leads/{i}/convert/contacts", None), 200),
    "convert a Lead": ("lead", {}, lambda i: ("POST", f"leads/{i}/convert", NEW_NEW), 200),
    "delete a Lead": ("lead", {}, lambda i: ("DELETE", f"leads/{i}", None), 204),
    "delete a Contact": ("contact", {}, lambda i: ("DELETE", f"contacts/{i}", None), 204),
    "delete an Account": ("account", {}, lambda i: ("DELETE", f"accounts/{i}", None), 204),
    "delete an Opportunity": (
        "opportunity", {}, lambda i: ("DELETE", f"opportunities/{i}", None), 204),
    "log on an Account": (
        "account", {}, lambda i: ("POST", "activities", NEW_ACTIVITY | {"account_id": i}), 201),
    "log on an Opportunity": (
        "opportunity", {},
        lambda i: ("POST", "activities", NEW_ACTIVITY | {"opportunity_id": i}), 201),
    "delete an Activity of an Account": (
        "account activity", {}, lambda i: ("DELETE", f"activities/{i}", None), 204),
    "delete an Activity of an Opportunity": (
        "opportunity activity", {}, lambda i: ("DELETE", f"activities/{i}", None), 204),
    "Done on an Account": (
        "account activity", {}, lambda i: ("POST", f"activities/{i}/done", None), 200),
    "Done on an Opportunity": (
        "opportunity activity", {}, lambda i: ("POST", f"activities/{i}/done", None), 200),
    "Not done on an Account": (
        "account activity", {"is_done": True},
        lambda i: ("POST", f"activities/{i}/not-done", None), 200),
    "Not done on an Opportunity": (
        "opportunity activity", {"is_done": True},
        lambda i: ("POST", f"activities/{i}/not-done", None), 200),
}


def test_every_action_has_a_row_in_the_table():
    assert set(ACTIONS) == set(CELLS)


# ---------------------------------------------------------------------------
# Data and requests


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    return clock


@pytest.fixture
def world(db, make_user):
    """world(**state) -> .people {name: User} and .ids {kind: {owner's name: id}}: everybody of
    PEOPLE with one record of each kind. `state` changes the fields of one kind.

    - "account" has a Contact and an Activity but no Opportunity, so it can be deleted;
    - "customer" is the Account of the Opportunity;
    - every Activity was logged by someone who may not see the record (US3-7);
    - every name starts with the owner's name; the amounts are 1, 2, 4, ... so a total tells
      which Opportunities are in it."""

    def _world(kind=None, state=None):
        people = {}
        for name, (role, manager, is_active) in PEOPLE.items():
            people[name] = make_user(
                full_name=f"{name} Sun", email=f"{name}@example.com", role=role,
                manager=people.get(manager), is_active=is_active,
            )
        user_ids = {name: user.id for name, user in people.items()}

        def fields(of, **defaults):
            return defaults | (state if of == kind else {})

        rows = {}
        for number, name in enumerate(PEOPLE):
            owner = {"owner_id": user_ids[name]}
            logger = {"owner_id": user_ids["Nao" if name == "Taro" else "Taro"]}
            follow_up = {
                "type": "Call", "activity_date": date(2026, 12, 20), "text": f"{name} call",
                "next_action": "Call again", "due_date": date(2027, 1, 10),
            }
            account = Account(**owner, **fields("account", name=f"{name} Kobe"))
            customer = Account(**owner, name=f"{name} Kobe customer")
            db.add_all([account, customer])
            db.flush()
            opportunity = Opportunity(
                **owner, account_id=customer.id, currency_code="JPY",
                **fields("opportunity", name=f"{name} Kobe", stage="Proposal", amount=2**number,
                         expected_close_date=date(2027, 1, 20)),
            )
            db.add(opportunity)
            db.flush()
            rows[name] = {
                "account": account,
                "customer": customer,
                "opportunity": opportunity,
                "contact": Contact(
                    **owner, account_id=account.id, **fields("contact", last_name=f"{name} Kobe")),
                "lead": Lead(
                    **owner, **fields("lead", last_name=f"{name} Kobe", company=f"{name} KK",
                                      email=f"{name}@lead.example.com", stage="Qualified")),
                "account activity": Activity(
                    **logger, account_id=account.id, **fields("account activity", **follow_up)),
                "opportunity activity": Activity(
                    **logger, opportunity_id=opportunity.id,
                    **fields("opportunity activity", **follow_up)),
            }
            db.add_all(rows[name].values())
        db.commit()
        ids = {}
        for name, records in rows.items():
            for record_kind, record in records.items():
                ids.setdefault(record_kind, {})[name] = record.id
        return SimpleNamespace(people=people, ids=ids)

    return _world


@pytest.fixture
def ask(client, auth_header):
    """ask(user, method, path, body=None) -> the response, with a token of that user."""

    def _ask(user, method, path, body=None):
        return client.request(method, f"/api/{path}", json=body, headers=auth_header(user))

    return _ask


@pytest.fixture
def everything(db):
    """everything() -> every row of every table as it is saved now."""

    def _everything():
        db.rollback()  # new snapshot: MySQL REPEATABLE READ
        return {
            table.name: [tuple(row) for row in db.execute(select(table).order_by(*table.primary_key))]
            for table in Base.metadata.sorted_tables
        }

    return _everything


def _of(ids, names):
    return {ids[name] for name in names}


def _listed(response):
    assert response.status_code == 200, response.text
    found = [item["id"] for item in response.json()]
    assert len(found) == len(set(found))
    return set(found)


# ===========================================================================
# Part 1: who sees what (US2)

MODELS = {"lead": Lead, "account": Account, "contact": Contact, "opportunity": Opportunity}


def _seen(db, user):
    """{kind: ids} from visible_records, after checking that can(read) says exactly the same."""
    seen = {}
    for kind, model in MODELS.items():
        seen[kind] = set(db.scalars(permissions.visible_records(user, kind, select(model.id))))
        may_read = {r.id for r in db.scalars(select(model)) if permissions.can(user, "read", kind, r)}
        assert may_read == seen[kind], kind
    seen["activity"] = set(
        db.scalars(permissions.visible_records(user, "activity", select(Activity.id)))
    )
    may_read = {
        a.id for a in db.scalars(select(Activity))
        if permissions.can(user, "read", "activity", a.account or a.opportunity)
    }
    assert may_read == seen["activity"], "activity"
    return seen


@pytest.mark.parametrize("viewer", SEES)
def test_may_read_and_is_in_the_list_always_agree(db, world, viewer):
    """FR-016: for every kind of record and Activity and every kind of owner."""
    w = world()
    names = SEES[viewer]
    assert _seen(db, w.people[viewer]) == {
        "lead": _of(w.ids["lead"], names),
        "account": _of(w.ids["account"], names) | _of(w.ids["customer"], names),
        "contact": _of(w.ids["contact"], names),
        "opportunity": _of(w.ids["opportunity"], names),
        "activity": _of(w.ids["account activity"], names)
        | _of(w.ids["opportunity activity"], names),
    }


def test_an_inactive_user_and_no_user_see_nothing(db, world):
    w = world()
    nothing = {kind: set() for kind in (*MODELS, "activity")}
    assert _seen(db, None) == nothing
    for user in w.people.values():
        user.is_active = False
    db.commit()
    for name, user in w.people.items():
        assert _seen(db, user) == nothing, name


def test_reading_and_editing_are_the_same_for_an_account_and_an_opportunity(db, world):
    """research.md §2: the page "Who can do what" shows one row for the Activities of both."""
    w = world()
    for viewer in w.people.values():
        for owner in PEOPLE:
            account = db.get(Account, w.ids["account"][owner])
            opportunity = db.get(Opportunity, w.ids["opportunity"][owner])
            for action in ("read", "edit"):
                assert permissions.can(viewer, action, "account", account) == permissions.can(
                    viewer, action, "opportunity", opportunity
                ), (viewer.full_name, action, owner)


@pytest.mark.parametrize("viewer", SEES)
def test_lists_searches_and_choices(world, ask, viewer):
    """US2-1 to US2-4."""
    w = world()
    me, names = w.people[viewer], SEES[viewer]
    accounts = {name: {w.ids["account"][name], w.ids["customer"][name]} for name in PEOPLE}
    expected = {
        "leads": {name: {w.ids["lead"][name]} for name in PEOPLE},
        "accounts": accounts,
        "contacts": {name: {w.ids["contact"][name]} for name in PEOPLE},
        "opportunities": {name: {w.ids["opportunity"][name]} for name in PEOPLE},
    }
    for path, ids in expected.items():
        visible = set().union(*(ids[name] for name in names))
        assert _listed(ask(me, "GET", path)) == visible, path
        assert _listed(ask(me, "GET", f"{path}?q=kobe")) == visible, path
        for name in PEOPLE:
            found = _listed(ask(me, "GET", f"{path}?q={name}"))
            assert found == (ids[name] if name in names else set()), (path, name)
    assert _listed(ask(me, "GET", "choices/accounts")) == set().union(
        *(accounts[name] for name in names)
    )


@pytest.mark.parametrize("viewer", VIEWERS)
def test_every_group_of_the_leads_list(db, world, ask, viewer):
    w = world()
    ids = {"open": w.ids["lead"], "not_a_fit": {}, "converted": {}}
    for name, user in w.people.items():
        for group, stage in (("not_a_fit", "Not a fit"), ("converted", "Converted")):
            lead = Lead(owner_id=user.id, last_name=name, company="KK", stage=stage)
            db.add(lead)
            db.flush()
            ids[group][name] = lead.id
    db.commit()
    visible = {group: _of(ids[group], SEES[viewer]) for group in ids}
    for group, expected in visible.items():
        assert _listed(ask(w.people[viewer], "GET", f"leads?group={group}")) == expected, group
    assert _listed(ask(w.people[viewer], "GET", "leads?group=all")) == set().union(
        *visible.values()
    )


# The amounts are 1, 2, 4, ... in the order of PEOPLE, so these totals are worked out by hand.
BOARD = {"Ken": (1, 4), "Mari": (4, 1 + 4 + 8 + 16), "Sato": (9, 511), "Aiko": (9, 511)}


@pytest.mark.parametrize(
    ("column", "state"),
    [("Proposal", {}), ("Won", {"stage": "Won", "closed_date": date(2026, 12, 20)})],
)
@pytest.mark.parametrize("viewer", VIEWERS)
def test_board_cards_counts_and_totals(world, ask, viewer, column, state):
    """US2-1 to US2-4 for the board: every count and total covers only the visible records."""
    w = world("opportunity", state)
    columns = ask(w.people[viewer], "GET", "opportunities/board").json()["columns"]
    for shown in columns:
        cards = {card["id"] for card in shown["cards"]}
        if shown["stage"] == column:
            assert (shown["count"], shown["total"]) == BOARD[viewer]
            assert cards == _of(w.ids["opportunity"], SEES[viewer])
        else:
            assert (shown["count"], shown["total"], cards) == (0, 0, set())


def test_my_opportunities_of_a_ceo_without_records(ask, make_user, make_opportunity):
    """US2-11."""
    sato = make_user(role=ROLE_CEO)
    make_opportunity()
    response = ask(sato, "GET", "opportunities/board?view=mine")
    assert response.status_code == 200
    columns = response.json()["columns"]
    assert [(c["count"], c["total"], c["cards"]) for c in columns] == [(0, 0, [])] * 6


def test_a_sales_manager_without_a_team_sees_only_their_own(ask, make_user, world, make_account):
    """US2-12."""
    world()
    emi = make_user(role=ROLE_SALES_MANAGER)
    assert _listed(ask(emi, "GET", "accounts")) == set()
    own = make_account(owner=emi)
    assert _listed(ask(emi, "GET", "accounts")) == {own.id}


def test_records_of_others_on_a_visible_account_are_not_shown(
    ask, world, make_contact, make_opportunity, make_activity
):
    """US2-6, FR-014: Ken's Account with a Contact and an Opportunity of Taro."""
    w = world()
    ken, taro, sato = w.people["Ken"], w.people["Taro"], w.people["Sato"]
    account_id = w.ids["customer"]["Ken"]
    account = SimpleNamespace(id=account_id)
    contact_id = make_contact(owner=taro, account=account).id
    opportunity = make_opportunity(owner=taro, account=account)
    activity_id = make_activity(owner=ken, opportunity=opportunity).id
    kens = w.ids["opportunity"]["Ken"]
    kens_activity = w.ids["opportunity activity"]["Ken"]

    def shown(user):
        activities = ask(user, "GET", f"activities?account_id={account_id}").json()["activities"]
        return (
            _listed(ask(user, "GET", f"contacts?account_id={account_id}")),
            _listed(ask(user, "GET", f"opportunities?account_id={account_id}")),
            {activity["id"] for activity in activities},
        )

    assert shown(ken) == (set(), {kens}, {kens_activity})
    assert shown(sato) == (
        {contact_id}, {kens, opportunity.id}, {kens_activity, activity_id}
    )


def test_a_hidden_account_of_a_visible_record(ask, world, make_contact, make_opportunity):
    """US2-7 and exceptions 2 and 6 of FR-017: no id and no name of Taro's Account. (The field
    `account_hidden` of a Contact is tested in test_allowed.py.)"""
    w = world()
    ken, account_id = w.people["Ken"], w.ids["account"]["Taro"]
    account = SimpleNamespace(id=account_id)
    opportunity_id = make_opportunity(owner=ken, account=account, stage="Discovery").id
    contact_id = make_contact(owner=ken, account=account).id

    board = ask(ken, "GET", "opportunities/board").json()["columns"]
    answers = [
        ask(ken, "GET", f"opportunities/{opportunity_id}").json(),
        ask(ken, "GET", f"contacts/{contact_id}").json(),
        *(o for o in ask(ken, "GET", "opportunities").json() if o["id"] == opportunity_id),
        *(c for c in ask(ken, "GET", "contacts").json() if c["id"] == contact_id),
        *next(column for column in board if column["stage"] == "Discovery")["cards"],
    ]
    assert len(answers) == 5
    for answer in answers:
        assert answer["account"] is None
        assert "Taro" not in str(answer)
    # The sections of the hidden Account say no more than those of an unknown one.
    for path in ("contacts", "opportunities"):
        for asked in (account_id, UNKNOWN_ID):
            assert ask(ken, "GET", f"{path}?account_id={asked}").json() == []


def test_hidden_records_of_a_converted_lead_are_not_available(db, ask, world):
    """US2-9, exception 3 of FR-017: one answer for each link by its own owner."""
    w = world()
    lead = Lead(
        owner_id=w.people["Ken"].id, last_name="Done", company="KK", stage="Converted",
        converted_account_id=w.ids["account"]["Taro"],
        converted_contact_id=w.ids["contact"]["Yui"],
        converted_opportunity_id=w.ids["opportunity"]["Ken"],
    )
    db.add(lead)
    db.commit()
    lead_id = lead.id

    def links(name):
        body = ask(w.people[name], "GET", f"leads/{lead_id}").json()
        return [body[f"converted_{kind}"] for kind in ("account", "contact", "opportunity")]

    hidden = {"available": False}
    taros = {"available": True, "id": w.ids["account"]["Taro"], "name": "Taro Kobe"}
    yuis = {"available": True, "id": w.ids["contact"]["Yui"], "name": "Yui Kobe"}
    kens = {"available": True, "id": w.ids["opportunity"]["Ken"], "name": "Ken Kobe"}
    assert links("Ken") == [hidden, hidden, kens]
    assert links("Mari") == [hidden, yuis, kens]
    assert links("Sato") == [taros, yuis, kens]


def test_an_activity_follows_its_record_not_the_person_who_logged_it(ask, world):
    """US2-10: Taro logged it on Ken's Account."""
    w = world()
    ken, taro = w.people["Ken"], w.people["Taro"]
    path = f"activities?account_id={w.ids['account']['Ken']}"
    (activity,) = ask(ken, "GET", path).json()["activities"]
    assert activity["logged_by"] == {"id": taro.id, "full_name": "Taro Sun"}
    for request in (("GET", path), ("DELETE", f"activities/{activity['id']}"),
                    ("POST", f"activities/{activity['id']}/done")):
        response = ask(taro, *request)
        assert (response.status_code, response.json()) == (404, NOT_FOUND), request


@pytest.mark.parametrize("viewer", SEES)
def test_recent_activities_with_every_filter(db, world, ask, viewer):
    """013 (specs/013-activities-page US1-7, US2-2, US2-3, FR-007, FR-011, SC-001): endpoint 57 shows exactly
    the Activities on the records of the people in SEES, with every view and type, and their number (D17).

    In `world` every Activity is a Call, and nobody logged one on a record they may see. So here the viewer
    and someone else each log one of every type on the Account and the Opportunity of everybody, also on the
    hidden ones (the CEO and the Administrator have none)."""
    w = world()
    me = w.people[viewer]
    someone = w.people["Taro" if viewer == "Nao" else "Nao"]
    logged = []  # (the owner of the record, the type, logged by the viewer?, the Activity)
    for owner in PEOPLE:
        for link, kind in (("account_id", "account"), ("opportunity_id", "opportunity")):
            for type_ in ("Call", "Visit", "Email", "Note"):
                for logger in (me, someone):
                    activity = Activity(
                        owner_id=logger.id, type=type_, activity_date=date(2026, 12, 21), text="New.",
                        **{link: w.ids[kind][owner]},
                    )
                    logged.append((owner, type_, logger is me, activity))
    db.add_all(activity for *_, activity in logged)
    db.commit()
    entries = [(owner, type_, is_mine, activity.id) for owner, type_, is_mine, activity in logged]
    # Those of `world`: Calls, and none that the viewer both logged and may see.
    entries += [
        (owner, "Call", False, w.ids[kind][owner])
        for kind in ("account activity", "opportunity activity") for owner in SEES[viewer]
    ]

    def shown(**params):
        """The ids of all steps, and `total` of the first one; every later one has none (D18)."""
        found, totals, after = [], [], {}
        for _ in range(10):
            query = "&".join(f"{name}={value}" for name, value in (params | after).items())
            response = ask(me, "GET", f"activities/recent?{query}")
            assert response.status_code == 200, response.text
            answer = response.json()
            found += [activity["id"] for activity in answer["activities"]]
            totals.append(answer["total"])
            if answer["next"] is None:
                assert len(found) == len(set(found))
                assert totals[1:] == [None] * (len(totals) - 1)
                return set(found), totals[0]
            after = {"after": answer["next"]}
        raise AssertionError("the list does not end")

    for view in ("all", "mine"):
        for type_ in (None, "Call", "Visit", "Email", "Note"):
            expected = {
                activity_id for owner, of, is_mine, activity_id in entries
                if owner in SEES[viewer] and (view == "all" or is_mine) and type_ in (None, of)
            }
            assert expected
            params = {"view": view} | ({"type": type_} if type_ else {})
            assert shown(**params) == (expected, len(expected)), params


# ===========================================================================
# Part 2: who does what (US3), and hidden = unknown (US2-5, SC-003)


def _reached(viewer, cell):
    return {
        "no": set(),
        "own": {viewer},
        "own and team": {viewer} | TEAM.get(viewer, set()),
        "all": EVERYONE,
    }[cell]


@pytest.mark.parametrize("viewer", VIEWERS)
@pytest.mark.parametrize("action", CELLS)
def test_table_of_rights(world, ask, everything, action, viewer):
    """Every cell of User Stories 2 and 3 (SC-001; US2-5, US3-1 to US3-5, US3-7) with direct
    requests: a hidden record is answered as an unknown id, a visible one without the right with
    403, and neither changes anything."""
    kind, state, request, success = ACTIONS[action]
    w = world(kind, state)
    me = w.people[viewer]
    works = _reached(viewer, CELLS[action][VIEWERS.index(viewer)])

    def send(record_id):
        method, path, body = request(record_id)
        response = ask(me, method, path, body)
        return response.status_code, response.json() if response.content else None

    before = everything()
    assert send(UNKNOWN_ID) == (404, NOT_FOUND)
    for owner in EVERYONE - works:
        expected = (403, FORBIDDEN) if owner in SEES[viewer] else (404, NOT_FOUND)
        assert send(w.ids[kind][owner]) == expected, owner
    assert everything() == before

    is_reading = request(0)[0] == "GET"
    for owner in works:
        status, body = send(w.ids[kind][owner])
        assert status == success, (owner, body)
        after = everything()
        assert (after == before) == is_reading, owner
        before = after


@pytest.mark.parametrize("viewer", VIEWERS)
@pytest.mark.parametrize("kind", MODELS)
def test_create(world, ask, everything, db, viewer, kind):
    """The first row of the table; the creator is the owner (FR-025). Nothing for a CEO, also not
    on their own Account."""
    w = world()
    me = w.people[viewer]
    account_id = w.ids["account"][viewer]
    path, body = {
        "lead": ("leads", {"last_name": "New", "company": "New KK", "email": "new@example.com"}),
        "account": ("accounts", {"name": "New"}),
        "contact": ("contacts", {"last_name": "New", "account_id": account_id}),
        "opportunity": (
            "opportunities",
            {"name": "New", "account_id": account_id, "expected_close_date": "2027-01-20"},
        ),
    }[kind]
    before = everything()
    response = ask(me, "POST", path, body)
    if CREATES[viewer]:
        assert response.status_code == 201, response.text
        db.rollback()
        assert db.get(MODELS[kind], response.json()["id"]).owner_id == me.id
    else:
        assert (response.status_code, response.json()) == (403, FORBIDDEN)
        assert everything() == before


def test_a_refused_delete_keeps_the_activities(world, ask, db):
    """US3-2: Ken deletes an own Account and an own Opportunity."""
    w = world()
    for path, kind in (("accounts", "account"), ("opportunities", "opportunity")):
        response = ask(w.people["Ken"], "DELETE", f"{path}/{w.ids[kind]['Ken']}")
        assert (response.status_code, response.json()) == (403, FORBIDDEN)
        db.rollback()
        assert db.get(Activity, w.ids[f"{kind} activity"]["Ken"]) is not None


# US3-8: the order of the answers ------------------------------------------------


@pytest.mark.parametrize(
    ("kind", "path", "body", "field", "message"),
    [
        ("account", "accounts/{}", {"name": " "}, "name", "Account name is required."),
        ("contact", "contacts/{}", {"last_name": " "}, "last_name", "Last name is required."),
    ],
)
@pytest.mark.parametrize("viewer", ["Ken", "Sato"])
def test_a_value_that_is_wrong_by_itself_comes_first(
    world, ask, viewer, kind, path, body, field, message
):
    """For everyone, and the same for a visible, a hidden and an unknown record."""
    w = world()
    for record_id in (w.ids[kind]["Ken"], w.ids[kind]["Taro"], UNKNOWN_ID):
        response = ask(w.people[viewer], "PATCH", path.format(record_id), body)
        assert (response.status_code, response.json()) == (422, _field_error(field, message))


@pytest.fixture
def awkward(world, db):
    """Records of Ken that also break another rule: a Won Opportunity, a converted Lead, and an
    Account with an Opportunity. The same requests for each person, and the answer when only the
    other rule is broken."""
    w = world("opportunity", {"stage": "Won", "closed_date": date(2026, 12, 20)})
    lead = Lead(owner_id=w.people["Ken"].id, last_name="Done", company="KK", stage="Converted")
    db.add(lead)
    db.commit()
    opportunity_id, open_lead = w.ids["opportunity"]["Ken"], w.ids["lead"]["Ken"]
    customer = w.ids["customer"]["Ken"]
    requests = [
        ("POST", f"opportunities/{opportunity_id}/move", {"stage": "New"}, "already_closed"),
        ("POST", f"opportunities/{opportunity_id}/won", None, "already_won"),
        ("PATCH", f"opportunities/{opportunity_id}",
         {"opened_stage": "Won", "account_id": UNKNOWN_ID}, "validation_error"),
        ("PATCH", f"leads/{lead.id}", {"opened_stage": "New"}, "lead_converted"),
        ("DELETE", f"leads/{lead.id}", None, "lead_converted"),
        ("POST", f"leads/{lead.id}/convert", NEW_NEW, "lead_already_converted"),
        ("GET", f"leads/{lead.id}/convert", None, "lead_already_converted"),
        ("POST", f"leads/{open_lead}/convert",
         {"account_choice": "existing", "account_id": UNKNOWN_ID, "contact_choice": "new"},
         "validation_error"),
        ("PATCH", f"contacts/{w.ids['contact']['Ken']}", {"account_id": UNKNOWN_ID},
         "validation_error"),
        ("POST", "activities",
         NEW_ACTIVITY | {"account_id": customer, "next_action": "Call"}, "validation_error"),
        ("DELETE", f"accounts/{customer}", None, "account_has_opportunities"),
    ]
    return SimpleNamespace(people=w.people, requests=requests)


@pytest.mark.parametrize("viewer", ["Mari", "Aiko"])
def test_the_messages_of_the_other_rules_stay(awkward, ask, everything, viewer):
    before = everything()
    for method, path, body, code in awkward.requests:
        response = ask(awkward.people[viewer], method, path, body)
        assert response.json()["error"]["code"] == code, (method, path)
    assert everything() == before


@pytest.mark.parametrize(
    ("viewer", "expected"), [("Sato", (403, FORBIDDEN)), ("Taro", (404, NOT_FOUND))]
)
def test_the_right_is_checked_before_the_other_rules(awkward, ask, everything, viewer, expected):
    before = everything()
    for method, path, body, _ in awkward.requests:
        response = ask(awkward.people[viewer], method, path, body)
        assert (response.status_code, response.json()) == expected, (method, path)
    assert everything() == before


def test_ken_may_not_delete_an_account_and_hears_nothing_about_its_opportunities(world, ask):
    w = world()
    response = ask(w.people["Ken"], "DELETE", f"accounts/{w.ids['customer']['Ken']}")
    assert (response.status_code, response.json()) == (403, FORBIDDEN)


def test_a_ceo_hears_nothing_about_duplicates_or_the_account(world, ask):
    """contracts "Creating a record": the right comes before the chosen Account and duplicates."""
    w = world()
    for path, body in (
        ("accounts", {"name": "Ken Kobe"}),
        ("contacts", {"last_name": "New", "account_id": UNKNOWN_ID}),
        ("leads", {"last_name": "New", "company": "KK"}),
        ("opportunities",
         {"name": "New", "account_id": UNKNOWN_ID, "expected_close_date": "2027-01-20"}),
    ):
        response = ask(w.people["Sato"], "POST", path, body)
        assert (response.status_code, response.json()) == (403, FORBIDDEN), path


# ===========================================================================
# Part 3: changes of role, manager and owner; links; names


@pytest.fixture
def aiko(make_user):
    return make_user(full_name="Aiko Sun", role=ROLE_ADMINISTRATOR)


@pytest.fixture
def mari(make_user):
    return make_user(full_name="Mari Sun", role=ROLE_SALES_MANAGER)


@pytest.fixture
def ken(make_user, mari):
    return make_user(full_name="Ken Sun", role=ROLE_SALES_REP, manager=mari)


@pytest.fixture
def yui(make_user, mari):
    return make_user(full_name="Yui Sun", role=ROLE_SALES_REP, manager=mari)


@pytest.fixture
def jun(make_user):
    return make_user(full_name="Jun Sun", role=ROLE_SALES_MANAGER)


@pytest.fixture
def taro(make_user, jun):
    return make_user(full_name="Taro Sun", role=ROLE_SALES_REP, manager=jun)


@pytest.fixture
def session(client, auth_header):
    """session(user) -> a function that sends requests with ONE token, made now. So a later
    change of the user is tested without a new login (FR-005)."""

    def _session(user):
        headers = auth_header(user)

        def send(method, path, body=None):
            return client.request(method, f"/api/{path}", json=body, headers=headers)

        return send

    return _session


@pytest.fixture
def change_user(session, aiko):
    """change_user(user, role=..., manager_id=...): Aiko saves it on the Users page."""
    as_aiko = session(aiko)

    def _change(user, **changes):
        response = as_aiko("PATCH", f"users/{user.id}", changes)
        assert response.status_code == 200, response.text

    return _change


def _sees(send, account_id):
    """Does this person see the Account? Its page and the list must say the same."""
    listed = account_id in _listed(send("GET", "accounts"))
    page = send("GET", f"accounts/{account_id}")
    if listed:
        assert page.status_code == 200
    else:
        assert (page.status_code, page.json()) == (404, NOT_FOUND)
    return listed


def _edit(send, account_id):
    return send("PATCH", f"accounts/{account_id}", {"city": "Kobe"})


def test_a_changed_manager_counts_from_the_next_request(session, change_user, ken, mari, jun,
                                                        make_account):
    """Edge Cases: Ken moves to Jun's team, and all records move along."""
    account_id = make_account(owner=ken).id
    as_ken, as_mari, as_jun = session(ken), session(mari), session(jun)
    assert [_sees(send, account_id) for send in (as_ken, as_mari, as_jun)] == [True, True, False]
    change_user(ken, manager_id=jun.id)
    assert [_sees(send, account_id) for send in (as_ken, as_mari, as_jun)] == [True, False, True]
    assert _edit(as_mari, account_id).json() == NOT_FOUND
    assert _edit(as_jun, account_id).status_code == 200


@pytest.mark.parametrize("role", [ROLE_SALES_MANAGER, ROLE_CEO, ROLE_ADMINISTRATOR])
def test_a_sales_rep_with_another_role_keeps_the_records(
    session, change_user, ken, yui, mari, make_account, make_activity, role
):
    """Edge Cases "Special users" and "Role changes"; US3-6 for the CEO."""
    account = make_account(owner=ken)
    account_id = account.id
    activity_id = make_activity(owner=ken, account=account, next_action="Call",
                                due_date=date(2027, 1, 10)).id
    yuis = make_account(owner=yui).id
    as_ken, as_mari = session(ken), session(mari)
    assert _edit(as_ken, account_id).status_code == 200

    change_user(ken, role=role)

    assert _sees(as_ken, account_id) is True
    assert _sees(as_ken, yuis) is (role != ROLE_SALES_MANAGER)
    assert _sees(as_mari, account_id) is False
    requests = [
        ("PATCH", f"accounts/{account_id}", {"city": "Osaka"}, 200),
        ("POST", f"activities/{activity_id}/done", None, 200),
        ("DELETE", f"activities/{activity_id}", None, 204),
        ("DELETE", f"accounts/{account_id}", None, 204),
    ]
    for method, path, body, success in requests:
        response = as_ken(method, path, body)
        if role == ROLE_CEO:
            assert (response.status_code, response.json()) == (403, FORBIDDEN), path
        else:
            assert response.status_code == success, path


def test_an_administrator_gives_the_record_of_a_ceo_to_someone_else(
    session, change_user, aiko, ken, yui, mari, make_account
):
    account_id = make_account(owner=ken).id
    change_user(ken, role=ROLE_CEO)
    response = session(aiko)("PATCH", f"accounts/{account_id}", {"owner_id": yui.id})
    assert response.status_code == 200, response.text
    assert _sees(session(yui), account_id) and _sees(session(mari), account_id)


def test_a_sales_manager_who_becomes_a_sales_rep(
    session, change_user, ken, mari, jun, make_account
):
    own, kens = make_account(owner=mari).id, make_account(owner=ken).id
    as_mari, as_jun = session(mari), session(jun)
    change_user(ken, manager_id=jun.id)
    change_user(mari, role=ROLE_SALES_REP, manager_id=jun.id)
    assert (_sees(as_mari, own), _sees(as_mari, kens)) == (True, False)
    assert (_sees(as_jun, own), _sees(as_jun, kens)) == (True, True)
    assert _edit(as_mari, own).status_code == 200
    assert as_mari("DELETE", f"accounts/{own}").json() == FORBIDDEN


@pytest.mark.parametrize("old", [ROLE_CEO, ROLE_ADMINISTRATOR])
def test_a_ceo_or_an_administrator_who_gets_another_role(
    session, change_user, make_user, ken, mari, make_account, old
):
    """Edge Cases (checklist): from the next request only what the new role allows."""
    emi = make_user(full_name="Emi Sun", role=old)
    own, kens = make_account(owner=emi).id, make_account(owner=ken).id
    as_emi, as_mari = session(emi), session(mari)
    assert (_sees(as_emi, own), _sees(as_emi, kens), _sees(as_mari, own)) == (True, True, False)

    change_user(emi, role=ROLE_SALES_MANAGER)
    assert (_sees(as_emi, own), _sees(as_emi, kens)) == (True, False)  # the team is empty
    assert _edit(as_emi, own).status_code == 200  # a former CEO can change their own again
    change_user(ken, manager_id=emi.id)
    assert (_sees(as_emi, kens), _sees(as_mari, kens)) == (True, False)
    change_user(ken, manager_id=mari.id)

    change_user(emi, role=ROLE_SALES_REP, manager_id=mari.id)
    assert (_sees(as_emi, own), _sees(as_emi, kens), _sees(as_mari, own)) == (True, False, True)
    assert _edit(as_emi, own).status_code == 200
    assert as_emi("DELETE", f"accounts/{own}").json() == FORBIDDEN


def test_the_records_of_a_deactivated_sales_rep_stay_with_the_manager(
    session, change_user, ken, yui, mari, make_account
):
    account_id = make_account(owner=ken).id
    change_user(ken, is_active=False)
    as_mari = session(mari)
    assert _sees(as_mari, account_id)
    response = as_mari("PATCH", f"accounts/{account_id}", {"owner_id": yui.id})
    assert response.status_code == 200, response.text
    assert _sees(session(yui), account_id)


def test_a_changed_owner_counts_from_the_next_request(
    session, ken, yui, mari, make_account, make_contact, make_opportunity, make_activity
):
    """Edge Cases "Owner changes": the Contacts and Opportunities keep their owner, the
    Activities follow the Account."""
    account = make_account(owner=ken)
    account_id = account.id
    contact_id = make_contact(owner=ken, account=account).id
    opportunity_id = make_opportunity(owner=ken, account=account).id
    activity_id = make_activity(owner=ken, account=account).id
    as_ken, as_yui, as_mari = session(ken), session(yui), session(mari)

    response = as_mari("PATCH", f"accounts/{account_id}", {"owner_id": yui.id})
    assert response.status_code == 200, response.text

    assert [_sees(send, account_id) for send in (as_ken, as_yui, as_mari)] == [False, True, True]
    assert _edit(as_ken, account_id).json() == NOT_FOUND
    assert as_ken("DELETE", f"activities/{activity_id}").json() == NOT_FOUND
    (activity,) = as_yui("GET", f"activities?account_id={account_id}").json()["activities"]
    assert activity["id"] == activity_id
    for path in (f"contacts/{contact_id}", f"opportunities/{opportunity_id}"):
        assert as_ken("GET", path).json()["account"] is None  # still Ken's
        assert as_yui("GET", path).json() == NOT_FOUND


# Links between records with different owners -----------------------------------------


def test_an_account_with_hidden_opportunities_is_not_deleted(
    session, everything, mari, ken, taro, make_account, make_opportunity
):
    """Exception 4 of FR-017: the same sentence for visible and hidden ones, and no number."""
    hidden, visible = make_account(owner=mari), make_account(owner=mari)
    make_opportunity(owner=taro, account=hidden)
    make_opportunity(owner=ken, account=visible)
    before = everything()
    answers = [session(mari)("DELETE", f"accounts/{a.id}") for a in (hidden, visible)]
    for answer in answers:
        assert (answer.status_code, answer.json()) == (409, {"error": {
            "code": "account_has_opportunities",
            "message": "This Account has Opportunities. "
                       "Delete them or move them to another Account first.",
        }})
    assert everything() == before


def test_deleting_an_account_unlinks_hidden_contacts_and_deletes_its_activities(
    session, db, mari, taro, make_account, make_contact, make_activity
):
    """Exception 5 of FR-017. The question before it counts only the visible Contacts (002
    FR-004)."""
    account = make_account(owner=mari)
    account_id = account.id
    contact_id = make_contact(owner=taro, account=account).id
    activity_id = make_activity(owner=taro, account=account).id
    as_mari = session(mari)
    assert as_mari("GET", f"contacts?account_id={account_id}").json() == []
    assert as_mari("DELETE", f"accounts/{account_id}").status_code == 204
    db.rollback()
    db.expire_all()
    assert db.get(Contact, contact_id).account_id is None
    assert db.get(Activity, activity_id) is None


def test_a_contact_that_a_sales_manager_makes_on_an_account_of_the_team(
    session, mari, ken, make_account
):
    """Edge Cases: Ken sees it only after Mari changed the owner."""
    account_id = make_account(owner=ken).id
    as_mari, as_ken = session(mari), session(ken)
    contact = as_mari("POST", "contacts", {"last_name": "Abe", "account_id": account_id}).json()
    assert contact["owner"]["id"] == mari.id
    path = f"contacts/{contact['id']}"
    assert as_ken("GET", path).json() == NOT_FOUND
    assert as_ken("GET", f"contacts?account_id={account_id}").json() == []
    assert as_mari("PATCH", path, {"owner_id": ken.id}).status_code == 200
    assert as_ken("GET", path).status_code == 200


def test_a_contact_on_a_hidden_account_can_be_saved(
    session, db, ken, taro, make_account, make_contact
):
    """US2-8: the link stays, until another Account or no Account is chosen."""
    hidden = make_account(owner=taro)
    hidden_id, own_id = hidden.id, make_account(owner=ken).id
    path = f"contacts/{make_contact(owner=ken, account=hidden).id}"
    contact_id = int(path.split("/")[1])
    as_ken = session(ken)

    def linked_to():
        db.rollback()
        db.expire_all()
        return db.get(Contact, contact_id).account_id

    response = as_ken("PATCH", path, {"phone": "078-123-4567"})
    assert (response.status_code, response.json()["account"]) == (200, None)
    assert linked_to() == hidden_id
    assert as_ken("PATCH", path, {"account_id": own_id}).json()["account"]["id"] == own_id
    assert linked_to() == own_id
    assert as_ken("PATCH", path, {"account_id": None}).status_code == 200
    assert linked_to() is None


def test_a_hidden_account_cannot_be_chosen(
    session, everything, ken, taro, make_account, make_contact, make_opportunity
):
    """FR-018: the answer for an unknown id, also for the Account the record already has."""
    present, other = make_account(owner=taro), make_account(owner=taro)
    contact_id = make_contact(owner=ken, account=present).id
    opportunity_id = make_opportunity(owner=ken, account=present).id
    as_ken = session(ken)
    before = everything()
    for account_id in (present.id, other.id, UNKNOWN_ID):
        for method, path, body in (
            ("PATCH", f"contacts/{contact_id}", {}),
            ("POST", "contacts", {"last_name": "New"}),
            ("PATCH", f"opportunities/{opportunity_id}", {"opened_stage": "New"}),
            ("POST", "opportunities", {"name": "New", "expected_close_date": "2027-01-20"}),
        ):
            response = as_ken(method, path, body | {"account_id": account_id})
            assert (response.status_code, response.json()) == (422, CHOOSE_ACCOUNT), path
    assert everything() == before


# Names of people (FR-019) -------------------------------------------------------


def test_names_of_people_of_another_team_are_shown(
    session, db, ken, mari, taro, make_account, make_lead, make_activity, clock
):
    """Who owns, logged or converted a visible record is shown by name to everyone who sees it."""
    account = make_account(owner=ken)
    make_activity(owner=taro, account=account)
    lead_id = make_lead(
        owner=ken, stage="Converted", converted_at=clock.now, converted_by_id=taro.id
    ).id
    taros = {"id": taro.id, "full_name": "Taro Sun"}
    for send in (session(ken), session(mari)):
        answer = send("GET", f"activities?account_id={account.id}").json()
        assert [activity["logged_by"] for activity in answer["activities"]] == [taros]
        lead = send("GET", f"leads/{lead_id}").json()
        assert (lead["converted_by"], lead["owner"]["full_name"]) == (taros, "Ken Sun")
        (listed,) = send("GET", "accounts").json()
        assert listed["owner"]["full_name"] == "Ken Sun"
