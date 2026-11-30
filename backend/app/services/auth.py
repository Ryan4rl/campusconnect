"""Authentication business rules: accounts, sessions and account recovery."""

import uuid
from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import (
    EmailAlreadyRegistered,
    InactiveUser,
    InvalidCredentials,
    InvalidToken,
    InvalidVerificationToken,
)
from app.core.security import (
    burn_password_check,
    create_access_token,
    generate_opaque_token,
    hash_opaque_token,
    hash_password,
    verify_password,
)
from app.core.time import as_utc, utcnow
from app.models.auth_token import RefreshToken, VerificationPurpose, VerificationToken
from app.models.user import User
from app.schemas.auth import TokenPair
from app.services.email import EmailMessage, EmailSender

# --------------------------------------------------------------------------
# Accounts
# --------------------------------------------------------------------------


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == normalize_email(email)))


def register_user(
    db: Session,
    *,
    email: str,
    full_name: str,
    password: str,
    sender: EmailSender,
) -> User:
    """Create an account and send the verification link."""
    if get_user_by_email(db, email) is not None:
        raise EmailAlreadyRegistered

    user = User(
        email=normalize_email(email),
        full_name=full_name.strip(),
        password_hash=hash_password(password),
    )
    db.add(user)
    db.flush()

    token = _issue_verification_token(
        db,
        user,
        purpose=VerificationPurpose.EMAIL_VERIFICATION,
        lifetime=timedelta(hours=settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS),
    )
    sender.send(
        EmailMessage(
            to=user.email,
            subject="Verify your CampusConnect email",
            text=(
                f"Hi {user.full_name},\n\n"
                "Confirm your email address to finish setting up your account:\n"
                f"{settings.FRONTEND_BASE_URL}/verify-email?token={token}\n\n"
                f"This link expires in "
                f"{settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS} hours.\n"
                "If you did not create this account, ignore this message."
            ),
        )
    )
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, *, email: str, password: str) -> User:
    user = get_user_by_email(db, email)
    if user is None:
        burn_password_check(password)
        raise InvalidCredentials

    if not verify_password(password, user.password_hash):
        raise InvalidCredentials

    if not user.is_active:
        raise InactiveUser

    return user


def update_display_name(db: Session, *, user: User, full_name: str) -> User:
    user.full_name = full_name
    db.commit()
    db.refresh(user)
    return user


# --------------------------------------------------------------------------
# Sessions (access + rotating refresh tokens)
# --------------------------------------------------------------------------


def issue_token_pair(db: Session, user: User) -> TokenPair:
    pair = _create_token_pair(db, user)
    db.commit()
    return pair


def rotate_refresh_token(db: Session, raw_token: str) -> TokenPair:
    """Exchange a refresh token for a new pair, invalidating the old one."""
    record = _get_refresh_record(db, raw_token)
    if record is None:
        raise InvalidToken("Refresh token is invalid or expired.")

    if record.revoked_at is not None:
        # A already-used token came back: assume theft and end every session
        # this account has.
        _revoke_all_sessions(db, record.user_id)
        db.commit()
        raise InvalidToken("Refresh token has already been used.")

    if as_utc(record.expires_at) <= utcnow():
        raise InvalidToken("Refresh token is invalid or expired.")

    user = db.get(User, record.user_id)
    if user is None or not user.is_active:
        raise InvalidToken("Refresh token is invalid or expired.")

    record.revoked_at = utcnow()
    pair = _create_token_pair(db, user)
    db.commit()
    return pair


def revoke_session(db: Session, raw_token: str) -> None:
    """Revoke a refresh token. Idempotent: unknown tokens are ignored."""
    record = _get_refresh_record(db, raw_token)
    if record is not None and record.revoked_at is None:
        record.revoked_at = utcnow()
        db.commit()


def _create_token_pair(db: Session, user: User) -> TokenPair:
    raw_token = generate_opaque_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_opaque_token(raw_token),
            expires_at=utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
    )
    db.flush()
    return TokenPair(
        access_token=create_access_token(user.id),
        refresh_token=raw_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


def _get_refresh_record(db: Session, raw_token: str) -> RefreshToken | None:
    return db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_opaque_token(raw_token))
    )


def _revoke_all_sessions(db: Session, user_id: uuid.UUID) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )


# --------------------------------------------------------------------------
# Email verification and password reset
# --------------------------------------------------------------------------


def verify_email(db: Session, raw_token: str) -> User:
    token = _consume_verification_token(db, raw_token, VerificationPurpose.EMAIL_VERIFICATION)
    user = db.get(User, token.user_id)
    if user is None:
        raise InvalidVerificationToken

    user.is_email_verified = True
    token.used_at = utcnow()
    db.commit()
    db.refresh(user)
    return user


def request_password_reset(db: Session, *, email: str, sender: EmailSender) -> None:
    """Send a reset link if the account exists.

    Callers always return the same response, so the endpoint cannot be used to
    discover which emails are registered.
    """
    user = get_user_by_email(db, email)
    if user is None or not user.is_active:
        return

    _invalidate_pending_tokens(db, user.id, VerificationPurpose.PASSWORD_RESET)
    token = _issue_verification_token(
        db,
        user,
        purpose=VerificationPurpose.PASSWORD_RESET,
        lifetime=timedelta(hours=settings.PASSWORD_RESET_TOKEN_EXPIRE_HOURS),
    )
    sender.send(
        EmailMessage(
            to=user.email,
            subject="Reset your CampusConnect password",
            text=(
                f"Hi {user.full_name},\n\n"
                "Use this link to choose a new password:\n"
                f"{settings.FRONTEND_BASE_URL}/reset-password?token={token}\n\n"
                f"This link expires in "
                f"{settings.PASSWORD_RESET_TOKEN_EXPIRE_HOURS} hours. "
                "If you did not request it, ignore this message."
            ),
        )
    )
    db.commit()


def reset_password(db: Session, *, raw_token: str, new_password: str) -> User:
    token = _consume_verification_token(db, raw_token, VerificationPurpose.PASSWORD_RESET)
    user = db.get(User, token.user_id)
    if user is None:
        raise InvalidVerificationToken

    user.password_hash = hash_password(new_password)
    token.used_at = utcnow()
    # A password change invalidates every existing session and any other
    # outstanding reset link.
    _revoke_all_sessions(db, user.id)
    _invalidate_pending_tokens(db, user.id, VerificationPurpose.PASSWORD_RESET)
    db.commit()
    db.refresh(user)
    return user


def _issue_verification_token(
    db: Session,
    user: User,
    *,
    purpose: VerificationPurpose,
    lifetime: timedelta,
) -> str:
    raw_token = generate_opaque_token()
    db.add(
        VerificationToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=hash_opaque_token(raw_token),
            expires_at=utcnow() + lifetime,
        )
    )
    db.flush()
    return raw_token


def _consume_verification_token(
    db: Session, raw_token: str, purpose: VerificationPurpose
) -> VerificationToken:
    token = db.scalar(
        select(VerificationToken).where(
            VerificationToken.token_hash == hash_opaque_token(raw_token),
            VerificationToken.purpose == purpose,
        )
    )
    if token is None or token.used_at is not None or as_utc(token.expires_at) <= utcnow():
        raise InvalidVerificationToken
    return token


def _invalidate_pending_tokens(
    db: Session, user_id: uuid.UUID, purpose: VerificationPurpose
) -> None:
    db.execute(
        update(VerificationToken)
        .where(
            VerificationToken.user_id == user_id,
            VerificationToken.purpose == purpose,
            VerificationToken.used_at.is_(None),
        )
        .values(used_at=utcnow())
    )
