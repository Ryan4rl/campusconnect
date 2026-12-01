"""Media asset registry: register external uploads, read, delete."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import Forbidden, NotFound
from app.models.media import MediaAsset
from app.models.user import User
from app.schemas.media import MediaUploadCreate
from app.services.membership import get_active_membership
from app.models.membership import MembershipRole


def create_asset(db: Session, *, owner: User, payload: MediaUploadCreate) -> MediaAsset:
    if payload.university_id is not None:
        membership = get_active_membership(db, owner.id, payload.university_id)
        if membership is None:
            raise Forbidden("You must be an active member of this university.")
    asset = MediaAsset(owner_id=owner.id, **payload.model_dump())
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset


def get_asset(db: Session, asset_id: uuid.UUID) -> MediaAsset:
    asset = db.get(MediaAsset, asset_id)
    if asset is None:
        raise NotFound("Media asset not found.")
    return asset


def delete_asset(db: Session, *, asset: MediaAsset, actor: User) -> None:
    allowed = asset.owner_id == actor.id
    if not allowed and asset.university_id is not None:
        membership = get_active_membership(db, actor.id, asset.university_id)
        allowed = membership is not None and membership.role == MembershipRole.UNIVERSITY_ADMIN
    if not allowed:
        raise Forbidden("Only the owner or a university admin may delete this asset.")
    from app.services.moderation import _audit

    _audit(db, actor=actor, university_id=asset.university_id,
           action="media.delete", target_type="media_asset", target_id=asset.id)
    db.delete(asset)
    db.commit()


def list_my_assets(db: Session, *, user: User, limit: int, offset: int) -> tuple[list[MediaAsset], int]:
    query = select(MediaAsset).where(MediaAsset.owner_id == user.id)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = list(db.scalars(query.order_by(MediaAsset.created_at.desc()).limit(limit).offset(offset)))
    return items, int(total)
