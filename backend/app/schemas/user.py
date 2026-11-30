"""Pydantic schemas for user accounts."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserPublic(BaseModel):
    """Data any visitor may see about a user."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    created_at: datetime


class UserMe(UserPublic):
    """The authenticated user's own representation."""

    email: EmailStr
    is_email_verified: bool


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)

    @field_validator("full_name")
    @classmethod
    def _strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("full_name must not be blank.")
        return stripped
