"""SQLAlchemy ORM models.

Every model must be imported here so Alembic autogeneration sees the full
metadata.
"""

from app.models.auth_token import RefreshToken, VerificationPurpose, VerificationToken
from app.models.base import Base
from app.models.catalog import Course, Faculty, Subject, Tag
from app.models.membership import (
    JoinRequest,
    JoinRequestStatus,
    Membership,
    MembershipRole,
    MembershipStatus,
)
from app.models.resource import Bookmark, Rating, Resource, ResourceKind, resource_tags
from app.models.university import Campus, University
from app.models.user import User

__all__ = [
    "Base",
    "Bookmark",
    "Campus",
    "Course",
    "Faculty",
    "JoinRequest",
    "JoinRequestStatus",
    "Membership",
    "MembershipRole",
    "MembershipStatus",
    "Rating",
    "RefreshToken",
    "Resource",
    "ResourceKind",
    "Subject",
    "Tag",
    "University",
    "User",
    "VerificationPurpose",
    "VerificationToken",
    "resource_tags",
]
