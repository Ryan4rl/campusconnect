"""Shared response schemas."""

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    """Offset-paginated collection response."""

    items: list[T]
    total: int = Field(description="Total number of matching records.")
    limit: int
    offset: int
