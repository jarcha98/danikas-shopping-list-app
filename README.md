# Wishlist (shopping list)

Full-stack wishlist / shopping-list app (FastAPI + React + PostgreSQL). Track products, store links, and prices; get alerts when deals drop.

The first registered user becomes an **admin**. Signup requires email verification before login.

## Features

- **Wishlist / My List** — add items manually, from a product URL, or via product search; categories, drafts, check/clear, and item detail
- **Store links & prices** — multiple sources per item, price watch readiness, manual/scheduled price checks, was-price vs current (↓ / ↑ / —)
- **Product search** — DuckDuckGo → Brave → Serper cascade (`search_providers/`); rate limits and optional paid API keys
- **Auth** — email signup + verification, password rules, forgot/reset password, change password, HTTP-only cookie JWTs, optional passkeys (WebAuthn / Face ID on HTTPS)
- **Email alerts** — optional SMTP price alerts and daily deal summary
- **Admin** — user/role management, metrics, theme studio; portable admin UI kit under `frontend/src/admin/`
- **PWA polish** — install prompt, service worker, app badge helpers
- **LAN / NAS deploy** — phone-on-Wi‑Fi scripts and Synology-oriented compose/nginx docs
- **Structured API** — `{ success, data, message, error }` envelope, request IDs, `/health` and admin `/metrics`

## Screenshots

Example views of the main screens. Images live in [`docs/screenshots/`](docs/screenshots/).

### Log in

Sign in with email/username and password (passkeys / Face ID appear when the browser supports them).

![Log in](docs/screenshots/01-login.png)

**What it’s for:** get back into your wishlist after signup and email verification.

### Sign up

Create an account with email and a strong password. You’ll verify email before the first login.

![Sign up](docs/screenshots/02-signup.png)

**What it’s for:** onboarding new users; the first account on an empty database becomes admin.

### Forgot password

Request a reset link by email, then set a new password on the reset page.

![Forgot password](docs/screenshots/03-forgot-password.png)

**What it’s for:** account recovery without admin intervention.

### My List

The home screen: add by name, paste a store URL, or search stores; filter by category; see price watch status (↓ lower / ↑ higher / — same) and “Needs setup” items.

![My List](docs/screenshots/04-my-list.png)

**What it’s for:** day-to-day browsing and managing everything you’re eyeing.

### Item detail

Edit name, target price, category, and notes; manage store links; check or refresh prices for alerts.

![Item detail](docs/screenshots/05-item-detail.png)

**What it’s for:** set up watching on a single product and keep store sources up to date.

### Overview

Personal dashboard: item counts, on-sale count, price-alert email prefs, password and passkey settings.

![Overview](docs/screenshots/06-overview.png)

**What it’s for:** account settings and a quick health check of your list.

### Admin (household)

Admins see household-wide stats, recent activity across users, plus Users & roles and Themes.

![Admin household](docs/screenshots/07-admin.png)

**What it’s for:** ops for a small household or tester group (not end-user shopping).

> Auth screens above were captured from a running instance. My List, Item detail, Overview, and Admin use the live app styles with sample data (see `docs/screenshot-fixtures/`) so the README stays reproducible without a seeded database.

## Tech stack

| Layer | Technology |
|-------|------------|
| Backend | Python, FastAPI, Uvicorn |
| Frontend | React (Create React App), React Router |
| Database | PostgreSQL 16 (Docker) |
| ORM / migrations | SQLAlchemy, Alembic |
| Auth | JWT, bcrypt, HTTP-only cookies, WebAuthn passkeys |
| Tests | pytest |

## Architecture

```mermaid
flowchart TB
    subgraph Client["Browser"]
        UI["React SPA<br/>My List · Detail · Dashboard · Admin"]
        AuthCtx["AuthContext + apiClient"]
        UI --> AuthCtx
    end

    subgraph Backend["FastAPI (main.py)"]
        MW["Middleware<br/>CORS · logging · metrics"]
        Auth["auth/<br/>email · passkeys · password reset"]
        List["list_items/<br/>CRUD · search · prices · alerts"]
        Search["search_providers/<br/>DDG · Brave · Serper"]
        Notes["notes/<br/>legacy CRUD"]
        Utils["utils/<br/>responses · email · admin"]
        MW --> Auth
        MW --> List
        MW --> Notes
        List --> Search
        Auth --> Utils
        List --> Auth
    end

    subgraph Data["Persistence"]
        DB[("PostgreSQL")]
        Models["db/models<br/>User · ListItem · Source · Note"]
        Models --> DB
    end

    AuthCtx -->|"credentials: include<br/>/api/v1/*-cookie"| MW
    Auth --> Models
    List --> Models
    Notes --> Models
```

### Request flow

1. The React app calls versioned API routes under `/api/v1` through a shared `apiClient` with `credentials: "include"`.
2. FastAPI middleware logs each request, attaches an `X-Request-ID` header, and records metrics.
3. Cookie-based endpoints validate the JWT from the `access_token` cookie (refresh via `/refresh` when needed). Session version bumps invalidate old cookies after password change/reset.
4. `auth` and `list_items` services enforce ownership (My List is per-user; admins manage users elsewhere).
5. Responses use a shared `{ success, data, message, error }` envelope.

### Project structure

```
wishlist/
├── main.py                 # FastAPI app entry point
├── auth/                   # Signup, verification, passkeys, password reset
├── list_items/             # Wishlist CRUD, URL import, search, prices, alerts
├── search_providers/       # Reusable DDG → Brave → Serper cascade
├── notes/                  # Legacy notes CRUD (still mounted)
├── db/                     # SQLAlchemy models and session
├── utils/                  # API responses, email, metrics, admin guards
├── alembic/                # Database migrations
├── tests/                  # pytest suite
├── frontend/               # React SPA (My List, detail, admin, PWA)
├── scripts/                # LAN setup, NAS build, promote_admin, verify_user
├── deploy/nas/             # Synology compose + nginx examples
├── docs/LAN_AND_NAS.md     # Phone LAN + NAS hosting guide
├── docker-compose.yml      # Local PostgreSQL
├── restart-backend.sh      # Start DB + backend
├── restart-frontend.sh     # Start React (loads setupProxy for cookies)
└── restart-*-lan.sh        # Same, bound for phone-on-Wi‑Fi testing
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

Core variables:

```env
DATABASE_URL=postgresql://appuser:apppass@localhost:5432/appdb
SECRET_KEY=change-me-to-a-long-random-string
ACCESS_TOKEN_EXPIRE_MINUTES=30
FRONTEND_URL=http://localhost:3000
COOKIE_SECURE=false
COOKIE_SAMESITE=lax
```

Optional (see `.env.example` for full list):

| Area | Variables |
|------|-----------|
| Price scheduler | `PRICE_CHECK_ENABLED`, `PRICE_CHECK_INTERVAL_HOURS` |
| Email alerts | `EMAIL_ALERTS_ENABLED`, `SMTP_*`, `DAILY_SUMMARY_*` |
| Passkeys | `WEBAUTHN_RP_ID`, `WEBAUTHN_RP_NAME` |
| Store search | `BRAVE_SEARCH_API_KEY`, `SERPER_API_KEY`, `PRODUCT_SEARCH_*` |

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

The API runs at [http://127.0.0.1:8000](http://127.0.0.1:8000). Health: `GET /health` should report `"app": "shopping-list"`.

### 3. Frontend setup

```bash
cd frontend
npm install
cd ..
./restart-frontend.sh
```

Use `./restart-frontend.sh` (not a bare `npm start` from an old shell) so `setupProxy.js` loads and cookie auth works on `:3000`.

The app runs at [http://localhost:3000](http://localhost:3000).

### Phone test (same Wi‑Fi) or NAS hosting

See [docs/LAN_AND_NAS.md](docs/LAN_AND_NAS.md). Quick start:

```bash
./scripts/lan-setup.sh         # prints your Mac IP + .env lines
./restart-backend-lan.sh       # terminal 1
./restart-frontend-lan.sh      # terminal 2
```

For NAS: `./scripts/build-for-nas.sh` and files under `deploy/nas/` (see [deploy/nas/README.md](deploy/nas/README.md)).

### 4. First login

1. Sign up with email — you will **not** be logged in until the address is verified.
2. Complete email verification, then log in.
3. The **first user** on an empty database is automatically assigned the `admin` role.

Rescue / promote admin: `python scripts/promote_admin.py --list` or `--username you`.

## API overview

All routes are prefixed with `/api/v1`.

| Area | Endpoints (representative) |
|------|----------------------------|
| Auth | `POST /signup`, `/verify-email`, `/resend-verification`, `/forgot-password`, `/reset-password`, `/login`, `/login-cookie`, `/logout-cookie`, `/refresh`, `/me-cookie` |
| Passkeys | `POST /passkey/register/options`, `/passkey/register/verify`, `/passkey/login/options`, `/passkey/login/verify` |
| Profile | `PUT /profile-cookie`, `POST /change-password-cookie` |
| Users (admin) | `GET /users-cookie`, `PATCH /users-cookie/{id}/role`, `DELETE /users-cookie/{id}` |
| List items | `GET/POST /list-items-cookie`, `PUT/DELETE /list-items-cookie/{id}`, `POST .../from-url`, `POST .../search-products`, `POST .../enrich-search-results`, `POST .../clear-checked`, `POST .../check-prices-cookie` |
| Item sources | `POST/PUT/DELETE .../sources-cookie`, `POST .../check-price-cookie`, `POST .../fetch-image-cookie`, `POST .../refresh-from-source-cookie` |
| Notes (legacy) | `GET/POST/PUT/DELETE /notes-cookie` |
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
| `restart-frontend.sh` | Free port 3000, run `npm start` in `frontend/` (with proxy) |
| `restart-backend-lan.sh` / `restart-frontend-lan.sh` | LAN-bound variants for phone testing |
| `scripts/lan-setup.sh` | Print LAN IP and suggested `.env` lines |
| `scripts/build-for-nas.sh` | Production frontend build for NAS deploy |
| `scripts/promote_admin.py` | List / promote / demote admin users |
| `scripts/verify_user.py` | Mark a user email as verified (dev/ops helper) |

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
