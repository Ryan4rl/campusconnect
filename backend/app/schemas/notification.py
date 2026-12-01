"""Pydantic schemas for notifications and preferences."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.notification import NotificationType


class NotificationPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    type: NotificationType
    title: str
    body: str | None
    reference_id: uuid.UUID | None
    read_at: datetime | None
    created_at: datetime


class NotificationPreferenceUpdate(BaseModel):
    messages_enabled: bool | None = None
    announcements_enabled: bool | None = None
    service_requests_enabled: bool | None = None


class NotificationPreferencePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    messages_enabled: bool
    announcements_enabled: bool
    service_requests_enabled: bool
