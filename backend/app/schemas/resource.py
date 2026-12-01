"""Pydantic schemas for learning resources, bookmarks and ratings."""

import uuid
from datetime import datetime
from typing import Annotated
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.resource import ResourceKind
from app.schemas.catalog import TagPublic
from app.schemas.user import UserPublic

TagIds = Annotated[list[uuid.UUID], Field(max_length=10)]


def _clean_url(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    parsed = urlparse(stripped)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("url must be an http or https address.")
    return stripped


class ResourceCreate(BaseModel):
    course_id: uuid.UUID
    subject_id: uuid.UUID | None = None
    title: str = Field(min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    kind: ResourceKind
    url: str | None = Field(default=None, max_length=2048)
    content: str | None = Field(default=None, max_length=20000)
    tag_ids: TagIds = Field(default_factory=list)

    @field_validator("title", "description")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value else value

    @field_validator("url")
    @classmethod
    def _validate_url(cls, value: str | None) -> str | None:
        return _clean_url(value)

    @model_validator(mode="after")
    def _check_kind(self) -> "ResourceCreate":
        if self.kind == ResourceKind.LINK:
            if not self.url:
                raise ValueError("url is required for link resources.")
            if self.content:
                raise ValueError("content is only valid for text resources.")
        if self.kind == ResourceKind.TEXT:
            if not self.content:
                raise ValueError("content is required for text resources.")
            if self.url:
                raise ValueError("url is only valid for link resources.")
        return self


class ResourceUpdate(BaseModel):
    course_id: uuid.UUID | None = None
    subject_id: uuid.UUID | None = None
    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    kind: ResourceKind | None = None
    url: str | None = Field(default=None, max_length=2048)
    content: str | None = Field(default=None, max_length=20000)
    tag_ids: TagIds | None = None

    @field_validator("title", "description")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value else value

    @field_validator("url")
    @classmethod
    def _validate_url(cls, value: str | None) -> str | None:
        return _clean_url(value)

    @model_validator(mode="after")
    def _check_fields(self) -> "ResourceUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be supplied to update a resource.")
        return self


class ResourcePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    university_id: uuid.UUID
    author: UserPublic
    course_id: uuid.UUID
    subject_id: uuid.UUID | None
    title: str
    description: str | None
    kind: ResourceKind
    url: str | None
    content: str | None
    download_count: int
    rating_avg: float | None = None
    rating_count: int = 0
    is_bookmarked: bool = False
    my_rating: int | None = None
    tags: list[TagPublic]
    created_at: datetime
    updated_at: datetime


class ResourceDownload(BaseModel):
    """Delivery boundary for a resource; a future slice adds signed file URLs here."""

    id: uuid.UUID
    kind: ResourceKind
    url: str | None
    content: str | None
    download_count: int


class RatingUpdate(BaseModel):
    score: int = Field(ge=1, le=5)
