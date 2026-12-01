"""Student services business rules: categories, listings, contact requests."""

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import Conflict, Forbidden, NotFound
from app.core.slug import slugify, validate_slug
from app.core.time import utcnow
from app.models.membership import MembershipRole
from app.models.service import (
    ServiceCategory,
    ServiceListing,
    ServiceListingStatus,
    ServiceRequest,
    ServiceRequestStatus,
)
from app.models.university import University
from app.models.user import User
from app.schemas.service import (
    ServiceCategoryCreate,
    ServiceListingCreate,
    ServiceListingUpdate,
    ServiceRequestCreate,
)
from app.models.notification import NotificationType
from app.services import notification as notification_service
from app.services.membership import (
    get_active_membership,
    require_active_member,
    require_university_admin,
)


def _can_manage(db: Session, listing: ServiceListing, user: User) -> bool:
    membership = get_active_membership(db, user.id, listing.university_id)
    if membership is None:
        return False
    return listing.provider_id == user.id or membership.role == MembershipRole.UNIVERSITY_ADMIN


def _require_manager(db: Session, listing: ServiceListing, user: User) -> None:
    if not _can_manage(db, listing, user):
        raise Forbidden("Only the provider or a university admin may manage this listing.")


def _get_category_in_tenant(
    db: Session, category_id: uuid.UUID, university_id: uuid.UUID
) -> ServiceCategory:
    category = db.get(ServiceCategory, category_id)
    if category is None or category.university_id != university_id or not category.is_active:
        raise NotFound("Service category not found in this university.")
    return category


# --- Categories ------------------------------------------------------------


def list_categories(db: Session, university: University) -> list[ServiceCategory]:
    return list(
        db.scalars(
            select(ServiceCategory)
            .where(
                ServiceCategory.university_id == university.id,
                ServiceCategory.is_active.is_(True),
            )
            .order_by(ServiceCategory.name)
        )
    )


def create_category(
    db: Session, *, university: University, admin: User, payload: ServiceCategoryCreate
) -> ServiceCategory:
    require_university_admin(db, admin, university.id)
    slug = validate_slug(payload.slug or slugify(payload.name))
    duplicate = db.scalar(
        select(ServiceCategory).where(
            ServiceCategory.university_id == university.id,
            (ServiceCategory.slug == slug)
            | (func.lower(ServiceCategory.name) == payload.name.lower()),
        )
    )
    if duplicate is not None:
        raise Conflict("A service category with this name or slug already exists.")
    category = ServiceCategory(
        university_id=university.id,
        name=payload.name,
        slug=slug,
        description=payload.description,
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


# --- Listings --------------------------------------------------------------


def list_listings(
    db: Session,
    *,
    university: University,
    limit: int,
    offset: int,
    category_id: uuid.UUID | None = None,
    listing_status: object | None = None,
    q: str | None = None,
) -> tuple[list[ServiceListing], int]:
    query = select(ServiceListing).where(ServiceListing.university_id == university.id)
    if category_id is not None:
        query = query.where(ServiceListing.category_id == category_id)
    if listing_status is not None:
        query = query.where(ServiceListing.status == listing_status)
    if q:
        pattern = f"%{q}%"
        query = query.where(
            or_(
                ServiceListing.title.ilike(pattern),
                ServiceListing.description.ilike(pattern),
                ServiceListing.location.ilike(pattern),
            )
        )
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = list(
        db.scalars(
            query.order_by(ServiceListing.created_at.desc()).limit(limit).offset(offset)
        ).unique()
    )
    return items, int(total)


def create_listing(
    db: Session, *, provider: User, university: University, payload: ServiceListingCreate
) -> ServiceListing:
    require_active_member(db, provider, university.id)
    _get_category_in_tenant(db, payload.category_id, university.id)
    listing = ServiceListing(
        university_id=university.id,
        provider_id=provider.id,
        category_id=payload.category_id,
        title=payload.title,
        description=payload.description,
        price_text=payload.price_text,
        location=payload.location,
        status=ServiceListingStatus.ACTIVE,
    )
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return listing


def get_listing(db: Session, listing_id: uuid.UUID) -> ServiceListing:
    listing = db.get(ServiceListing, listing_id)
    if listing is None:
        raise NotFound("Service listing not found.")
    return listing


def update_listing(
    db: Session, *, listing: ServiceListing, actor: User, payload: ServiceListingUpdate
) -> ServiceListing:
    _require_manager(db, listing, actor)
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("category_id") is not None:
        _get_category_in_tenant(db, changes["category_id"], listing.university_id)
    for field, value in changes.items():
        setattr(listing, field, value)
    db.commit()
    db.refresh(listing)
    return listing


def list_my_listings(
    db: Session, *, user: User, limit: int, offset: int
) -> tuple[list[ServiceListing], int]:
    query = select(ServiceListing).where(ServiceListing.provider_id == user.id)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = list(
        db.scalars(
            query.order_by(ServiceListing.created_at.desc()).limit(limit).offset(offset)
        ).unique()
    )
    return items, int(total)


# --- Contact requests ------------------------------------------------------


def list_requests(db: Session, *, listing: ServiceListing, actor: User) -> list[ServiceRequest]:
    _require_manager(db, listing, actor)
    return list(
        db.scalars(
            select(ServiceRequest)
            .where(ServiceRequest.listing_id == listing.id)
            .order_by(ServiceRequest.created_at.desc())
        )
    )


def create_request(
    db: Session, *, listing: ServiceListing, requester: User, payload: ServiceRequestCreate
) -> ServiceRequest:
    require_active_member(db, requester, listing.university_id)
    if listing.provider_id == requester.id:
        raise Forbidden("You cannot request your own service.")
    if listing.status != ServiceListingStatus.ACTIVE:
        raise Conflict("This listing is not accepting requests.")
    pending = db.scalar(
        select(ServiceRequest).where(
            ServiceRequest.listing_id == listing.id,
            ServiceRequest.requester_id == requester.id,
            ServiceRequest.status == ServiceRequestStatus.PENDING,
        )
    )
    if pending is not None:
        raise Conflict("You already have a pending request for this listing.")
    accepted = db.scalar(
        select(ServiceRequest).where(
            ServiceRequest.listing_id == listing.id,
            ServiceRequest.requester_id == requester.id,
            ServiceRequest.status == ServiceRequestStatus.ACCEPTED,
        )
    )
    if accepted is not None:
        raise Conflict("Your request for this listing was already accepted.")
    request = ServiceRequest(
        listing_id=listing.id, requester_id=requester.id, message=payload.message
    )
    db.add(request)
    db.commit()
    db.refresh(request)
    notification_service.notify(db, user_id=listing.provider_id, type=NotificationType.SERVICE_REQUEST,
                                title=f"New request for {listing.title}", body=payload.message,
                                reference_id=listing.id)
    db.commit()
    return request


def decide_request(
    db: Session,
    *,
    listing: ServiceListing,
    request_id: uuid.UUID,
    actor: User,
    accept: bool,
) -> ServiceRequest:
    _require_manager(db, listing, actor)
    request = db.get(ServiceRequest, request_id)
    if request is None or request.listing_id != listing.id:
        raise NotFound("Service request not found.")
    if listing.status != ServiceListingStatus.ACTIVE:
        raise Conflict("This listing is not accepting requests.")
    if request.status != ServiceRequestStatus.PENDING:
        raise Conflict("This request has already been reviewed.")
    request.status = (
        ServiceRequestStatus.ACCEPTED if accept else ServiceRequestStatus.REJECTED
    )
    request.reviewed_by = actor.id
    request.reviewed_at = utcnow()
    db.commit()
    db.refresh(request)
    return request


def list_my_requests(
    db: Session, *, user: User, limit: int, offset: int
) -> tuple[list[ServiceRequest], int]:
    query = select(ServiceRequest).where(ServiceRequest.requester_id == user.id)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = list(
        db.scalars(
            query.order_by(ServiceRequest.created_at.desc()).limit(limit).offset(offset)
        )
    )
    return items, int(total)
