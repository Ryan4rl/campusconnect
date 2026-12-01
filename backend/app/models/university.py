"""University tenants and their campuses."""

import uuid

from sqlalchemy import Boolean, ForeignKey, String, Uuid, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.mixins import TimestampMixin


class University(Base, TimestampMixin):
    """A university tenant. Every other domain object will hang off this."""

    __tablename__ = "universities"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    short_name: Mapped[str | None] = mapped_column(String(40), nullable=True)
    # Students joining this university must use an address in this domain.
    email_domain: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"<University slug={self.slug}>"


class Campus(Base, TimestampMixin):
    """A physical campus belonging to a university."""

    __tablename__ = "campuses"
    __table_args__ = (
        UniqueConstraint("university_id", "name", name="uq_campuses_university_id_name"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    university_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    city: Mapped[str | None] = mapped_column(String(120), nullable=True)
