# Project state

> Living context for agents. Update at the end of each meaningful coding session.
> **Last updated:** 2026-07-05

## Summary

Full-stack notes app with cookie-based JWT auth, role-based access (first user = admin), and a React frontend. Backend is FastAPI + PostgreSQL; frontend is CRA + React Router.

**Status:** Core building block fundamentals complete — ready to scaffold shopping-list app.

## Current focus

- Four fundamentals closed in app-builder (see Recent changes).
- **Next:** scaffold shopping-list repo from this template.

## Recent changes

- **Alembic-only schema:** removed `create_all()` from `main.py`; run `alembic upgrade head` before first start.
- **Consistent API envelope:** all routes return `{ success, data, message }` via `success_response`.
- **Refresh flow:** frontend `apiClient` retries on 401 via `/refresh` before logging out.
- **Integration tests:** `tests/test_api_integration.py` — signup → login → create note → list; refresh token path.
- Added `.env.example`.

## Architecture (short)

```
React (frontend/) → apiClient (unwraps envelope, auto-refresh)
                 → FastAPI (auth/, notes/, utils/)
                 → PostgreSQL (docker-compose + Alembic)
```

## Key files

| Area | Path |
|------|------|
| App entry | `main.py` |
| Auth | `auth/routes.py`, `auth/service.py`, `auth/dependencies.py` |
| Notes | `notes/routes.py`, `notes/service.py` |
| API envelope | `utils/responses.py` |
| API client | `frontend/src/api/client.js` |
| Integration tests | `tests/test_api_integration.py` |
| Migrations | `alembic/` |

## Decisions

- Cookie auth is the primary frontend path; bearer-token endpoints also exist.
- First registered user gets `role=admin`; everyone else is `user`.
- Schema changes via Alembic only — no `create_all()` on startup.
- All success responses use `success_response`; errors use `{ success: false, error }`.
- Tests use in-memory SQLite (`tests/conftest.py`), not Postgres.

## Known issues / gotchas

- `secure=True` on auth cookies may require HTTPS in some browsers — set `COOKIE_SECURE=false` in `.env` for local HTTP dev (see `.env.example`).
- Duplicate paths exist under `frontend/src/components/` and `frontend/src/src/` — prefer the top-level `components/` and `hooks/` dirs.

## Open questions

- None.

## Next steps

1. Create `shopping-list` repo, copy template patterns from app-builder.
2. Shopping list v1: one list per user, add/edit/delete/check items.
