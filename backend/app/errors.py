"""The one standard error format (spec FR-023, contracts/api.md §Errors).

Every error response has the shape
    {"error": {"code": "...", "message": "...", "fields": {...}}}
where "fields" is present only for validation_error. Responses never contain technical
details or the values that were sent (so a password can never be echoed back).

004 adds one optional part, "matches", used only by 409 possible_duplicate
(specs/004-leads/contracts/api.md "Errors", research.md §8):
    {"error": {"code": "possible_duplicate", "message": "...", "matches": {...}}}
It goes from AppError(..., matches=...) through the AppError handler, error_response and
error_body, and appears only when it is given. Every other error body is unchanged.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("app.errors")

# Codes and messages exactly as in contracts/api.md §Errors.
INVALID_CREDENTIALS = ("invalid_credentials", "Email or password is incorrect.")
NOT_AUTHENTICATED = ("not_authenticated", "Please log in.")
SESSION_EXPIRED = ("session_expired", "Your session has expired. Please log in again.")
SESSION_ENDED = ("session_ended", "You have been logged out. Please log in again.")
FORBIDDEN = ("forbidden", "You do not have permission to do this.")
NOT_FOUND = ("not_found", "The requested item was not found.")
EMAIL_TAKEN = ("email_taken", "This email is already used by another user.")
CANNOT_REMOVE_OWN_ACCESS = ("cannot_remove_own_access", "Administrators cannot remove their own access.")
LAST_ADMIN = ("last_admin", "At least one active administrator must remain.")
# 005 FR-008: deactivate a Sales Manager who has Sales Reps, or give them another role; 409.
MANAGER_HAS_TEAM = (
    "manager_has_team",
    "This Sales Manager still has a team. Give the team another manager first.",
)
VALIDATION_ERROR = ("validation_error", "Some fields are not valid.")
LOGIN_BLOCKED_CODE = "login_blocked"  # message is built from LOGIN_BLOCK_MINUTES (T028)
# 2026-12-23, review fix (b): My Password blocked; message built from LOGIN_BLOCK_MINUTES too.
PASSWORD_CHANGE_BLOCKED_CODE = "password_change_blocked"
INTERNAL_ERROR = ("internal_error", "Something went wrong, please try again.")

# 003: Opportunity state refusals and the Account delete rule, all 409 without "fields"
# (specs/003-opportunities/contracts/api.md "Errors"; FR-015 to FR-019).
ALREADY_CLOSED = (
    "already_closed",
    "This Opportunity is already closed. Reopen it to change its stage.",
)
REOPENED_BY_SOMEONE_ELSE = (
    "reopened_by_someone_else",
    "This Opportunity was reopened by someone else. Open it again to edit it.",
)
ALREADY_WON = ("already_won", "This Opportunity is already Won.")
ALREADY_LOST = ("already_lost", "This Opportunity is already Lost.")
ALREADY_OPEN = ("already_open", "This Opportunity is already open.")
REOPEN_BEFORE_WON = ("reopen_before_won", "Reopen this Opportunity before marking it as Won.")
REOPEN_BEFORE_LOST = ("reopen_before_lost", "Reopen this Opportunity before marking it as Lost.")
AMOUNT_REQUIRED_FOR_WON = (
    "amount_required_for_won",
    "Enter an amount before marking this Opportunity as Won.",
)
ACCOUNT_HAS_OPPORTUNITIES = (
    "account_has_opportunities",
    "This Account has Opportunities. Delete them or move them to another Account first.",
)

# 004: Lead state refusals, the Convert safety net and the duplicate warning, all 409 without
# "fields" (specs/004-leads/contracts/api.md "Errors"; FR-018, FR-019, FR-026).
LEAD_CONVERTED = (
    "lead_converted",
    "This Lead has been converted and can no longer be changed.",
)
LEAD_ALREADY_CONVERTED = ("lead_already_converted", "This Lead has already been converted.")
LEAD_NOT_A_FIT = (
    "lead_not_a_fit",
    "This Lead is already Not a fit. Reopen it to change its stage.",
)
LEAD_REOPENED_BY_SOMEONE_ELSE = (
    "lead_reopened_by_someone_else",
    "This Lead was reopened by someone else. Open it again to edit it.",
)
LEAD_ALREADY_NOT_A_FIT = ("lead_already_not_a_fit", "This Lead is already Not a fit.")
LEAD_ALREADY_OPEN = ("lead_already_open", "This Lead is already open.")
LEAD_REOPEN_BEFORE_CONVERT = (
    "lead_reopen_before_convert",
    "Reopen this Lead before converting it.",
)
CONVERT_TRY_AGAIN = (
    "convert_try_again",
    "Someone else changed these records at the same moment. Please try again.",
)
# 009: a deadlock or lock wait timeout outside Convert (app/db_errors.py), 409 without "fields"
# (specs/009-activities/contracts/api.md "Errors"; FR-040). 005 FR-049: also for user changes.
TRY_AGAIN = (
    "try_again",
    "Someone else changed these records at the same moment. Please try again.",
)
# 009: Done or Not done on an Activity without a next action (FR-016), 409 without "fields".
ACTIVITY_NO_NEXT_ACTION = ("activity_no_next_action", "This Activity has no next action.")
# 008: 503 for every failure of the AI, also without a key, and 429 for the 21st call within 60
# minutes (specs/008-ai-assistant/research.md §10). A status of the AI is never passed on: its 401
# would end the login in the browser.
AI_FAILED = ("ai_failed", "The AI could not answer. Please try again.")
AI_LIMIT_REACHED = (
    "ai_limit_reached",
    "You can use the AI 20 times per hour. Please try again later.",
)
# possible_duplicate has one message per kind of record, and the only "matches" part.
POSSIBLE_DUPLICATE_CODE = "possible_duplicate"
POSSIBLE_DUPLICATE_ACCOUNT_MESSAGE = "This Account may already exist:"
POSSIBLE_DUPLICATE_CONTACT_MESSAGE = "This Contact may already exist:"
POSSIBLE_DUPLICATE_LEAD_MESSAGE = "This Lead may already exist:"

FIELD_REQUIRED_MESSAGE = "This field is required."
INVALID_EMAIL_MESSAGE = "Enter a valid email address."
CURRENT_PASSWORD_INCORRECT_MESSAGE = "Current password is incorrect."


class AppError(Exception):
    """An error the app raises on purpose; turned into the standard error JSON."""

    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        fields: dict[str, str] | None = None,
        matches: dict | None = None,
    ):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.fields = fields
        # 004: only for 409 possible_duplicate (research.md §8); None everywhere else.
        self.matches = matches


def error_body(
    code: str,
    message: str,
    fields: dict[str, str] | None = None,
    matches: dict | None = None,
) -> dict:
    error: dict = {"code": code, "message": message}
    if fields is not None:
        error["fields"] = fields
    if matches is not None:
        error["matches"] = matches
    return {"error": error}


def error_response(
    status: int,
    code: str,
    message: str,
    fields: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
    matches: dict | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status, content=error_body(code, message, fields, matches), headers=headers
    )


# ---------------------------------------------------------------------------
# Handlers


async def _app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return error_response(exc.status, exc.code, exc.message, exc.fields, matches=exc.matches)


# HTTP errors raised by FastAPI/Starlette themselves (e.g. an unknown path), mapped to our codes.
_HTTP_STATUS_TO_ERROR = {
    401: (401, *NOT_AUTHENTICATED),
    403: (403, *FORBIDDEN),
    404: (404, *NOT_FOUND),
    # A known path with a method it does not have (e.g. DELETE /api/users/1) is
    # reported as "not found": that endpoint does not exist.
    405: (404, *NOT_FOUND),
}


async def _http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    mapped = _HTTP_STATUS_TO_ERROR.get(exc.status_code)
    if mapped is not None:
        status, code, message = mapped
    elif exc.status_code < 500:
        status, (code, message) = exc.status_code, VALIDATION_ERROR
    else:
        status, (code, message) = 500, INTERNAL_ERROR
    headers = getattr(exc, "headers", None) if status == exc.status_code else None
    return error_response(status, code, message, headers=headers)


_LOCATION_PARTS = {"body", "query", "path", "header", "cookie"}


def _field_name(loc: tuple) -> str:
    parts = [str(p) for p in loc if isinstance(p, str) and p not in _LOCATION_PARTS]
    return ".".join(parts) if parts else "body"


def _field_message(err: dict) -> str:
    """A user-facing message for one validation problem. Never includes the input value."""
    err_type = err.get("type", "")
    if err_type == "missing":
        return FIELD_REQUIRED_MESSAGE
    if err_type == "value_error":
        ctx_error = (err.get("ctx") or {}).get("error")
        if ctx_error is not None:
            # A ValueError raised by our own validators: its text is our message.
            return str(ctx_error)
        if "email address" in err.get("msg", ""):
            return INVALID_EMAIL_MESSAGE
    return err.get("msg") or VALIDATION_ERROR[1]


async def _validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    fields: dict[str, str] = {}
    for err in exc.errors():
        name = _field_name(tuple(err.get("loc", ())))
        fields.setdefault(name, _field_message(err))
    return error_response(422, *VALIDATION_ERROR, fields=fields)


async def _unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
    # The traceback goes to the server log only; the response has no details.
    logger.exception("Unexpected error on %s %s", request.method, request.url.path)
    return error_response(500, *INTERNAL_ERROR)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error_handler)
    app.add_exception_handler(StarletteHTTPException, _http_error_handler)
    app.add_exception_handler(RequestValidationError, _validation_error_handler)
    app.add_exception_handler(Exception, _unexpected_error_handler)
