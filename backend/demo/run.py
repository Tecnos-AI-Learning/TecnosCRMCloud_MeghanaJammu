"""Command 2: start the app with the demo database (specs/010-demo-data: FR-024 to FR-026; contracts/commands.md,
section 2).

    uv run python -m demo.run

It changes nothing in the database. The order in main() matters: app.main reads the settings when it is imported, so
the demo database must be chosen before. Nothing happens when this file is only imported.
"""

import argparse
import sys

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy.orm import Session

from demo import fill
from demo.target import DEMO_DATABASE, Refused, use_demo_database

HOST = "127.0.0.1"  # only this PC
PORT = 8000  # the same as the normal app, so the frontend does not change


def main(argv: list[str] | None = None) -> int:
    try:
        use_demo_database()  # before anything else reads the settings
        _read_options(argv)
        _check_ready()
    except fill.STOPS as exc:
        return fill.failed(exc)

    import uvicorn

    from app.main import app

    print(
        f"DEMO DATABASE ({DEMO_DATABASE}): invented data. Your normal data is not used. Stop with Ctrl+C.",
        flush=True,
    )
    # When the port is in use, uvicorn writes its own message and ends with its own exit code.
    uvicorn.run(app, host=HOST, port=PORT)
    return 0


def _read_options(argv: list[str] | None) -> None:
    argparse.ArgumentParser(
        prog="python -m demo.run", description=f"Start the app with the demo database {DEMO_DATABASE}."
    ).parse_args(argv)


def _check_ready() -> None:
    """Refused unless the tables have the newest version and there is a user. The version is only compared; the
    session is closed afterwards, because demo.fill may run while the demo app is open (research.md R5)."""
    newest = ScriptDirectory.from_config(Config(str(fill.ALEMBIC_INI))).get_current_head()

    def is_ready(db: Session) -> bool:
        version = MigrationContext.configure(db.connection()).get_current_revision()
        return version == newest and fill.count(db)[0] > 0

    if not fill.ask_database(is_ready):
        raise Refused("The demo database is not ready. Fill it first: uv run python -m demo.fill")


if __name__ == "__main__":
    sys.exit(main())
