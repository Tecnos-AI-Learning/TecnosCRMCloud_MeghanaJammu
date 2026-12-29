"""`allowed` in the answers (specs/005-roles-access FR-027, research.md §6; contracts/api.md
"Changed objects"). First part (T030): it costs no query for each row, and it is in every answer of
the contract. Second part (T057): every value is what the server then does (US5-1 to US5-4, US5-8,
US5-9, SC-007). Last part (T059): `account_hidden` of a Contact (US2-7, US2-8, FR-017 no. 6, FR-018).

The expected values are written by hand from the table of User Story 3, never read from
app/permissions.py.
"""

from datetime import date
from types import SimpleNamespace

import pytest
from sqlalchemy import event, select

from app.models import ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SALES_MANAGER, ROLE_SALES_REP
from app.models.contact import Contact


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    return clock


@pytest.fixture
def mari(make_user):
    return make_user(full_name="Mari Abe", role=ROLE_SALES_MANAGER)


@pytest.fixture
def ken(make_user, mari):
    return make_user(full_name="Ken Mori", role=ROLE_SALES_REP, manager=mari)


# ---------------------------------------------------------------------------
# No query for each row


@pytest.fixture
def add_records(make_user, make_account, make_contact, make_opportunity, make_lead,
                make_activity, mari):
    """add_records(n) -> the id of Mari's Account: n Sales Reps of Mari, each with an Account, a
    Contact, a Lead and an Opportunity on Mari's Account, and an Activity on it that another new
    user logged. A Sales Manager, because only that right needs the owner's role and manager."""
    big = make_account(owner=mari, name="Big one")
    big_id = big.id

    def _add(number):
        for _ in range(number):
            rep = make_user(role=ROLE_SALES_REP, manager=mari)
            make_contact(owner=rep, account=make_account(owner=rep))
            make_lead(owner=rep)
            opportunity = make_opportunity(owner=rep, account=big)
            make_activity(owner=make_user(role=ROLE_SALES_REP), opportunity=opportunity)
        return big_id

    return _add


def _rows(body):
    if isinstance(body, list):
        return body
    if "columns" in body:
        return [card for column in body["columns"] for card in column["cards"]]
    return body["activities"]


LISTS = {
    "10 Accounts": ("accounts", 1),  # and Mari's own Account
    "15 Contacts": ("contacts", 0),
    "23 Opportunities": ("opportunities", 0),
    "25 board": ("opportunities/board", 0),
    "35 Leads": ("leads", 0),
    "46 Activities": ("activities?account_id={}", 0),
}


def test_the_lists_need_the_same_number_of_queries_with_3_and_30_records(
    client, test_engine, auth_header, mari, add_records
):
    headers = auth_header(mari)
    statements = []

    def _record(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    def measure(account_id, records):
        needed = {}
        for name, (path, more) in LISTS.items():
            statements.clear()
            event.listen(test_engine, "before_cursor_execute", _record)
            try:
                response = client.get(f"/api/{path.format(account_id)}", headers=headers)
            finally:
                event.remove(test_engine, "before_cursor_execute", _record)
            assert response.status_code == 200, response.text
            assert len(_rows(response.json())) == records + more, name
            needed[name] = len(statements)
        return needed

    with_3 = measure(add_records(3), 3)
    with_30 = measure(add_records(27), 30)
    assert with_30 == with_3


# ---------------------------------------------------------------------------
# In every answer of the contract

# For records of Ken: (edit, delete a Lead or Contact, delete an Account or Opportunity,
# change the owner).
KENS_RECORDS = {
    ROLE_SALES_REP: (True, True, False, False),
    ROLE_SALES_MANAGER: (True, True, True, True),
    ROLE_CEO: (False, False, False, False),
    ROLE_ADMINISTRATOR: (True, True, True, True),
}


def _expected(role):
    edit, delete_person, delete_deal, change_owner = KENS_RECORDS[role]
    base = {"edit": edit, "change_owner": change_owner}
    deal = base | {"delete": delete_deal, "log_activity": edit}
    return {
        "lead": base | {"delete": delete_person, "convert": edit},
        "contact": base | {"delete": delete_person},
        "account": deal,
        "opportunity": deal,
        "activity": {"edit": edit, "delete": edit},
    }


@pytest.mark.parametrize("role", KENS_RECORDS)
def test_reading(client, auth_header, make_user, mari, ken, make_account, make_contact,
                 make_opportunity, make_lead, make_activity, role):
    """10, 12, 15, 17, 23, 25, 26, 37, 42 and 46."""
    user = {ROLE_SALES_REP: ken, ROLE_SALES_MANAGER: mari}.get(role) or make_user(role=role)
    headers = auth_header(user)
    account = make_account(owner=ken)
    contact, lead = make_contact(owner=ken, account=account), make_lead(owner=ken)
    opportunity = make_opportunity(owner=ken, account=account)
    make_activity(account=account)
    expected = _expected(role)

    def get(path):
        response = client.get(f"/api/{path}", headers=headers)
        assert response.status_code == 200, response.text
        return response.json()

    board = _rows(get("opportunities/board"))
    for kind, answers in {
        "account": [get(f"accounts/{account.id}"), *get("accounts")],
        "contact": [get(f"contacts/{contact.id}"), *get("contacts")],
        "opportunity": [get(f"opportunities/{opportunity.id}"), *get("opportunities"), *board],
        "lead": [get(f"leads/{lead.id}")],
        "activity": get(f"activities?account_id={account.id}")["activities"],
    }.items():
        assert answers
        for answer in answers:
            assert answer["allowed"] == expected[kind], kind
    # The rows of the Leads list have no buttons, so no `allowed` (35).
    assert "allowed" not in get("leads")[0]
    # The Convert page needs the right to edit (42).
    if expected["lead"]["edit"]:
        assert get(f"leads/{lead.id}/convert")["lead"]["allowed"] == expected["lead"]


def test_saving(client, auth_header, ken):
    """11, 13, 16, 18, 24, 27, 29 to 32, 36, 38, 40, 41, 44, 47, 49 and 50, as a Sales Rep: `allowed`
    is only about rights, so it is the same in every state of a record."""
    headers, expected = auth_header(ken), _expected(ROLE_SALES_REP)

    def send(kind, method, path, body=None):
        response = client.request(method, f"/api/{path}", json=body, headers=headers)
        assert response.status_code in (200, 201), response.text
        assert response.json()["allowed"] == expected[kind], (method, path)
        return response.json()["id"]

    account = send("account", "POST", "accounts", {"name": "Kobe"})
    send("account", "PATCH", f"accounts/{account}", {"city": "Kobe"})
    contact = send("contact", "POST", "contacts", {"last_name": "Abe", "account_id": account})
    send("contact", "PATCH", f"contacts/{contact}", {"job_title": "Buyer"})

    opportunity = send(
        "opportunity", "POST", "opportunities",
        {"name": "Renewal", "account_id": account, "expected_close_date": "2027-01-20"},
    )
    path = f"opportunities/{opportunity}"
    send("opportunity", "PATCH", path, {"opened_stage": "New", "amount": 5})
    send("opportunity", "POST", f"{path}/move", {"stage": "Proposal"})
    send("opportunity", "POST", f"{path}/won")
    send("opportunity", "POST", f"{path}/reopen", {"stage": "New"})
    send("opportunity", "POST", f"{path}/lost", {"lost_reason": "Price"})

    lead = send("lead", "POST", "leads", {"last_name": "Ito", "company": "KK", "phone": "078"})
    path = f"leads/{lead}"
    send("lead", "PATCH", path, {"opened_stage": "New", "job_title": "Buyer"})
    send("lead", "POST", f"{path}/not-a-fit", {"not_a_fit_reason": "No need"})
    send("lead", "POST", f"{path}/reopen", {"stage": "New"})
    send("lead", "POST", f"{path}/convert", {"account_choice": "new", "contact_choice": "new"})

    activity = send("activity", "POST", "activities", {
        "account_id": account, "type": "Call", "activity_date": "2026-12-21", "text": "Called.",
        "next_action": "Call again", "due_date": date(2027, 1, 10).isoformat(),
    })
    send("activity", "POST", f"activities/{activity}/done")
    send("activity", "POST", f"activities/{activity}/not-done")


def test_the_duplicate_warning_does_not_have_it(client, auth_header, ken, make_account):
    """contracts "Unchanged on purpose"."""
    make_account(owner=ken, name="Kobe")
    response = client.post("/api/accounts", json={"name": "Kobe"}, headers=auth_header(ken))
    assert response.status_code == 409
    (match,) = response.json()["error"]["matches"]["records"]
    assert "allowed" not in match


# ===========================================================================
# T057: every value of `allowed` is what the server then does
#
# test_role_matrix.py proves the table of rights with requests. Here the answer that the screen
# reads and the request that its button sends are compared, for the same record.

FORBIDDEN = {"error": {"code": "forbidden", "message": "You do not have permission to do this."}}
NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}

VIEWERS = {
    "ken": ROLE_SALES_REP,
    "mari": ROLE_SALES_MANAGER,
    "sato": ROLE_CEO,
    "aiko": ROLE_ADMINISTRATOR,
}
# The kinds of owner: the user, an active member of Mari's team, a Sales Rep of another manager,
# another Sales Manager, a CEO and an Administrator (nobody of them is a viewer).
OWNERS = ("self", "yui", "taro", "jun", "goto", "nana")
# User Story 2, by hand. On every record a role sees, its rights are the same: see _expected.
SEES = {"ken": {"self"}, "mari": {"self", "yui"}, "sato": set(OWNERS), "aiko": set(OWNERS)}

PATHS = {
    "lead": "leads", "account": "accounts", "contact": "contacts", "opportunity": "opportunities"
}
FOLLOW_UP = {"next_action": "Call again", "due_date": date(2027, 1, 10)}


@pytest.fixture
def people(make_user, mari, ken):
    jun = make_user(full_name="Jun Ota", role=ROLE_SALES_MANAGER)
    return {
        "ken": ken,
        "mari": mari,
        "sato": make_user(full_name="Sato Rin", role=ROLE_CEO),
        "aiko": make_user(full_name="Aiko Tanaka", role=ROLE_ADMINISTRATOR),
        "yui": make_user(full_name="Yui Kato", role=ROLE_SALES_REP, manager=mari),
        "jun": jun,
        "taro": make_user(full_name="Taro Ito", role=ROLE_SALES_REP, manager=jun),
        "goto": make_user(full_name="Goto Emi", role=ROLE_CEO),
        "nana": make_user(full_name="Nana Oka", role=ROLE_ADMINISTRATOR),
    }


@pytest.fixture
def ask(client, auth_header):
    """ask(user, method, path, body=None) -> (status, answer)."""

    def _ask(user, method, path, body=None):
        response = client.request(method, f"/api/{path}", json=body, headers=auth_header(user))
        return response.status_code, response.json() if response.content else None

    return _ask


@pytest.fixture
def new_record(make_account, make_contact, make_opportunity, make_lead):
    """new_record(kind, owner, **state) -> the id of a fresh record."""

    def _new(kind, owner, **state):
        if kind == "opportunity":
            state["account"] = make_account(owner=owner)
        make = {
            "account": make_account, "contact": make_contact,
            "opportunity": make_opportunity, "lead": make_lead,
        }[kind]
        return make(owner=owner, **state).id

    return _new


def _request(kind, action, record_id, stage="New", new_owner=None):
    """The request behind a value of `allowed`."""
    path = f"{PATHS[kind]}/{record_id}"
    edit = {
        "lead": {"opened_stage": stage, "job_title": "Buyer"},
        "account": {"city": "Kobe"},
        "contact": {"job_title": "Buyer"},
        "opportunity": {"opened_stage": stage, "amount": 5},
    }[kind]
    return {
        "edit": ("PATCH", path, edit),
        "change_owner": ("PATCH", path, edit | {"owner_id": new_owner and new_owner.id}),
        "delete": ("DELETE", path, None),
        "convert": ("POST", f"{path}/convert", {"account_choice": "new", "contact_choice": "new"}),
        "log_activity": ("POST", "activities", {
            f"{kind}_id": record_id, "type": "Call", "activity_date": "2026-12-21", "text": "Hi",
        }),
    }[action]


def _assert_answer(answer, may, what):
    """True: the server accepts it. False: 403."""
    if may:
        assert answer[0] in (200, 201, 204), (what, answer)
    else:
        assert answer == (403, FORBIDDEN), what


@pytest.mark.parametrize("owner", OWNERS)
@pytest.mark.parametrize("kind", PATHS)
@pytest.mark.parametrize("viewer", VIEWERS)
def test_a_record(ask, people, new_record, viewer, kind, owner):
    """Each value with its own fresh record. A hidden record: 404 for reading and every action."""
    me = people[viewer]
    owned_by = people.get(owner, me)
    # Mari and Aiko may choose both; Ken and Sato may choose nobody.
    new_owner = me if owner == "yui" else people["yui"]
    expected = _expected(VIEWERS[viewer])[kind]
    for action, may in expected.items():
        record_id = new_record(kind, owned_by)
        status, page = ask(me, "GET", f"{PATHS[kind]}/{record_id}")
        answer = ask(me, *_request(kind, action, record_id, new_owner=new_owner))
        if owner in SEES[viewer]:
            assert (status, page["allowed"]) == (200, expected)
            _assert_answer(answer, may, action)
        else:
            assert (status, page) == answer == (404, NOT_FOUND), action


@pytest.mark.parametrize("owner", OWNERS)
@pytest.mark.parametrize("kind", ["account", "opportunity"])
@pytest.mark.parametrize("viewer", VIEWERS)
def test_an_activity(ask, people, new_record, make_activity, viewer, kind, owner):
    """Done and Not done (`edit`) and Delete. Taro logged those that may be changed, the user those
    that may not: only the record counts, never who logged it."""
    me = people[viewer]
    expected = _expected(VIEWERS[viewer])["activity"]
    visible = owner in SEES[viewer]
    for action, is_done, method, end in (
        ("edit", False, "POST", "/done"),
        ("edit", True, "POST", "/not-done"),
        ("delete", False, "DELETE", ""),
    ):
        may = visible and expected[action]
        record_id = new_record(kind, people.get(owner, me))
        activity_id = make_activity(
            owner=people["taro"] if may else me, **{kind: SimpleNamespace(id=record_id)},
            is_done=is_done, **FOLLOW_UP,
        ).id
        status, section = ask(me, "GET", f"activities?{kind}_id={record_id}")
        answer = ask(me, method, f"activities/{activity_id}{end}")
        if visible:
            assert status == 200
            assert [a["allowed"] for a in section["activities"]] == [expected]
            _assert_answer(answer, may, (action, end))
        else:
            assert (status, section) == answer == (404, NOT_FOUND), (action, end)


@pytest.mark.parametrize("viewer", VIEWERS)
def test_the_logged_in_user(ask, people, new_record, viewer):
    """The "New ..." buttons and "Users" in the menu."""
    me = people[viewer]
    may_create, may_manage_users = viewer != "sato", viewer == "aiko"
    _, answer = ask(me, "GET", "me")
    assert answer["allowed"] == {
        "manage_users": may_manage_users, "create": dict.fromkeys(PATHS, may_create)
    }
    account_id = new_record("account", me)
    for kind, body in {
        "lead": {"last_name": "Ito", "company": "KK", "phone": "078"},
        "account": {"name": "Kobe"},
        "contact": {"last_name": "Abe", "account_id": account_id},
        "opportunity": {
            "name": "Renewal", "account_id": account_id, "expected_close_date": "2027-01-20"
        },
    }.items():
        _assert_answer(ask(me, "POST", PATHS[kind], body), may_create, kind)
    _assert_answer(ask(me, "GET", "users"), may_manage_users, "users")


# `allowed` is only about rights, never about the state (US5-9) ----------------------

CLOSED = {"closed_date": date(2026, 12, 20), "amount": 5}
STATES = {
    ("opportunity", "New"): {},
    ("opportunity", "Won"): CLOSED,
    ("opportunity", "Lost"): CLOSED | {"lost_reason": "Price"},
    ("lead", "New"): {},
    ("lead", "Not a fit"): {"not_a_fit_reason": "No need"},
    ("lead", "Converted"): {},
}
# What a state forbids although the right is there. Everything else works in that state.
STATE_ERRORS = {
    ("lead", "Not a fit"): {"convert": "lead_reopen_before_convert"},
    ("lead", "Converted"): {
        "edit": "lead_converted",
        "delete": "lead_converted",
        "change_owner": "lead_converted",
        "convert": "lead_already_converted",
    },
}


@pytest.mark.parametrize(("kind", "stage"), STATES)
@pytest.mark.parametrize("viewer", VIEWERS)
def test_every_state_has_the_same_allowed(ask, people, new_record, viewer, kind, stage):
    """Records of Ken. With the right, the state answers (409), never the 403."""
    me = people[viewer]
    expected = _expected(VIEWERS[viewer])[kind]
    errors = STATE_ERRORS.get((kind, stage), {})
    for action, may in expected.items():
        record_id = new_record(kind, people["ken"], stage=stage, **STATES[kind, stage])
        _, page = ask(me, "GET", f"{PATHS[kind]}/{record_id}")
        assert (page["stage"], page["allowed"]) == (stage, expected)
        if kind == "opportunity":  # the summary of the list and the board has it too
            for path in ("opportunities", "opportunities/board"):
                rows = {row["id"]: row["allowed"] for row in _rows(ask(me, "GET", path)[1])}
                assert rows[record_id] == expected, path
        answer = ask(me, *_request(kind, action, record_id, stage, people["yui"]))
        if may and action in errors:
            assert (answer[0], answer[1]["error"]["code"]) == (409, errors[action]), action
        else:
            _assert_answer(answer, may, action)


LOST, NOT_A_FIT = {"lost_reason": "Price"}, {"not_a_fit_reason": "No need"}
REOPEN = MOVE = {"stage": "Proposal"}


@pytest.mark.parametrize(
    ("kind", "stage", "button", "body", "code"),
    [
        ("opportunity", "New", "reopen", REOPEN, "already_open"),
        ("opportunity", "Won", "move", MOVE, "already_closed"),
        ("opportunity", "Won", "won", None, "already_won"),
        ("opportunity", "Won", "lost", LOST, "reopen_before_lost"),
        ("opportunity", "Lost", "move", MOVE, "already_closed"),
        ("opportunity", "Lost", "won", None, "reopen_before_won"),
        ("opportunity", "Lost", "lost", LOST, "already_lost"),
        ("lead", "New", "reopen", {"stage": "New"}, "lead_already_open"),
        ("lead", "Not a fit", "not-a-fit", NOT_A_FIT, "lead_already_not_a_fit"),
        ("lead", "Converted", "not-a-fit", NOT_A_FIT, "lead_converted"),
        ("lead", "Converted", "reopen", {"stage": "New"}, "lead_converted"),
    ],
)
def test_the_other_buttons_of_edit_hear_the_state(
    ask, people, new_record, kind, stage, button, body, code
):
    """Won, Lost, Reopen, "Move to" and Not a fit go by `edit`."""
    record_id = new_record(kind, people["ken"], stage=stage, **STATES[kind, stage])
    path = f"{PATHS[kind]}/{record_id}"
    for viewer in ("ken", "mari", "aiko"):
        assert ask(people[viewer], "GET", path)[1]["allowed"]["edit"] is True
        status, answer = ask(people[viewer], "POST", f"{path}/{button}", body)
        assert (status, answer["error"]["code"]) == (409, code), viewer


def test_an_activity_without_a_next_action(ask, people, new_record, make_activity):
    """`edit` is yes, but there is nothing to mark; the screen shows only Delete."""
    record_id = new_record("account", people["ken"])
    activity_id = make_activity(account=SimpleNamespace(id=record_id)).id
    for viewer in ("ken", "mari", "aiko"):
        _, section = ask(people[viewer], "GET", f"activities?account_id={record_id}")
        assert [a["allowed"] for a in section["activities"]] == [{"edit": True, "delete": True}]
        for end in ("done", "not-done"):
            status, answer = ask(people[viewer], "POST", f"activities/{activity_id}/{end}")
            assert (status, answer["error"]["code"]) == (409, "activity_no_next_action"), viewer


# ===========================================================================
# T059: `account_hidden` of a Contact (contracts "Changed objects")

# Every field of the Contact object. None of them says which Account is hidden.
CONTACT_FIELDS = {
    "id", "first_name", "last_name", "email", "phone", "job_title", "account", "account_hidden",
    "owner", "allowed", "created_at", "updated_at",
}
ACCOUNT_REFUSED = {
    "error": {
        "code": "validation_error",
        "message": "Some fields are not valid.",
        "fields": {"account_id": "Choose an Account from the list."},
    }
}
EMAIL = "ito@example.com"


@pytest.fixture
def kens_contacts(people, make_account, make_contact):
    """Ken's Contacts: on Ken's own Account, without one, and on an Account of Taro, which only Sato
    and Aiko see."""
    ken = people["ken"]
    own = make_account(owner=ken, name="Kobe Steel")
    taros = make_account(owner=people["taro"], name="Sun Trading")
    return SimpleNamespace(
        own={"id": own.id, "name": "Kobe Steel"},
        taros={"id": taros.id, "name": "Sun Trading"},
        on_own=make_contact(owner=ken, account=own).id,
        without=make_contact(owner=ken).id,
        on_taros=make_contact(owner=ken, account=taros, last_name="Ito", email=EMAIL).id,
    )


@pytest.fixture
def saved_contact(db):
    """saved_contact(id) -> (account_id, phone) as they are in the database now."""

    def _saved(contact_id):
        db.rollback()  # a new transaction, so it sees what the request saved
        query = select(Contact.account_id, Contact.phone).where(Contact.id == contact_id)
        return tuple(db.execute(query).one())

    return _saved


def _assert_account(answer, account, hidden):
    assert (answer["account"], answer["account_hidden"]) == (account, hidden)
    assert set(answer) == CONTACT_FIELDS
    if hidden:
        assert "Sun Trading" not in str(answer)


@pytest.mark.parametrize(
    ("viewer", "is_hidden"), [("ken", True), ("mari", True), ("sato", False), ("aiko", False)]
)
def test_the_three_rows_of_account_hidden(ask, people, kens_contacts, viewer, is_hidden):
    """15, 17 and 18. A CEO may not edit, so not 18 for Sato."""
    me, k = people[viewer], kens_contacts
    expected = {
        k.on_own: (k.own, False),
        k.without: (None, False),
        k.on_taros: (None, True) if is_hidden else (k.taros, False),
    }
    _, listed = ask(me, "GET", "contacts")
    assert {contact["id"] for contact in listed} == set(expected)
    for contact in listed:
        _assert_account(contact, *expected[contact["id"]])
    _, section = ask(me, "GET", f"contacts?account_id={k.own['id']}")
    assert [contact["id"] for contact in section] == [k.on_own]
    _assert_account(section[0], k.own, False)

    for contact_id, row in expected.items():
        path = f"contacts/{contact_id}"
        _assert_account(ask(me, "GET", path)[1], *row)
        if viewer != "sato":
            status, answer = ask(me, "PATCH", path, {"job_title": "Buyer"})
            assert status == 200
            _assert_account(answer, *row)


@pytest.mark.parametrize("viewer", ["ken", "mari", "aiko"])
def test_account_hidden_of_a_new_contact(ask, people, kens_contacts, viewer):
    """16. The third row cannot be made here: a hidden Account is refused (below)."""
    for account in (kens_contacts.own, None):
        body = {"last_name": "Abe", "account_id": account and account["id"]}
        status, answer = ask(people[viewer], "POST", "contacts", body)
        assert status == 201
        _assert_account(answer, account, False)


@pytest.mark.parametrize("viewer", ["ken", "mari"])
def test_saving_a_contact_with_a_hidden_account(
    ask, people, kens_contacts, saved_contact, viewer
):
    """US2-8: only the phone, then "No Account" or another Account."""
    me, k = people[viewer], kens_contacts
    path = f"contacts/{k.on_taros}"

    def save(body, account, hidden):
        status, answer = ask(me, "PATCH", path, body)
        assert status == 200
        _assert_account(answer, account, hidden)
        _assert_account(ask(me, "GET", path)[1], account, hidden)

    save({"phone": "078-1"}, None, True)
    assert saved_contact(k.on_taros) == (k.taros["id"], "078-1")
    save({"account_id": None}, None, False)
    assert saved_contact(k.on_taros) == (None, "078-1")

    # Aiko links Taro's Account again; then straight to another Account.
    assert ask(people["aiko"], "PATCH", path, {"account_id": k.taros["id"]})[0] == 200
    _assert_account(ask(me, "GET", path)[1], None, True)
    save({"account_id": k.own["id"]}, k.own, False)
    assert saved_contact(k.on_taros) == (k.own["id"], "078-1")


@pytest.mark.parametrize("viewer", ["ken", "mari"])
def test_the_id_of_a_hidden_account_is_refused(ask, people, kens_contacts, saved_contact, viewer):
    """FR-018: also when it is the present one, and exactly as an unknown id."""
    me, k = people[viewer], kens_contacts
    before = {i: saved_contact(i) for i in (k.on_taros, k.on_own, k.without)}
    for account_id in (k.taros["id"], 2_000_000_000):
        body = {"phone": "078-1", "account_id": account_id}
        for contact_id in before:
            assert ask(me, "PATCH", f"contacts/{contact_id}", body) == (422, ACCOUNT_REFUSED)
        new = {"last_name": "Abe", "account_id": account_id}
        assert ask(me, "POST", "contacts", new) == (422, ACCOUNT_REFUSED)
    assert {i: saved_contact(i) for i in before} == before
    assert len(ask(me, "GET", "contacts")[1]) == 3


def test_matches_say_nothing_about_a_hidden_account(ask, people, kens_contacts, make_lead):
    """contracts "Unchanged on purpose", 004 FR-013 and FR-027: the duplicate warning (409 of 16), 42
    and 43. The Contact that matches really has a hidden Account."""
    ken, k = people["ken"], kens_contacts
    lead_id = make_lead(owner=ken, last_name="Ito", company="KK", email=EMAIL).id
    match = {
        "id": k.on_taros, "first_name": None, "last_name": "Ito", "email": EMAIL, "account": None
    }
    assert ask(ken, "GET", f"contacts/{k.on_taros}")[1]["account_hidden"] is True

    status, warning = ask(ken, "POST", "contacts", {"last_name": "Ito", "email": EMAIL})
    assert (status, warning["error"]["code"]) == (409, "possible_duplicate")
    # `hidden_account` is the sentence of an Account create (004 FR-028): never for a Contact.
    assert warning["error"]["matches"] == {"records": [match], "hidden_account": False}

    status, page = ask(ken, "GET", f"leads/{lead_id}/convert")
    assert status == 200
    assert (page["accounts"], page["account_matches"]) == ([k.own], [])
    assert page["hidden_account"] is False

    answers = [warning, page]
    for query in ("", f"?account_id={k.own['id']}", f"?account_id={k.taros['id']}"):
        status, part = ask(ken, "GET", f"leads/{lead_id}/convert/contacts{query}")
        assert status == 200
        assert part["email_elsewhere"] == [match], query
        answers.append(part)
    for answer in answers:
        assert "account_hidden" not in str(answer)
        assert "Sun Trading" not in str(answer)
