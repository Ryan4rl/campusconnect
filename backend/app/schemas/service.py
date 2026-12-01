"""Pydantic schemas for student service categories, listings and requests."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.service import ServiceListingStatus, ServiceRequestStatus
from app.schemas.user import UserPublic


def _strip(value: str | None) -> str | None:
    return value.strip() if value else value


class ServiceCategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    slug: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=2000)

    @field_validator("name", "slug", "description")
    @classmethod
    def _clean(cls, value: str | None) -> str | None:
        return _strip(value)


class ServiceCategoryPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    university_id: uuid.UUID
    name: str
    slug: str
    description: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ServiceListingCreate(BaseModel):
    category_id: uuid.UUID
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(min_length=2, max_length=5000)
    price_text: str | None = Field(default=None, max_length=100)
    location: str | None = Field(default=None, max_length=200)

    @field_validator("title", "description", "price_text", "location")
    @classmethod
    def _clean(cls, value: str | None) -> str | None:
        return _strip(value)


class ServiceListingUpdate(BaseModel):
    category_id: uuid.UUID | None = None
    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, min_length=2, max_length=5000)
    price_text: str | None = Field(default=None, max_length=100)
    location: str | None = Field(default=None, max_length=200)
    status: ServiceListingStatus | None = None

    @field_validator("title", "description", "price_text", "location")
    @classmethod
    def _clean(cls, value: str | None) -> str | None:
        return _strip(value)


class ServiceRequestCreate(BaseModel):
    message: str | None = Field(default=None, max_length=1000)

    @field_validator("message")
    @classmethod
    def _clean(cls, value: str | None) -> str | None:
        return _strip(value)


class ServiceRequestDecision(BaseModel):
    accept: bool


class ServiceRequestPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    listing_id: uuid.UUID
    requester: UserPublic
    message: str | None
    status: ServiceRequestStatus
    created_at: datetime
    reviewed_at: datetime | None


class ServiceListingPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    university_id: uuid.UUID
    provider: UserPublic
    category: ServiceCategoryPublic
    title: str
    description: str
    price_text: str | None
    location: str | None
    status: ServiceListingStatus
    request_count: int
    created_at: datetime
    updated_at: datetime
