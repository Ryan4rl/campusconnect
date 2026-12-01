"""SQLAlchemy ORM models.

Every model must be imported here so Alembic autogeneration sees the full
metadata.
"""

from app.models.auth_token import RefreshToken, VerificationPurpose, VerificationToken
from app.models.base import Base
from app.models.membership import (
    JoinRequest,
    JoinRequestStatus,
    Membership,
    MembershipRole,
    MembershipStatus,
)
from app.models.university import Campus, University
from app.models.user import User

__all__ = [
    "Base",
    "Campus",
    "JoinRequest",
    "JoinRequestStatus",
    "Membership",
    "MembershipRole",
    "MembershipStatus",
    "RefreshToken",
    "University",
    "User",
    "VerificationPurpose",
    "VerificationToken",
]
