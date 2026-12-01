# CampusConnect — Architecture & Slice Roadmap

Status: complete; **slices 1–13 delivered** (Identity & Auth,
Universities & Membership, Academic Catalog, Learning Resources, Study Partners
& Groups, Lost & Found, Student Services, Messaging, Announcements, Notifications, Media & Files, Search, Moderation & Admin). All 13 slices delivered. This document is
the agreed delivery plan; each slice is built and merged independently.

## 1. Shape of the system

- **Modular monolith.** FastAPI exposes a versioned REST API (`/api/v1`); Next.js is a
  separate SPA-like App Router client. One deployable backend, one deployable
  frontend, clear module boundaries inside the backend.
- **Vertical slices.** A slice delivers model → Alembic migration → Pydantic
  schemas → service → router → tests → the frontend types/client for that
  contract. No "all models first" horizontal phases.
- **Layering.** `router` (HTTP, validation) → `service` (business rules) →
  `model` (persistence). Routers never touch the ORM directly; services never
  depend on FastAPI request objects.
- **Multi-university by construction.** Tenant-scoped tables carry
  `university_id`; queries are always filtered by the caller's verified
  membership. Introducing that filter late is how multi-tenant bugs happen.

## 2. Slice map — 13 slices, 4 phases

| # | Slice | Phase | Responsibility | Depends on |
|---|-------|-------|----------------|------------|
| 1 | Identity & Auth ✅ | Foundation | accounts, passwords, JWT access tokens, rotating refresh tokens, email verification, password reset | — |
| 2 | Universities & Membership ✅ | Foundation | university/campus tenants, join requests, student email verification, roles | 1 |
| 3 | Academic Catalog ✅ | Foundation | departments, courses, subjects, tags (shared vocabulary) | 2 |
| 4 | Learning Resources (Notes) ✅ | Core value | link/inline-text notes, metadata, tags, bookmarks, ratings, download counts | 3 |
| 5 | Study Partners & Groups ✅ | Core value | partner ads and responses, groups, join requests, sessions | 3 |
| 6 | Lost & Found ✅ | Core value | item reports, image links, claims, resolution | 2 |
| 7 | Student Services ✅ | Core value | service categories, listings, contact requests | 3 |
| 8 | Messaging ✅ | Engagement | conversations, messages, read state (REST; WebSocket later) | 2 |
| 9 | Announcements ✅ | Engagement | university-scoped announcements, targeting, read state | 2 |
| 10 | Notifications ✅ | Engagement | in-app notifications, preferences | 8, 9 |
| 11 | Media & Files ✅ | Platform | upload registry, asset metadata (signed URLs deferred) | 1 |
| 12 | Search & Discovery ✅ | Platform | cross-resource search, filters, pagination | 3–7 |
| 13 | Moderation & Admin ✅ | Platform | content reports, moderator actions, suspensions, audit log | 2, 4–9 |

## 3. REST resources

| Slice | Endpoints |
|-------|-----------|
| 1 | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `POST /auth/verify-email`, `POST /auth/password/reset-request`, `POST /auth/password/reset`, `GET/PATCH /users/me`, `GET /users/{id}` |
| 2 | `GET /universities`, `GET /universities/{slug}`, `GET /universities/{slug}/campuses`, `POST /universities/{slug}/join-requests`, `GET /users/me/memberships`, `POST /admin/universities/{id}/join-requests/{rid}/approve`, `.../reject` |
| 3 | `GET/POST /universities/{slug}/faculties`, `GET/POST /universities/{slug}/courses`, `GET /courses/{id}`, `GET/POST /courses/{id}/subjects`, `GET /subjects/{id}`, `GET/POST /universities/{slug}/tags` |
| 4 | `GET/POST /resources?university={slug}`, `GET/PATCH/DELETE /resources/{id}`, `GET /resources/{id}/download`, `PUT/DELETE /resources/{id}/bookmark`, `PUT/DELETE /resources/{id}/rating`, `GET /users/me/bookmarks` |
| 5 | `GET/POST /study/partners?university={slug}`, `GET/PATCH /study/partners/{id}`, `GET/POST /study/partners/{id}/responses`, `PUT /study/partners/{id}/responses/{rid}`, `GET/POST /study/groups?university={slug}`, `GET/PATCH /study/groups/{id}`, `GET /study/groups/{id}/members`, `GET/POST /study/groups/{id}/join-requests`, `PUT /study/groups/{id}/join-requests/{rid}`, `DELETE /study/groups/{id}/members/me`, `GET/POST /study/groups/{id}/sessions`, `PATCH/DELETE /study/groups/{id}/sessions/{sid}` |
| 6 | `GET/POST /lost-items?university={slug}`, `GET/PATCH /lost-items/{id}`, `POST /lost-items/{id}/images`, `DELETE /lost-items/{id}/images/{image_id}`, `GET/POST /lost-items/{id}/claims`, `PUT /lost-items/{id}/claims/{claim_id}`, `POST /lost-items/{id}/resolve` |
| 7 | `GET/POST /service-categories?university={slug}`, `GET/POST /services?university={slug}`, `GET/PATCH /services/{id}`, `GET/POST /services/{id}/requests`, `PUT /services/{id}/requests/{rid}`, `GET /users/me/services`, `GET /users/me/service-requests` |
| 8 | `GET /conversations`, `POST /conversations?university={slug}`, `GET /conversations/{id}`, `GET/POST /conversations/{id}/messages`, `POST /conversations/{id}/read` |
| 9 | `GET/POST /announcements?university={slug}`, `GET/PATCH/DELETE /announcements/{id}`, `POST /announcements/{id}/read` (admin CRUD delivered here; slice 13 adds moderation) |
| 10 | `GET /notifications`, `POST /notifications/{id}/read`, `POST /notifications/read-all`, `GET/PATCH /users/me/notification-preferences` |
| 11 | `POST /uploads`, `GET /media/{id}`, `DELETE /media/{id}`, `GET /users/me/media` |
| 12 | `GET /search?q=&type=resources\|groups\|lost\|services` |
| 13 | `POST /reports?university={slug}`, `GET /admin/reports?university={slug}`, `POST /admin/reports/{id}/resolve`, `POST /admin/universities/{id}/users/{uid}/suspend`, `GET /admin/audit-logs?university={slug}` |

Catalog endpoints use `/universities/{slug}/...`; resource, study, lost-found and service
endpoints use a required `university={slug}` query parameter for tenant-scoped
writes and listings instead of putting `university_id` in request bodies: the
tenant must always come from the URL and be checked against the caller's
membership. Detail endpoints derive the tenant from the persisted record and
re-check it for every write.

## 4. Tables by slice

1. `users`, `refresh_tokens`, `verification_tokens`
2. `universities`, `campuses`, `memberships`, `join_requests`
3. `faculties`, `courses`, `subjects`, `tags`
4. `resources`, `resource_tags`, `bookmarks`, `ratings` (`resource_files` deferred with slice 11 — no storage provider yet)
5. `study_partner_ads`, `partner_responses`, `study_groups`, `group_members`, `group_join_requests`, `study_sessions`
6. `lost_items`, `lost_item_images`, `lost_item_claims`
7. `service_categories`, `service_listings`, `service_requests`
8. `conversations`, `conversation_participants`, `messages`, `message_reads`
9. `announcements`, `announcement_reads`
10. `notifications`, `notification_preferences`
11. `media_assets`
13. `reports`, `moderation_actions`, `audit_logs`

## 5. Cross-cutting rules

- **Authentication:** JWT access tokens (short-lived, stateless) + opaque rotating
  refresh tokens stored hashed in the database so sessions are revocable.
- **Authorization:** a single dependency resolves the current user; role checks
  live in one place (`student`, `university_admin`, `moderator`, `super_admin`).
- **Tenancy:** tenant-scoped queries always filter by `university_id` from the
  caller's active membership, never from request payloads.
- **Validation:** Pydantic v2 schemas are the API contract; ORM objects are never
  returned directly.
- **Migrations:** Alembic is the only path that changes schema; every slice ships
  its migration.
- **Errors:** domain exceptions map to HTTP status codes in one handler, not in
  each route.
- **Privacy:** public user representations expose only id, display name and join
  date — never email.

## 6. Deferred

Realtime messaging (WebSockets), transactional email provider, object storage
provider, payments, full-text search engine, admin UI, rate limiting.

## 7. Definition of done for a slice

1. Migration applies cleanly (`alembic upgrade head`) and reverses (`downgrade`).
2. Tests cover happy path, authorization and the main failure modes.
3. OpenAPI schema documents every endpoint.
4. README/env templates updated if configuration changed.
5. Frontend types/client updated for the contract; UI only when its design is agreed.
