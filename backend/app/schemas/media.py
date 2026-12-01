"""Pydantic schemas for media assets."""

import uuid
from datetime import datetime
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.user import UserPublic

_ALLOWED_PREFIXES = ("image/", "video/", "audio/", "application/pdf", "text/")


class MediaUploadCreate(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    url: str = Field(max_length=2048)
    content_type: str = Field(min_length=3, max_length=100)
    size_bytes: int | None = Field(default=None, ge=0)
    alt_text: str | None = Field(default=None, max_length=500)
    university_id: uuid.UUID | None = None

    @field_validator("url")
    @classmethod
    def _url(cls, v: str) -> str:
        parsed = urlparse(v.strip())
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("url must be an http or https address.")
        return v.strip()

    @field_validator("content_type")
    @classmethod
    def _type(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if not cleaned.startswith(_ALLOWED_PREFIXES):
            raise ValueError("Unsupported content type.")
        return cleaned

    @field_validator("filename")
    @classmethod
    def _name(cls, v: str) -> str: return v.strip()


class MediaAssetPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    owner: UserPublic
    university_id: uuid.UUID | None
    filename: str
    url: str
    content_type: str
    size_bytes: int | None
    alt_text: str | None
    created_at: datetime
