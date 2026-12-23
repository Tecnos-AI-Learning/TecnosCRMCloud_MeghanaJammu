"""Settings read from backend/.env (spec FR-026, research.md §12).

check_settings refuses a missing, short or placeholder JWT_SECRET, and (2026-12-23) the
four number settings below 1.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"

# The value in .env.example. A copy of the example file must not be usable as-is.
PLACEHOLDER_JWT_SECRET = "change-me-to-a-random-secret-of-at-least-32-characters"
MIN_JWT_SECRET_LENGTH = 32

# Settings that must be at least 1 (spec FR-026 note).
POSITIVE_SETTINGS = (
    "JWT_EXPIRE_MINUTES",
    "LOGIN_MAX_FAILURES",
    "LOGIN_WINDOW_MINUTES",
    "LOGIN_BLOCK_MINUTES",
)

_HOW_TO_FIX_SECRET = (
    'Make one with: uv run python -c "import secrets; print(secrets.token_urlsafe(48))" '
    "and set it as JWT_SECRET in backend/.env."
)


class ConfigError(Exception):
    """The settings are missing or unsafe; the app must not start."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = ""
    test_database_url: str = ""
    jwt_secret: str = ""
    jwt_expire_minutes: int = 480
    login_max_failures: int = 5
    login_window_minutes: int = 15
    login_block_minutes: int = 15


def check_settings(settings: Settings) -> None:
    """Raise ConfigError if the settings are not safe to run with.

    The messages never include the secret itself.
    """
    if not settings.database_url.strip():
        raise ConfigError("DATABASE_URL is missing in backend/.env. See backend/.env.example.")

    secret = settings.jwt_secret
    if not secret:
        raise ConfigError(f"JWT_SECRET is missing in backend/.env. {_HOW_TO_FIX_SECRET}")
    if secret == PLACEHOLDER_JWT_SECRET:
        raise ConfigError(
            f"JWT_SECRET in backend/.env is still the example value. {_HOW_TO_FIX_SECRET}"
        )
    if len(secret) < MIN_JWT_SECRET_LENGTH:
        raise ConfigError(
            f"JWT_SECRET in backend/.env is too short: it must be at least "
            f"{MIN_JWT_SECRET_LENGTH} characters. {_HOW_TO_FIX_SECRET}"
        )

    # 2026-12-23, review fix (d), research.md §12: 0 or a negative number would expire every
    # login at once, block after 0 failures, or end every window at once.
    for name in POSITIVE_SETTINGS:
        if getattr(settings, name.lower()) < 1:
            raise ConfigError(f"{name} in backend/.env must be at least 1.")


def load_settings(**overrides) -> Settings:
    """Read the settings (overrides win over .env) and check them."""
    settings = Settings(**overrides)
    check_settings(settings)
    return settings


@lru_cache
def get_settings() -> Settings:
    """The app's settings, read once from backend/.env."""
    return load_settings()
