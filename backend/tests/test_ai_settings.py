"""The settings of the AI, "ai" at the logged-in user, the proof that no test reaches the network, and that the
stand-in for the checks by hand is not a part of the app (specs/008-ai-assistant: US5-5; FR-034, FR-035, FR-037,
FR-043; SC-009; D29; research.md §1, §13, §21, §23)."""

import ast
import asyncio
import os
import socket
import subprocess
import sys
import threading
from asyncio import BaseEventLoop
from fnmatch import fnmatch
from pathlib import Path

import pytest
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool

from app import config, main
from app.config import ConfigError, Settings, get_settings, load_settings
from app.models import ROLES
from tests.conftest import NetworkGuard, NetworkRefused

# They lead nowhere: a name that never exists (RFC 6761) and an address only for examples (RFC 5737).
NO_NAME = "ai.invalid"
NO_ADDRESS = "192.0.2.1"
WAYS = [("getaddrinfo", NO_NAME), ("connect", NO_ADDRESS), ("create_connection", NO_ADDRESS)]


# ---------------------------------------------------------------------------
# The proof of the two safeties of conftest.py (T004)


@pytest.fixture
def trap(network):
    """A second guard above functions that only note a call. So nothing leaves this PC in these tests, also
    when a way is missing in the guard."""
    reached = []

    def getaddrinfo(host, *args, **kwargs):
        reached.append(("getaddrinfo", host))
        return []

    def connect(sock, address):
        reached.append(("connect", address[0]))

    async def create_connection(loop, protocol_factory, host=None, port=None, **kwargs):
        reached.append(("create_connection", host))

    guard = NetworkGuard("localhost")
    loop = asyncio.new_event_loop()  # before the trap: it needs a real connection to this PC
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(socket, "getaddrinfo", getaddrinfo)
        patch.setattr(socket.socket, "connect", connect)
        patch.setattr(BaseEventLoop, "create_connection", create_connection)
        guard.install(patch)
        yield guard, reached, loop
    loop.close()


def _try(way, host, loop):
    if way == "getaddrinfo":
        socket.getaddrinfo(host, 443)
    elif way == "connect":
        with socket.socket() as sock:
            sock.connect((host, 443))
    else:
        loop.run_until_complete(loop.create_connection(asyncio.Protocol, host, 443))


@pytest.mark.parametrize(("way", "host"), WAYS)
def test_a_try_to_reach_the_network_is_refused_and_fails_the_test(trap, way, host):
    guard, reached, loop = trap
    refused = False
    try:
        _try(way, host, loop)
    except NetworkRefused:
        refused = True
    assert reached == []
    assert refused
    assert guard.tries == [(way, host)]
    with pytest.raises(pytest.fail.Exception, match=host):
        guard.check()


def test_a_caught_refusal_still_fails_the_test(trap):
    """The app catches every error of the AI: the list is what makes the test fail."""
    guard, _, loop = trap
    try:
        _try("getaddrinfo", NO_NAME, loop)
    except Exception:
        pass
    with pytest.raises(pytest.fail.Exception):
        guard.check()


def test_an_own_event_loop_in_another_thread_is_refused_too(trap):
    """As the client does it: a new loop in the thread of the request."""
    guard, reached, loop = trap
    results = []

    async def both():
        for call in (
            loop.getaddrinfo(NO_NAME, 443),
            loop.create_connection(asyncio.Protocol, NO_ADDRESS, 443),
        ):
            try:
                await call
            except OSError as error:
                results.append(type(error))

    thread = threading.Thread(target=lambda: loop.run_until_complete(both()))
    thread.start()
    thread.join(10)
    assert results == [NetworkRefused, NetworkRefused]
    assert reached == []
    assert guard.tries == [("getaddrinfo", NO_NAME), ("create_connection", NO_ADDRESS)]


def test_the_safety_is_active_in_every_test(network):
    """Not asked for here by name: `network` is always active. These are its functions, not the real ones."""
    for owner, name in [
        (socket, "getaddrinfo"),
        (socket.socket, "connect"),
        (BaseEventLoop, "create_connection"),
    ]:
        assert getattr(owner, name).__qualname__.startswith(f"NetworkGuard.{name}.")


def test_this_pc_can_be_reached(network):
    async def by_name(port):
        reader, writer = await asyncio.open_connection("localhost", port, family=socket.AF_INET)
        writer.close()
        await writer.wait_closed()

    with socket.create_server(("127.0.0.1", 0)) as server:
        port = server.getsockname()[1]
        socket.create_connection(("127.0.0.1", port), timeout=5).close()
        asyncio.run(by_name(port))  # a new event loop, with its own connection to this PC
    assert network.tries == []


def test_the_test_database_can_be_reached(network):
    engine = create_engine(
        get_settings().test_database_url, poolclass=NullPool, hide_parameters=True
    )
    with engine.connect() as conn:  # a new connection, not one from the pool
        assert conn.scalar(text("SELECT 1")) == 1
    assert network.tries == []


def test_the_settings_file_is_not_read_any_more(monkeypatch):
    """Also not when a test removes a variable. Only yes or no is compared, so no value is printed."""
    for name in ("DATABASE_URL", "JWT_SECRET"):
        monkeypatch.delenv(name, raising=False)
    settings = Settings()
    assert bool(settings.database_url) is False
    assert bool(settings.jwt_secret) is False


def test_the_key_is_empty_in_the_tests(monkeypatch):
    """Also in newly read settings without the variable. A SecretStr never shows its value."""
    assert get_settings().ai_api_key == SecretStr("")
    monkeypatch.delenv("AI_API_KEY")
    assert Settings().ai_api_key == SecretStr("")


# ---------------------------------------------------------------------------
# The three settings (T006; data-model.md §7)

DB_URL = "mysql+pymysql://tecnos_app:pw@localhost:3306/tecnos_crm?charset=utf8mb4"
INVENTED_KEY = "invented-key-for-the-tests"
EXAMPLE_FILE = Path(__file__).resolve().parents[1] / ".env.example"
EFFORT_MESSAGE = "AI_EFFORT in backend/.env must be low, medium, high, xhigh or max."
MODEL_MESSAGE = "AI_MODEL in backend/.env is empty. Write the name of a model, or delete the line."


@pytest.fixture
def load(monkeypatch):
    """load(...): only the values given here count, as in test_config.py."""
    for name in ("AI_API_KEY", "AI_MODEL", "AI_EFFORT"):
        monkeypatch.delenv(name)

    def _load(**values):
        return load_settings(_env_file=None, database_url=DB_URL, jwt_secret="s" * 32, **values)

    return _load


def _use(monkeypatch, key):
    """Into the loaded settings object, never into a variable."""
    monkeypatch.setattr(get_settings(), "ai_api_key", SecretStr(key))


def test_a_missing_line_gives_the_default(load):
    settings = load()
    assert settings.ai_api_key == SecretStr("")
    assert settings.ai_model == "claude-sonnet-5-6"
    assert settings.ai_effort == "medium"


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
def test_each_effort_is_accepted(load, effort):
    assert load(ai_effort=effort).ai_effort == effort


@pytest.mark.parametrize("effort", ["", "  ", "Medium", "none", "highest"])
def test_a_wrong_effort_stops_the_start(load, effort):
    with pytest.raises(ConfigError) as error:
        load(ai_effort=effort)
    assert str(error.value) == EFFORT_MESSAGE


@pytest.mark.parametrize("model", ["", "   "])
def test_an_empty_model_stops_the_start(load, model):
    """D31."""
    with pytest.raises(ConfigError) as error:
        load(ai_model=model)
    assert str(error.value) == MODEL_MESSAGE


def test_the_settings_are_read_from_the_environment(load, monkeypatch):
    """As they come from the settings file."""
    monkeypatch.setenv("AI_API_KEY", INVENTED_KEY)
    monkeypatch.setenv("AI_MODEL", "another-model")
    monkeypatch.setenv("AI_EFFORT", "low")
    settings = load()
    assert settings.ai_api_key.get_secret_value() == INVENTED_KEY
    assert (settings.ai_model, settings.ai_effort) == ("another-model", "low")


@pytest.mark.parametrize(
    ("values", "message"), [({"ai_effort": "wrong"}, EFFORT_MESSAGE), ({"ai_model": " "}, MODEL_MESSAGE)]
)
def test_the_app_does_not_start(load, monkeypatch, values, message):
    monkeypatch.setattr(main, "get_settings", lambda: load(**values))
    with pytest.raises(SystemExit) as exit_info:
        main.create_app()
    assert str(exit_info.value.code) == f"Tecnos CRM Cloud cannot start: {message}"


def test_printing_the_settings_never_shows_the_key(load):
    settings = load(ai_api_key=INVENTED_KEY)
    for shown in (repr(settings), str(settings), repr(settings.model_dump()), settings.model_dump_json()):
        assert INVENTED_KEY not in shown


def test_the_example_settings_and_the_code_agree():
    lines = EXAMPLE_FILE.read_text("utf-8").splitlines()
    example = dict(line.split("=", 1) for line in lines if line.startswith("AI_"))
    assert example == {
        "AI_API_KEY": config.PLACEHOLDER_AI_API_KEY,
        "AI_MODEL": "claude-sonnet-5-6",
        "AI_EFFORT": "medium",
    }


# ---------------------------------------------------------------------------
# "The AI can be used" (FR-034, FR-035, D28)

NO_KEY = ["", "   ", "put-your-own-key-here", " put-your-own-key-here "]


@pytest.mark.parametrize(("key", "expected"), [*((key, False) for key in NO_KEY), (INVENTED_KEY, True)])
def test_can_be_used(monkeypatch, key, expected):
    from app.services import ai_client

    _use(monkeypatch, key)
    assert ai_client.can_be_used() is expected


def _logged_in(client, user, auth_header):
    """`user` as the login and as GET /api/me send it."""
    login = client.post(
        "/api/auth/login", json={"email": user.email, "password": "correct-password"}
    )
    me = client.get("/api/me", headers=auth_header(user))
    assert (login.status_code, me.status_code) == (200, 200)
    return login.json()["user"], me.json()


@pytest.mark.parametrize("role", ROLES)
def test_ai_at_the_logged_in_user(client, make_user, auth_header, monkeypatch, role):
    user = make_user(role=role)
    without = _logged_in(client, user, auth_header)
    _use(monkeypatch, INVENTED_KEY)
    with_key = _logged_in(client, user, auth_header)
    for before, after in zip(without, with_key, strict=True):
        assert "ai" not in before  # not false and not null
        assert after == {**before, "ai": True}
        assert after["manager"] is None and "manager" in after
        assert INVENTED_KEY not in str(after)


@pytest.mark.parametrize("key", NO_KEY)
def test_no_ai_without_a_usable_key(client, make_user, auth_header, monkeypatch, key):
    _use(monkeypatch, key)
    for user in _logged_in(client, make_user(), auth_header):
        assert "ai" not in user


def test_the_description_of_the_api_can_still_be_made():
    """The app does not serve it (001), but FastAPI must be able to make it, with `ai` and `allowed`."""
    schemas = main.app.openapi()["components"]["schemas"]
    assert {"ai", "allowed", "manager"} <= set(schemas["LoggedInUser"]["properties"])


# ---------------------------------------------------------------------------
# tests/manual_ai.py, the stand-in for the checks by hand (T026, D29, contracts/functions.md, section G)

BACKEND = Path(__file__).resolve().parents[1]
MANUAL_AI = BACKEND / "tests" / "manual_ai.py"


def _imported_names(path: Path) -> set[str]:
    """Every name that the file imports, also inside a function: "a.b" and, for `from a import b`, also "a.b"."""
    names = set()
    for node in ast.walk(ast.parse(path.read_text("utf-8"))):
        if isinstance(node, ast.Import):
            names |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            module = "." * node.level + (node.module or "")
            names |= {module} | {f"{module}.{alias.name}" for alias in node.names}
    return names


def test_nothing_in_the_app_uses_the_tests_or_the_stand_in():
    """Also not as a text, for example for importlib."""
    files = sorted((BACKEND / "app").rglob("*.py"))
    assert len(files) > 30
    for file in files:
        used = {part for name in _imported_names(file) for part in name.split(".")}
        assert not used & {"tests", "manual_ai"}, file
        assert "manual_ai" not in file.read_text("utf-8"), file


def test_pytest_does_not_collect_the_stand_in(pytestconfig):
    assert MANUAL_AI.is_file()
    patterns = pytestconfig.getini("python_files")
    assert patterns
    assert not any(fnmatch(MANUAL_AI.name, pattern) for pattern in patterns)


def test_the_stand_in_does_nothing_when_it_is_imported():
    """In a new Python: no key, no app, no start. And it never uses conftest.py, which is for the test database."""
    code = (
        "import os, sys; import tests.manual_ai; "
        "print(os.environ['AI_API_KEY'] == '', "
        "[name for name in sys.modules if name.split('.')[0] in ('app', 'anthropic', 'uvicorn')])"
    )
    done = subprocess.run(
        [sys.executable, "-c", code],
        cwd=BACKEND,
        env={**os.environ, "AI_API_KEY": ""},
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert (done.returncode, done.stdout.strip()) == (0, "True []"), done.stderr
    assert "conftest" not in {part for name in _imported_names(MANUAL_AI) for part in name.split(".")}
