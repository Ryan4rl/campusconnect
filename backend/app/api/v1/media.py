"""Media asset metadata (uploads are external URLs until a storage provider lands)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.common import Page
from app.schemas.media import MediaAssetPublic, MediaUploadCreate
from app.services import media as media_service

router = APIRouter(tags=["media"])
uploads_router = APIRouter(prefix="/uploads", tags=["media"])
assets_router = APIRouter(prefix="/media", tags=["media"])
mine_router = APIRouter(prefix="/users/me", tags=["media"])


@uploads_router.post("", response_model=MediaAssetPublic, status_code=status.HTTP_201_CREATED,
                     summary="Register an uploaded asset (external URL)")
def register_upload(payload: MediaUploadCreate, db: DbSession, current_user: CurrentUser) -> MediaAssetPublic:
    return MediaAssetPublic.model_validate(media_service.create_asset(db, owner=current_user, payload=payload))


@assets_router.get("/{asset_id}", response_model=MediaAssetPublic, summary="Read a media asset")
def get_asset(asset_id: uuid.UUID, db: DbSession) -> MediaAssetPublic:
    return MediaAssetPublic.model_validate(media_service.get_asset(db, asset_id))


@assets_router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a media asset")
def delete_asset(asset_id: uuid.UUID, db: DbSession, current_user: CurrentUser) -> None:
    media_service.delete_asset(db, asset=media_service.get_asset(db, asset_id), actor=current_user)


@mine_router.get("/media", response_model=Page[MediaAssetPublic], summary="My media assets")
def my_assets(db: DbSession, current_user: CurrentUser,
              limit: Annotated[int, Query(ge=1, le=100)] = 20,
              offset: Annotated[int, Query(ge=0)] = 0) -> Page[MediaAssetPublic]:
    items, total = media_service.list_my_assets(db, user=current_user, limit=limit, offset=offset)
    return Page(items=[MediaAssetPublic.model_validate(a) for a in items], total=total, limit=limit, offset=offset)
