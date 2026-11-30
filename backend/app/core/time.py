"""Timezone helpers.

All timestamps are stored as UTC. SQLite (used by the test suite) hands back
naive datetimes even for `DateTime(timezone=True)` columns, so comparisons go
through `as_utc`.
"""

from datetime import datetime, timezone


def utcnow() -> datetime:
    """Current time as an aware UTC datetime."""
    return datetime.now(timezone.utc)


def as_utc(value: datetime) -> datetime:
    """Return `value` as an aware UTC datetime."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
