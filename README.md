# shopping-list

Full-stack shopping list app (FastAPI + React + PostgreSQL). Scaffolded from the app-builder template — auth and notes CRUD work today; list items are the next feature to build.

The first registered user becomes an **admin** with broader visibility across users and notes.

## Features

- **Authentication** — signup, login, logout via HTTP-only cookies with JWT access and refresh tokens
- **Notes CRUD** — create, read, update, and delete notes
- **Role-based access** — regular users see only their own notes; admins see all notes and can manage users
- **Dashboard** — summary counts and recent activity
- **Operational endpoints** — `/health` for liveness and admin-only `/metrics` for request tracking
- **Structured API** — consistent response envelope, global error handlers, and request logging with request IDs

## Tech stack

| Layer | Technology |
|-------|------------|
| Backend | Python, FastAPI, Uvicorn |
| Frontend | React (Create React App), React Router |
| Database | PostgreSQL 16 (Docker) |
| ORM / migrations | SQLAlchemy, Alembic |
| Auth | JWT, bcrypt, HTTP-only cookies |
| Tests | pytest |

## Architecture

```mermaid
flowchart TB
    subgraph Client["Browser"]
        UI["React SPA<br/>Login · Dashboard · Notes (temp)"]
        AuthCtx["AuthContext + apiClient"]
        UI --> AuthCtx
    end

    subgraph Backend["FastAPI (main.py)"]
        MW["Middleware<br/>CORS · logging · metrics"]
        Auth["auth/<br/>routes · service · dependencies"]
        Notes["notes/<br/>routes · service"]
        Utils["utils/<br/>responses · metrics · admin"]
        MW --> Auth
        MW --> Notes
        Auth --> Utils
        Notes --> Auth
    end

    subgraph Data["Persistence"]
        DB[("PostgreSQL")]
        Models["db/models<br/>User · Note"]
        Models --> DB
    end

    AuthCtx -->|"credentials: include<br/>/api/v1/*-cookie"| MW
    Auth --> Models
    Notes --> Models
```

### Request flow

1. The React app calls versioned API routes under `/api/v1` through a shared `apiClient` with `credentials: "include"`.
2. FastAPI middleware logs each request, attaches an `X-Request-ID` header, and records metrics.
3. Cookie-based endpoints validate the JWT from the `access_token` cookie (refresh via `/refresh` when needed).
4. The `auth` and `notes` service layers enforce ownership and admin rules before reading or writing through SQLAlchemy.
5. Responses use a shared `{ success, data, message, error }` envelope.

### Project structure

```
shopping-list/
├── main.py              # FastAPI app entry point
├── auth/                # Authentication routes, service, JWT helpers
├── notes/               # Notes CRUD routes and service
├── db/                  # SQLAlchemy models and session
├── utils/               # API responses, metrics, admin guards
├── alembic/             # Database migrations
├── tests/               # pytest suite
├── frontend/            # React SPA
├── docker-compose.yml   # PostgreSQL service
├── restart-backend.sh   # Start DB + backend
├── reset-backend.sh     # Wipe DB volumes + restart backend
└── restart-frontend.sh  # Start React dev server
```

## Getting started

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker

### 1. Environment variables

Copy `.env.example` to `.env` and adjust as needed:

```bash
cp .env.example .env
```

Or create a `.env` file in the project root manually:

```env
DATABASE_URL=postgresql://appuser:apppass@localhost:5432/appdb
SECRET_KEY=your-secret-key-here
ACCESS_TOKEN_EXPIRE_MINUTES=30
FRONTEND_URL=http://localhost:3000
```

Optional frontend override (defaults to `http://localhost:8000`):

```env
REACT_APP_API_BASE_URL=http://localhost:8000
```

### 2. Backend setup

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Apply migrations before first run:

```bash
alembic upgrade head
```

Start the database and backend:

```bash
./restart-backend.sh
```

The API runs at [http://127.0.0.1:8000](http://127.0.0.1:8000).

### 3. Frontend setup

```bash
cd frontend
npm install
cd ..
./restart-frontend.sh
```

The app runs at [http://localhost:3000](http://localhost:3000).

### Phone test (same Wi‑Fi) or NAS hosting

See [docs/LAN_AND_NAS.md](docs/LAN_AND_NAS.md). Quick start:

```bash
./scripts/lan-setup.sh           # prints your Mac IP + .env lines
./restart-backend-lan.sh       # terminal 1
./restart-frontend-lan.sh      # terminal 2
```

For NAS: `./scripts/build-for-nas.sh` and `deploy/nas/nginx.conf.example`.

### 4. First login

The **first user to sign up** is automatically assigned the `admin` role. Subsequent users receive the `user` role.

## API overview

All routes are prefixed with `/api/v1`.

| Area | Endpoints |
|------|-----------|
| Auth (cookie) | `POST /login-cookie`, `POST /logout-cookie`, `GET /me-cookie`, `POST /refresh` |
| Auth (bearer) | `POST /signup`, `POST /login`, `GET /me` |
| Users (admin) | `GET /users-cookie`, `PATCH /users-cookie/{user_id}/role`, `DELETE /users-cookie/{user_id}` |
| Notes | `GET /notes-cookie`, `POST /notes-cookie`, `PUT /notes-cookie/{note_id}`, `DELETE /notes-cookie/{note_id}` |
| List items | `GET /list-items-cookie`, `POST /list-items-cookie`, `PUT /list-items-cookie/{item_id}`, `DELETE /list-items-cookie/{item_id}` |
| Item sources | `POST /list-items-cookie/{item_id}/sources-cookie`, `PUT .../sources-cookie/{source_id}`, `DELETE .../sources-cookie/{source_id}` |
| Ops | `GET /health`, `GET /metrics` (admin only) |

## Tests

```bash
source venv/bin/activate
pytest
```

Tests use an in-memory SQLite database and do not require Docker.

## Scripts

| Script | Description |
|--------|-------------|
| `restart-backend.sh` | Free port 8000, start Postgres, run Uvicorn with reload |
| `reset-backend.sh` | Same as above but wipes Postgres volumes first |
| `restart-frontend.sh` | Free port 3000, run `npm start` in `frontend/` |

## Agent context (cross-session)

For AI-assisted development, this repo keeps a living state file agents read at session start and update at session end:

| File | Purpose |
|------|---------|
| [`AGENTS.md`](AGENTS.md) | Stable agent onboarding and session workflow |
| [`.cursor/PROJECT_STATE.md`](.cursor/PROJECT_STATE.md) | Current focus, recent changes, decisions, open questions |
| [`.cursor/rules/maintain-project-state.mdc`](.cursor/rules/maintain-project-state.mdc) | Cursor rule that enforces read/update behavior |
| [`.cursor/hooks.json`](.cursor/hooks.json) | Session hooks: inject context on start, remind to update state on stop |

`README.md` holds durable documentation; `PROJECT_STATE.md` holds volatile session-to-session context.

### Hooks

| Event | Script | Purpose |
|-------|--------|---------|
| `sessionStart` | `.cursor/hooks/session-start.sh` | Inject read reminder + init session tracking |
| `afterFileEdit` | `.cursor/hooks/track-edits.sh` | Record edited files |
| `stop` | `.cursor/hooks/remind-update-state.sh` | One follow-up if state file was not updated after edits |
| `sessionEnd` | `.cursor/hooks/session-end.sh` | Write session audit log (local only, gitignored) |

Session audit logs live in `.cursor/.hook_state/sessions/`. Restart Cursor if hooks do not load after adding `hooks.json`.
