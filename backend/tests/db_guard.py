"""The test-database guard (spec FR-027, research.md §11).

Tests empty tables, so they must never point at the real database.
"""

from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

DEFAULT_MYSQL_PORT = 3306
# Different ways to write "this computer".
_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", ""}


def _database_key(url: str) -> tuple[str, int, str]:
    """(host, port, database) compared without regard to upper/lower case."""
    parsed = make_url(url)
    host = (parsed.host or "").lower()
    if host in _LOCAL_HOSTS:
        host = "localhost"
    return host, parsed.port or DEFAULT_MYSQL_PORT, (parsed.database or "").lower()


def check_test_database(database_url: str, test_database_url: str | None) -> str | None:
    """Return why the tests must not run, or None if the test database is safe to use."""
    if not test_database_url or not test_database_url.strip():
        return (
            "TEST_DATABASE_URL is missing in backend/.env. Point it at a separate test "
            "database (tecnos_crm_test); the tests empty its tables."
        )
    try:
        test_key = _database_key(test_database_url)
    except ArgumentError:
        return "TEST_DATABASE_URL in backend/.env is not a valid database URL."
    if not test_key[2]:
        return "TEST_DATABASE_URL in backend/.env has no database name."
    try:
        real_key = _database_key(database_url)
    except ArgumentError:
        return "DATABASE_URL in backend/.env is not a valid database URL."
    if test_key == real_key:
        return (
            "TEST_DATABASE_URL points at the same database as DATABASE_URL. The tests empty "
            "every table, so they refuse to run. Point TEST_DATABASE_URL at tecnos_crm_test."
        )
    return None
