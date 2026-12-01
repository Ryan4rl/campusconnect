"""Shared API dependencies."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import InactiveUser, InvalidToken, NotAuthenticated
from app.core.security import AccessTokenError, decode_access_token
from app.models.user import User
from app.services.email import EmailSender, get_email_sender

DbSession = Annotated[Session, Depends(get_db)]
EmailSenderDep = Annotated[EmailSender, Depends(get_email_sender)]

bearer_scheme = HTTPBearer(
    auto_error=False,
    description="Access token returned by `POST /api/v1/auth/login`.",
)


def get_current_user(
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> User:
    """Resolve the authenticated user or raise a 401."""
    if credentials is None:
        raise NotAuthenticated

    try:
        user_id = decode_access_token(credentials.credentials)
    except AccessTokenError as exc:
        raise InvalidToken from exc

    user = db.get(User, user_id)
    if user is None:
        raise InvalidToken("Account no longer exists.")
    if not user.is_active:
        raise InactiveUser

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_optional_current_user(
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> User | None:
    """Resolve a viewer for public reads; invalid credentials mean anonymous."""
    if credentials is None:
        return None
    try:
        user_id = decode_access_token(credentials.credentials)
    except AccessTokenError:
        return None
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        return None
    return user


OptionalUser = Annotated[User | None, Depends(get_optional_current_user)]

__all__ = [
    "CurrentUser",
    "DbSession",
    "EmailSenderDep",
    "OptionalUser",
    "bearer_scheme",
    "get_current_user",
    "get_db",
    "get_optional_current_user",
]
