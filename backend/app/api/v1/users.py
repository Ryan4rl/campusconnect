"""User profile endpoints."""

import uuid

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import NotFound
from app.models.user import User
from app.schemas.user import UserMe, UserPublic, UserUpdate
from app.services import auth as auth_service

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserMe, summary="Read own profile")
def read_current_user(current_user: CurrentUser) -> User:
    return current_user


@router.patch("/me", response_model=UserMe, summary="Update own profile")
def update_current_user(
    payload: UserUpdate, db: DbSession, current_user: CurrentUser
) -> User:
    if payload.full_name is not None:
        current_user = auth_service.update_display_name(
            db, user=current_user, full_name=payload.full_name
        )
    return current_user


@router.get("/{user_id}", response_model=UserPublic, summary="Read a public profile")
def read_user(user_id: uuid.UUID, db: DbSession) -> User:
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise NotFound("User not found.")
    return user
