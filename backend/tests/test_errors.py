"""The standard error format (spec FR-023, contracts/api.md §Errors)."""

from typing import Annotated

import pytest
from fastapi.testclient import TestClient
from pydantic import AfterValidator, BaseModel

from app import errors
from app.errors import AppError, error_body
from app.main import create_app
from app.security import validate_password

SECRET_DETAIL = "secret internal detail: SELECT password_hash FROM users"


class _Body(BaseModel):
    email: str
    age: int
    password: Annotated[str, AfterValidator(validate_password)]


@pytest.fixture
def error_client():
    """The real app plus a few test-only routes that fail in different ways."""
    app = create_app()

    @app.post("/api/_test/validate")
    def _validate(body: _Body):
        return {"ok": True}

    @app.get("/api/_test/app-error")
    def _app_error():
        raise AppError(409, "email_taken", "This email is already used by another user.")

    @app.get("/api/_test/crash")
    def _crash():
        raise RuntimeError(SECRET_DETAIL)

    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


def test_unknown_api_path_gives_404_in_the_standard_shape(error_client):
    response = error_client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "not_found", "message": "The requested item was not found."}
    }


def test_wrong_method_on_a_known_path_gives_404_in_the_standard_shape(error_client):
    response = error_client.delete("/api/_test/app-error")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_validation_error_has_code_message_and_fields(error_client):
    response = error_client.post(
        "/api/_test/validate", json={"age": "not-a-number", "password": "short7!"}
    )
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["message"] == "Some fields are not valid."
    assert error["fields"]["email"] == "This field is required."
    assert "age" in error["fields"]
    assert error["fields"]["password"] == "Password must be at least 8 characters."


def test_validation_error_never_echoes_the_values_sent(error_client):
    response = error_client.post(
        "/api/_test/validate", json={"email": "a@example.com", "age": 1, "password": "short7!"}
    )
    assert response.status_code == 422
    assert "short7!" not in response.text


def test_password_over_72_bytes_gets_the_byte_message(error_client):
    japanese_25 = "あ" * 25  # 75 bytes in UTF-8
    response = error_client.post(
        "/api/_test/validate", json={"email": "a@example.com", "age": 1, "password": japanese_25}
    )
    assert response.status_code == 422
    assert response.json()["error"]["fields"]["password"] == (
        "Password must be at most 72 bytes (fewer if it has non-English characters)."
    )


def test_app_error_uses_its_status_code_and_message(error_client):
    response = error_client.get("/api/_test/app-error")
    assert response.status_code == 409
    assert response.json() == {
        "error": {"code": "email_taken", "message": "This email is already used by another user."}
    }


def test_unexpected_exception_gives_500_without_technical_details(error_client):
    response = error_client.get("/api/_test/crash")
    assert response.status_code == 500
    assert response.json() == {
        "error": {"code": "internal_error", "message": "Something went wrong, please try again."}
    }
    assert "SELECT" not in response.text
    assert "RuntimeError" not in response.text
    assert "Traceback" not in response.text


# ---------------------------------------------------------------------------
# 004: the optional "matches" part, only when given (T013; specs/004-leads research.md §8)

MATCHES = {
    "records": [
        {"id": 7, "name": "Kobe Steel Works", "city": "Kobe",
         "owner": {"id": 2, "full_name": "Ken Mori"}}
    ],
    "hidden_account": True,
}


@pytest.fixture
def matches_client():
    """The real app plus test-only routes raising AppError with and without matches."""
    app = create_app()

    @app.get("/api/_test/duplicate")
    def _duplicate():
        raise AppError(409, "possible_duplicate", "This Account may already exist:",
                       matches=MATCHES)

    @app.get("/api/_test/duplicate-empty")
    def _duplicate_empty():
        raise AppError(409, "possible_duplicate", "This Lead may already exist:",
                       matches={"records": [], "hidden_account": False})

    @app.get("/api/_test/no-matches")
    def _no_matches():
        raise AppError(409, "lead_converted",
                       "This Lead has been converted and can no longer be changed.")

    @app.get("/api/_test/fields")
    def _fields():
        raise AppError(422, "validation_error", "Some fields are not valid.",
                       {"company": "Company is required."})

    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


def test_matches_reach_the_answer_through_app_error(matches_client):
    response = matches_client.get("/api/_test/duplicate")
    assert response.status_code == 409
    assert response.json() == {
        "error": {
            "code": "possible_duplicate",
            "message": "This Account may already exist:",
            "matches": MATCHES,
        }
    }


def test_empty_matches_given_are_still_shown(matches_client):
    body = matches_client.get("/api/_test/duplicate-empty").json()
    assert body["error"]["matches"] == {"records": [], "hidden_account": False}
    assert "fields" not in body["error"]


def test_no_matches_part_when_not_given(matches_client):
    response = matches_client.get("/api/_test/no-matches")
    assert response.status_code == 409
    assert response.json() == {
        "error": {
            "code": "lead_converted",
            "message": "This Lead has been converted and can no longer be changed.",
        }
    }


def test_fields_without_matches_are_unchanged(matches_client):
    response = matches_client.get("/api/_test/fields")
    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "validation_error",
            "message": "Some fields are not valid.",
            "fields": {"company": "Company is required."},
        }
    }


def test_error_body_adds_matches_only_when_given():
    assert error_body("not_found", "The requested item was not found.") == {
        "error": {"code": "not_found", "message": "The requested item was not found."}
    }
    assert error_body("validation_error", "Some fields are not valid.", {"a": "b"}) == {
        "error": {"code": "validation_error", "message": "Some fields are not valid.",
                  "fields": {"a": "b"}}
    }
    assert error_body("possible_duplicate", "x", matches=MATCHES) == {
        "error": {"code": "possible_duplicate", "message": "x", "matches": MATCHES}
    }


def test_app_error_has_no_matches_by_default():
    assert AppError(403, "forbidden", "You do not have permission to do this.").matches is None


def test_the_nine_004_codes_and_messages():
    """contracts/api.md "Errors": the nine new codes, with their exact messages."""
    assert errors.LEAD_CONVERTED == (
        "lead_converted", "This Lead has been converted and can no longer be changed.")
    assert errors.LEAD_ALREADY_CONVERTED == (
        "lead_already_converted", "This Lead has already been converted.")
    assert errors.LEAD_NOT_A_FIT == (
        "lead_not_a_fit", "This Lead is already Not a fit. Reopen it to change its stage.")
    assert errors.LEAD_REOPENED_BY_SOMEONE_ELSE == (
        "lead_reopened_by_someone_else",
        "This Lead was reopened by someone else. Open it again to edit it.")
    assert errors.LEAD_ALREADY_NOT_A_FIT == (
        "lead_already_not_a_fit", "This Lead is already Not a fit.")
    assert errors.LEAD_ALREADY_OPEN == ("lead_already_open", "This Lead is already open.")
    assert errors.LEAD_REOPEN_BEFORE_CONVERT == (
        "lead_reopen_before_convert", "Reopen this Lead before converting it.")
    assert errors.CONVERT_TRY_AGAIN == (
        "convert_try_again",
        "Someone else changed these records at the same moment. Please try again.")
    assert errors.POSSIBLE_DUPLICATE_CODE == "possible_duplicate"
    assert errors.POSSIBLE_DUPLICATE_ACCOUNT_MESSAGE == "This Account may already exist:"
    assert errors.POSSIBLE_DUPLICATE_CONTACT_MESSAGE == "This Contact may already exist:"
    assert errors.POSSIBLE_DUPLICATE_LEAD_MESSAGE == "This Lead may already exist:"
