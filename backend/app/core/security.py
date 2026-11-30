"""Password hashing, JWT access tokens and opaque token helpers."""

import hashlib
import secrets
import uuid
from datetime import timedelta

import jwt
from pwdlib import PasswordHash

from app.core.config import settings
from app.core.time import utcnow

_password_hasher = PasswordHash.recommended()

# Verified against when no user matches, so a failed login costs the same time
# as a real password check (no user enumeration through timing).
_DUMMY_HASH = _password_hasher.hash("campusconnect-dummy-password")


class AccessTokenError(Exception):
    """Raised when an access token cannot be trusted."""


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password, password_hash)
    except Exception:  # malformed hash — treat as a failed login
        return False


def burn_password_check(password: str) -> None:
    """Spend the same work as a real verification against a dummy hash."""
    verify_password(password, _DUMMY_HASH)


def create_access_token(subject: uuid.UUID) -> str:
    now = utcnow()
    payload = {
        "sub": str(subject),
        "type": "access",
        "iss": settings.JWT_ISSUER,
        "iat": now,
        "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> uuid.UUID:
    """Return the token subject, or raise `AccessTokenError`."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            issuer=settings.JWT_ISSUER,
            options={"require": ["exp", "iat", "sub", "iss"]},
        )
    except jwt.PyJWTError as exc:
        raise AccessTokenError("Access token rejected.") from exc

    if payload.get("type") != "access":
        raise AccessTokenError("Unexpected token type.")

    try:
        return uuid.UUID(str(payload["sub"]))
    except (KeyError, ValueError) as exc:
        raise AccessTokenError("Malformed token subject.") from exc


def generate_opaque_token() -> str:
    """Generate a high-entropy token to be handed to the client once."""
    return secrets.token_urlsafe(32)


def hash_opaque_token(token: str) -> str:
    """Store only the digest, so a leaked database cannot mint sessions."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
