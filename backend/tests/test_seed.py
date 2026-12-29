"""The setup command for the first administrator (US2-1, US2-2; FR-007, FR-008, FR-015).

getpass is replaced, so no test ever waits for typing or touches a real password.
"""

import pytest
from sqlalchemy import select

from app import seed
from app.models import User
from app.security import verify_password

PASSWORD = "first-admin-password"
ALREADY_DONE = "Setup was already done: users already exist. Nothing was changed."


@pytest.fixture
def run_seed(monkeypatch, db, TestSession, capsys):
    """run_seed(args, passwords) -> (exit code, printed text, number of getpass calls)."""
    monkeypatch.setattr(seed, "_open_session", TestSession)

    def _run(args, passwords=(PASSWORD, PASSWORD)):
        answers = list(passwords)
        prompts = []

        def fake_getpass(prompt=""):
            prompts.append(prompt)
            return answers.pop(0)

        monkeypatch.setattr(seed, "getpass", fake_getpass)
        code = seed.main(args)
        captured = capsys.readouterr()
        return code, captured.out + captured.err, len(prompts)

    return _run


def _users(db):
    # End the test session's transaction, so it sees what the command committed
    # (MySQL's REPEATABLE READ keeps showing the old snapshot otherwise).
    db.rollback()
    return db.scalars(select(User)).all()


def test_creates_one_active_administrator_when_no_users_exist(run_seed, db):
    code, output, prompts = run_seed(["--name", " Aiko Tanaka ", "--email", " Aiko@Example.com "])

    assert code == 0
    assert output.strip() == "Administrator created: aiko@example.com"
    assert prompts == 2  # the password is asked for twice
    users = _users(db)
    assert len(users) == 1
    admin = users[0]
    assert admin.full_name == "Aiko Tanaka"
    assert admin.email == "aiko@example.com"
    assert (admin.role, admin.manager_id) == ("Administrator", None)
    assert admin.is_active is True
    assert admin.password_hash != PASSWORD
    assert verify_password(PASSWORD, admin.password_hash)
    assert PASSWORD not in output


def test_the_created_administrator_can_log_in(run_seed, client):
    run_seed(["--name", "Aiko Tanaka", "--email", "aiko@example.com"])
    response = client.post("/api/auth/login", json={"email": "aiko@example.com", "password": PASSWORD})
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "Administrator"


def test_refuses_when_a_user_already_exists(run_seed, make_user, db):
    existing = make_user(email="first@example.com", role="Administrator")
    before = (existing.full_name, existing.email, existing.password_hash, existing.updated_at)

    code, output, prompts = run_seed(["--name", "Someone Else", "--email", "other@example.com"])

    assert code == 1
    assert output.strip() == ALREADY_DONE
    assert prompts == 0  # no password is asked for
    users = _users(db)
    assert len(users) == 1
    assert (users[0].full_name, users[0].email, users[0].password_hash, users[0].updated_at) == before


def test_refuses_when_only_inactive_users_exist(run_seed, make_user, db):
    make_user(is_active=False)
    code, output, _ = run_seed(["--name", "Aiko Tanaka", "--email", "aiko@example.com"])
    assert code == 1
    assert output.strip() == ALREADY_DONE
    assert len(_users(db)) == 1


def test_refuses_the_same_email_as_an_existing_user(run_seed, make_user, db):
    make_user(email="aiko@example.com")
    code, output, _ = run_seed(["--name", "Aiko Tanaka", "--email", "AIKO@example.com"])
    assert code == 1
    assert output.strip() == ALREADY_DONE


@pytest.mark.parametrize("email", ["not-an-email", "aiko@", "@example.com", "aiko example@example.com", ""])
def test_refuses_an_invalid_email(run_seed, db, email):
    code, output, prompts = run_seed(["--name", "Aiko Tanaka", "--email", email])
    assert code == 1
    assert output.strip() == "Enter a valid email address."
    assert prompts == 0
    assert _users(db) == []


def test_refuses_a_7_character_password(run_seed, db):
    code, output, _ = run_seed(
        ["--name", "Aiko Tanaka", "--email", "aiko@example.com"], passwords=("seven77", "seven77")
    )
    assert code == 1
    assert output.strip() == "Password must be at least 8 characters."
    assert "seven77" not in output
    assert _users(db) == []


def test_refuses_a_25_japanese_character_password(run_seed, db):
    password = "あ" * 25  # 75 bytes in UTF-8
    code, output, _ = run_seed(
        ["--name", "Aiko Tanaka", "--email", "aiko@example.com"], passwords=(password, password)
    )
    assert code == 1
    assert output.strip() == (
        "Password must be at most 72 bytes (fewer if it has non-English characters)."
    )
    assert _users(db) == []


@pytest.mark.parametrize("password", ["correct-\ud83d", "\ude00"], ids=["right length", "too short"])
def test_refuses_a_password_that_cannot_be_saved(run_seed, db, password):
    """005 FR-040: wherever a password is set."""
    code, output, _ = run_seed(
        ["--name", "Aiko Tanaka", "--email", "aiko@example.com"], passwords=(password, password)
    )
    assert code == 1
    assert output.strip() == "This text contains a character that cannot be saved."
    assert _users(db) == []


def test_accepts_an_8_japanese_character_password(run_seed, db):
    password = "あ" * 8  # 8 characters, 24 bytes
    code, _, _ = run_seed(
        ["--name", "Aiko Tanaka", "--email", "aiko@example.com"], passwords=(password, password)
    )
    assert code == 0
    assert verify_password(password, _users(db)[0].password_hash)


def test_refuses_when_the_two_passwords_differ(run_seed, db):
    code, output, _ = run_seed(
        ["--name", "Aiko Tanaka", "--email", "aiko@example.com"],
        passwords=(PASSWORD, PASSWORD + "x"),
    )
    assert code == 1
    assert output.strip() == "The two passwords do not match. Nothing was changed."
    assert _users(db) == []


@pytest.mark.parametrize("name", ["", "   ", "x" * 101])
def test_refuses_an_empty_or_too_long_name(run_seed, db, name):
    code, output, _ = run_seed(["--name", name, "--email", "aiko@example.com"])
    assert code == 1
    assert output.strip() == "Full name must be 1 to 100 characters."
    assert _users(db) == []
