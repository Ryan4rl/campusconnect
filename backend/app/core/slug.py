"""Slug helpers shared by tenants and catalog entries."""

import re

from app.core.exceptions import InvalidInput

_SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def slugify(value: str) -> str:
    """Turn a human-readable name into a URL-safe slug."""
    return re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")


def validate_slug(value: str, *, max_length: int = 100) -> str:
    slug = value.strip().lower()
    if len(slug) < 2 or len(slug) > max_length or not _SLUG_PATTERN.fullmatch(slug):
        raise InvalidInput("Slug must be 2-100 lowercase letters, digits and hyphens.")
    return slug
