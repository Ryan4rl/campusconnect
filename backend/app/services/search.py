"""Cross-resource search over slices 4-7 within one tenant (ILIKE, no engine yet)."""

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.lost_found import LostItem, LostItemStatus
from app.models.resource import Resource
from app.models.service import ServiceListing, ServiceListingStatus
from app.models.study import StudyGroup
from app.models.university import University
from app.schemas.search import SearchResult

_TYPES = {"resources", "groups", "lost", "services"}


def _escape(term: str) -> str:
    """Escape LIKE wildcards so user input matches literally."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search(db: Session, *, university: University, q: str, type_filter: str | None,
           limit: int, offset: int) -> tuple[list[SearchResult], int]:
    pattern = f"%{_escape(q.strip())}%"
    results: list[SearchResult] = []
    wanted = _TYPES if type_filter is None else {type_filter}

    if "resources" in wanted:
        for row in db.scalars(select(Resource).where(
            Resource.university_id == university.id, Resource.deleted_at.is_(None),
            or_(Resource.title.ilike(pattern, escape="\\"), Resource.description.ilike(pattern, escape="\\")))
            .order_by(Resource.created_at.desc())).unique():
            results.append(SearchResult(type="resources", id=row.id, university_id=row.university_id,
                                        title=row.title, snippet=row.description))
    if "groups" in wanted:
        for row in db.scalars(select(StudyGroup).where(
            StudyGroup.university_id == university.id, StudyGroup.is_active.is_(True),
            or_(StudyGroup.name.ilike(pattern, escape="\\"), StudyGroup.description.ilike(pattern, escape="\\")))
            .order_by(StudyGroup.created_at.desc())).unique():
            results.append(SearchResult(type="groups", id=row.id, university_id=row.university_id,
                                        title=row.name, snippet=row.description))
    if "lost" in wanted:
        for row in db.scalars(select(LostItem).where(
            LostItem.university_id == university.id, LostItem.status == LostItemStatus.OPEN,
            or_(LostItem.title.ilike(pattern, escape="\\"), LostItem.description.ilike(pattern, escape="\\"),
                LostItem.location.ilike(pattern, escape="\\"))).order_by(LostItem.created_at.desc())).unique():
            results.append(SearchResult(type="lost", id=row.id, university_id=row.university_id,
                                        title=row.title, snippet=row.description or row.location))
    if "services" in wanted:
        for row in db.scalars(select(ServiceListing).where(
            ServiceListing.university_id == university.id, ServiceListing.status == ServiceListingStatus.ACTIVE,
            or_(ServiceListing.title.ilike(pattern, escape="\\"), ServiceListing.description.ilike(pattern, escape="\\")))
            .order_by(ServiceListing.created_at.desc())).unique():
            results.append(SearchResult(type="services", id=row.id, university_id=row.university_id,
                                        title=row.title, snippet=row.description))
    total = len(results)
    return results[offset:offset + limit], total
