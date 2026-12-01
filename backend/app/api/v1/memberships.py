"""Current user's university memberships."""

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.membership import MembershipPublic
from app.services import membership as membership_service

router = APIRouter(prefix="/users/me", tags=["memberships"])


@router.get(
    "/memberships",
    response_model=list[MembershipPublic],
    summary="List my university memberships",
)
def list_my_memberships(db: DbSession, current_user: CurrentUser) -> list[MembershipPublic]:
    memberships = membership_service.list_for_user(db, current_user.id)
    return [MembershipPublic.model_validate(item) for item in memberships]
