"""SQLAlchemy ORM models.

Every model must be imported here so Alembic autogeneration sees the full
metadata.
"""

from app.models.announcement import Announcement, AnnouncementAudience, AnnouncementRead
from app.models.auth_token import RefreshToken, VerificationPurpose, VerificationToken
from app.models.base import Base
from app.models.catalog import Course, Faculty, Subject, Tag
from app.models.lost_found import (
    ClaimStatus,
    LostItem,
    LostItemClaim,
    LostItemImage,
    LostItemKind,
    LostItemStatus,
)
from app.models.messaging import (
    Conversation,
    ConversationKind,
    ConversationParticipant,
    Message,
    MessageRead,
)
from app.models.notification import Notification, NotificationPreference, NotificationType
from app.models.media import MediaAsset
from app.models.moderation import AuditLog, ModerationAction, ModerationActionType, Report, ReportStatus, ReportTargetType
from app.models.membership import (
    JoinRequest,
    JoinRequestStatus,
    Membership,
    MembershipRole,
    MembershipStatus,
)
from app.models.resource import Bookmark, Rating, Resource, ResourceKind, resource_tags
from app.models.service import (
    ServiceCategory,
    ServiceListing,
    ServiceListingStatus,
    ServiceRequest,
    ServiceRequestStatus,
)
from app.models.study import (
    GroupJoinRequest,
    GroupJoinStatus,
    GroupMember,
    GroupRole,
    PartnerAdStatus,
    PartnerMode,
    PartnerResponse,
    ResponseStatus,
    StudyGroup,
    StudyPartnerAd,
    StudySession,
)
from app.models.university import Campus, University
from app.models.user import User

__all__ = [
    "Announcement",
    "AnnouncementAudience",
    "AnnouncementRead",
    "AuditLog",
    "Base",
    "Bookmark",
    "Campus",
    "ClaimStatus",
    "Course",
    "Faculty",
    "GroupJoinRequest",
    "GroupJoinStatus",
    "GroupMember",
    "GroupRole",
    "JoinRequest",
    "JoinRequestStatus",
    "LostItem",
    "LostItemClaim",
    "LostItemImage",
    "LostItemKind",
    "LostItemStatus",
    "Conversation",
    "ConversationKind",
    "ConversationParticipant",
    "MediaAsset",
    "Membership",
    "ModerationAction",
    "ModerationActionType",
    "Message",
    "Notification",
    "NotificationPreference",
    "NotificationType",
    "MessageRead",
    "MembershipRole",
    "MembershipStatus",
    "PartnerAdStatus",
    "PartnerMode",
    "PartnerResponse",
    "Rating",
    "ResponseStatus",
    "RefreshToken",
    "Report",
    "ReportStatus",
    "ReportTargetType",
    "Resource",
    "ResourceKind",
    "ServiceCategory",
    "ServiceListing",
    "ServiceListingStatus",
    "ServiceRequest",
    "ServiceRequestStatus",
    "StudyGroup",
    "StudyPartnerAd",
    "StudySession",
    "Subject",
    "Tag",
    "University",
    "User",
    "VerificationPurpose",
    "VerificationToken",
    "resource_tags",
]
