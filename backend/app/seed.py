"""One-time setup: create the first administrator (spec FR-007, FR-008).

    uv run python -m app.seed --name "Full Name" --email admin@example.com

The password is asked for twice with getpass, so it never appears on screen, in the
command history or in a file (research.md §10). Results and exit codes as in
contracts/api.md §Setup command.
"""

import argparse
import sys
from getpass import getpass

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import ConfigError, get_settings
from app.database import SessionLocal, get_engine
from app.errors import INVALID_EMAIL_MESSAGE
from app.models.user import ROLE_ADMINISTRATOR, User, normalize_email
from app.security import hash_password, validate_password

ALREADY_DONE_MESSAGE = "Setup was already done: users already exist. Nothing was changed."
PASSWORDS_DIFFER_MESSAGE = "The two passwords do not match. Nothing was changed."
NAME_MESSAGE = "Full name must be 1 to 100 characters."
FULL_NAME_MAX = 100
EMAIL_MAX = 254


def _open_session() -> Session:
    return SessionLocal(bind=get_engine())


def _fail(message: str) -> int:
    print(message, file=sys.stderr)
    return 1


def _is_valid_email(email: str) -> bool:
    if not email or len(email) > EMAIL_MAX:
        return False
    try:
        validate_email(email, check_deliverability=False)
    except EmailNotValidError:
        return False
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.seed",
        description="Create the first administrator. Works only when no users exist.",
    )
    parser.add_argument("--name", required=True, help="the administrator's full name")
    parser.add_argument("--email", required=True, help="the administrator's email address")
    args = parser.parse_args(argv)

    try:
        get_settings()
    except ConfigError as exc:
        return _fail(f"Setup cannot start: {exc}")

    full_name = args.name.strip()
    if not 1 <= len(full_name) <= FULL_NAME_MAX:
        return _fail(NAME_MESSAGE)
    email = normalize_email(args.email)
    if not _is_valid_email(email):
        return _fail(INVALID_EMAIL_MESSAGE)

    with _open_session() as db:
        # Any user at all, active or not, means setup was already done (FR-008).
        if db.scalar(select(func.count()).select_from(User)):
            return _fail(ALREADY_DONE_MESSAGE)

        password = getpass("Password: ")
        confirmation = getpass("Password again: ")
        if password != confirmation:
            return _fail(PASSWORDS_DIFFER_MESSAGE)
        try:
            validate_password(password)
        except ValueError as exc:
            return _fail(str(exc))

        db.add(
            User(
                full_name=full_name,
                email=email,
                password_hash=hash_password(password),
                role=ROLE_ADMINISTRATOR,
                is_active=True,
            )
        )
        db.commit()

    print(f"Administrator created: {email}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
