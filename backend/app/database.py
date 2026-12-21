"""Database engine, sessions and the get_db dependency."""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings

# Sessions are bound to the engine when they are opened (SessionLocal(bind=get_engine())),
# so importing this module never connects to the database or reads settings.
SessionLocal = sessionmaker(autoflush=False)


@lru_cache
def get_engine() -> Engine:
    """The engine for DATABASE_URL, created on first use."""
    return create_engine(
        get_settings().database_url,
        pool_pre_ping=True,
        # Keep query values (such as password hashes) out of error messages and logs (FR-015).
        hide_parameters=True,
    )


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one session per request, always closed."""
    db = SessionLocal(bind=get_engine())
    try:
        yield db
    finally:
        db.close()
