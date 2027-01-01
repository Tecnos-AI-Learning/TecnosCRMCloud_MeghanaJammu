"""Every endpoint except login and health needs a login (spec US4-2, FR-020, SC-003).

PROTECTED_ENDPOINTS is the full list of endpoints that need a login. Every new endpoint
MUST be added here: US5 (T044) adds the five /api/users endpoints, US6 (T054) adds
PUT /api/me/password, and later features add theirs.

002 adds its endpoints (10 to 22) phase by phase, in the same phase as the endpoint itself:
a path that does not exist yet would answer 404, not 401, so it cannot be listed early.
003 added its endpoints (23 to 34) the same way, phase by phase (phase 1: 33 and 34; phase 2:
23, 24, 26-28; phase 3: 30-32; phase 4: 25 and 29), so all of 23-34 are listed now.
004 adds its endpoints (35 to 45) the same way: phase 1 added 45, phase 2 added 35-39,
phase 3 added 40 and 41, phase 4 added 42-44, so all of 35-45 are listed now.
009 adds its endpoints (46 to 53) the same way: phase 2 added 46-48, phase 3
added 49 and 50, phase 4 added 51, phase 5 added 52 (53 is not built).
005 adds its endpoints (54 to 56) the same way: phase 1 added 54, phase 6 added 55.
test_every_api_route_is_listed fails as soon as an endpoint exists without being listed
here (SC-003 "checked against the full list").
"""

import pytest

NOT_AUTHENTICATED = {"error": {"code": "not_authenticated", "message": "Please log in."}}

# Routes that need no login (constitution III).
PUBLIC_ROUTES = {("POST", "/api/auth/login"), ("GET", "/api/health")}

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
         "role": "Sales Rep", "manager_id": 1},
    ),
    ("GET", "/api/users/1", None),
    ("PATCH", "/api/users/1", {"full_name": "Changed"}),
    ("PUT", "/api/users/1/password", {"new_password": "brand-new-pass"}),
    # 005 phase 1 (T009): the choices of the user form, endpoint 54.
    ("GET", "/api/users/form-choices", None),
    # 005 phase 6 (T066): "Who can do what", endpoint 55.
    ("GET", "/api/users/access-overview", None),
    # 002 phase 1 (T010): drop-down lists, endpoints 20, 21, 22.
    ("GET", "/api/choices/accounts", None),
    ("GET", "/api/choices/owners", None),
    ("GET", "/api/choices/industries", None),
    # 002 phase 2 (T022): Accounts, endpoints 10-13.
    ("GET", "/api/accounts", None),
    ("POST", "/api/accounts", {"name": "Kobe Steel Works"}),
    ("GET", "/api/accounts/1", None),
    ("PATCH", "/api/accounts/1", {"name": "Changed"}),
    # 002 phase 3 (T035): Contacts, endpoints 15-18.
    ("GET", "/api/contacts", None),
    ("GET", "/api/contacts?account_id=1", None),
    ("POST", "/api/contacts", {"last_name": "Tanaka"}),
    ("GET", "/api/contacts/1", None),
    ("PATCH", "/api/contacts/1", {"last_name": "Changed"}),
    # 002 phase 4 (T048): search and delete, endpoints 14 and 19 (and ?q= on 10 and 15).
    ("GET", "/api/accounts?q=kobe", None),
    ("GET", "/api/contacts?q=tana", None),
    ("DELETE", "/api/accounts/1", None),
    ("DELETE", "/api/contacts/1", None),
    # 003 phase 1 (T012): stage and lost reason lists, endpoints 33 and 34.
    ("GET", "/api/choices/stages", None),
    ("GET", "/api/choices/lost-reasons", None),
    # 003 phase 2 (T025): Opportunities, endpoints 23, 24, 26, 27, 28.
    ("GET", "/api/opportunities", None),
    ("GET", "/api/opportunities?q=kobe", None),
    ("GET", "/api/opportunities?account_id=1", None),
    (
        "POST",
        "/api/opportunities",
        {"name": "Kobe renewal", "account_id": 1, "expected_close_date": "2027-01-20"},
    ),
    ("GET", "/api/opportunities/1", None),
    ("PATCH", "/api/opportunities/1", {"opened_stage": "New", "name": "Changed"}),
    ("DELETE", "/api/opportunities/1", None),
    # 003 phase 3 (T046): Won, Lost, reopen, endpoints 30, 31, 32.
    ("POST", "/api/opportunities/1/won", None),
    ("POST", "/api/opportunities/1/lost", {"lost_reason": "Price"}),
    ("POST", "/api/opportunities/1/reopen", {"stage": "New"}),
    # 003 phase 4 (T060): the board and move, endpoints 25 and 29.
    ("GET", "/api/opportunities/board", None),
    ("GET", "/api/opportunities/board?view=mine", None),
    ("POST", "/api/opportunities/1/move", {"stage": "Discovery"}),
    # 004 phase 1 (T009): the Lead lists, endpoint 45.
    ("GET", "/api/choices/lead-lists", None),
    # 004 phase 2 (T018): Leads, endpoints 35-39.
    ("GET", "/api/leads", None),
    ("GET", "/api/leads?group=all&q=kobe", None),
    (
        "POST",
        "/api/leads",
        {"last_name": "Tanaka", "company": "Kobe Steel Works", "email": "aiko@example.com"},
    ),
    ("GET", "/api/leads/1", None),
    ("PATCH", "/api/leads/1", {"opened_stage": "New", "last_name": "Changed"}),
    ("DELETE", "/api/leads/1", None),
    # 004 phase 3 (T033): Not a fit and Reopen, endpoints 40 and 41.
    ("POST", "/api/leads/1/not-a-fit", {"not_a_fit_reason": "No need"}),
    ("POST", "/api/leads/1/reopen", {"stage": "New"}),
    # 004 phase 4 (T049): Convert, endpoints 42-44.
    ("GET", "/api/leads/1/convert", None),
    ("GET", "/api/leads/1/convert/contacts", None),
    ("GET", "/api/leads/1/convert/contacts?account_id=1", None),
    ("POST", "/api/leads/1/convert", {"account_choice": "new", "contact_choice": "new"}),
    # 009 phase 2 (T012): Activities, endpoints 46-48.
    ("GET", "/api/activities", None),
    (
        "POST",
        "/api/activities",
        {"account_id": 1, "type": "Call", "activity_date": "2026-12-01", "text": "Called."},
    ),
    ("DELETE", "/api/activities/1", None),
    # 009 phase 3 (T025): Done and Not done, endpoints 49 and 50.
    ("POST", "/api/activities/1/done", None),
    ("POST", "/api/activities/1/not-done", None),
    # 009 phase 4 (T031): My Day, endpoint 51.
    ("GET", "/api/my-day", None),
    # 009 phase 5 (T038): the quiet panel, endpoint 52.
    ("GET", "/api/my-day/quiet-deals", None),
    # 013 phase 1 (T006): the Activities page, endpoint 57.
    ("GET", "/api/activities/recent", None),
    # 008 phase 1 (T015): the visit summary, endpoint 58.
    ("POST", "/api/ai/visit-summary", {"opportunity_id": 1, "language": "en"}),
    # 008 phase 3 (T043): the rough note, endpoint 59.
    ("POST", "/api/ai/rough-note", {"opportunity_id": 1, "note": "hello"}),
    ("GET", "/api/expected-revenue", None),  # 007 phase 2 (T016): endpoint 60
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


def test_deactivated_users_token_is_refused_on_accounts(client, db, make_user, auth_header):
    """A deactivated user's token is refused exactly as in 001 (US6-6, SC-003)."""
    user = make_user()
    headers = auth_header(user)
    assert client.get("/api/accounts", headers=headers).status_code == 200

    user.is_active = False
    db.commit()

    response = client.get("/api/accounts", headers=headers)
    assert response.status_code == 401
    assert response.json() == {
        "error": {
            "code": "session_ended",
            "message": "You have been logged out. Please log in again.",
        }
    }


def _all_routes(routes):
    """Every route of the app, as objects with .path, .methods and .path_regex.

    FastAPI 0.168 keeps an included router as one wrapper entry in app.routes; its routes
    (with the prefix already applied) come from effective_route_contexts(). Older versions
    list the routes themselves. Both forms are handled.
    """
    for route in routes:
        contexts = getattr(route, "effective_route_contexts", None)
        if callable(contexts):
            yield from contexts()
        else:
            yield route


def test_every_api_route_is_listed():
    """Every /api/... route and method except login and health has at least one
    PROTECTED_ENDPOINTS entry with the same method whose path matches the route
    (entries use real ids such as /api/users/1, routes use templates such as
    /api/users/{user_id}) (002 T011, SC-003)."""
    from app.main import app

    checked = 0
    missing = []
    for route in _all_routes(app.routes):
        path = getattr(route, "path", "")
        methods = getattr(route, "methods", None)
        if not path.startswith("/api/") or not methods:
            continue
        for method in sorted(methods - {"HEAD", "OPTIONS"}):
            if (method, path) in PUBLIC_ROUTES:
                continue
            checked += 1
            listed = any(
                entry_method == method and route.path_regex.match(entry_path)
                for entry_method, entry_path, _ in PROTECTED_ENDPOINTS
            )
            if not listed:
                missing.append(f"{method} {path}")

    assert checked > 0, "no /api routes were found; the check would prove nothing"
    assert missing == [], f"endpoints missing from PROTECTED_ENDPOINTS: {missing}"
