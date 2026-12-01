"""Pydantic schemas for universities and campuses."""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

Slug = Annotated[str, Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", min_length=2, max_length=100)]


class UniversityCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    slug: Slug | None = None
    short_name: str | None = Field(default=None, max_length=40)
    email_domain: str | None = Field(default=None, max_length=120)

    @field_validator("name", "short_name", "email_domain")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value else value

    @field_validator("email_domain")
    @classmethod
    def _normalize_domain(cls, value: str | None) -> str | None:
        if not value:
            return None
        return value.lstrip("@").strip().lower() or None


class UniversityPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    short_name: str | None
    email_domain: str | None
    created_at: datetime


class CampusCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    city: str | None = Field(default=None, max_length=120)

    @field_validator("name", "city")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value else value


class CampusPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    university_id: uuid.UUID
    name: str
    city: str | None
    created_at: datetime
