"""The safety check and the questions of the demo commands (specs/010-demo-data: FR-002 to FR-008, FR-026;
research.md R2 to R5; contracts/commands.md).

No test opens the demo database, and none calls use_demo_database: the addresses here are invented, and
demo_values only calculates.
"""

import sys
from types import SimpleNamespace

import pytest
import uvicorn
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app import security
from app.config import MIN_JWT_SECRET_LENGTH, Settings, get_settings
from app.models import Account, Base, User
from demo import fill, run
from demo.target import Refused, check_connection, demo_values

PASSWORD = "p@ss/w:o%r#d"
PASSWORD_IN_ADDRESS = "p%40ss%2Fw%3Ao%25r%23d"
KEY = "an-invented-key-for-the-tests-0123456789"
NORMAL = f"mysql+pymysql://somebody:{PASSWORD_IN_ADDRESS}@localhost:3306/normal_db?charset=utf8mb4"
TEST = f"mysql+pymysql://somebody:{PASSWORD_IN_ADDRESS}@localhost:3306/test_db"

OTHER_COMPUTER = "The address names another computer."
OPTIONS = "The address has options that are not allowed."
NORMAL_OR_TEST = "The settings use this database as the normal or the test database."
OTHER_DATABASE = "The open connection is to another database."
NOT_VALID = "The address is not valid."


def settings(database_url: str = NORMAL, test_database_url: str = TEST) -> Settings:
    return Settings(database_url=database_url, test_database_url=test_database_url, jwt_secret=KEY)


def refusal(reason: str) -> str:
    return (
        "Refused: this command works only on the database tecnos_crm_demo on this PC. "
        f"{reason} Nothing was changed."
    )


# ---------------------------------------------------------------------------
# The address (R2)


@pytest.mark.parametrize(
    ("database_url", "test_database_url", "reason"),
    [
        (NORMAL.replace("localhost", "db.example.com"), TEST, OTHER_COMPUTER),
        (NORMAL.replace("localhost", "192.0.2.10"), TEST, OTHER_COMPUTER),
        (NORMAL.replace("localhost", "localhost.example.com"), TEST, OTHER_COMPUTER),
        (NORMAL + "&host=db.example.com", TEST, OPTIONS),
        (NORMAL + "&unix_socket=/somewhere", TEST, OPTIONS),
        (NORMAL + "&read_default_file=/somewhere", TEST, OPTIONS),
        (NORMAL.replace("normal_db", "tecnos_crm_demo"), TEST, NORMAL_OR_TEST),
        (NORMAL.replace("normal_db", "Tecnos_CRM_Demo"), TEST, NORMAL_OR_TEST),
        (NORMAL, TEST.replace("test_db", "tecnos_crm_demo"), NORMAL_OR_TEST),
        (NORMAL, TEST.replace("test_db", "TECNOS_CRM_DEMO"), NORMAL_OR_TEST),
        (
            NORMAL,
            TEST.replace("localhost", "db.example.com").replace("test_db", "tecnos_crm_demo"),
            NORMAL_OR_TEST,
        ),
        (f"no address {PASSWORD}", TEST, NOT_VALID),
        (NORMAL.replace(":3306", ":port"), TEST, NOT_VALID),
        (NORMAL, f"no address {PASSWORD}", NOT_VALID),
    ],
)
def test_every_other_address_is_refused(database_url, test_database_url, reason):
    with pytest.raises(Refused) as caught:
        demo_values(settings(database_url, test_database_url))

    message = str(caught.value)
    assert message == refusal(reason)
    for secret in (PASSWORD, PASSWORD_IN_ADDRESS, KEY, "somebody", "example.com:"):
        assert secret not in message


@pytest.mark.parametrize("host", ["localhost", "LocalHost", "127.0.0.1", "[::1]", ""])
def test_only_the_name_of_the_database_differs(host):
    normal = NORMAL.replace("localhost:3306", f"{host}:3306" if host else "")

    made = make_url(demo_values(settings(normal)).database_url)

    assert made.database == "tecnos_crm_demo"
    assert made.password == PASSWORD
    assert made.set(database="normal_db") == make_url(normal)


def test_without_a_test_database_the_address_is_fine():
    assert demo_values(settings(test_database_url="")).database_url.endswith(
        "/tecnos_crm_demo?charset=utf8mb4"
    )


def test_the_values_are_not_shown_when_they_are_printed():
    values = demo_values(settings())
    for secret in (PASSWORD, PASSWORD_IN_ADDRESS, KEY, values.jwt_secret):
        assert secret not in repr(values)


# ---------------------------------------------------------------------------
# The open connection


@pytest.mark.parametrize("name", ["tecnos_crm_demo2", "Tecnos_crm_demo", "", None])
def test_the_open_connection_must_report_exactly_the_demo_database(name):
    with pytest.raises(Refused) as caught:
        check_connection(SimpleNamespace(scalar=lambda query: name))
    assert str(caught.value) == refusal(OTHER_DATABASE)


def test_the_demo_database_itself_is_accepted():
    check_connection(SimpleNamespace(scalar=lambda query: "tecnos_crm_demo"))


def test_the_test_database_is_refused(db):
    with pytest.raises(Refused) as caught:
        check_connection(db)
    assert str(caught.value) == refusal(OTHER_DATABASE)


# ---------------------------------------------------------------------------
# The signing key (R4)


def test_the_key_is_long_enough_different_and_always_the_same():
    key = demo_values(settings()).jwt_secret
    assert len(key) >= MIN_JWT_SECRET_LENGTH
    assert key != KEY
    assert key == demo_values(settings()).jwt_secret


def test_a_login_of_one_app_is_not_valid_in_the_other(monkeypatch, clock):
    keys = (KEY, demo_values(settings()).jwt_secret)
    user = SimpleNamespace(id=7, token_version=0)

    for own, other in (keys, reversed(keys)):
        monkeypatch.setattr(get_settings(), "jwt_secret", own)
        token, _ = security.create_token(user)
        assert security.decode_token(token)["sub"] == "7"
        monkeypatch.setattr(get_settings(), "jwt_secret", other)
        with pytest.raises(security.TokenInvalid):
            security.decode_token(token)


# ---------------------------------------------------------------------------
# The questions of command 1 (contracts/commands.md, section 1)

GOOD = "a-good-password"
NUMBERS = {"users": 8, "accounts": 20, "contacts": 30, "opportunities": 40, "leads": 20, "activities": 118}


class Command:
    """demo.fill with stand-ins for the typing and the database (an empty one in the memory, without tables).
    `steps` has what happened, in order."""

    def __init__(self, monkeypatch, capsys):
        self.capsys = capsys
        self.steps = []
        self.sessions = []
        self.passwords = [GOOD, GOOD]
        self.answer = "yes"
        self.errors = {}  # step -> the error it raises
        self.engine = create_engine("sqlite://", poolclass=StaticPool)
        for name, stand_in in (
            ("use_demo_database", lambda: self.step("choose")),
            ("_open_session", self.open_session),
            ("check_connection", lambda db: self.step("check")),
            ("getpass", self.getpass),
            ("_migrate", self.migrate),
            ("replace_all", self.replace_all),
        ):
            monkeypatch.setattr(fill, name, stand_in)
        monkeypatch.setattr("builtins.input", self.input)

    def step(self, name):
        self.steps.append(name)
        if name in self.errors:
            raise self.errors[name]

    def open_session(self):
        self.step("open")
        self.sessions.append(Session(self.engine))
        return self.sessions[-1]

    def no_session_is_open(self):
        return not any(session.in_transaction() for session in self.sessions)

    def input(self, prompt):
        assert self.no_session_is_open()
        self.question = prompt
        self.step("question")
        return self.answer

    def getpass(self, prompt):
        self.step(prompt)
        return self.passwords.pop(0)

    def migrate(self):
        assert self.no_session_is_open()
        self.step("migrate")

    def replace_all(self, db, now, password_hash, users_only):
        assert db is self.sessions[-1] and len(self.sessions) == 2
        assert security.verify_password(GOOD, password_hash)
        self.users_only = users_only
        self.step("replace")
        return NUMBERS

    def add_old_data(self):
        Base.metadata.create_all(self.engine)
        with Session(self.engine) as db:
            user = User(full_name="Old", email="old@example.com", password_hash="h", role="CEO")
            db.add(user)
            db.flush()
            db.add_all([Account(name="A", owner_id=user.id), Account(name="B", owner_id=user.id)])
            db.commit()

    def run(self, *options):
        code = fill.main(list(options))
        printed = self.capsys.readouterr()
        assert GOOD not in printed.out + printed.err
        return code, printed.out, printed.err.strip()


@pytest.fixture
def demo_fill(monkeypatch, capsys, clock):
    made = Command(monkeypatch, capsys)
    yield made
    made.engine.dispose()


PASSWORD_QUESTIONS = ["Password for all demo users: ", "Password again: "]


@pytest.mark.parametrize("with_tables", [False, True])
def test_an_empty_database_is_filled_without_the_question(demo_fill, with_tables):
    if with_tables:
        Base.metadata.create_all(demo_fill.engine)

    code, out, err = demo_fill.run()

    assert (code, err) == (0, "")
    assert demo_fill.steps == [
        "choose", "open", "check", *PASSWORD_QUESTIONS, "migrate", "open", "check", "replace"
    ]
    assert demo_fill.users_only is False
    lines = out.splitlines()
    assert lines[0].startswith("Demo database filled (tecnos_crm_demo), today is ")
    assert lines[1:7] == [
        "  Users           8",
        "  Accounts       20",
        "  Contacts       30",
        "  Opportunities  40",
        "  Leads          20",
        "  Activities    118",
    ]
    assert lines[7] == "  aiko@example.com   Administrator"
    assert len(lines) == 17


def test_yes_goes_on_and_only_the_users(demo_fill):
    demo_fill.add_old_data()

    code, _, err = demo_fill.run("--users-only")

    assert (code, err) == (0, "")
    assert demo_fill.question == (
        "The demo database has 1 users and 2 records. All of them will be removed. "
        "Type yes to continue: "
    )
    assert demo_fill.steps.index("question") < demo_fill.steps.index("migrate")
    assert demo_fill.users_only is True


@pytest.mark.parametrize("answer", ["Yes", "y", "", " yes"])
def test_everything_except_yes_ends_it(demo_fill, answer):
    demo_fill.add_old_data()
    demo_fill.answer = answer
    assert demo_fill.run() == (1, "", "Not confirmed. Nothing was changed.")
    assert demo_fill.steps == ["choose", "open", "check", "question"]


@pytest.mark.parametrize(
    ("passwords", "message"),
    [
        ([GOOD, "another-password"], "The two passwords do not match. Nothing was changed."),
        (["short", "short"], "Password must be at least 8 characters."),
    ],
)
def test_a_wrong_password_ends_it(demo_fill, passwords, message):
    demo_fill.passwords = list(passwords)
    assert demo_fill.run() == (1, "", message)
    assert demo_fill.steps == ["choose", "open", "check", *PASSWORD_QUESTIONS]


def mysql_error(number: int) -> OperationalError:
    text = f"Access denied for user 'somebody'@'some-computer' (using password: {PASSWORD})"
    return OperationalError("SELECT 1", {}, Exception(number, text))


@pytest.mark.parametrize(
    ("step", "error", "message"),
    [
        (
            "open",
            mysql_error(2003),
            "The database could not be reached (MySQL error 2003). Is the MySQL server running? "
            "Nothing was changed.",
        ),
        (
            "migrate",
            mysql_error(1142),
            "The tables could not be brought up to date (MySQL error 1142). The data was not changed.",
        ),
        (
            "migrate",
            SystemExit(f"Cannot run: {PASSWORD}"),
            "The tables could not be brought up to date. The data was not changed.",
        ),
        (
            "replace",
            mysql_error(1213),
            "The demo data could not be saved (MySQL error 1213). The old data is still there. "
            "Please run the command again.",
        ),
        ("replace", KeyboardInterrupt(), "Stopped. The old data is still there."),
    ],
)
def test_an_error_gives_only_the_short_message(demo_fill, step, error, message):
    demo_fill.errors[step] = error
    assert demo_fill.run() == (1, "", message)


# ---------------------------------------------------------------------------
# The check before the start of the demo app (contracts/commands.md, section 2)

NOT_READY = "The demo database is not ready. Fill it first: uv run python -m demo.fill"
DEMO_LINE = (
    "DEMO DATABASE (tecnos_crm_demo): invented data. Your normal data is not used. Stop with Ctrl+C."
)


class StartCommand(Command):
    """demo.run with the same stand-ins, and with one for app.main and for the start of uvicorn."""

    def __init__(self, monkeypatch, capsys):
        super().__init__(monkeypatch, capsys)
        monkeypatch.setattr(run, "use_demo_database", lambda: self.step("choose"))
        monkeypatch.setitem(sys.modules, "app.main", AppModule(self))
        monkeypatch.setattr(uvicorn, "run", self.start)
        self.started = None

    def set_version(self, revision):
        with self.engine.begin() as connection:
            MigrationContext.configure(connection).stamp(SCRIPTS, revision)

    def start(self, app, **options):
        assert self.no_session_is_open()
        self.started = (app, options)
        self.printed_before = self.capsys.readouterr().out
        self.step("start")

    def run(self):
        code = run.main([])
        printed = self.capsys.readouterr()
        return code, printed.out, printed.err.strip()


class AppModule:
    """Instead of app.main: it writes down when the app is imported."""

    def __init__(self, command):
        self.command = command

    @property
    def app(self):
        assert self.command.no_session_is_open()
        self.command.step("import the app")
        return "the app"


SCRIPTS = ScriptDirectory.from_config(Config(str(fill.ALEMBIC_INI)))
NEWEST = SCRIPTS.get_current_head()
OLDER = SCRIPTS.get_revision(NEWEST).down_revision


@pytest.fixture
def demo_run(monkeypatch, capsys):
    made = StartCommand(monkeypatch, capsys)
    yield made
    made.engine.dispose()


def test_the_demo_app_starts(demo_run):
    demo_run.add_old_data()
    demo_run.set_version(NEWEST)

    assert demo_run.run() == (0, "", "")

    assert demo_run.steps == ["choose", "open", "check", "import the app", "start"]
    assert demo_run.started == ("the app", {"host": "127.0.0.1", "port": 8000})  # no reload
    assert demo_run.printed_before.splitlines() == [DEMO_LINE]


@pytest.mark.parametrize("missing", ["tables", "newest version", "users"])
def test_a_database_that_is_not_ready_does_not_start(demo_run, missing):
    if missing == "newest version":
        demo_run.add_old_data()
        demo_run.set_version(OLDER)
    elif missing == "users":
        Base.metadata.create_all(demo_run.engine)
        demo_run.set_version(NEWEST)

    assert demo_run.run() == (1, "", NOT_READY)
    assert demo_run.steps == ["choose", "open", "check"]


@pytest.mark.parametrize(("step", "reason"), [("choose", OTHER_COMPUTER), ("check", OTHER_DATABASE)])
def test_a_refused_database_does_not_start(demo_run, step, reason):
    demo_run.errors[step] = Refused(refusal(reason))

    assert demo_run.run() == (1, "", refusal(reason))
    assert demo_run.steps[-1] == step
