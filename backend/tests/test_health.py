"""GET /api/health (spec US4-3, FR-021, contracts/api.md endpoint 1).

The database failure is simulated by replacing get_db with a session whose queries fail;
no real database outage is needed.
"""

import pytest
from sqlalchemy.exc import OperationalError

from app.database import get_db


class _BrokenSession:
    """Stands in for a session when the database cannot be reached."""

    def execute(self, *args, **kwargs):
        raise OperationalError("SELECT 1", {}, Exception("Can't connect to MySQL server"))

    def close(self):
        pass


@pytest.fixture
def database_down(client):
    """Make every request in this test see an unreachable database."""
    from app.main import app

    def _broken_get_db():
        yield _BrokenSession()

    app.dependency_overrides[get_db] = _broken_get_db
    yield
    # The client fixture removes the override after the test.


def test_health_ok_without_login(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_health_reports_unreachable_database(client, database_down):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "degraded", "database": "unreachable"}


def test_health_when_database_down_shows_no_technical_details(client, database_down):
    response = client.get("/api/health")
    assert "MySQL" not in response.text
    assert "SELECT" not in response.text
    assert "OperationalError" not in response.text


def test_health_body_holds_no_user_data(client, make_user):
    make_user(full_name="Hidden Person", email="hidden.person@example.com", role="Administrator")
    response = client.get("/api/health")
    body = response.json()
    assert set(body) == {"status", "database"}
    assert "Hidden Person" not in response.text
    assert "hidden.person@example.com" not in response.text


def test_health_ignores_a_broken_token(client):
    response = client.get("/api/health", headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}
