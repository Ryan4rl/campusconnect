"""University and campus endpoints."""

from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.common import Page
from app.schemas.membership import JoinRequestCreate, JoinRequestPublic
from app.schemas.university import CampusCreate, CampusPublic, UniversityCreate, UniversityPublic
from app.services import membership as membership_service
from app.services import university as university_service

router = APIRouter(prefix="/universities", tags=["universities"])


@router.get("", response_model=Page[UniversityPublic], summary="List universities")
def list_universities(
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[UniversityPublic]:
    items, total = university_service.list_universities(db, limit=limit, offset=offset)
    return Page(
        items=[UniversityPublic.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "",
    response_model=UniversityPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Register a university (creator becomes admin)",
)
def create_university(
    payload: UniversityCreate, db: DbSession, current_user: CurrentUser
) -> UniversityPublic:
    university = university_service.create_university(
        db, creator=current_user, payload=payload
    )
    return UniversityPublic.model_validate(university)


@router.get("/{slug}", response_model=UniversityPublic, summary="Read a university")
def get_university(slug: str, db: DbSession) -> UniversityPublic:
    return UniversityPublic.model_validate(university_service.get_by_slug(db, slug))


@router.get(
    "/{slug}/campuses", response_model=list[CampusPublic], summary="List campuses"
)
def list_campuses(slug: str, db: DbSession) -> list[CampusPublic]:
    university = university_service.get_by_slug(db, slug)
    return [CampusPublic.model_validate(item) for item in university_service.list_campuses(db, university)]


@router.post(
    "/{slug}/campuses",
    response_model=CampusPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Add a campus (admin only)",
)
def create_campus(
    slug: str, payload: CampusCreate, db: DbSession, current_user: CurrentUser
) -> CampusPublic:
    university = university_service.get_by_slug(db, slug)
    campus = university_service.create_campus(
        db, university=university, admin=current_user, payload=payload
    )
    return CampusPublic.model_validate(campus)


@router.post(
    "/{slug}/join-requests",
    response_model=JoinRequestPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Apply to join a university",
)
def apply_to_join(
    slug: str, payload: JoinRequestCreate, db: DbSession, current_user: CurrentUser
) -> JoinRequestPublic:
    university = university_service.get_by_slug(db, slug)
    request = membership_service.apply(
        db,
        user=current_user,
        university=university,
        student_email=payload.student_email,
        message=payload.message,
    )
    return JoinRequestPublic.model_validate(request)
