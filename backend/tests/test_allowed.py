"""`allowed` in the answers (specs/005-roles-access FR-027, research.md §6; contracts/api.md
"Changed objects"). First part (T030): it costs no query for each row, and it is in every answer of
the contract. The comparison with what the server then accepts comes in phase 4 (T057).

The expected values are written by hand from the table of User Story 3, never read from
app/permissions.py.
"""

from datetime import date

import pytest
from sqlalchemy import event

from app.models import ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SALES_MANAGER, ROLE_SALES_REP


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
