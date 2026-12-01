"""Pydantic schemas for conversations and messages."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.messaging import ConversationKind
from app.schemas.user import UserPublic


class ConversationCreate(BaseModel):
    participant_ids: list[uuid.UUID] = Field(min_length=1, max_length=50)
    title: str | None = Field(default=None, max_length=200)

    @field_validator("title")
    @classmethod
    def _clean(cls, value: str | None) -> str | None:
        return value.strip() if value else value


class MessageCreate(BaseModel):
    body: str = Field(min_length=1, max_length=5000)

    @field_validator("body")
    @classmethod
    def _clean(cls, value: str) -> str:
        return value.strip()


class MessagePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    conversation_id: uuid.UUID
    sender: UserPublic
    body: str
    created_at: datetime


class ParticipantPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user: UserPublic


class ConversationPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    university_id: uuid.UUID
    kind: ConversationKind
    title: str | None
    participants: list[ParticipantPublic]
    last_message_at: datetime | None
    unread_count: int = 0
    created_at: datetime
    updated_at: datetime
