# CampusConnect

A university student community platform: academic notes and learning resources,
study partners and study groups, lost-and-found, student services, messaging and
university announcements — designed to support multiple universities.

> **Status:** development environment only. No product features are implemented
> yet.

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
│   │   ├── services/          # API clients / data access
│   │   ├── types/             # Shared TypeScript types
│   │   └── lib/               # Framework-agnostic helpers
│   ├── public/                # Static assets
│   ├── package.json
│   └── .env.example
│
├── backend/                   # FastAPI application (independent)
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py        # Shared FastAPI dependencies
│   │   │   └── v1/            # Versioned routers and endpoints
│   │   ├── core/              # Settings, database engine, cross-cutting concerns
│   │   ├── models/            # SQLAlchemy ORM models
│   │   ├── schemas/           # Pydantic request/response schemas
│   │   ├── services/          # Business logic
│   │   └── main.py            # Application factory and ASGI entry point
│   ├── alembic/               # Migration environment (versions/ is empty for now)
│   ├── alembic.ini
│   ├── tests/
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

`DATABASE_URL` exists for managed databases and CI. When it is absent, the URL
is assembled at runtime from the `POSTGRES_*` variables, so credentials never
appear in source control.

### `frontend/.env.local`

| Variable              | Default                 | Purpose                  |
| --------------------- | ----------------------- | ------------------------ |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Base URL of the backend  |

Only `NEXT_PUBLIC_*` variables are exposed to the browser — never put secrets in
the frontend environment.

---

## Database and migrations

Alembic is configured but intentionally has **no migrations yet**: the domain
models do not exist. The migration environment reads the same settings as the
application (`app.core.config.settings`), so `alembic.ini` holds no credentials.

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

Current infrastructure endpoints:

| Method | Path                 | Description                          |
| ------ | -------------------- | ------------------------------------ |
| `GET`  | `/`                  | Service metadata                     |
| `GET`  | `/api/v1/health`     | Liveness probe                       |
| `GET`  | `/api/v1/health/ready` | Readiness probe (checks PostgreSQL) |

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
pytest                                  # run the test suite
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
