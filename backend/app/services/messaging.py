"""Messaging rules: conversations, messages and read state (REST only)."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import Conflict, Forbidden, NotFound
from app.core.time import utcnow
from app.models.messaging import (
    Conversation,
    ConversationKind,
    ConversationParticipant,
    Message,
    MessageRead,
)
from app.models.university import University
from app.models.user import User
from app.schemas.messaging import ConversationCreate, MessageCreate
from app.models.notification import NotificationType
from app.services import notification as notification_service
from app.services.membership import require_active_member


def _require_participant(db: Session, conversation: Conversation, user: User) -> None:
    found = db.scalar(
        select(ConversationParticipant).where(
            ConversationParticipant.conversation_id == conversation.id,
            ConversationParticipant.user_id == user.id,
        )
    )
    if found is None:
        raise Forbidden("You are not a participant in this conversation.")


def get_conversation(db: Session, conversation_id: uuid.UUID) -> Conversation:
    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        raise NotFound("Conversation not found.")
    return conversation


def create_conversation(
    db: Session, *, creator: User, university: University, payload: ConversationCreate
) -> Conversation:
    require_active_member(db, creator, university.id)
    others = list(dict.fromkeys(pid for pid in payload.participant_ids if pid != creator.id))
    if not others:
        raise Conflict("A conversation needs at least one other participant.")
    for pid in others:
        user = db.get(User, pid)
        if user is None:
            raise NotFound("A participant was not found.")
        require_active_member(db, user, university.id)

    kind = ConversationKind.DIRECT if len(others) == 1 else ConversationKind.GROUP
    if kind == ConversationKind.DIRECT:
        # Return the existing 1:1 conversation for this pair in this tenant.
        existing = db.scalars(select(Conversation).where(
            Conversation.university_id == university.id,
            Conversation.kind == ConversationKind.DIRECT,
        )).unique()
        for conv in existing:
            ids = {p.user_id for p in conv.participants}
            if ids == {creator.id, others[0]}:
                return conv

    conversation = Conversation(
        university_id=university.id, kind=kind, title=payload.title, created_by=creator.id
    )
    db.add(conversation)
    db.flush()
    for uid in [creator.id, *others]:
        db.add(ConversationParticipant(conversation_id=conversation.id, user_id=uid))
    db.commit()
    db.refresh(conversation)
    return conversation


def list_conversations(
    db: Session, *, user: User, limit: int, offset: int
) -> tuple[list[Conversation], int]:
    query = (
        select(Conversation)
        .join(ConversationParticipant, ConversationParticipant.conversation_id == Conversation.id)
        .where(ConversationParticipant.user_id == user.id)
    )
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = list(db.scalars(
        query.order_by(func.coalesce(Conversation.last_message_at, Conversation.created_at).desc())
        .limit(limit).offset(offset)
    ).unique())
    return items, int(total)


def unread_count(db: Session, conversation: Conversation, user: User) -> int:
    read = db.scalar(select(MessageRead).where(
        MessageRead.conversation_id == conversation.id, MessageRead.user_id == user.id
    ))
    query = select(func.count()).select_from(Message).where(
        Message.conversation_id == conversation.id, Message.sender_id != user.id
    )
    if read is not None and read.last_read_message_id is not None:
        last = db.get(Message, read.last_read_message_id)
        if last is not None:
            from sqlalchemy import and_, or_

            query = query.where(or_(
                Message.created_at > last.created_at,
                and_(Message.created_at == last.created_at, Message.id > last.id),
            ))
    return int(db.scalar(query) or 0)


def list_messages(
    db: Session, *, conversation: Conversation, user: User, limit: int, offset: int
) -> tuple[list[Message], int]:
    _require_participant(db, conversation, user)
    require_active_member(db, user, conversation.university_id)
    query = select(Message).where(Message.conversation_id == conversation.id)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = list(db.scalars(query.order_by(Message.created_at, Message.id).limit(limit).offset(offset)))
    return items, int(total)


def send_message(
    db: Session, *, conversation: Conversation, sender: User, payload: MessageCreate
) -> Message:
    _require_participant(db, conversation, sender)
    require_active_member(db, sender, conversation.university_id)
    message = Message(conversation_id=conversation.id, sender_id=sender.id, body=payload.body)
    db.add(message)
    conversation.last_message_at = utcnow()
    db.flush()
    for participant in conversation.participants:
        if participant.user_id != sender.id:
            notification_service.notify(db, user_id=participant.user_id, type=NotificationType.MESSAGE,
                                        title=f"New message from {sender.full_name}", body=payload.body[:200],
                                        reference_id=conversation.id)
    db.commit()
    db.refresh(message)
    return message


def mark_read(db: Session, *, conversation: Conversation, user: User) -> MessageRead:
    _require_participant(db, conversation, user)
    require_active_member(db, user, conversation.university_id)
    latest = db.scalar(
        select(Message).where(Message.conversation_id == conversation.id)
        .order_by(Message.created_at.desc())
    )
    read = db.scalar(select(MessageRead).where(
        MessageRead.conversation_id == conversation.id, MessageRead.user_id == user.id
    ))
    if read is None:
        read = MessageRead(conversation_id=conversation.id, user_id=user.id)
        db.add(read)
    read.last_read_message_id = latest.id if latest else None
    read.read_at = utcnow()
    db.commit()
    db.refresh(read)
    return read
