"""Shared test setup (T017).

Before anything else the run stops if TEST_DATABASE_URL is missing or is the real
database (spec FR-027). Tests that use the database get freshly emptied tables.
"""

import itertools
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, insert
from sqlalchemy.orm import sessionmaker

from app import clock as app_clock
from app import security
from app.config import ConfigError, get_settings
from app.database import get_db
from app.models import USER_TYPE_STANDARD, Account, Base, Contact, User
from tests.db_guard import check_test_database


def pytest_configure(config):
    try:
        settings = get_settings()
    except ConfigError as exc:
        pytest.exit(f"Tests cannot run: {exc}", returncode=2)
    problem = check_test_database(settings.database_url, settings.test_database_url)
    if problem:
        pytest.exit(f"Tests refuse to run: {problem}", returncode=2)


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
    """Create and save a user: make_user(user_type="admin", password="...", ...)."""
    counter = itertools.count(1)

    def _make_user(
        *,
        full_name: str | None = None,
        email: str | None = None,
        password: str = "correct-password",
        user_type: str = USER_TYPE_STANDARD,
        is_active: bool = True,
        token_version: int = 0,
    ) -> User:
        n = next(counter)
        user = User(
            full_name=full_name or f"Test User {n}",
            email=(email or f"user{n}@example.com").strip().lower(),
            password_hash=security.hash_password(password),
            user_type=user_type,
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
