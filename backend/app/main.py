"""The FastAPI app. Run with: uv run uvicorn app.main:app --reload"""

from fastapi import FastAPI

from app.config import ConfigError, get_settings
from app.errors import register_error_handlers
from app.routers import (
    accounts,
    activities,
    ai,
    auth,
    choices,
    contacts,
    expected_revenue,
    health,
    leads,
    me,
    my_day,
    opportunities,
    users,
)

API_PREFIX = "/api"


def create_app() -> FastAPI:
    # Load and check the settings first: refuse to start with a missing, short or
    # placeholder JWT_SECRET (spec FR-026).
    try:
        get_settings()
    except ConfigError as exc:
        raise SystemExit(f"Tecnos CRM Cloud cannot start: {exc}") from None

    app = FastAPI(
        title="Tecnos CRM Cloud API",
        # No public API docs: every endpoint except login and health needs a login.
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    register_error_handlers(app)

    # Routers, each under API_PREFIX. Later phases add theirs here.
    app.include_router(auth.router, prefix=API_PREFIX)
    app.include_router(me.router, prefix=API_PREFIX)
    app.include_router(health.router, prefix=API_PREFIX)
    app.include_router(users.router, prefix=API_PREFIX)
    # 002: drop-down lists (endpoints 20-22).
    app.include_router(choices.router, prefix=API_PREFIX)
    # 002: Accounts (endpoints 10-13).
    app.include_router(accounts.router, prefix=API_PREFIX)
    # 002: Contacts (endpoints 15-18).
    app.include_router(contacts.router, prefix=API_PREFIX)
    # 003: Opportunities (endpoints 23, 24, 26-28; the board and stage actions come later).
    app.include_router(opportunities.router, prefix=API_PREFIX)
    # 004: Leads (endpoints 35-39; Not a fit, Reopen and Convert come later).
    app.include_router(leads.router, prefix=API_PREFIX)
    # 009: Activities (endpoints 46-50; editing an Activity is not built, E1).
    app.include_router(activities.router, prefix=API_PREFIX)
    # 009: My Day and the quiet panel (endpoints 51, 52).
    app.include_router(my_day.router, prefix=API_PREFIX)
    # 008: the AI assistant (endpoints 58, 59).
    app.include_router(ai.router, prefix=API_PREFIX)
    # 007: the expected revenue (endpoint 60).
    app.include_router(expected_revenue.router, prefix=API_PREFIX)

    return app


app = create_app()
