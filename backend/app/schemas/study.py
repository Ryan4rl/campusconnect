"""Pydantic schemas for study partner ads, groups and sessions."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.study import (
    GroupJoinStatus,
    GroupRole,
    PartnerAdStatus,
    PartnerMode,
    ResponseStatus,
)
from app.schemas.user import UserPublic


class Decision(BaseModel):
    """Accept/reject body shared by response and join-request reviews."""

    accept: bool


class PartnerAdCreate(BaseModel):
    course_id: uuid.UUID | None = None
    topic: str = Field(min_length=2, max_length=200)
    message: str | None = Field(default=None, max_length=1000)
    mode: PartnerMode

    @field_validator("topic", "message")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value else value


class PartnerAdPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    university_id: uuid.UUID
    author: UserPublic
    course_id: uuid.UUID | None
    topic: str
    message: str | None
    mode: PartnerMode
    status: PartnerAdStatus
    closed_at: datetime | None
    response_count: int
    created_at: datetime
    updated_at: datetime


class PartnerAdUpdate(BaseModel):
    course_id: uuid.UUID | None = None
    topic: str | None = Field(default=None, min_length=2, max_length=200)
    message: str | None = Field(default=None, max_length=1000)
    mode: PartnerMode | None = None
    status: PartnerAdStatus | None = None

    @field_validator("topic", "message")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value else value


class PartnerResponseCreate(BaseModel):
    message: str | None = Field(default=None, max_length=1000)

    @field_validator("message")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value else value


class PartnerResponsePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    ad_id: uuid.UUID
    responder: UserPublic
    message: str | None
    status: ResponseStatus
    created_at: datetime


class StudyGroupCreate(BaseModel):
    course_id: uuid.UUID | None = None
    name: str = Field(min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    capacity: int | None = Field(default=None, ge=2, le=100)

    @field_validator("name", "description")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value else value


class StudyGroupPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    university_id: uuid.UUID
    course_id: uuid.UUID | None
    name: str
    description: str | None
    capacity: int | None
    member_count: int
    is_active: bool
    created_at: datetime


class StudyGroupUpdate(BaseModel):
    course_id: uuid.UUID | None = None
    name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    capacity: int | None = Field(default=None, ge=2, le=100)
    is_active: bool | None = None

    @field_validator("name", "description")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value else value


class GroupMemberPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user: UserPublic
    role: GroupRole
    joined_at: datetime


class GroupJoinRequestCreate(BaseModel):
    message: str | None = Field(default=None, max_length=500)

    @field_validator("message")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value else value


class GroupJoinRequestPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    group_id: uuid.UUID
    user: UserPublic
    message: str | None
    status: GroupJoinStatus
    created_at: datetime
    reviewed_at: datetime | None


def _require_timezone(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timestamps must include a timezone offset.")
    return value


class StudySessionCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    starts_at: datetime
    ends_at: datetime
    location: str | None = Field(default=None, max_length=200)

    @field_validator("title", "description", "location")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value else value

    @field_validator("starts_at", "ends_at")
    @classmethod
    def _timezone(cls, value: datetime) -> datetime:
        return _require_timezone(value)

    @model_validator(mode="after")
    def _check_window(self) -> "StudySessionCreate":
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be after starts_at.")
        return self


class StudySessionUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    location: str | None = Field(default=None, max_length=200)

    @field_validator("title", "description", "location")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value else value

    @field_validator("starts_at", "ends_at")
    @classmethod
    def _timezone(cls, value: datetime | None) -> datetime | None:
        return _require_timezone(value) if value is not None else None


class StudySessionPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    group_id: uuid.UUID
    title: str
    description: str | None
    starts_at: datetime
    ends_at: datetime
    location: str | None
    created_at: datetime
