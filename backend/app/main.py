"""FastAPI application entry point.

Run locally with:
    uvicorn app.main:app --reload --port 8000
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import engine
from app.core.exceptions import AppError

OPENAPI_TAGS = [
    {"name": "auth", "description": "Accounts, sessions and account recovery."},
    {"name": "users", "description": "Profiles."},
    {"name": "memberships", "description": "My university memberships."},
    {"name": "universities", "description": "University tenants and campuses."},
    {"name": "admin", "description": "University administrator actions."},
    {"name": "catalog", "description": "Faculties, courses, subjects and tags."},
    {"name": "resources", "description": "Shared notes, bookmarks and ratings."},
    {"name": "study", "description": "Study partner ads, groups, join requests and sessions."},
    {"name": "lost-found", "description": "Lost-and-found reports, image links, claims and resolution."},
    {"name": "services", "description": "Student service categories, listings and contact requests."},
    {"name": "messaging", "description": "Conversations, messages and read state."},
    {"name": "announcements", "description": "University announcements and read state."},
    {"name": "notifications", "description": "In-app notifications and preferences."},
    {"name": "media", "description": "Media asset metadata and uploads."},
    {"name": "search", "description": "Cross-resource search and discovery."},
    {"name": "moderation", "description": "Content reports, moderation actions and audit log."},
    {"name": "health", "description": "Liveness and readiness probes."},
    {"name": "meta", "description": "Service metadata."},
]


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Release pooled database connections on shutdown."""
    yield
    engine.dispose()


def create_app() -> FastAPI:
    """Application factory."""
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=__version__,
        description="REST API for the CampusConnect university student platform.",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        openapi_tags=OPENAPI_TAGS,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        """Translate domain errors into HTTP responses in one place."""
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=exc.headers,
        )

    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    @app.get("/", tags=["meta"], summary="API index")
    def index() -> dict[str, str]:
        return {
            "name": settings.PROJECT_NAME,
            "version": __version__,
            "environment": settings.ENVIRONMENT,
            "docs": "/docs",
            "openapi": "/openapi.json",
        }

    return app


app = create_app()
