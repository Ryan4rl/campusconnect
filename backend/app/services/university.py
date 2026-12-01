"""University tenant and campus operations."""

import re
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import Conflict, NotFound
from app.models.membership import Membership, MembershipRole, MembershipStatus
from app.models.university import Campus, University
from app.models.user import User
from app.schemas.university import CampusCreate, UniversityCreate
from app.services.membership import require_university_admin


def create_university(
    db: Session, *, creator: User, payload: UniversityCreate
) -> University:
    """Create a tenant; the creator becomes its first administrator."""
    slug = payload.slug or _slugify(payload.name)
    if db.scalar(select(University).where(University.slug == slug)) is not None:
        raise Conflict("A university with this slug already exists.")

    university = University(
        name=payload.name,
        slug=slug,
        short_name=payload.short_name,
        email_domain=payload.email_domain,
    )
    db.add(university)
    db.flush()

    db.add(
        Membership(
            user_id=creator.id,
            university_id=university.id,
            role=MembershipRole.UNIVERSITY_ADMIN,
            status=MembershipStatus.ACTIVE,
            # The founder is trusted as an administrator of their own tenant.
            student_verified=True,
        )
    )
    db.commit()
    db.refresh(university)
    return university


def get_by_slug(db: Session, slug: str, *, active_only: bool = True) -> University:
    query = select(University).where(University.slug == slug)
    if active_only:
        query = query.where(University.is_active.is_(True))
    university = db.scalar(query)
    if university is None:
        raise NotFound("University not found.")
    return university


def get_by_id(db: Session, university_id: uuid.UUID) -> University:
    university = db.get(University, university_id)
    if university is None or not university.is_active:
        raise NotFound("University not found.")
    return university


def list_universities(
    db: Session, *, limit: int, offset: int
) -> tuple[list[University], int]:
    total = db.scalar(
        select(func.count()).select_from(University).where(University.is_active.is_(True))
    )
    items = list(
        db.scalars(
            select(University)
            .where(University.is_active.is_(True))
            .order_by(University.name)
            .limit(limit)
            .offset(offset)
        )
    )
    return items, int(total or 0)


def create_campus(
    db: Session, *, university: University, admin: User, payload: CampusCreate
) -> Campus:
    require_university_admin(db, admin, university.id)

    duplicate = db.scalar(
        select(Campus).where(
            Campus.university_id == university.id,
            Campus.name == payload.name,
        )
    )
    if duplicate is not None:
        raise Conflict("A campus with this name already exists.")

    campus = Campus(
        university_id=university.id,
        name=payload.name,
        city=payload.city,
    )
    db.add(campus)
    db.commit()
    db.refresh(campus)
    return campus


def list_campuses(db: Session, university: University) -> list[Campus]:
    return list(
        db.scalars(
            select(Campus)
            .where(Campus.university_id == university.id)
            .order_by(Campus.name)
        )
    )


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    if len(slug) < 2 or len(slug) > 100:
        raise Conflict("Provide an explicit slug for this university name.")
    return slug
