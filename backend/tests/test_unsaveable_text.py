"""Half of a character pair in a text (specs/009-activities/research.md §5, 2026-12-28, fix D;
specs/001-foundation/research.md §18 (h); 009 FR-044: wrong input never gives a server error).

An emoji is sent in JSON as a pair, for example "\\ud83d\\ude00". Only one half of it is a text
Python can hold, but it cannot be encoded as UTF-8, so neither the database nor bcrypt takes it.
The requests here are sent as JSON escapes (json.dumps), exactly as a client would send them; the
test client's own json= cannot encode such a text.
"""

import json

import pytest
from sqlalchemy import func, select
from starlette.testclient import TestClient

from app.models import (
    ROLE_ADMINISTRATOR,
    ROLE_SALES_MANAGER,
    Account,
    Activity,
    Contact,
    Lead,
    LoginAttempt,
    Opportunity,
    User,
)
from app.models.password_change_attempt import PasswordChangeAttempt
from app.schemas import fields

MESSAGE = "This text contains a character that cannot be saved."
HALVES = ["\ud83d", "\ude00"]  # the first and the second half of 😀
EMOJI = "Nice 😀 東京"
PASSWORD = "correct-password"


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    return clock


@pytest.fixture
def send(client):
    """send(method, path, body, headers) -> the response; a server error is an answer (500), not
    an exception in the test."""
    quiet_client = TestClient(client.app, raise_server_exceptions=False)

    def _send(method, path, body, headers=None):
        return quiet_client.request(
            method,
            path,
            content=json.dumps(body),
            headers={**(headers or {}), "Content-Type": "application/json"},
        )

    return _send


def _assert_refused(response, field):
    assert response.status_code == 422, response.text
    assert response.json() == {
        "error": {
            "code": "validation_error",
            "message": "Some fields are not valid.",
            "fields": {field: MESSAGE},
        }
    }


def _count(db, model):
    db.rollback()
    return db.scalar(select(func.count()).select_from(model))


# ---------------------------------------------------------------------------
# The shared helpers: every text field that uses them

TEXT_RULES = [
    fields.account_name,
    fields.last_name,
    fields.first_name,
    fields.job_title,
    fields.street,
    fields.city,
    fields.prefecture_state,
    fields.country,
    fields.description,
    fields.email,
    fields.website,
    fields.phone,
    fields.postal_code,
    fields.opportunity_name,
    fields.lost_note,
    fields.company,
    fields.activity_text,
    fields.next_action,
]


@pytest.mark.parametrize("half", HALVES, ids=ascii)
@pytest.mark.parametrize("check", TEXT_RULES, ids=lambda f: f.__name__)
def test_every_text_rule_refuses_half_a_pair(check, half):
    for value in (half, f"a{half}", f" {half}b "):
        with pytest.raises(ValueError) as info:
            check(value)
        assert str(info.value) == MESSAGE


@pytest.mark.parametrize("text", ["x\ud83d@example.com", "x@ex\ud83dample.com"], ids=ascii)
def test_an_email_with_half_a_pair_gets_the_same_message(text):
    with pytest.raises(ValueError) as info:
        fields.email(text)
    assert str(info.value) == MESSAGE


# ---------------------------------------------------------------------------
# 002 to 004 and 009: through the API


def _bodies(account_id):
    """name -> (path, a valid body)."""
    return {
        "activity": (
            "/api/activities",
            {
                "account_id": account_id,
                "type": "Call",
                "activity_date": "2026-12-21",
                "text": "Called",
                "next_action": "Send the offer",
                "due_date": "2026-12-22",
            },
        ),
        "account": ("/api/accounts", {"name": "Kobe Steel Works"}),
        "contact": ("/api/contacts", {"last_name": "Mori"}),
        "opportunity": (
            "/api/opportunities",
            {"name": "Renewal", "account_id": account_id, "expected_close_date": "2027-01-20"},
        ),
        "lead": (
            "/api/leads",
            {"last_name": "Mori", "company": "Osaka Line", "email": "mori@example.com"},
        ),
    }


API_FIELDS = [
    ("activity", "text", Activity),
    ("activity", "next_action", Activity),
    ("account", "name", Account),
    ("contact", "last_name", Contact),
    ("opportunity", "name", Opportunity),
    ("lead", "company", Lead),
]
API_IDS = [f"{kind}-{field}" for kind, field, _ in API_FIELDS]


@pytest.mark.parametrize("half", HALVES, ids=ascii)
@pytest.mark.parametrize(("kind", "field", "model"), API_FIELDS, ids=API_IDS)
def test_half_a_pair_is_refused_next_to_its_field(
    send, db, make_user, make_account, auth_header, kind, field, model, half
):
    user = make_user()
    path, body = _bodies(make_account(user).id)[kind]
    before = _count(db, model)

    response = send("POST", path, {**body, field: f"Text {half}"}, auth_header(user))

    _assert_refused(response, field)
    assert _count(db, model) == before


@pytest.mark.parametrize(("kind", "field", "model"), API_FIELDS, ids=API_IDS)
def test_a_whole_emoji_and_japanese_text_are_saved(
    send, make_user, make_account, auth_header, kind, field, model
):
    user = make_user()
    path, body = _bodies(make_account(user).id)[kind]

    response = send("POST", path, {**body, field: EMOJI}, auth_header(user))

    assert response.status_code == 201, response.text
    assert response.json()[field] == EMOJI


def test_an_edit_refuses_it_too(send, db, make_user, make_account, auth_header):
    user = make_user()
    account = make_account(user, name="Kobe Steel Works")
    response = send(
        "PATCH", f"/api/accounts/{account.id}", {"name": "Kobe \ud83d"}, auth_header(user)
    )
    _assert_refused(response, "name")
    db.refresh(account)
    assert account.name == "Kobe Steel Works"


# ---------------------------------------------------------------------------
# 001: login, Users, My Password


@pytest.mark.parametrize("email", ["aiko@example.com", "nobody@example.com"])
def test_a_login_password_with_half_a_pair_is_refused_and_not_counted(
    send, db, make_user, email
):
    make_user(email="aiko@example.com")
    for _ in range(6):  # more than the limit of 5: never blocked
        response = send("POST", "/api/auth/login", {"email": email, "password": "correct\ud83d"})
        _assert_refused(response, "password")
    assert _count(db, LoginAttempt) == 0
    body = {"email": "aiko@example.com", "password": PASSWORD}
    assert send("POST", "/api/auth/login", body).status_code == 200


def test_a_login_email_with_half_a_pair_is_refused_and_not_counted(send, db):
    body = {"email": "a\ud83d@example.com", "password": PASSWORD}
    response = send("POST", "/api/auth/login", body)
    assert response.status_code == 422
    assert list(response.json()["error"]["fields"]) == ["email"]
    assert _count(db, LoginAttempt) == 0


def test_a_full_name_with_half_a_pair_is_refused(send, db, make_user, auth_header):
    admin = make_user(role=ROLE_ADMINISTRATOR, full_name="Aiko Tanaka")
    new_user = {
        "full_name": "Ken \ud83d",
        "email": "ken@example.com",
        "password": PASSWORD,
        "role": ROLE_SALES_MANAGER,
    }
    _assert_refused(send("POST", "/api/users", new_user, auth_header(admin)), "full_name")
    edit = {"full_name": "Aiko \ud83d"}
    response = send("PATCH", f"/api/users/{admin.id}", edit, auth_header(admin))
    _assert_refused(response, "full_name")
    assert _count(db, User) == 1
    db.refresh(admin)
    assert admin.full_name == "Aiko Tanaka"


def test_a_full_name_with_a_whole_emoji_is_saved(send, make_user, auth_header):
    admin = make_user(role=ROLE_ADMINISTRATOR)
    response = send(
        "PATCH", f"/api/users/{admin.id}", {"full_name": EMOJI}, auth_header(admin)
    )
    assert response.status_code == 200
    assert response.json()["full_name"] == EMOJI


@pytest.mark.parametrize("method", ["POST", "PATCH"])
def test_a_user_email_with_half_a_pair_is_no_server_error(
    send, db, make_user, auth_header, method
):
    admin = make_user(role=ROLE_ADMINISTRATOR)
    body = {"email": "ken\ud83d@example.com"}
    if method == "POST":
        body |= {"full_name": "Ken Mori", "password": PASSWORD, "role": ROLE_SALES_MANAGER}
        response = send("POST", "/api/users", body, auth_header(admin))
    else:
        response = send("PATCH", f"/api/users/{admin.id}", body, auth_header(admin))
    assert response.status_code == 422
    assert list(response.json()["error"]["fields"]) == ["email"]
    assert _count(db, User) == 1


def test_new_passwords_with_half_a_pair_are_no_server_error(send, make_user, auth_header):
    admin = make_user(role=ROLE_ADMINISTRATOR, email="aiko@example.com")
    bad = "correct-\ud83d"
    new_user = {
        "full_name": "Ken Mori",
        "email": "ken@example.com",
        "password": bad,
        "role": ROLE_SALES_MANAGER,
    }
    requests = [
        ("POST", "/api/users", new_user, "password"),
        ("PUT", f"/api/users/{admin.id}/password", {"new_password": bad}, "new_password"),
        (
            "PUT",
            "/api/me/password",
            {"current_password": PASSWORD, "new_password": bad},
            "new_password",
        ),
    ]
    for method, path, body, field in requests:
        response = send(method, path, body, auth_header(admin))
        assert response.status_code == 422, path
        assert list(response.json()["error"]["fields"]) == [field]
    login = {"email": "aiko@example.com", "password": PASSWORD}
    assert send("POST", "/api/auth/login", login).status_code == 200  # nothing changed


# 005 FR-040, US8-6: also when the text is too short or too long, because it is checked first.
BAD_PASSWORDS = ["correct-\ud83d", "\ude00", "a" * 80 + "\ud83d"]


@pytest.mark.parametrize("bad", BAD_PASSWORDS, ids=["right length", "too short", "too long"])
@pytest.mark.parametrize("number", [4, 6, 9])
def test_a_new_password_with_half_a_pair_gets_the_text_next_to_it(
    send, db, make_user, auth_header, number, bad
):
    admin = make_user(role=ROLE_ADMINISTRATOR)
    method, path, body, field = {
        4: ("PUT", "/api/me/password", {"current_password": PASSWORD}, "new_password"),
        6: ("POST", "/api/users", {"full_name": "Ken Mori", "email": "ken@example.com",
                                   "role": ROLE_SALES_MANAGER}, "password"),
        9: ("PUT", f"/api/users/{admin.id}/password", {}, "new_password"),
    }[number]
    before = db.execute(select(User.__table__)).all()

    _assert_refused(send(method, path, {**body, field: bad}, auth_header(admin)), field)

    db.rollback()
    assert db.execute(select(User.__table__)).all() == before
    assert _count(db, PasswordChangeAttempt) == 0


def test_a_current_password_with_half_a_pair_is_refused_and_not_counted(
    send, db, make_user, auth_header
):
    user = make_user()
    body = {"current_password": "correct\ud83d", "new_password": "another-password"}
    _assert_refused(send("PUT", "/api/me/password", body, auth_header(user)), "current_password")
    assert _count(db, PasswordChangeAttempt) == 0
