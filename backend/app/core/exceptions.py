"""Domain exceptions and their HTTP mapping.

Services raise these instead of `HTTPException` so business rules stay
independent of the transport layer. `app.main` translates them once.
"""

from typing import ClassVar


class AppError(Exception):
    """Base class for errors that map to a specific HTTP status."""

    status_code: ClassVar[int] = 400
    default_detail: ClassVar[str] = "Request could not be processed."

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.default_detail
        super().__init__(self.detail)

    @property
    def headers(self) -> dict[str, str]:
        return {}


class EmailAlreadyRegistered(AppError):
    status_code = 409
    default_detail = "An account with this email already exists."


class InvalidCredentials(AppError):
    status_code = 401
    default_detail = "Incorrect email or password."


class NotAuthenticated(AppError):
    status_code = 401
    default_detail = "Not authenticated."

    @property
    def headers(self) -> dict[str, str]:
        return {"WWW-Authenticate": "Bearer"}


class InvalidToken(NotAuthenticated):
    default_detail = "Token is invalid or has expired."


class InactiveUser(AppError):
    status_code = 403
    default_detail = "This account is not active."


class InvalidVerificationToken(AppError):
    status_code = 400
    default_detail = "This link is invalid or has expired."


class NotFound(AppError):
    status_code = 404
    default_detail = "Resource not found."


class Conflict(AppError):
    status_code = 409
    default_detail = "This resource already exists."


class Forbidden(AppError):
    status_code = 403
    default_detail = "You do not have permission to perform this action."


class InvalidStudentEmail(AppError):
    status_code = 422
    default_detail = "Student email does not match the university domain."


class InvalidInput(AppError):
    status_code = 422
    default_detail = "The supplied value is not valid."
