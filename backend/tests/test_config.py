"""Safe operation (spec FR-026, FR-027): the JWT_SECRET startup check, the number settings
(at least 1; review fix (d), 2026-12-23) and the test-database guard."""

import pytest

from app import main, seed
from app.config import POSITIVE_SETTINGS, PLACEHOLDER_JWT_SECRET, ConfigError, load_settings
from tests.db_guard import check_test_database

DB_URL = "mysql+pymysql://tecnos_app:pw@localhost:3306/tecnos_crm?charset=utf8mb4"
GOOD_SECRET = "s" * 32


@pytest.fixture(autouse=True)
def _no_env_secret(monkeypatch):
    # Only the values passed in each test count, never the real .env or environment.
    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    for name in POSITIVE_SETTINGS:
        monkeypatch.delenv(name, raising=False)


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


# --- Number settings at least 1 (FR-026 note, review fix (d), T067) ----------


def test_the_four_number_settings_are_checked():
    assert POSITIVE_SETTINGS == (
        "JWT_EXPIRE_MINUTES",
        "LOGIN_MAX_FAILURES",
        "LOGIN_WINDOW_MINUTES",
        "LOGIN_BLOCK_MINUTES",
    )


@pytest.mark.parametrize("value", [0, -1])
@pytest.mark.parametrize("name", POSITIVE_SETTINGS)
def test_a_number_setting_below_1_is_refused(name, value):
    with pytest.raises(ConfigError) as error:
        _settings(database_url=DB_URL, jwt_secret=GOOD_SECRET, **{name.lower(): value})
    assert str(error.value) == f"{name} in backend/.env must be at least 1."


@pytest.mark.parametrize("name", POSITIVE_SETTINGS)
def test_a_number_setting_of_1_is_accepted(name):
    settings = _settings(database_url=DB_URL, jwt_secret=GOOD_SECRET, **{name.lower(): 1})
    assert getattr(settings, name.lower()) == 1


@pytest.mark.parametrize("name", POSITIVE_SETTINGS)
def test_a_number_setting_below_1_is_refused_when_read_from_the_environment(monkeypatch, name):
    monkeypatch.setenv(name, "0")  # as it would come from backend/.env
    with pytest.raises(ConfigError, match=name):
        _settings(database_url=DB_URL, jwt_secret=GOOD_SECRET)


@pytest.mark.parametrize("name", POSITIVE_SETTINGS)
def test_app_refuses_to_start_with_a_number_setting_below_1(monkeypatch, name):
    values = {"database_url": DB_URL, "jwt_secret": GOOD_SECRET, name.lower(): 0}
    monkeypatch.setattr(main, "get_settings", lambda: _settings(**values))

    with pytest.raises(SystemExit) as exit_info:
        main.create_app()

    message = str(exit_info.value.code)
    assert "cannot start" in message
    assert name in message


@pytest.mark.parametrize("name", POSITIVE_SETTINGS)
def test_setup_command_refuses_to_start_with_a_number_setting_below_1(monkeypatch, capsys, name):
    values = {"database_url": DB_URL, "jwt_secret": GOOD_SECRET, name.lower(): 0}
    monkeypatch.setattr(seed, "get_settings", lambda: _settings(**values))

    def no_database():
        raise AssertionError("the setup command must stop before opening the database")

    monkeypatch.setattr(seed, "_open_session", no_database)

    code = seed.main(["--name", "Aiko Tanaka", "--email", "aiko@example.com"])

    assert code == 1
    output = capsys.readouterr().err
    assert "Setup cannot start" in output
    assert f"{name} in backend/.env must be at least 1." in output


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
