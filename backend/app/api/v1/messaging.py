"""Conversations, messages and read state."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.common import Page
from app.schemas.messaging import ConversationCreate, ConversationPublic, MessageCreate, MessagePublic
from app.services import messaging as messaging_service
from app.services import university as university_service

router = APIRouter(prefix="/conversations", tags=["messaging"])


def _public(db, conversation, user) -> ConversationPublic:
    data = ConversationPublic.model_validate(conversation)
    data.unread_count = messaging_service.unread_count(db, conversation, user)
    return data


@router.get("", response_model=Page[ConversationPublic], summary="My conversations")
def list_conversations(db: DbSession, current_user: CurrentUser,
                       limit: Annotated[int, Query(ge=1, le=100)] = 20,
                       offset: Annotated[int, Query(ge=0)] = 0) -> Page[ConversationPublic]:
    items, total = messaging_service.list_conversations(db, user=current_user, limit=limit, offset=offset)
    return Page(items=[_public(db, c, current_user) for c in items], total=total, limit=limit, offset=offset)


@router.post("", response_model=ConversationPublic, status_code=status.HTTP_201_CREATED, summary="Start a conversation (active member)")
def create_conversation(payload: ConversationCreate, db: DbSession, current_user: CurrentUser,
                          university: Annotated[str, Query(min_length=2)]) -> ConversationPublic:
    tenant = university_service.get_by_slug(db, university)
    conv = messaging_service.create_conversation(db, creator=current_user, university=tenant, payload=payload)
    return _public(db, conv, current_user)


@router.get("/{conversation_id}", response_model=ConversationPublic, summary="Read a conversation")
def get_conversation(conversation_id: uuid.UUID, db: DbSession, current_user: CurrentUser) -> ConversationPublic:
    conv = messaging_service.get_conversation(db, conversation_id)
    messaging_service._require_participant(db, conv, current_user)
    return _public(db, conv, current_user)


@router.get("/{conversation_id}/messages", response_model=Page[MessagePublic], summary="List messages")
def list_messages(conversation_id: uuid.UUID, db: DbSession, current_user: CurrentUser,
                  limit: Annotated[int, Query(ge=1, le=100)] = 50,
                  offset: Annotated[int, Query(ge=0)] = 0) -> Page[MessagePublic]:
    conv = messaging_service.get_conversation(db, conversation_id)
    items, total = messaging_service.list_messages(db, conversation=conv, user=current_user, limit=limit, offset=offset)
    return Page(items=[MessagePublic.model_validate(m) for m in items], total=total, limit=limit, offset=offset)


@router.post("/{conversation_id}/messages", response_model=MessagePublic, status_code=status.HTTP_201_CREATED, summary="Send a message")
def send_message(conversation_id: uuid.UUID, payload: MessageCreate, db: DbSession, current_user: CurrentUser) -> MessagePublic:
    conv = messaging_service.get_conversation(db, conversation_id)
    return MessagePublic.model_validate(messaging_service.send_message(db, conversation=conv, sender=current_user, payload=payload))


@router.post("/{conversation_id}/read", response_model=ConversationPublic, summary="Mark conversation as read")
def mark_read(conversation_id: uuid.UUID, db: DbSession, current_user: CurrentUser) -> ConversationPublic:
    conv = messaging_service.get_conversation(db, conversation_id)
    messaging_service.mark_read(db, conversation=conv, user=current_user)
    return _public(db, conv, current_user)
