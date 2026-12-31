"""Shared test setup (T017).

Before anything else the run stops if TEST_DATABASE_URL is missing or is the real
database (spec FR-027). Tests that use the database get freshly emptied tables.
"""

import os

# 008 (specs/008-ai-assistant/research.md §21): before anything of `app` is imported. The environment
# wins over the settings file, so a real key or another setting of the developer never gets into a test.
os.environ["AI_API_KEY"] = ""
os.environ["AI_MODEL"] = "claude-sonnet-5-6"
os.environ["AI_EFFORT"] = "medium"

import asyncio
import itertools
import json
import socket
import threading
from asyncio import BaseEventLoop
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, false, insert
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app import clock as app_clock
from app import permissions, security
from app.config import ConfigError, Settings, get_settings
from app.database import get_db
from app.models import (
    ROLE_ADMINISTRATOR,
    Account,
    Activity,
    Base,
    Contact,
    Lead,
    Opportunity,
    User,
)
from app.services import ai_client, ai_limit
from tests.db_guard import check_test_database


def pytest_configure(config):
    try:
        settings = get_settings()
    except ConfigError as exc:
        pytest.exit(f"Tests cannot run: {exc}", returncode=2)
    # 008: from here on no read of the settings opens the settings file, also when a test removes a variable.
    Settings.model_config["env_file"] = None
    problem = check_test_database(settings.database_url, settings.test_database_url)
    if problem:
        pytest.exit(f"Tests refuse to run: {problem}", returncode=2)


# ---------------------------------------------------------------------------
# No test reaches the network (008 FR-043, research.md §21)


class NetworkRefused(OSError):
    """A test tried to reach something that is neither this PC nor the test database."""


class NetworkGuard:
    """Lets through only this PC and the host of the test database. Every other try is refused and written
    down: the app catches the error, so without the list the test would pass.

    All three ways are needed. An async call with a name comes through getaddrinfo, one with an address
    only through create_connection, and PyMySQL through connect. This PC must stay open: on Windows every
    event loop makes a connection to it for itself (socketpair)."""

    WAYS = (
        (socket, "getaddrinfo"),
        (socket.socket, "connect"),
        (BaseEventLoop, "create_connection"),
    )

    def __init__(self, database_host: str | None):
        self.database_host = (database_host or "localhost").lower()
        self.addresses = set()  # of the test database, from its own lookups
        self.tries = []

    def install(self, patch: pytest.MonkeyPatch) -> None:
        for owner, name in self.WAYS:
            patch.setattr(owner, name, getattr(self, name)(getattr(owner, name)))

    def _check(self, way: str, host) -> None:
        name = host.decode("ascii", "replace") if isinstance(host, bytes) else str(host or "")
        name = name.lower()
        this_pc = name in ("", "localhost", "::1") or name.startswith("127.")
        if this_pc or name == self.database_host or name in self.addresses:
            return
        self.tries.append((way, name))
        raise NetworkRefused(f"A test must not reach the network: {way} {name}")

    def getaddrinfo(self, real):
        def guarded(host, *args, **kwargs):
            self._check("getaddrinfo", host)
            found = real(host, *args, **kwargs)
            if host and str(host).lower() == self.database_host:
                self.addresses.update(str(info[4][0]).lower() for info in found)
            return found

        return guarded

    def connect(self, real):
        def guarded(sock, address):
            self._check("connect", address[0] if isinstance(address, tuple) else address)
            return real(sock, address)

        return guarded

    def create_connection(self, real):
        async def guarded(loop, protocol_factory, host=None, port=None, **kwargs):
            self._check("create_connection", host)
            return await real(loop, protocol_factory, host, port, **kwargs)

        return guarded

    def check(self) -> None:
        """At the end of every test."""
        if self.tries:
            pytest.fail(f"The test tried to reach the network: {self.tries}")


@pytest.fixture(autouse=True)
def network():
    """Always active, also in the test of the real package. It has its own MonkeyPatch, so a test that
    undoes its changes cannot switch it off."""
    guard = NetworkGuard(make_url(get_settings().test_database_url).host)
    with pytest.MonkeyPatch.context() as patch:
        guard.install(patch)
        yield guard
    guard.check()


# ---------------------------------------------------------------------------
# No test calls the real AI (008 FR-043, D14)

REAL_SEND = ai_client._send


@pytest.fixture(autouse=True)
def _no_ai():
    """Always active: a call that the test did not prepare fails, is written down, and lets the test fail at its
    end. The app catches the error, so without the list nobody would see it."""
    calls = []

    async def send(instructions, data, schema):
        calls.append(data)
        raise AssertionError("This test did not prepare a call of the AI.")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(ai_client, "_send", send)
        yield
    if calls:
        pytest.fail(f"{len(calls)} call(s) of the AI that the test did not prepare")


class FakeAI:
    """The stand-in for the AI. `received` has every call; `sent` its data as read from the JSON.

    What the next answer is: `answer` (a dict, or a text as it is), `content` (the blocks themselves),
    `stop_reason`, `error` (raised instead), `seconds` (the answer comes later). `during()` is called while the
    app waits."""

    def __init__(self, monkeypatch):
        self._monkeypatch = monkeypatch
        self.received = []
        self.answer = {"situation": "S", "last_events": "L", "suggestions": "V"}
        self.content = ...
        self.stop_reason = "end_turn"
        self.error = None
        self.seconds = 0
        self.during = None
        self.use_key("invented-key-for-the-tests")

    def use_key(self, key: str) -> None:
        """Into the loaded settings object, never into a variable. Never a real key."""
        self.key = key
        self._monkeypatch.setattr(get_settings(), "ai_api_key", SecretStr(key))

    @property
    def sent(self) -> list[dict]:
        return [json.loads(call.data) for call in self.received]

    async def send(self, instructions, data, schema):
        self.received.append(SimpleNamespace(instructions=instructions, data=data, schema=schema))
        if self.during is not None:
            self.during()
        await asyncio.sleep(self.seconds)
        if self.error is not None:
            raise self.error
        content = self.content
        if content is ...:
            text = self.answer if isinstance(self.answer, str) else json.dumps(self.answer)
            content = [
                SimpleNamespace(type="thinking", thinking="Not the answer."),
                SimpleNamespace(type="text", text=text),
            ]
        return SimpleNamespace(stop_reason=self.stop_reason, content=content)


@pytest.fixture
def ai(_no_ai, monkeypatch):
    """The AI can be used, and the stand-in answers."""
    fake = FakeAI(monkeypatch)
    monkeypatch.setattr(ai_client, "_send", fake.send)
    return fake


@pytest.fixture
def real_send(ai, monkeypatch):
    """The real `_send`, only for the tests of the real package with a stand-in for its transport. The
    invented key and the safety against the network stay."""
    monkeypatch.setattr(ai_client, "_send", REAL_SEND)


@pytest.fixture(autouse=True)
def _nobody_has_used_the_ai():
    ai_limit.clear()


@pytest.fixture(autouse=True)
def _fast_password_hashing(monkeypatch):
    # Fewer bcrypt rounds keep the test run quick; the hashes work the same way.
    monkeypatch.setattr(security, "BCRYPT_ROUNDS", 4)


@pytest.fixture(scope="session")
def test_engine():
    """The test database, with every table created fresh once per run."""
    engine = create_engine(
        get_settings().test_database_url, pool_pre_ping=True, hide_parameters=True
    )
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def TestSession(test_engine):
    return sessionmaker(bind=test_engine, autoflush=False)


@pytest.fixture
def db(test_engine, TestSession):
    """A session on the test database; every table is emptied first."""
    with test_engine.begin() as conn:
        # 005: MySQL refuses to delete a manager before their Sales Reps.
        conn.execute(User.__table__.update().values(manager_id=None))
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())
    session = TestSession()
    yield session
    session.close()


@pytest.fixture
def client(db, TestSession):
    """A TestClient whose requests use the test database (never DATABASE_URL)."""
    from app.main import app

    def _test_get_db():
        session = TestSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _test_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def make_user(db):
    """Create and save a user: make_user(role=ROLE_SALES_REP, manager=mari, password="...", ...).

    005 (specs/005-roles-access/research.md §9): the default is an ADMINISTRATOR, the only role
    that may still do everything. A test that is about a right, or about user management, names
    the role. Values are saved exactly as given: a Sales Rep without a manager is a user from
    before 005.
    """
    counter = itertools.count(1)

    def _make_user(
        *,
        full_name: str | None = None,
        email: str | None = None,
        password: str = "correct-password",
        role: str = ROLE_ADMINISTRATOR,
        manager: User | None = None,
        is_active: bool = True,
        token_version: int = 0,
    ) -> User:
        n = next(counter)
        user = User(
            full_name=full_name or f"Test User {n}",
            email=(email or f"user{n}@example.com").strip().lower(),
            password_hash=security.hash_password(password),
            role=role,
            manager_id=manager.id if manager is not None else None,
            is_active=is_active,
            token_version=token_version,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    return _make_user


@pytest.fixture
def make_account(db, make_user):
    """Create and save an Account: make_account(owner=None, name="...", ...).

    The owner defaults to a new user. Values are saved exactly as given, without the field
    rules (002 T009).
    """
    counter = itertools.count(1)

    def _make_account(owner: User | None = None, **fields) -> Account:
        n = next(counter)
        fields.setdefault("name", f"Test Account {n}")
        account = Account(owner_id=(owner or make_user()).id, **fields)
        db.add(account)
        db.commit()
        db.refresh(account)
        return account

    return _make_account


@pytest.fixture
def make_contact(db, make_user):
    """Create and save a Contact: make_contact(owner=None, account=None, last_name="...", ...).

    The owner defaults to a new user; no Account unless one is given. Values are saved
    exactly as given, without the field rules (002 T009).
    """
    counter = itertools.count(1)

    def _make_contact(
        owner: User | None = None, account: Account | None = None, **fields
    ) -> Contact:
        n = next(counter)
        fields.setdefault("last_name", f"Test Contact {n}")
        contact = Contact(
            owner_id=(owner or make_user()).id,
            account_id=account.id if account is not None else None,
            **fields,
        )
        db.add(contact)
        db.commit()
        db.refresh(contact)
        return contact

    return _make_contact


@pytest.fixture
def make_opportunity(db, make_user, make_account):
    """Create and save an Opportunity: make_opportunity(owner=None, account=None, name=..., ...).

    The owner defaults to a new user and the Account to a new Account. Defaults: name
    "Test Opportunity <n>", stage "New", expected close date 2027-01-20, currency "JPY".
    Every value is saved exactly as given, without the field rules, so tests can create
    Won and Lost ones directly, with closed_date, lost_reason and lost_note (003 T010,
    research.md §17). The default expected close date becomes overdue after 2027-01-20:
    tests that check is_overdue use the `clock` fixture or dates counted from
    clock.today_jst(), never the PC's real date.
    """
    counter = itertools.count(1)

    def _make_opportunity(
        owner: User | None = None, account: Account | None = None, **fields
    ) -> Opportunity:
        n = next(counter)
        fields.setdefault("name", f"Test Opportunity {n}")
        fields.setdefault("stage", "New")
        fields.setdefault("expected_close_date", date(2027, 1, 20))
        fields.setdefault("currency_code", "JPY")
        opportunity = Opportunity(
            owner_id=(owner or make_user()).id,
            account_id=(account or make_account()).id,
            **fields,
        )
        db.add(opportunity)
        db.commit()
        db.refresh(opportunity)
        return opportunity

    return _make_opportunity


@pytest.fixture
def make_lead(db, make_user):
    """Create and save a Lead: make_lead(owner=None, last_name=..., ...).

    The owner defaults to a new user. Defaults: last name "Test Lead <n>", company "Test
    Company <n>", email "lead<n>@example.com", stage "New". Every value is saved exactly as
    given, without the field rules, so tests can create Not a fit and converted Leads
    directly, with their reason, note, converted_at and links (004 T008, research.md §14).
    Times such as converted_at are given by the test (from the `clock` fixture), never from
    the PC's real date.
    """
    counter = itertools.count(1)

    def _make_lead(owner: User | None = None, **fields) -> Lead:
        n = next(counter)
        fields.setdefault("last_name", f"Test Lead {n}")
        fields.setdefault("company", f"Test Company {n}")
        fields.setdefault("email", f"lead{n}@example.com")
        fields.setdefault("stage", "New")
        lead = Lead(owner_id=(owner or make_user()).id, **fields)
        db.add(lead)
        db.commit()
        db.refresh(lead)
        return lead

    return _make_lead


@pytest.fixture
def make_activity(db, make_user, make_account):
    """Create and save an Activity: make_activity(owner=None, account=None, opportunity=None, ...).

    It belongs to the given Account or Opportunity, or to a new Account when none is given;
    both is an error, because the database does not check it (009 research.md §1). The owner
    (the user who logged it) defaults to a new user. Defaults: type "Call", text "Test Activity
    <n>", the date 2026-12-21 (the day of the `clock` fixture, never the PC's real date), no
    next action, not done. Every value is saved exactly as given, without the field rules, so
    tests can use old dates and set is_done, created_at and updated_at (009 T005, FR-045).
    """
    counter = itertools.count(1)

    def _make_activity(
        owner: User | None = None,
        account: Account | None = None,
        opportunity: Opportunity | None = None,
        **fields,
    ) -> Activity:
        if account is not None and opportunity is not None:
            raise ValueError("An Activity belongs to one Account or one Opportunity, not both.")
        if account is None and opportunity is None:
            account = make_account()
        n = next(counter)
        fields.setdefault("type", "Call")
        fields.setdefault("activity_date", date(2026, 12, 21))
        fields.setdefault("text", f"Test Activity {n}")
        activity = Activity(
            owner_id=(owner or make_user()).id,
            account_id=account.id if account is not None else None,
            opportunity_id=opportunity.id if opportunity is not None else None,
            **fields,
        )
        db.add(activity)
        db.commit()
        db.refresh(activity)
        return activity

    return _make_activity


@pytest.fixture
def bulk_insert(db):
    """bulk_insert(Model, rows): insert many rows with ONE insert statement, then commit
    (used by the SC-002 timing test). Each row is a dict of column values."""

    def _bulk_insert(model, rows: list[dict]) -> None:
        db.execute(insert(model), rows)
        db.commit()

    return _bulk_insert


@pytest.fixture
def auth_header():
    """auth_header(user) -> {"Authorization": "Bearer <a fresh token for the user>"}."""

    def _auth_header(user: User) -> dict[str, str]:
        token, _ = security.create_token(user)
        return {"Authorization": f"Bearer {token}"}

    return _auth_header


class FakeClock:
    """Replaces app.clock.utcnow; move it with clock.advance(minutes=15)."""

    def __init__(self, now: datetime):
        self.now = now

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **delta) -> None:
        self.now += timedelta(**delta)


@pytest.fixture
def clock(monkeypatch):
    fake = FakeClock(datetime(2026, 12, 21, 9, 0, 0, tzinfo=timezone.utc))
    monkeypatch.setattr(app_clock, "utcnow", fake)
    return fake


# ---------------------------------------------------------------------------
# Requests at the same moment (001 review fixes (a) and (b), research.md §18, added 2026-12-23)

# No test may hang: every wait below ends after this many seconds.
PARALLEL_TIMEOUT_SECONDS = 20


@pytest.fixture
def at_once():
    """at_once(calls) -> results: run every call in its own thread at the same time and
    return each one's result (or the exception it raised), in the same order. Fails the test
    if a thread is still running after PARALLEL_TIMEOUT_SECONDS."""

    def _at_once(calls):
        results = [None] * len(calls)

        def _run(index, call):
            try:
                results[index] = call()
            except BaseException as exc:  # reported in results, never lost in a thread
                results[index] = exc

        threads = [
            threading.Thread(target=_run, args=(i, call), daemon=True)
            for i, call in enumerate(calls)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(PARALLEL_TIMEOUT_SECONDS)
        assert not any(thread.is_alive() for thread in threads), "a request did not finish"
        return results

    return _at_once


@pytest.fixture
def barrier_before_password_check(monkeypatch):
    """barrier_before_password_check(parties): replace auth_service.verify_password so that
    every request waits until `parties` requests have reached the password check, and only
    then checks its password for real. So all of them have passed the first block check
    before any failure is recorded. With a timeout: if fewer arrive, the barrier breaks and
    those requests fail (500) instead of hanging."""
    from app.services import auth_service

    real_verify = auth_service.verify_password

    def _install(parties):
        barrier = threading.Barrier(parties, timeout=PARALLEL_TIMEOUT_SECONDS)

        def verify(password, password_hash):
            barrier.wait()
            return real_verify(password, password_hash)

        monkeypatch.setattr(auth_service, "verify_password", verify)
        return barrier

    return _install


# ---------------------------------------------------------------------------
# Shared permission helpers (moved unchanged from test_record_permissions.py in 003 T011,
# research.md §17), so every test file can make the central permission check record its
# calls, refuse an action or hide records.
#
# The module functions permissions.can / require / visible_records are replaced
# (monkeypatch). This works because the app calls them through the module
# (`permissions.require(...)`).

REAL_CAN = permissions.can
REAL_REQUIRE = permissions.require
REAL_VISIBLE_RECORDS = permissions.visible_records

# The id column of each object type, for hide(type, ids).
ID_COLUMNS = {
    "account": Account.id,
    "contact": Contact.id,
    "user": User.id,
    "opportunity": Opportunity.id,
    "lead": Lead.id,  # 004 T008
    "activity": Activity.id,  # 009 T005
}


@pytest.fixture
def spy(monkeypatch):
    """Record every call as (function, action, object_type); visible_records has no
    action, so it is recorded as ("visible_records", None, object_type)."""
    calls = []

    def can(user, action, object_type, record=None):
        calls.append(("can", action, object_type))
        return REAL_CAN(user, action, object_type, record)

    def require(user, action, object_type, record=None):
        calls.append(("require", action, object_type))
        return REAL_REQUIRE(user, action, object_type, record)

    def visible_records(user, object_type, query):
        calls.append(("visible_records", None, object_type))
        return REAL_VISIBLE_RECORDS(user, object_type, query)

    monkeypatch.setattr(permissions, "can", can)
    monkeypatch.setattr(permissions, "require", require)
    monkeypatch.setattr(permissions, "visible_records", visible_records)
    return calls


@pytest.fixture
def refuse(monkeypatch):
    """refuse(object_type, action=None): permissions.can says no for that type (and action,
    if given). The real require() asks can(), so it refuses too."""

    def _refuse(object_type, action=None):
        def can(user, act, obj_type, record=None):
            if obj_type == object_type and (action is None or act == action):
                return False
            return REAL_CAN(user, act, obj_type, record)

        monkeypatch.setattr(permissions, "can", can)

    return _refuse


@pytest.fixture
def hide(monkeypatch):
    """hide(object_type, ids=None): visible_records hides every record of that type, or
    only the given ids."""

    def _hide(object_type, ids=None):
        def visible_records(user, obj_type, query):
            query = REAL_VISIBLE_RECORDS(user, obj_type, query)
            if obj_type != object_type:
                return query
            if ids is None:
                return query.where(false())
            return query.where(ID_COLUMNS[object_type].not_in(ids))

        monkeypatch.setattr(permissions, "visible_records", visible_records)

    return _hide
