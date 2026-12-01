"""Pydantic schemas for cross-resource search."""

import uuid

from pydantic import BaseModel


class SearchResult(BaseModel):
    type: str  # resources | groups | lost | services
    id: uuid.UUID
    university_id: uuid.UUID
    title: str
    snippet: str | None = None


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
    total: int
    limit: int
    offset: int
