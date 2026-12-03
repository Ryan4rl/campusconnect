# CampusConnect — Handoff

_Last updated: 2026-12-01. Repo: https://github.com/Ryan4rl/campusconnect_

## Where things stand

All **13 planned slices are implemented** and committed locally. `main` is
**9 commits ahead** of `origin/main`; the push is blocked only by an invalid
GitHub token (see "Blocker" below).

| Commit | What |
|---|---|
| `eec10c8`–`1b19d71` | Scaffold + slices 1–5 (Auth, Universities, Catalog, Resources, Study) — already on GitHub |
| `9b198b0` | Slice 6 Lost & Found (started by OpenCode, finished and verified here) |
| `ed1db16` | Slice 7 Student Services |
| `bad8030` | Slice 8 Messaging |
| `eaf15b8` | Slice 9 Announcements |
| `c7d79bd` | Slice 10 Notifications |
| `d61f294` | Slice 11 Media & Files (metadata registry; signed uploads deferred) |
| `c814279` | Slice 12 Search & Discovery (no new tables) |
| `6a954e3` | Slice 13 Moderation & Admin |
| `a551815` | Fix batch from the multi-agent workflow review (see below) |

## Verified state

- Backend: **69 pytest tests pass** (`cd backend && .venv/bin/pytest`).
- Frontend: `npx tsc --noEmit`, ESLint and production build all clean.
- API surface: **77 OpenAPI paths**.
- Migrations: 13 Alembic revisions, single head `fb1ba728a924`;
  SQLite upgrade → downgrade → upgrade round-trip passes.
  A live PostgreSQL round-trip has **not** been run yet.
- Live design/roadmap docs: [`README.md`](README.md) and
  [`docs/architecture.md`](docs/architecture.md).

## Workflow review fix batch (`a551815`)

A 6-agent workflow review found authz/data-integrity blockers that the test
suite missed; all are fixed with regression tests:

- Announcements: audience-filtered notification fan-out, anonymous/expiry
  checks on detail reads, future-only `expires_at`.
- Lost & Found / Services: reopen reverts the accepted claim, closing rejects
  pending claims, decisions require an active listing, no re-request after
  acceptance, owners need an active membership.
- Moderation / Search: tenant-checked message/announcement report targets
  with real removal, suspend-author via report, self/admin suspend guards,
  status-filtered and wildcard-escaped search.
- Notifications / Messaging: flush-then-commit fan-out (no partial sends),
  active-membership message reads, `(created_at, id)` unread ordering.
- Audit FKs are `SET NULL`; announcement/media deletes are audit-logged;
  new `(listing, requester, status)` unique constraint on service requests.

Known leftovers (inferred, not probe-verified): the direct-conversation
dedup in messaging has no DB constraint, so concurrent creates could race.

## Blocker: GitHub push

`gh auth status` reports the `Ryan4rl` token invalid, so nothing since
slice 5 has reached GitHub. To publish all 9 commits:

```bash
gh auth login -h github.com
git -C /home/raleempire/Work/campusconnect push origin main
```

## Suggested next steps

1. Push (above), then run a live PostgreSQL migration round-trip:
   `cd backend && alembic upgrade head && alembic downgrade base && alembic upgrade head`.
2. ~~Build the frontend UI pages~~ — done 2026-12-01 (uncommitted): auth shell,
   home/university search, login/register, university workspace (join,
   announcements, resources, groups, lost & found, services with create
   forms), messages and notifications pages. Verified by production build
   plus a live smoke (backend on SQLite, `next start` on 127.0.0.1).
3. Deferred platform work from the roadmap: WebSocket messaging, storage
   provider for real uploads/signed URLs, transactional email, full-text
   search engine, rate limiting.
