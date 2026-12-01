"""Cross-resource search endpoint."""

from typing import Annotated, Literal

from fastapi import APIRouter, Query

from app.api.deps import DbSession
from app.schemas.search import SearchResponse
from app.services import search as search_service
from app.services import university as university_service

router = APIRouter(prefix="/search", tags=["search"])


@router.get("", response_model=SearchResponse, summary="Search resources, groups, lost items and services")
def search(db: DbSession,
           university: Annotated[str, Query(min_length=2)],
           q: Annotated[str, Query(min_length=1, max_length=100)],
           type: Literal["resources", "groups", "lost", "services"] | None = None,
           limit: Annotated[int, Query(ge=1, le=100)] = 20,
           offset: Annotated[int, Query(ge=0)] = 0) -> SearchResponse:
    tenant = university_service.get_by_slug(db, university)
    results, total = search_service.search(db, university=tenant, q=q, type_filter=type, limit=limit, offset=offset)
    return SearchResponse(query=q, results=results, total=total, limit=limit, offset=offset)
