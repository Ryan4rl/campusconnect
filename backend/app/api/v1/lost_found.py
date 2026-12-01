"""Lost-and-found item reports, image links, claims and resolution."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, DbSession
from app.models.lost_found import LostItemKind, LostItemStatus
from app.schemas.common import Page
from app.schemas.lost_found import (
    ClaimDecision,
    LostItemClaimCreate,
    LostItemClaimPublic,
    LostItemCreate,
    LostItemImageCreate,
    LostItemImagePublic,
    LostItemPublic,
    LostItemUpdate,
)
from app.services import lost_found as lost_found_service
from app.services import university as university_service

router = APIRouter(prefix="/lost-items", tags=["lost-found"])


@router.get("", response_model=Page[LostItemPublic], summary="List lost and found items")
def list_items(
    db: DbSession,
    university: Annotated[str, Query(min_length=2)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    kind: LostItemKind | None = None,
    item_status: Annotated[LostItemStatus | None, Query(alias="status")] = None,
    category: Annotated[str | None, Query(max_length=100)] = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
) -> Page[LostItemPublic]:
    tenant = university_service.get_by_slug(db, university)
    items, total = lost_found_service.list_items(
        db,
        university=tenant,
        limit=limit,
        offset=offset,
        kind=kind,
        item_status=item_status,
        category=category,
        q=q,
    )
    return Page(
        items=[LostItemPublic.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "",
    response_model=LostItemPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Report a lost or found item",
)
def create_item(
    payload: LostItemCreate,
    db: DbSession,
    current_user: CurrentUser,
    university: Annotated[str, Query(min_length=2)],
) -> LostItemPublic:
    tenant = university_service.get_by_slug(db, university)
    item = lost_found_service.create_item(
        db, reporter=current_user, university=tenant, payload=payload
    )
    return LostItemPublic.model_validate(item)


@router.get(
    "/{item_id}", response_model=LostItemPublic, summary="Read a lost or found item"
)
def get_item(item_id: uuid.UUID, db: DbSession) -> LostItemPublic:
    return LostItemPublic.model_validate(lost_found_service.get_item(db, item_id))


@router.patch(
    "/{item_id}", response_model=LostItemPublic, summary="Edit an item report"
)
def update_item(
    item_id: uuid.UUID,
    payload: LostItemUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> LostItemPublic:
    item = lost_found_service.get_item(db, item_id)
    updated = lost_found_service.update_item(
        db, item=item, actor=current_user, payload=payload
    )
    return LostItemPublic.model_validate(updated)


@router.post(
    "/{item_id}/images",
    response_model=LostItemImagePublic,
    status_code=status.HTTP_201_CREATED,
    summary="Attach an external image link",
)
def add_image(
    item_id: uuid.UUID,
    payload: LostItemImageCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> LostItemImagePublic:
    item = lost_found_service.get_item(db, item_id)
    image = lost_found_service.add_image(
        db, item=item, actor=current_user, payload=payload
    )
    return LostItemImagePublic.model_validate(image)


@router.delete(
    "/{item_id}/images/{image_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove an image link",
)
def delete_image(
    item_id: uuid.UUID,
    image_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
) -> None:
    item = lost_found_service.get_item(db, item_id)
    lost_found_service.delete_image(db, item=item, image_id=image_id, actor=current_user)


@router.get(
    "/{item_id}/claims",
    response_model=list[LostItemClaimPublic],
    summary="List claims (reporter or admin)",
)
def list_claims(
    item_id: uuid.UUID, db: DbSession, current_user: CurrentUser
) -> list[LostItemClaimPublic]:
    item = lost_found_service.get_item(db, item_id)
    return [
        LostItemClaimPublic.model_validate(claim)
        for claim in lost_found_service.list_claims(db, item=item, actor=current_user)
    ]


@router.post(
    "/{item_id}/claims",
    response_model=LostItemClaimPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Claim an item (active member)",
)
def create_claim(
    item_id: uuid.UUID,
    payload: LostItemClaimCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> LostItemClaimPublic:
    item = lost_found_service.get_item(db, item_id)
    claim = lost_found_service.create_claim(
        db, item=item, claimant=current_user, payload=payload
    )
    return LostItemClaimPublic.model_validate(claim)


@router.put(
    "/{item_id}/claims/{claim_id}",
    response_model=LostItemClaimPublic,
    summary="Accept or reject a claim",
)
def decide_claim(
    item_id: uuid.UUID,
    claim_id: uuid.UUID,
    payload: ClaimDecision,
    db: DbSession,
    current_user: CurrentUser,
) -> LostItemClaimPublic:
    item = lost_found_service.get_item(db, item_id)
    claim = lost_found_service.decide_claim(
        db, item=item, claim_id=claim_id, actor=current_user, accept=payload.accept
    )
    return LostItemClaimPublic.model_validate(claim)


@router.post(
    "/{item_id}/resolve",
    response_model=LostItemPublic,
    summary="Resolve an item directly (reporter or admin)",
)
def resolve_item(
    item_id: uuid.UUID, db: DbSession, current_user: CurrentUser
) -> LostItemPublic:
    item = lost_found_service.get_item(db, item_id)
    resolved = lost_found_service.resolve_item(db, item=item, actor=current_user)
    return LostItemPublic.model_validate(resolved)
