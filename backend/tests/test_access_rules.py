"""Every endpoint except login and health needs a login (spec US4-2, FR-020, SC-003).

PROTECTED_ENDPOINTS is the full list of endpoints that need a login. Every new endpoint
MUST be added here: US5 (T044) adds the five /api/users endpoints, US6 (T054) adds
PUT /api/me/password, and later features add theirs.
"""

import pytest

NOT_AUTHENTICATED = {"error": {"code": "not_authenticated", "message": "Please log in."}}

# (method, path, json body or None)
PROTECTED_ENDPOINTS = [
    ("GET", "/api/me", None),
    # US6 (T054): own password.
    (
        "PUT",
        "/api/me/password",
        {"current_password": "correct-password", "new_password": "brand-new-pass"},
    ),
    # US5 (T044): user management.
    ("GET", "/api/users", None),
    (
        "POST",
        "/api/users",
        {"full_name": "Ken Sato", "email": "ken@example.com", "password": "starting-password",
         "user_type": "standard"},
    ),
    ("GET", "/api/users/1", None),
    ("PATCH", "/api/users/1", {"full_name": "Changed"}),
    ("PUT", "/api/users/1/password", {"new_password": "brand-new-pass"}),
]


def _ids(endpoints):
    return [f"{method} {path}" for method, path, _ in endpoints]


@pytest.mark.parametrize(
    ("method", "path", "body"), PROTECTED_ENDPOINTS, ids=_ids(PROTECTED_ENDPOINTS)
)
def test_refused_without_a_token(client, method, path, body):
    response = client.request(method, path, json=body)
    assert response.status_code == 401
    assert response.json() == NOT_AUTHENTICATED


@pytest.mark.parametrize(
    ("method", "path", "body"), PROTECTED_ENDPOINTS, ids=_ids(PROTECTED_ENDPOINTS)
)
def test_refused_with_a_broken_token(client, method, path, body):
    response = client.request(
        method, path, json=body, headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert response.status_code == 401
    assert response.json() == NOT_AUTHENTICATED


def test_health_needs_no_login(client):
    assert client.get("/api/health").status_code == 200


def test_login_needs_no_login(client):
    # Wrong details, but the request reaches the login check instead of being refused
    # with "Please log in.".
    response = client.post(
        "/api/auth/login", json={"email": "nobody@example.com", "password": "wrong-password"}
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"
