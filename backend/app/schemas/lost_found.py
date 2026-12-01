"""Pydantic schemas for lost-and-found reports, images and claims."""

import uuid
from datetime import datetime
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.lost_found import ClaimStatus, LostItemKind, LostItemStatus
from app.schemas.user import UserPublic


def _clean_url(value: str) -> str:
    stripped = value.strip()
    parsed = urlparse(stripped)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("url must be an http or https address.")
    return stripped


def _require_timezone(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timestamps must include a timezone offset.")
    return value


class LostItemCreate(BaseModel):
    kind: LostItemKind
    title: str = Field(min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    category: str = Field(min_length=2, max_length=100)
    location: str = Field(min_length=2, max_length=200)
    occurred_at: datetime

    @field_validator("title", "description", "category", "location")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value else value

    @field_validator("occurred_at")
    @classmethod
    def _timezone(cls, value: datetime) -> datetime:
        return _require_timezone(value)


class LostItemUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    category: str | None = Field(default=None, min_length=2, max_length=100)
    location: str | None = Field(default=None, min_length=2, max_length=200)
    occurred_at: datetime | None = None
    status: LostItemStatus | None = None

    @field_validator("title", "description", "category", "location")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value else value

    @field_validator("occurred_at")
    @classmethod
    def _timezone(cls, value: datetime | None) -> datetime | None:
        return _require_timezone(value) if value is not None else None

    @model_validator(mode="after")
    def _restrict_status(self) -> "LostItemUpdate":
        if self.status == LostItemStatus.RESOLVED:
            raise ValueError("Resolve an item through its accepted claim instead.")
        return self


class LostItemImageCreate(BaseModel):
    url: str = Field(max_length=2048)
    caption: str | None = Field(default=None, max_length=200)

    @field_validator("url")
    @classmethod
    def _validate_url(cls, value: str) -> str:
        return _clean_url(value)

    @field_validator("caption")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value else value


class LostItemImagePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    url: str
    caption: str | None
    position: int
    created_at: datetime


class LostItemClaimCreate(BaseModel):
    message: str | None = Field(default=None, max_length=1000)

    @field_validator("message")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value else value


class ClaimDecision(BaseModel):
    accept: bool


class LostItemClaimPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    item_id: uuid.UUID
    claimant: UserPublic
    message: str | None
    status: ClaimStatus
    created_at: datetime
    reviewed_at: datetime | None


class LostItemPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    university_id: uuid.UUID
    reporter: UserPublic
    kind: LostItemKind
    status: LostItemStatus
    title: str
    description: str | None
    category: str
    location: str
    occurred_at: datetime
    resolved_at: datetime | None
    claim_count: int
    images: list[LostItemImagePublic]
    created_at: datetime
    updated_at: datetime
