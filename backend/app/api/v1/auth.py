"""Authentication endpoints: accounts, sessions and recovery."""

from fastapi import APIRouter, Response, status

from app.api.deps import DbSession, EmailSenderDep
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    MessageResponse,
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshRequest,
    RegisterRequest,
    TokenPair,
    VerifyEmailRequest,
)
from app.schemas.user import UserMe
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserMe,
    status_code=status.HTTP_201_CREATED,
    summary="Create an account",
)
def register(payload: RegisterRequest, db: DbSession, sender: EmailSenderDep) -> UserMe:
    """Register and send an email-verification link."""
    user = auth_service.register_user(
        db,
        email=payload.email,
        full_name=payload.full_name,
        password=payload.password,
        sender=sender,
    )
    return UserMe.model_validate(user)


@router.post("/login", response_model=TokenPair, summary="Sign in")
def login(payload: LoginRequest, db: DbSession) -> TokenPair:
    """Exchange email and password for an access/refresh token pair."""
    user = auth_service.authenticate(db, email=payload.email, password=payload.password)
    return auth_service.issue_token_pair(db, user)


@router.post("/refresh", response_model=TokenPair, summary="Rotate refresh token")
def refresh(payload: RefreshRequest, db: DbSession) -> TokenPair:
    """Exchange a refresh token for a new pair; the old token is revoked."""
    return auth_service.rotate_refresh_token(db, payload.refresh_token)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Sign out",
)
def logout(payload: LogoutRequest, db: DbSession) -> Response:
    """Revoke the supplied refresh token."""
    auth_service.revoke_session(db, payload.refresh_token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/verify-email", response_model=MessageResponse, summary="Verify email")
def verify_email(payload: VerifyEmailRequest, db: DbSession) -> MessageResponse:
    """Consume an email-verification token."""
    auth_service.verify_email(db, payload.token)
    return MessageResponse(detail="Email verified.")


@router.post(
    "/password/reset-request",
    response_model=MessageResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Request a password reset",
)
def request_password_reset(
    payload: PasswordResetRequest, db: DbSession, sender: EmailSenderDep
) -> MessageResponse:
    """Always returns 202 to avoid disclosing which emails are registered."""
    auth_service.request_password_reset(db, email=payload.email, sender=sender)
    return MessageResponse(
        detail="If the account exists, a password reset link has been sent."
    )


@router.post("/password/reset", response_model=MessageResponse, summary="Reset password")
def reset_password(payload: PasswordResetConfirm, db: DbSession) -> MessageResponse:
    """Set a new password and end every existing session."""
    auth_service.reset_password(
        db, raw_token=payload.token, new_password=payload.new_password
    )
    return MessageResponse(detail="Password updated. Sign in with the new password.")
