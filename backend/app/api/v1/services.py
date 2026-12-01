"""Student service categories, listings and contact requests."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, DbSession
from app.models.service import ServiceListingStatus
from app.schemas.common import Page
from app.schemas.service import (
    ServiceCategoryCreate,
    ServiceCategoryPublic,
    ServiceListingCreate,
    ServiceListingPublic,
    ServiceListingUpdate,
    ServiceRequestCreate,
    ServiceRequestDecision,
    ServiceRequestPublic,
)
from app.services import service as service_service
from app.services import university as university_service

router = APIRouter(tags=["services"])
categories_router = APIRouter(prefix="/service-categories", tags=["services"])
listings_router = APIRouter(prefix="/services", tags=["services"])
mine_router = APIRouter(prefix="/users/me", tags=["services"])


@categories_router.get(
    "", response_model=list[ServiceCategoryPublic], summary="List service categories"
)
def list_categories(
    db: DbSession, university: Annotated[str, Query(min_length=2)]
) -> list[ServiceCategoryPublic]:
    tenant = university_service.get_by_slug(db, university)
    return [
        ServiceCategoryPublic.model_validate(c)
        for c in service_service.list_categories(db, tenant)
    ]


@categories_router.post(
    "",
    response_model=ServiceCategoryPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Create a service category (admin only)",
)
def create_category(
    payload: ServiceCategoryCreate,
    db: DbSession,
    current_user: CurrentUser,
    university: Annotated[str, Query(min_length=2)],
) -> ServiceCategoryPublic:
    tenant = university_service.get_by_slug(db, university)
    category = service_service.create_category(
        db, university=tenant, admin=current_user, payload=payload
    )
    return ServiceCategoryPublic.model_validate(category)


@listings_router.get(
    "", response_model=Page[ServiceListingPublic], summary="List service listings"
)
def list_listings(
    db: DbSession,
    university: Annotated[str, Query(min_length=2)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    category_id: uuid.UUID | None = None,
    listing_status: Annotated[ServiceListingStatus | None, Query(alias="status")] = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
) -> Page[ServiceListingPublic]:
    tenant = university_service.get_by_slug(db, university)
    items, total = service_service.list_listings(
        db,
        university=tenant,
        limit=limit,
        offset=offset,
        category_id=category_id,
        listing_status=listing_status,
        q=q,
    )
    return Page(
        items=[ServiceListingPublic.model_validate(i) for i in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@listings_router.post(
    "",
    response_model=ServiceListingPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Create a service listing (active member)",
)
def create_listing(
    payload: ServiceListingCreate,
    db: DbSession,
    current_user: CurrentUser,
    university: Annotated[str, Query(min_length=2)],
) -> ServiceListingPublic:
    tenant = university_service.get_by_slug(db, university)
    listing = service_service.create_listing(
        db, provider=current_user, university=tenant, payload=payload
    )
    return ServiceListingPublic.model_validate(listing)


@listings_router.get(
    "/{listing_id}", response_model=ServiceListingPublic, summary="Read a service listing"
)
def get_listing(listing_id: uuid.UUID, db: DbSession) -> ServiceListingPublic:
    return ServiceListingPublic.model_validate(service_service.get_listing(db, listing_id))


@listings_router.patch(
    "/{listing_id}", response_model=ServiceListingPublic, summary="Edit a service listing"
)
def update_listing(
    listing_id: uuid.UUID,
    payload: ServiceListingUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> ServiceListingPublic:
    listing = service_service.get_listing(db, listing_id)
    updated = service_service.update_listing(
        db, listing=listing, actor=current_user, payload=payload
    )
    return ServiceListingPublic.model_validate(updated)


@listings_router.get(
    "/{listing_id}/requests",
    response_model=list[ServiceRequestPublic],
    summary="List contact requests (provider or admin)",
)
def list_requests(
    listing_id: uuid.UUID, db: DbSession, current_user: CurrentUser
) -> list[ServiceRequestPublic]:
    listing = service_service.get_listing(db, listing_id)
    return [
        ServiceRequestPublic.model_validate(r)
        for r in service_service.list_requests(db, listing=listing, actor=current_user)
    ]


@listings_router.post(
    "/{listing_id}/requests",
    response_model=ServiceRequestPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Request a service (active member)",
)
def create_request(
    listing_id: uuid.UUID,
    payload: ServiceRequestCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> ServiceRequestPublic:
    listing = service_service.get_listing(db, listing_id)
    request = service_service.create_request(
        db, listing=listing, requester=current_user, payload=payload
    )
    return ServiceRequestPublic.model_validate(request)


@listings_router.put(
    "/{listing_id}/requests/{request_id}",
    response_model=ServiceRequestPublic,
    summary="Accept or reject a contact request",
)
def decide_request(
    listing_id: uuid.UUID,
    request_id: uuid.UUID,
    payload: ServiceRequestDecision,
    db: DbSession,
    current_user: CurrentUser,
) -> ServiceRequestPublic:
    listing = service_service.get_listing(db, listing_id)
    request = service_service.decide_request(
        db, listing=listing, request_id=request_id, actor=current_user, accept=payload.accept
    )
    return ServiceRequestPublic.model_validate(request)


@mine_router.get(
    "/services", response_model=Page[ServiceListingPublic], summary="My service listings"
)
def my_listings(
    db: DbSession,
    current_user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[ServiceListingPublic]:
    items, total = service_service.list_my_listings(
        db, user=current_user, limit=limit, offset=offset
    )
    return Page(
        items=[ServiceListingPublic.model_validate(i) for i in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@mine_router.get(
    "/service-requests",
    response_model=Page[ServiceRequestPublic],
    summary="Service requests I sent",
)
def my_requests(
    db: DbSession,
    current_user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[ServiceRequestPublic]:
    items, total = service_service.list_my_requests(
        db, user=current_user, limit=limit, offset=offset
    )
    return Page(
        items=[ServiceRequestPublic.model_validate(r) for r in items],
        total=total,
        limit=limit,
        offset=offset,
    )
