# CampusConnect

A university student community platform with a Next.js web UI: academic notes and learning resources,
study partners and study groups, lost-and-found, student services, messaging and
university announcements — designed to support multiple universities.

> **Status:** development environment + **slices 1–13** (Identity & Auth;
> Universities & Membership; Academic Catalog; Learning Resources; Study Partners
> & Groups; Lost & Found; Student Services; Messaging; Announcements; Notifications; Media &
> Files; Search; Moderation & Admin). All 13 planned slices are implemented. The delivery plan lives in
> [`docs/architecture.md`](docs/architecture.md).

---

## Table of contents

1. [Stack](#stack)
2. [Project structure](#project-structure)
3. [Prerequisites](#prerequisites)
4. [Quick start](#quick-start)
5. [Environment variables](#environment-variables)
6. [Database and migrations](#database-and-migrations)
7. [API documentation](#api-documentation)
8. [Useful commands](#useful-commands)
9. [Conventions](#conventions)
10. [Troubleshooting](#troubleshooting)
11. [License](#license)

---

## Stack

| Layer      | Technology                                                        |
| ---------- | ----------------------------------------------------------------- |
| Frontend   | Next.js 16 (App Router), React 19, TypeScript (strict), Tailwind CSS 4, ESLint |
| Backend    | Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2, Uvicorn          |
| Database   | PostgreSQL 18, Alembic migrations                                 |
| Dev tooling| Git, npm, Python virtualenv, `.env` files, OpenAPI/Swagger        |

Frontend and backend are fully independent services that communicate over HTTP;
neither has build-time knowledge of the other.

---

## Project structure

```text
campusconnect/
├── frontend/                  # Next.js application (independent)
│   ├── src/
│   │   ├── app/               # App Router routes, layouts, global styles
│   │   ├── components/        # Reusable UI components
│   │   ├── hooks/             # Custom React hooks
│   │   ├── services/          # Typed clients (auth, university, membership, catalog, resource, study, lostFound, service, messaging, announcement, notification, media, search, moderation)
│   │   ├── types/             # Shared TypeScript types (one file per slice)
│   │   └── lib/               # Framework-agnostic helpers (api.ts)
│   ├── public/                # Static assets
│   ├── package.json
│   └── .env.example
│
├── backend/                   # FastAPI application (independent)
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py        # Shared FastAPI dependencies
│   │   │   └── v1/            # Versioned routers and endpoints
│   │   ├── core/              # Settings, database, security, errors
│   │   ├── models/            # ORM models (auth, tenancy, catalog, resources, study, lost-found, services, messaging, announcements, notifications, media, search, moderation)
│   │   ├── schemas/           # Pydantic request/response schemas
│   │   ├── services/          # Business logic (auth, email, tenancy, catalog, resources, study, lost-found, services, messaging, announcements, notifications, media, search, moderation)
│   │   └── main.py            # Application factory and ASGI entry point
│   ├── alembic/               # Migration environment and versions
│   ├── alembic.ini
│   ├── tests/                 # pytest suite (runs on SQLite, no DB required)
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── .env.example
│
├── database/                  # Local PostgreSQL via Docker Compose
│   └── docker-compose.yml
├── docs/                      # Architecture and product documentation
├── scripts/                   # Developer automation
├── .gitignore
├── README.md
└── LICENSE
```

---

## Prerequisites

Verified on the setup machine:

| Tool        | Version used | Minimum |
| ----------- | ------------ | ------- |
| Python      | 3.11.18      | 3.11    |
| Node.js     | 26.13.1      | 20.9    |
| npm         | 11.20.0      | 10      |
| Git         | 2.56.0       | 2.30    |
| PostgreSQL  | 18.6 (client) | 14     |

Python 3.11 is used for the backend virtualenv because it has the widest wheel
coverage for the pinned dependencies. Newer interpreters are not required.

---

## Quick start

### 1. Backend

```bash
cd backend

python3.11 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements-dev.txt   # runtime + test dependencies

cp .env.example .env               # then set POSTGRES_PASSWORD
```

Start the API:

```bash
uvicorn app.main:app --reload --port 8000
```

- API: <http://localhost:8000>
- Swagger UI: <http://localhost:8000/docs>
- ReDoc: <http://localhost:8000/redoc>
- OpenAPI JSON: <http://localhost:8000/openapi.json>

### 2. Frontend

```bash
cd frontend

npm install                        # already done once, safe to repeat

cp .env.example .env.local         # adjust NEXT_PUBLIC_API_URL if needed

npm run dev
```

App: <http://localhost:3000>

### 3. PostgreSQL

The backend needs a reachable PostgreSQL instance. The simplest local option:

```bash
# Requires Docker and membership in the "docker" group
cp backend/.env.example backend/.env    # set POSTGRES_PASSWORD
docker compose -f database/docker-compose.yml up -d
```

Check it:

```bash
docker compose -f database/docker-compose.yml ps
```

If you prefer a native PostgreSQL server, create the role and database that
match `backend/.env` and start the service — the application only needs the
`POSTGRES_*` values from that file.

Apply migrations once the database is reachable:

```bash
cd backend && alembic upgrade head
```

---

## Environment variables

Templates are committed; real files are git-ignored.

### `backend/.env`

| Variable                | Default                     | Purpose                                              |
| ----------------------- | --------------------------- | ---------------------------------------------------- |
| `ENVIRONMENT`           | `local`                     | `local` \| `staging` \| `production`                 |
| `DEBUG`                 | `true`                      | Enables SQL echo and verbose behaviour               |
| `API_V1_PREFIX`         | `/api/v1`                   | Mount point for versioned routers                    |
| `BACKEND_CORS_ORIGINS`  | `http://localhost:3000,...` | Comma-separated allowed browser origins              |
| `POSTGRES_HOST`         | `localhost`                 | Database host                                        |
| `POSTGRES_PORT`         | `5432`                      | Database port                                        |
| `POSTGRES_USER`         | `campusconnect`             | Database role                                        |
| `POSTGRES_PASSWORD`     | *(empty)*                   | Database password — **required locally**             |
| `POSTGRES_DB`           | `campusconnect`             | Database name                                        |
| `DATABASE_URL`          | *(unset)*                   | Full SQLAlchemy URL; overrides every `POSTGRES_*`    |
| `SECRET_KEY`            | *(empty)*                   | JWT signing key — **required outside `local`**       |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15`                  | Access token lifetime                                |
| `REFRESH_TOKEN_EXPIRE_DAYS`   | `30`                  | Refresh token lifetime                               |
| `EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS` | `24`        | Verification link lifetime                           |
| `PASSWORD_RESET_TOKEN_EXPIRE_HOURS`     | `2`         | Reset link lifetime                                  |
| `PASSWORD_MIN_LENGTH`   | `8`                         | Minimum password length                              |
| `FRONTEND_BASE_URL`     | `http://localhost:3000`     | Base URL used to build links in emails               |
| `EMAIL_BACKEND`         | `console`                   | Prints emails (verification/reset links) to the log  |

`DATABASE_URL` exists for managed databases and CI. When it is absent, the URL
is assembled at runtime from the `POSTGRES_*` variables, so credentials never
appear in source control.

`SECRET_KEY` is validated at startup: staging/production refuse to boot without
at least 32 characters, while `local` generates an ephemeral key and warns
(tokens then do not survive a server restart). Generate one with:

```bash
openssl rand -hex 32
```

### `frontend/.env.local`

| Variable              | Default                 | Purpose                  |
| --------------------- | ----------------------- | ------------------------ |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Base URL of the backend  |

Only `NEXT_PUBLIC_*` variables are exposed to the browser — never put secrets in
the frontend environment.

---

## Database and migrations

Thirteen revisions are committed (slice 12 adds no tables), one per delivered slice. The migration environment
reads the same settings as the application (`app.core.config.settings`), so
`alembic.ini` holds no credentials. Use `--sql` to inspect generated PostgreSQL
DDL without a running database.

```bash
cd backend
source .venv/bin/activate

alembic current                      # show applied revision
alembic revision --autogenerate -m "add <model>"   # create a migration
alembic upgrade head                 # apply migrations
alembic downgrade -1                 # roll back one revision
alembic upgrade head --sql           # print SQL without a database
```

`alembic.ini` uses a date-prefixed `file_template` and `%(here)s` on
`prepend_sys_path`, so migrations can be generated from any working directory.

---

## API documentation

Swagger UI is served at `/docs`, ReDoc at `/redoc`, and the raw schema at
`/openapi.json`. The schema is generated by FastAPI from the Pydantic models —
keep docstrings and `response_model` declarations accurate and the docs stay
accurate.

Current endpoints (slices 1–13; 77 documented paths):

| Method | Path                              | Description                                   |
| ------ | --------------------------------- | --------------------------------------------- |
| `GET`  | `/`                               | Service metadata                              |
| `GET`  | `/api/v1/health`                  | Liveness probe                                |
| `GET`  | `/api/v1/health/ready`            | Readiness probe (checks PostgreSQL)           |
| `POST` | `/api/v1/auth/register`           | Create an account, sends verification link    |
| `POST` | `/api/v1/auth/login`              | Email + password → access/refresh tokens      |
| `POST` | `/api/v1/auth/refresh`            | Rotate refresh token (old one is revoked)     |
| `POST` | `/api/v1/auth/logout`             | Revoke a refresh token                        |
| `POST` | `/api/v1/auth/verify-email`       | Consume an email-verification token           |
| `POST` | `/api/v1/auth/password/reset-request` | Request a reset link (always 202)         |
| `POST` | `/api/v1/auth/password/reset`     | Set a new password, ends all sessions         |
| `GET`  | `/api/v1/users/me`                | Own profile (authenticated)                   |
| `PATCH`| `/api/v1/users/me`                | Update own display name                       |
| `GET`  | `/api/v1/users/{id}`              | Public profile (no email exposed)             |
| `GET`  | `/api/v1/universities`            | Paginated list of universities                |
| `POST` | `/api/v1/universities`            | Register a university (creator becomes admin) |
| `GET`  | `/api/v1/universities/{slug}`     | Read a university                             |
| `GET`  | `/api/v1/universities/{slug}/campuses` | List campuses                           |
| `POST` | `/api/v1/universities/{slug}/campuses` | Add a campus (admin only)               |
| `POST` | `/api/v1/universities/{slug}/join-requests` | Apply to join                    |
| `GET`  | `/api/v1/users/me/memberships`    | My university memberships                     |
| `POST` | `/api/v1/admin/universities/{id}/join-requests/{rid}/approve`  | Approve (admin only) |
| `POST` | `/api/v1/admin/universities/{id}/join-requests/{rid}/reject`   | Reject (admin only)  |
| `GET|POST` | `/api/v1/universities/{slug}/faculties`             | List / add faculties (admin writes) |
| `GET|POST` | `/api/v1/universities/{slug}/courses`               | Paginated courses / add course |
| `GET`  | `/api/v1/courses/{id}`                              | Read a course                             |
| `GET|POST` | `/api/v1/courses/{id}/subjects`                  | List / add subjects (admin writes) |
| `GET`  | `/api/v1/subjects/{id}`                             | Read a subject                            |
| `GET|POST` | `/api/v1/universities/{slug}/tags`               | List / add tags (admin writes)    |
| `GET`  | `/api/v1/resources?university={slug}`             | Paginated resources (filters: course, subject, tag, q) |
| `POST` | `/api/v1/resources?university={slug}`             | Share a note (active member)      |
| `GET|PATCH` | `/api/v1/resources/{id}`                     | Read / edit (author or admin)     |
| `DELETE` | `/api/v1/resources/{id}`                        | Soft-delete (author or admin)     |
| `GET`  | `/api/v1/resources/{id}/download`                | Count a download and return its payload |
| `PUT|DELETE` | `/api/v1/resources/{id}/bookmark`          | Save / remove a bookmark          |
| `PUT|DELETE` | `/api/v1/resources/{id}/rating`            | Set / remove a 1–5 rating         |
| `GET`  | `/api/v1/users/me/bookmarks`                     | My bookmarked resources           |
| `GET|POST` | `/api/v1/study/partners?university={slug}`    | List / post partner ads (member writes) |
| `GET|PATCH` | `/api/v1/study/partners/{id}`               | Read / edit an ad (author only)   |
| `GET|POST` | `/api/v1/study/partners/{id}/responses`     | List (author) / respond (member)  |
| `PUT`  | `/api/v1/study/partners/{id}/responses/{rid}`  | Accept or decline (ad author)     |
| `GET|POST` | `/api/v1/study/groups?university={slug}`    | List / create groups (member writes) |
| `GET|PATCH` | `/api/v1/study/groups/{id}`                | Read / edit (owner or admin)      |
| `GET`  | `/api/v1/study/groups/{id}/members`             | List group members                |
| `GET|POST` | `/api/v1/study/groups/{id}/join-requests`   | Review (owner) / apply (member)   |
| `PUT`  | `/api/v1/study/groups/{id}/join-requests/{rid}` | Approve / reject (owner or admin) |
| `DELETE` | `/api/v1/study/groups/{id}/members/me`        | Leave a group                     |
| `GET|POST` | `/api/v1/study/groups/{id}/sessions`        | List / schedule sessions (members) |
| `PATCH|DELETE` | `/api/v1/study/groups/{id}/sessions/{sid}` | Edit / cancel (creator or owner)  |
| `GET|POST` | `/api/v1/lost-items?university={slug}`       | List / report items (member writes) |
| `GET|PATCH` | `/api/v1/lost-items/{id}`                  | Read / edit (reporter or admin)   |
| `POST` | `/api/v1/lost-items/{id}/images`               | Attach an image link (max 5)      |
| `DELETE` | `/api/v1/lost-items/{id}/images/{image_id}`   | Remove an image link              |
| `GET|POST` | `/api/v1/lost-items/{id}/claims`           | Review (reporter) / claim (member) |
| `PUT`  | `/api/v1/lost-items/{id}/claims/{claim_id}`   | Accept / reject a claim           |
| `POST` | `/api/v1/lost-items/{id}/resolve`             | Resolve directly (reporter or admin) |
| `GET`  | `/api/v1/service-categories?university={slug}` | List service categories           |
| `POST` | `/api/v1/service-categories?university={slug}` | Add a category (admin only)       |
| `GET|POST` | `/api/v1/services?university={slug}`       | List / create listings (member writes) |
| `GET|PATCH` | `/api/v1/services/{id}`                  | Read / edit (provider or admin)   |
| `GET|POST` | `/api/v1/services/{id}/requests`         | Review (provider) / request (member) |
| `PUT`  | `/api/v1/services/{id}/requests/{rid}`     | Accept / reject a request         |
| `GET`  | `/api/v1/users/me/services`                | My service listings               |
| `GET`  | `/api/v1/users/me/service-requests`        | Service requests I sent           |
| `GET`  | `/api/v1/conversations`                    | My conversations                  |
| `POST` | `/api/v1/conversations?university={slug}` | Start a conversation              |
| `GET`  | `/api/v1/conversations/{id}`               | Read a conversation (participant) |
| `GET|POST` | `/api/v1/conversations/{id}/messages`  | List / send messages (participant) |
| `POST` | `/api/v1/conversations/{id}/read`          | Mark conversation as read         |
| `GET|POST` | `/api/v1/announcements?university={slug}` | List / publish (admin writes)   |
| `GET|PATCH|DELETE` | `/api/v1/announcements/{id}`   | Read / edit / delete (admin writes) |
| `POST` | `/api/v1/announcements/{id}/read`          | Mark announcement as read         |
| `GET`  | `/api/v1/notifications`                    | My notifications                  |
| `POST` | `/api/v1/notifications/{id}/read`          | Mark a notification as read       |
| `POST` | `/api/v1/notifications/read-all`           | Mark all notifications as read    |
| `GET|PATCH` | `/api/v1/users/me/notification-preferences` | Notification preferences   |
| `POST` | `/api/v1/uploads`                          | Register an uploaded asset        |
| `GET|DELETE` | `/api/v1/media/{id}`                 | Read / delete a media asset       |
| `GET`  | `/api/v1/users/me/media`                   | My media assets                   |
| `GET`  | `/api/v1/search?university={slug}&q=`      | Search resources/groups/lost/services |
| `POST` | `/api/v1/reports?university={slug}`        | Report content (active member)    |
| `GET`  | `/api/v1/admin/reports?university={slug}`  | List reports (admin only)         |
| `POST` | `/api/v1/admin/reports/{id}/resolve`       | Resolve a report (admin only)     |
| `POST` | `/api/v1/admin/universities/{id}/users/{uid}/suspend` | Suspend a member (admin) |
| `GET`  | `/api/v1/admin/audit-logs?university={slug}` | Audit log (admin only)          |

### Multi-university model

- **Self-serve tenants:** any authenticated user may register a university; they
  become its first `university_admin` with a verified membership. There is no
  hidden superuser bootstrap.
- **Joining:** students submit a join request, optionally with a student email.
  When the university defines `email_domain`, that address is required and
  checked against the domain; approval marks the membership `student_verified`.
- **Tenant-scoped authorisation:** every admin action resolves the caller's
  membership for the *specific* university id. An admin of university A cannot
  approve requests for university B.
- **Memberships** are unique per `(user, university)`; suspended/active status
  and role are checked in one dependency before any scoped action.

### Academic catalog

Faculties → courses → subjects form a three-level tree, with university-scoped
tags as shared labels for the resource and study slices to come. Reads are
public; writes require an admin membership on the university named in the URL.
Codes are normalised to uppercase, tag slugs are generated from names, and all
duplicates are rejected within their tenant.

### Learning resources

Notes are either external `link`s or inline `text` — file uploads stay in the
Media & Files slice, so no storage provider is chosen prematurely. Listings and
creation take a required `university={slug}` query parameter: the tenant comes
from the URL, and writes additionally verify an **active membership** in that
university. Course, subject and tag references must all belong to the same
tenant. Public reads expose the author's public profile, average rating and the
viewer's own bookmark/rating state when authenticated.

Only the author or a university admin may edit or soft-delete a resource.
Bookmarks are private, ratings are one per user and resource, and the download
endpoint is the single place that records usage — it will return signed file
URLs once the media slice lands.

### Study partners & groups

Partner ads and groups are university-scoped: listings and creation use a
required `university={slug}` query parameter, and every write verifies an active
membership in that tenant. Course references are checked against the same
university. Ads may be online, in-person or either; exactly one response per
ad/responder is allowed, and the ad author reviews them — accepting one closes
the ad and declines the other pending responses.

Group creators become the owner. Members apply through join requests, which the
owner (or university admin) approves while capacity allows. Sessions are
scheduled by members and edited by their creator, the group owner or an admin.
If the owner leaves, the longest-standing remaining member is promoted; if the
group becomes empty it is deactivated instead of deleted.

### Lost & found

Reports are `lost` or `found` and carry a category, location and
timezone-aware occurrence time. Listings use a required `university={slug}`
query parameter; reporting, claims and review require an active membership in
that tenant. Image links are metadata only (max five per item) — binary uploads
wait for the media slice.

Claims are private to the reporter (and university admins) and unique per item
and claimant. Accepting one resolves the item and rejects the other pending
claims; a reporter can also resolve directly when a handover happened offline.
Resolved items can be reopened and later closed. No phone numbers or emails are
stored on reports — conversation belongs to the messaging slice.

### Student services

Categories are university-scoped and admin-managed (slug generated from the
name, duplicates rejected). Listings use a required `university={slug}` query
parameter; creating one and sending contact requests require an active
membership in that tenant, and the category must belong to the same
university. Price is free-form text (`price_text`) — payments stay deferred.

Only the provider or a university admin may edit a listing or review its
requests. Requests are private to the provider (and admins); a pending
duplicate is rejected, but a rejected requester may ask again. Paused or
closed listings accept no new requests, and accepting a request does not
close the listing — a provider may serve many students.

### Messaging

Conversations are university-scoped: every participant must be an active
member of the tenant named by the required `university={slug}` query
parameter. A 1:1 conversation is idempotent — starting it again returns the
existing thread; larger sets become group conversations. Only participants
may read or send messages, read state is a per-user cursor, and listings
expose an unread count. REST only; WebSockets stay deferred.

### Announcements

Admin-published and university-scoped, with audience targeting (`all`,
`students`, `admins`), pinning and optional expiry — expired items are
hidden. Targeting is enforced on both lists and detail reads, and read state
is a per-user row; marking read requires an active membership and is
idempotent.

### Notifications

In-app only (email/push stay deferred). Sending a message notifies the other
participants, publishing an announcement notifies active members, and a
service request notifies the provider — each honouring the recipient's
per-type preferences. Notifications are private: reading another user's
notification returns 404.

### Media & files

Metadata registry only: clients register an external http(s) URL with a
filename, content type (images, video, audio, PDF, text) and optional size —
no storage provider is chosen yet, so there are no signed URLs. Tenant-tagged
assets require an active membership; only the owner or a university admin
may delete.

### Search & discovery

One tenant-scoped `GET /search` over resources, study groups, lost items and
service listings (optional `type` filter), using ILIKE matching — a full-text
engine stays deferred. Soft-deleted resources and inactive groups are excluded.

### Moderation & admin

Any active member may report resources, lost items or service listings;
reports for other types are accepted without a tenant existence check.
University admins list and resolve reports — dismissing keeps the content,
`remove_content` soft-deletes a resource or closes a lost item / listing —
and may suspend a member (which blocks tenant-scoped writes). Every
resolution and suspension is written to the tenant audit log.

### Authentication model

- **Access tokens** are short-lived JWTs (HS256) carrying only the user id.
  Clients send them as `Authorization: Bearer <token>`. In Swagger UI use the
  **Authorize** button.
- **Refresh tokens** are opaque random strings stored as SHA-256 digests, so a
  database leak cannot mint sessions. They rotate on every use; replaying a
  consumed token is treated as theft and revokes every session for that user.
- **Passwords** are hashed with Argon2id (`pwdlib`). Login does a dummy hash
  check for unknown emails so response timing does not reveal registered users.
- **Email links** (verification, password reset) are printed to the backend log
  because `EMAIL_BACKEND=console`. The tokens are single-use and expiring.

---

## Useful commands

### Frontend

```bash
npm run dev      # development server (Turbopack)
npm run build    # production build
npm run start    # serve the production build
npm run lint     # ESLint
npx tsc --noEmit # type-check without emitting
```

### Backend

```bash
pytest                                  # run the test suite (SQLite, no PostgreSQL needed)
uvicorn app.main:app --reload --port 8000
alembic upgrade head
pip freeze > requirements.lock.txt      # optional full lock for deployments
```

---

## Conventions

- **Strict TypeScript** (`strict: true`) — no implicit `any`, no unchecked nulls.
- **Layered backend:** routers (`app/api`) → services (`app/services`) → models
  (`app/models`). Routers validate and delegate; business logic stays in
  services; database access stays in models/session.
- **Pydantic schemas** are the API contract; ORM models are never returned
  directly.
- **Settings** come from `app.core.config.settings` (cached), never from
  `os.environ` scattered through the code.
- **Migrations** are the only way schema changes reach a database.
- **No secrets in Git.** `.env` files are ignored; `.env.example` files document
  every supported variable.
- **Keep the services independent** — the frontend talks to the backend over
  HTTP using `NEXT_PUBLIC_API_URL`.

---

## Troubleshooting

**`permission denied ... /var/run/docker.sock`**
Add your user to the `docker` group (`sudo usermod -aG docker "$USER"`), then log
out and back in.

**`connection refused` on port 5432**
No PostgreSQL server is running. Start the Compose service or a native server
and confirm with `pg_isready -h localhost -p 5432`.

**`/api/v1/health/ready` returns 503**
The API is running but cannot reach PostgreSQL — check `backend/.env`.

**Port already in use**
`uvicorn app.main:app --port 8001` and set `NEXT_PUBLIC_API_URL` accordingly.

---

## License

[MIT](LICENSE)
