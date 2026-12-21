"""The FastAPI app. Run with: uv run uvicorn app.main:app --reload"""

from fastapi import FastAPI

from app.config import ConfigError, get_settings
from app.errors import register_error_handlers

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

    # Routers are added by the user-story phases, each under API_PREFIX, e.g.
    #   app.include_router(auth.router, prefix=API_PREFIX)

    return app


app = create_app()
