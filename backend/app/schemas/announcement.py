"""Pydantic schemas for announcements."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.announcement import AnnouncementAudience
from app.schemas.user import UserPublic


def _tz(value: datetime | None) -> datetime | None:
    if value is not None and (value.tzinfo is None or value.utcoffset() is None):
        raise ValueError("Timestamps must include a timezone offset.")
    return value


def _future(value: datetime | None) -> datetime | None:
    from app.core.time import utcnow

    value = _tz(value)
    if value is not None and value <= utcnow():
        raise ValueError("expires_at must be in the future.")
    return value


class AnnouncementCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    body: str = Field(min_length=2, max_length=10000)
    audience: AnnouncementAudience = AnnouncementAudience.ALL
    pinned: bool = False
    expires_at: datetime | None = None

    @field_validator("title", "body")
    @classmethod
    def _clean(cls, v: str) -> str: return v.strip()

    @field_validator("expires_at")
    @classmethod
    def _expires(cls, v: datetime | None) -> datetime | None: return _future(v)


class AnnouncementUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    body: str | None = Field(default=None, min_length=2, max_length=10000)
    audience: AnnouncementAudience | None = None
    pinned: bool | None = None
    expires_at: datetime | None = None

    @field_validator("expires_at")
    @classmethod
    def _expires(cls, v: datetime | None) -> datetime | None: return _future(v)


class AnnouncementPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    university_id: uuid.UUID
    author: UserPublic
    title: str
    body: str
    audience: AnnouncementAudience
    pinned: bool
    expires_at: datetime | None
    is_read: bool = False
    created_at: datetime
    updated_at: datetime
