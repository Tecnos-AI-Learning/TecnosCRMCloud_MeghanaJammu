"""Which database the demo commands work on: only tecnos_crm_demo on this PC (specs/010-demo-data: FR-002,
FR-003, FR-008, FR-026; research.md R2 to R4). The rule is written once, here, for both commands.

No message contains an address, a password or a key.
"""

import hmac
import os
from dataclasses import dataclass, field
from hashlib import sha256

from sqlalchemy import func, select
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.orm import Session

from app.config import Settings, load_settings

DEMO_DATABASE = "tecnos_crm_demo"

# Different ways to write "this computer".
_THIS_PC = {"localhost", "127.0.0.1", "::1", ""}
# PyMySQL lets other options, such as host or unix_socket, win over the address.
_ALLOWED_OPTIONS = {"charset"}
_KEY_PURPOSE = b"tecnos-crm-demo"


class Refused(Exception):
    """The command must stop. The text is the whole message for the terminal."""


@dataclass(frozen=True)
class DemoValues:
    """Both are secret, so neither is shown when the object is printed."""

    database_url: str = field(repr=False)
    jwt_secret: str = field(repr=False)


def _refused(reason: str) -> Refused:
    return Refused(
        f"Refused: this command works only on the database {DEMO_DATABASE} on this PC. "
        f"{reason} Nothing was changed."
    )


def _parse(address: str) -> URL:
    try:
        return make_url(address)
    except (ArgumentError, ValueError):
        # The error itself contains the address.
        raise _refused("The address is not valid.") from None


def demo_values(settings: Settings) -> DemoValues:
    """The address and the signing key for the demo app, or Refused. Only calculates: it changes nothing and
    opens no connection."""
    normal = _parse(settings.database_url)
    named = [normal]
    if settings.test_database_url.strip():
        named.append(_parse(settings.test_database_url))

    if (normal.host or "").lower() not in _THIS_PC:
        raise _refused("The address names another computer.")
    if not set(normal.query) <= _ALLOWED_OPTIONS:
        raise _refused("The address has options that are not allowed.")
    if any((url.database or "").lower() == DEMO_DATABASE for url in named):
        raise _refused("The settings use this database as the normal or the test database.")

    address = normal.set(database=DEMO_DATABASE)
    return DemoValues(
        # str(address) would write *** in place of the password.
        database_url=address.render_as_string(hide_password=False),
        # Another key than the normal app, so a login of one is not valid in the other.
        jwt_secret=hmac.new(settings.jwt_secret.encode("utf-8"), _KEY_PURPOSE, sha256).hexdigest(),
    )


def use_demo_database() -> None:
    """Choose the demo database for this process. The first call of both commands: the environment wins over
    the settings file, but get_settings and get_engine remember what they read first."""
    values = demo_values(load_settings())
    os.environ["DATABASE_URL"] = values.database_url
    os.environ["JWT_SECRET"] = values.jwt_secret


def check_connection(db: Session) -> None:
    """Refused unless the open connection itself reports exactly the demo database."""
    if db.scalar(select(func.database())) != DEMO_DATABASE:
        raise _refused("The open connection is to another database.")
