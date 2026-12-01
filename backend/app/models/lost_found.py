"""Lost-and-found item reports, image links and ownership claims."""

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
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


class LostItemKind(str, enum.Enum):
    LOST = "lost"
    FOUND = "found"


class LostItemStatus(str, enum.Enum):
    OPEN = "open"
    RESOLVED = "resolved"
    CLOSED = "closed"


class ClaimStatus(str, enum.Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class LostItem(Base, TimestampMixin):
    """A university-scoped report of a lost or found item."""

    __tablename__ = "lost_items"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    university_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("universities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reporter_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    kind: Mapped[LostItemKind] = mapped_column(
        Enum(LostItemKind, native_enum=False, length=8), nullable=False
    )
    status: Mapped[LostItemStatus] = mapped_column(
        Enum(LostItemStatus, native_enum=False, length=10),
        nullable=False,
        default=LostItemStatus.OPEN,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    location: Mapped[str] = mapped_column(String(200), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    reporter: Mapped[User] = relationship(lazy="joined")
    images: Mapped[list["LostItemImage"]] = relationship(
        back_populates="item",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="LostItemImage.position",
    )
    claims: Mapped[list["LostItemClaim"]] = relationship(
        back_populates="item",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    @property
    def claim_count(self) -> int:  # pragma: no cover - derived response field
        return len(self.claims)


class LostItemImage(Base, TimestampMixin):
    """External image link metadata; uploads arrive with the media slice."""

    __tablename__ = "lost_item_images"
    __table_args__ = (
        UniqueConstraint("item_id", "position", name="uq_lost_item_images_item_id_position"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("lost_items.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    caption: Mapped[str | None] = mapped_column(String(200), nullable=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False)

    item: Mapped[LostItem] = relationship(back_populates="images")


class LostItemClaim(Base, TimestampMixin):
    """A student's claim on an item; one per item and claimant."""

    __tablename__ = "lost_item_claims"
    __table_args__ = (
        UniqueConstraint(
            "item_id", "claimant_id", name="uq_lost_item_claims_item_id_claimant_id"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("lost_items.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    claimant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[ClaimStatus] = mapped_column(
        Enum(ClaimStatus, native_enum=False, length=10),
        nullable=False,
        default=ClaimStatus.PENDING,
    )
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    item: Mapped[LostItem] = relationship(back_populates="claims")
    claimant: Mapped[User] = relationship(lazy="joined", foreign_keys=[claimant_id])
