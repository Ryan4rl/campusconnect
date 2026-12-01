"""Version 1 of the CampusConnect REST API."""

from fastapi import APIRouter

from app.api.v1 import (
    admin,
    announcements,
    auth,
    catalog,
    health,
    lost_found,
    memberships,
    media,
    messaging,
    moderation,
    notifications,
    resources,
    search,
    services,
    study,
    universities,
    users,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(memberships.router)
api_router.include_router(universities.router)
api_router.include_router(admin.router)
api_router.include_router(catalog.router)
api_router.include_router(resources.router)
api_router.include_router(resources.bookmarks_router)
api_router.include_router(study.router)
api_router.include_router(lost_found.router)
api_router.include_router(services.categories_router)
api_router.include_router(services.listings_router)
api_router.include_router(services.mine_router)
api_router.include_router(messaging.router)
api_router.include_router(announcements.router)
api_router.include_router(notifications.router)
api_router.include_router(notifications.prefs_router)
api_router.include_router(media.uploads_router)
api_router.include_router(media.assets_router)
api_router.include_router(media.mine_router)
api_router.include_router(search.router)
api_router.include_router(moderation.router)
api_router.include_router(moderation.admin_router)
api_router.include_router(health.router)
