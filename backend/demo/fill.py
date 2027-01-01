"""Command 1: fill the demo database (specs/010-demo-data: FR-001 to FR-008; contracts/commands.md, section 1).

    uv run python -m demo.fill
    uv run python -m demo.fill --users-only

It works only on tecnos_crm_demo on this PC (target.py). No message contains a password or an address, and an
error of the database is never printed as it is, because it can name the user and the computer.
"""

import argparse
import sys
from collections.abc import Callable
from datetime import datetime
from getpass import getpass
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app import clock
from app.config import ConfigError
from app.database import SessionLocal, get_engine
from app.models import Account, Activity, Contact, Lead, Opportunity, User
from app.security import hash_password, validate_password
from demo import build, records
from demo.target import DEMO_DATABASE, Refused, check_connection, use_demo_database

ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"
RECORDS = (Account, Contact, Opportunity, Lead, Activity)


class _Stop(Exception):
    """The command ends with exit code 1. The text is the whole message."""


# What ends a command with a short message, see failed().
STOPS = (ConfigError, Refused, _Stop, KeyboardInterrupt, EOFError)


def replace_all(
    db: Session, now: datetime, password_hash: str, users_only: bool = False
) -> dict[str, int]:
    """Remove everything and add the demo data, in one transaction: both, or neither and the same error again.

    It does NOT check which database it is. Call check_connection with the same session directly before it."""
    try:
        build.remove_all(db)
        made = build.add_all(db, now, password_hash, users_only)
        db.commit()
    except BaseException:
        db.rollback()
        raise
    return made


def main(argv: list[str] | None = None) -> int:
    try:
        use_demo_database()  # before anything else reads the settings
        users_only = _read_options(argv)
        _fill(users_only)
    except STOPS as exc:
        return failed(exc)
    return 0


def failed(exc: BaseException) -> int:
    """Show the message for one of STOPS and give the exit code. Also for demo.run."""
    if isinstance(exc, ConfigError):
        message = f"The demo command cannot start: {exc}"
    elif isinstance(exc, (Refused, _Stop)):
        message = str(exc)
    else:
        message = "Stopped. The old data is still there."
    print(message, file=sys.stderr)
    return 1


def _read_options(argv: list[str] | None) -> bool:
    parser = argparse.ArgumentParser(
        prog="python -m demo.fill",
        description=f"Fill the demo database {DEMO_DATABASE}. All data in it is replaced.",
    )
    parser.add_argument(
        "--users-only", action="store_true", help="create only the eight users, without records"
    )
    return parser.parse_args(argv).users_only


def _fill(users_only: bool) -> None:
    users, others = ask_database(count)
    if users or others:
        answer = input(
            f"The demo database has {users} users and {others} records. All of them will be removed. "
            "Type yes to continue: "
        )
        if answer != "yes":
            raise _Stop("Not confirmed. Nothing was changed.")
    password_hash = hash_password(_ask_password())
    _bring_tables_up_to_date()
    now, made = _save(password_hash, users_only)
    _show(now, made)


def _open_session() -> Session:
    return SessionLocal(bind=get_engine())


def ask_database[T](question: Callable[[Session], T]) -> T:
    """Check the connection, then ask. The session is closed afterwards: while it is open it can hold a lock on
    the tables, and the migrations would wait for it (research.md R5). Also for demo.run."""
    try:
        with _open_session() as db:
            check_connection(db)
            return question(db)
    except Refused:
        raise
    except Exception as exc:
        raise _Stop(
            f"The database could not be reached{_mysql_number(exc)}. Is the MySQL server running? "
            "Nothing was changed."
        ) from None


def count(db: Session) -> tuple[int, int]:
    """Users and records. A table that does not exist yet counts as 0."""
    tables = set(inspect(db.connection()).get_table_names())
    users, *others = (
        db.scalar(select(func.count()).select_from(model)) if model.__tablename__ in tables else 0
        for model in (User, *RECORDS)
    )
    return users, sum(others)


def _ask_password() -> str:
    password = getpass("Password for all demo users: ")
    if password != getpass("Password again: "):
        raise _Stop("The two passwords do not match. Nothing was changed.")
    try:
        return validate_password(password)
    except ValueError as exc:
        raise _Stop(str(exc)) from None


def _migrate() -> None:
    command.upgrade(Config(str(ALEMBIC_INI)), "head")


def _bring_tables_up_to_date() -> None:
    try:
        _migrate()
    except (Exception, SystemExit) as exc:  # alembic/env.py ends with SystemExit
        raise _Stop(
            f"The tables could not be brought up to date{_mysql_number(exc)}. The data was not changed."
        ) from None


def _save(password_hash: str, users_only: bool) -> tuple[datetime, dict[str, int]]:
    """A new session and one transaction: the check of the name, then at once everything else."""
    now = clock.utcnow()  # the one time of this run (research.md R7)
    try:
        with _open_session() as db:
            check_connection(db)
            return now, replace_all(db, now, password_hash, users_only)
    except Refused:
        raise
    except Exception as exc:
        raise _Stop(
            f"The demo data could not be saved{_mysql_number(exc)}. The old data is still there. "
            "Please run the command again."
        ) from None


def _mysql_number(exc: BaseException) -> str:
    """ " (MySQL error 2003)", or nothing when it is no error of MySQL. Never its text."""
    args = getattr(exc.orig, "args", ()) if isinstance(exc, DBAPIError) else ()
    return f" (MySQL error {args[0]})" if args and isinstance(args[0], int) else ""


def _show(now: datetime, made: dict[str, int]) -> None:
    today = (now + clock.JST_OFFSET).date()
    print(f"Demo database filled ({DEMO_DATABASE}), today is {today.isoformat()}.")
    for kind, number in made.items():
        print(f"  {kind.capitalize():<14}{number:>3}")
    for user in records.USERS:
        print(f"  {f'{user.name.lower()}@example.com':<19}{user.role}")
    print("Start the demo app with: uv run python -m demo.run")
    print("Everybody must log in again.")


if __name__ == "__main__":
    sys.exit(main())
