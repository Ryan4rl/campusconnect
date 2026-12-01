"""University administrator endpoints."""

import uuid

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.auth import MessageResponse
from app.schemas.membership import JoinRequestPublic
from app.services import membership as membership_service

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post(
    "/universities/{university_id}/join-requests/{request_id}/approve",
    response_model=JoinRequestPublic,
    summary="Approve a join request (university admin only)",
)
def approve_join_request(
    university_id: uuid.UUID,
    request_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
) -> JoinRequestPublic:
    request = membership_service.decide(
        db,
        admin=current_user,
        university_id=university_id,
        request_id=request_id,
        approve=True,
    )
    return JoinRequestPublic.model_validate(request)


@router.post(
    "/universities/{university_id}/join-requests/{request_id}/reject",
    response_model=JoinRequestPublic,
    summary="Reject a join request (university admin only)",
)
def reject_join_request(
    university_id: uuid.UUID,
    request_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
) -> JoinRequestPublic:
    request = membership_service.decide(
        db,
        admin=current_user,
        university_id=university_id,
        request_id=request_id,
        approve=False,
    )
    return JoinRequestPublic.model_validate(request)
