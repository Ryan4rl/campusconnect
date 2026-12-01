"""Pydantic schemas for memberships and join requests."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.membership import JoinRequestStatus, MembershipRole, MembershipStatus
from app.schemas.university import UniversityPublic


class JoinRequestCreate(BaseModel):
    student_email: EmailStr | None = None
    message: str | None = Field(default=None, max_length=500)

    @field_validator("student_email")
    @classmethod
    def _lower_email(cls, value: EmailStr | None) -> EmailStr | None:
        return str(value).lower() if value else value

    @field_validator("message")
    @classmethod
    def _strip_message(cls, value: str | None) -> str | None:
        return value.strip() if value else value


class JoinRequestPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    university_id: uuid.UUID
    status: JoinRequestStatus
    student_email: EmailStr | None
    message: str | None
    created_at: datetime
    reviewed_at: datetime | None


class MembershipPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    university: UniversityPublic
    role: MembershipRole
    status: MembershipStatus
    student_verified: bool
    joined_at: datetime
