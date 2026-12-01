"""Lost-and-found business rules: reports, image links, claims and resolution."""

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import Conflict, Forbidden, InvalidInput, NotFound
from app.core.time import utcnow
from app.models.lost_found import (
    ClaimStatus,
    LostItem,
    LostItemClaim,
    LostItemImage,
    LostItemStatus,
)
from app.models.membership import MembershipRole
from app.models.university import University
from app.models.user import User
from app.schemas.lost_found import (
    LostItemClaimCreate,
    LostItemCreate,
    LostItemImageCreate,
    LostItemUpdate,
)
from app.services.membership import get_active_membership, require_active_member

MAX_IMAGES = 5


def _can_manage(db: Session, item: LostItem, user: User) -> bool:
    membership = get_active_membership(db, user.id, item.university_id)
    if membership is None:
        return False
    return item.reporter_id == user.id or membership.role == MembershipRole.UNIVERSITY_ADMIN


def _require_manager(db: Session, item: LostItem, user: User) -> None:
    if not _can_manage(db, item, user):
        raise Forbidden("Only the reporter or a university admin may manage this item.")


def list_items(
    db: Session,
    *,
    university: University,
    limit: int,
    offset: int,
    kind: object | None = None,
    item_status: object | None = None,
    category: str | None = None,
    q: str | None = None,
) -> tuple[list[LostItem], int]:
    query = select(LostItem).where(LostItem.university_id == university.id)
    if kind is not None:
        query = query.where(LostItem.kind == kind)
    if item_status is not None:
        query = query.where(LostItem.status == item_status)
    if category:
        query = query.where(LostItem.category.ilike(category))
    if q:
        pattern = f"%{q}%"
        query = query.where(
            or_(
                LostItem.title.ilike(pattern),
                LostItem.description.ilike(pattern),
                LostItem.location.ilike(pattern),
            )
        )

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = list(
        db.scalars(
            query.order_by(LostItem.created_at.desc()).limit(limit).offset(offset)
        ).unique()
    )
    return items, int(total)


def create_item(
    db: Session, *, reporter: User, university: University, payload: LostItemCreate
) -> LostItem:
    require_active_member(db, reporter, university.id)
    item = LostItem(
        university_id=university.id,
        reporter_id=reporter.id,
        kind=payload.kind,
        status=LostItemStatus.OPEN,
        title=payload.title,
        description=payload.description,
        category=payload.category,
        location=payload.location,
        occurred_at=payload.occurred_at,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def get_item(db: Session, item_id: uuid.UUID) -> LostItem:
    item = db.get(LostItem, item_id)
    if item is None:
        raise NotFound("Lost item not found.")
    return item


def update_item(
    db: Session, *, item: LostItem, actor: User, payload: LostItemUpdate
) -> LostItem:
    _require_manager(db, item, actor)
    changes = payload.model_dump(exclude_unset=True)
    status = changes.get("status")
    if status == LostItemStatus.RESOLVED:
        raise InvalidInput("Resolve an item through its accepted claim.")
    if status == LostItemStatus.CLOSED and item.status == LostItemStatus.RESOLVED:
        raise Conflict("A resolved item cannot be closed; reopen it first.")

    for field, value in changes.items():
        setattr(item, field, value)
    if status == LostItemStatus.OPEN:
        item.resolved_at = None
        # Reopening reverts any accepted claim so a second winner cannot emerge.
        for claim in item.claims:
            if claim.status == ClaimStatus.ACCEPTED:
                claim.status = ClaimStatus.REJECTED
    if status == LostItemStatus.CLOSED:
        # Closing rejects pending claims instead of stranding them.
        for claim in item.claims:
            if claim.status == ClaimStatus.PENDING:
                claim.status = ClaimStatus.REJECTED
                claim.reviewed_by = actor.id
                claim.reviewed_at = utcnow()

    db.commit()
    db.refresh(item)
    return item


def add_image(
    db: Session, *, item: LostItem, actor: User, payload: LostItemImageCreate
) -> LostItemImage:
    _require_manager(db, item, actor)
    if len(item.images) >= MAX_IMAGES:
        raise Conflict(f"An item may have at most {MAX_IMAGES} images.")
    position = max((image.position for image in item.images), default=0) + 1
    image = LostItemImage(
        item_id=item.id,
        url=payload.url,
        caption=payload.caption,
        position=position,
    )
    db.add(image)
    db.commit()
    db.refresh(image)
    return image


def delete_image(
    db: Session, *, item: LostItem, image_id: uuid.UUID, actor: User
) -> None:
    _require_manager(db, item, actor)
    image = db.get(LostItemImage, image_id)
    if image is None or image.item_id != item.id:
        raise NotFound("Image not found.")
    db.delete(image)
    db.commit()


def list_claims(db: Session, *, item: LostItem, actor: User) -> list[LostItemClaim]:
    _require_manager(db, item, actor)
    return list(
        db.scalars(
            select(LostItemClaim)
            .where(LostItemClaim.item_id == item.id)
            .order_by(LostItemClaim.created_at.desc())
        )
    )


def create_claim(
    db: Session, *, item: LostItem, claimant: User, payload: LostItemClaimCreate
) -> LostItemClaim:
    require_active_member(db, claimant, item.university_id)
    if item.reporter_id == claimant.id:
        raise Forbidden("You cannot claim your own report.")
    if item.status != LostItemStatus.OPEN:
        raise Conflict("This item is no longer accepting claims.")

    existing = db.scalar(
        select(LostItemClaim).where(
            LostItemClaim.item_id == item.id,
            LostItemClaim.claimant_id == claimant.id,
        )
    )
    if existing is not None:
        raise Conflict("You have already claimed this item.")

    claim = LostItemClaim(
        item_id=item.id, claimant_id=claimant.id, message=payload.message
    )
    db.add(claim)
    db.commit()
    db.refresh(claim)
    return claim


def decide_claim(
    db: Session,
    *,
    item: LostItem,
    claim_id: uuid.UUID,
    actor: User,
    accept: bool,
) -> LostItemClaim:
    _require_manager(db, item, actor)
    claim = db.get(LostItemClaim, claim_id)
    if claim is None or claim.item_id != item.id:
        raise NotFound("Claim not found.")
    if claim.status != ClaimStatus.PENDING:
        raise Conflict("This claim has already been reviewed.")
    if item.status != LostItemStatus.OPEN:
        raise Conflict("This item is no longer accepting claims.")

    reviewed_at = utcnow()
    claim.status = ClaimStatus.ACCEPTED if accept else ClaimStatus.REJECTED
    claim.reviewed_by = actor.id
    claim.reviewed_at = reviewed_at
    if accept:
        pending = db.scalars(
            select(LostItemClaim).where(
                LostItemClaim.item_id == item.id,
                LostItemClaim.id != claim.id,
                LostItemClaim.status == ClaimStatus.PENDING,
            )
        ).all()
        for other in pending:
            other.status = ClaimStatus.REJECTED
            other.reviewed_by = actor.id
            other.reviewed_at = reviewed_at
        item.status = LostItemStatus.RESOLVED
        item.resolved_at = reviewed_at

    db.commit()
    db.refresh(claim)
    return claim


def resolve_item(db: Session, *, item: LostItem, actor: User) -> LostItem:
    """Resolve directly (e.g. handed over offline), rejecting pending claims."""
    _require_manager(db, item, actor)
    if item.status != LostItemStatus.OPEN:
        raise Conflict("Only an open item can be resolved.")

    resolved_at = utcnow()
    for claim in db.scalars(
        select(LostItemClaim).where(
            LostItemClaim.item_id == item.id,
            LostItemClaim.status == ClaimStatus.PENDING,
        )
    ):
        claim.status = ClaimStatus.REJECTED
        claim.reviewed_by = actor.id
        claim.reviewed_at = resolved_at

    item.status = LostItemStatus.RESOLVED
    item.resolved_at = resolved_at
    db.commit()
    db.refresh(item)
    return item
