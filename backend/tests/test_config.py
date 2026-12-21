"""Safe operation (spec FR-026, FR-027): the JWT_SECRET startup check and the
test-database guard."""

import pytest

from app import main
from app.config import PLACEHOLDER_JWT_SECRET, ConfigError, load_settings
from tests.db_guard import check_test_database

DB_URL = "mysql+pymysql://tecnos_app:pw@localhost:3306/tecnos_crm?charset=utf8mb4"
GOOD_SECRET = "s" * 32


@pytest.fixture(autouse=True)
def _no_env_secret(monkeypatch):
    # Only the values passed in each test count, never the real .env or environment.
    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)


def _settings(**values):
    return load_settings(_env_file=None, **values)


# --- JWT_SECRET (FR-026) ----------------------------------------------------


def test_good_secret_is_accepted():
    settings = _settings(database_url=DB_URL, jwt_secret=GOOD_SECRET)
    assert settings.jwt_secret == GOOD_SECRET


def test_missing_secret_is_refused():
    with pytest.raises(ConfigError, match="JWT_SECRET is missing"):
        _settings(database_url=DB_URL)


def test_31_character_secret_is_refused():
    with pytest.raises(ConfigError, match="at least 32 characters"):
        _settings(database_url=DB_URL, jwt_secret="s" * 31)


def test_placeholder_secret_is_refused():
    with pytest.raises(ConfigError, match="example value"):
        _settings(database_url=DB_URL, jwt_secret=PLACEHOLDER_JWT_SECRET)


@pytest.mark.parametrize("secret", [None, "s" * 31, PLACEHOLDER_JWT_SECRET])
def test_app_refuses_to_start_with_a_bad_secret(monkeypatch, secret):
    values = {"database_url": DB_URL}
    if secret is not None:
        values["jwt_secret"] = secret
    monkeypatch.setattr(main, "get_settings", lambda: _settings(**values))

    with pytest.raises(SystemExit) as exit_info:
        main.create_app()

    message = str(exit_info.value.code)
    assert "cannot start" in message
    assert "JWT_SECRET" in message
    if secret:
        assert secret not in message  # the secret itself is never printed


# --- Test-database guard (FR-027) --------------------------------------------


@pytest.mark.parametrize("test_url", [None, "", "   "])
def test_guard_refuses_missing_test_database(test_url):
    problem = check_test_database(DB_URL, test_url)
    assert problem is not None
    assert "TEST_DATABASE_URL is missing" in problem


@pytest.mark.parametrize(
    "test_url",
    [
        DB_URL,
        # The same database written differently: other user, case, no port, other options.
        "mysql+pymysql://someone:other@LOCALHOST/Tecnos_CRM",
        "mysql://tecnos_app:pw@127.0.0.1:3306/TECNOS_CRM?charset=utf8mb4",
    ],
)
def test_guard_refuses_the_real_database(test_url):
    problem = check_test_database(DB_URL, test_url)
    assert problem is not None
    assert "same database" in problem


def test_guard_accepts_a_separate_test_database():
    test_url = "mysql+pymysql://tecnos_app:pw@localhost:3306/tecnos_crm_test?charset=utf8mb4"
    assert check_test_database(DB_URL, test_url) is None


def test_guard_accepts_the_same_name_on_another_server():
    test_url = "mysql+pymysql://tecnos_app:pw@localhost:3307/tecnos_crm"
    assert check_test_database(DB_URL, test_url) is None
