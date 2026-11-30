"""Health and readiness endpoints.

These endpoints exist so the environment itself can be verified. They are
infrastructure, not product features.
"""

from fastapi import APIRouter, Response, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app import __version__
from app.api.deps import DbSession
from app.core.config import settings
from app.schemas.health import HealthResponse, ReadinessResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Liveness probe")
def health() -> HealthResponse:
    """Return OK when the process is able to serve requests."""
    return HealthResponse(service=settings.PROJECT_NAME, version=__version__)


@router.get(
    "/health/ready",
    response_model=ReadinessResponse,
    summary="Readiness probe",
    responses={503: {"model": ReadinessResponse, "description": "Database unreachable"}},
)
def readiness(response: Response, db: DbSession) -> ReadinessResponse:
    """Return OK when the API can reach PostgreSQL."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ReadinessResponse(status="degraded", database="down")

    return ReadinessResponse(status="ready", database="up")
