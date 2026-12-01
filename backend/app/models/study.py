"""Study partner ads, study groups, their memberships and sessions."""

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    Uuid,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utcnow
from app.models.base import Base
from app.models.mixins import TimestampMixin
from app.models.user import User


class PartnerMode(str, enum.Enum):
    ONLINE = "online"
    IN_PERSON = "in_person"
    EITHER = "either"


class PartnerAdStatus(str, enum.Enum):
    OPEN = "open"
    CLOSED = "closed"


class ResponseStatus(str, enum.Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"


class GroupRole(str, enum.Enum):
    OWNER = "owner"
    MEMBER = "member"


class GroupJoinStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class StudyPartnerAd(Base, TimestampMixin):
    """A student looking for study partners for a topic or course."""

    __tablename__ = "study_partner_ads"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    university_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("universities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    author_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    course_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("courses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    topic: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    mode: Mapped[PartnerMode] = mapped_column(
        Enum(PartnerMode, native_enum=False, length=10), nullable=False
    )
    status: Mapped[PartnerAdStatus] = mapped_column(
        Enum(PartnerAdStatus, native_enum=False, length=8),
        nullable=False,
        default=PartnerAdStatus.OPEN,
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    responses: Mapped[list["PartnerResponse"]] = relationship(
        back_populates="ad", cascade="all, delete-orphan", lazy="selectin"
    )
    author: Mapped[User] = relationship(lazy="joined")

    @property
    def response_count(self) -> int:  # pragma: no cover - derived response field
        return len(self.responses)


class PartnerResponse(Base, TimestampMixin):
    """A student's reply to a partner ad; one per ad and responder."""

    __tablename__ = "partner_responses"
    __table_args__ = (
        UniqueConstraint(
            "ad_id", "responder_id", name="uq_partner_responses_ad_id_responder_id"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    ad_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("study_partner_ads.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    responder_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[ResponseStatus] = mapped_column(
        Enum(ResponseStatus, native_enum=False, length=10),
        nullable=False,
        default=ResponseStatus.PENDING,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    ad: Mapped[StudyPartnerAd] = relationship(back_populates="responses")
    responder: Mapped[User] = relationship(lazy="joined")


class StudyGroup(Base, TimestampMixin):
    """A university-scoped group of students studying together."""

    __tablename__ = "study_groups"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    university_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("universities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    course_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("courses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    members: Mapped[list["GroupMember"]] = relationship(lazy="selectin")

    @property
    def member_count(self) -> int:  # pragma: no cover - derived response field
        return len(self.members)


class GroupMember(Base, TimestampMixin):
    """A user's place in a study group; the creator starts as owner."""

    __tablename__ = "group_members"

    group_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("study_groups.id", ondelete="CASCADE"),
        primary_key=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )
    role: Mapped[GroupRole] = mapped_column(
        Enum(GroupRole, native_enum=False, length=8),
        nullable=False,
        default=GroupRole.MEMBER,
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    user: Mapped[User] = relationship(lazy="joined")


class GroupJoinRequest(Base, TimestampMixin):
    """Application to join a study group, reviewed by its owner or an admin."""

    __tablename__ = "group_join_requests"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    group_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("study_groups.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[GroupJoinStatus] = mapped_column(
        Enum(GroupJoinStatus, native_enum=False, length=10),
        nullable=False,
        default=GroupJoinStatus.PENDING,
    )
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped[User] = relationship(
        lazy="joined", foreign_keys=[user_id]
    )


class StudySession(Base, TimestampMixin):
    """A scheduled meeting for a study group."""

    __tablename__ = "study_sessions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    group_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("study_groups.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    location: Mapped[str | None] = mapped_column(String(200), nullable=True)
