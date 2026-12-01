"""Pydantic schemas for moderation."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.moderation import ModerationActionType, ReportStatus, ReportTargetType
from app.schemas.user import UserPublic


class ReportCreate(BaseModel):
    target_type: ReportTargetType
    target_id: uuid.UUID
    reason: str = Field(min_length=2, max_length=2000)

    @field_validator("reason")
    @classmethod
    def _clean(cls, v: str) -> str: return v.strip()


class ReportResolve(BaseModel):
    action: ModerationActionType
    note: str | None = Field(default=None, max_length=2000)


class SuspendCreate(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)


class ReportPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    university_id: uuid.UUID
    reporter: UserPublic
    target_type: ReportTargetType
    target_id: uuid.UUID
    reason: str
    status: ReportStatus
    created_at: datetime


class ModerationActionPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    report_id: uuid.UUID | None
    university_id: uuid.UUID
    moderator_id: uuid.UUID
    action: ModerationActionType
    note: str | None
    created_at: datetime


class AuditLogPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    university_id: uuid.UUID | None
    actor_id: uuid.UUID | None
    action: str
    target_type: str | None
    target_id: uuid.UUID | None
    detail: str | None
    occurred_at: datetime
    created_at: datetime
