"""The standard error format (spec FR-023, contracts/api.md §Errors)."""

from typing import Annotated

import pytest
from fastapi.testclient import TestClient
from pydantic import AfterValidator, BaseModel

from app.errors import AppError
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
