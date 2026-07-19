# Agent guide

Read this file at the start of every coding session. For current project state, also read [`.cursor/PROJECT_STATE.md`](.cursor/PROJECT_STATE.md).

## Quick orientation

**shopping-list** is a full-stack shopping list app (scaffolded from app-builder):

- **Backend:** FastAPI (`main.py`), PostgreSQL, SQLAlchemy, Alembic
- **Frontend:** React CRA SPA in `frontend/`
- **Auth:** HTTP-only cookie JWTs; first signup becomes `admin`
- **API prefix:** `/api/v1`
- **Identify:** UI header says "Shopping List"; `/health` returns `"app": "shopping-list"`

See [README.md](README.md) for setup, architecture diagram, and API overview.

## Session workflow

Hooks in `.cursor/hooks.json` automate cross-session context:

| Hook | Behavior |
|------|----------|
| `sessionStart` | Injects a reminder to read `AGENTS.md` and `PROJECT_STATE.md` |
| `afterFileEdit` | Tracks which files were edited this session |
| `stop` | If code changed but `PROJECT_STATE.md` was not updated, auto-submits a follow-up prompt (once per session) |
| `sessionEnd` | Writes a session summary to `.cursor/.hook_state/sessions/` |

### Activating hooks (one-time setup)

1. **Open this repo as the workspace root** (`shopping-list/`, not a parent folder).
2. **Trust the workspace** when Cursor prompts you — project hooks do not run in untrusted folders.
3. **Restart Cursor** once after adding or changing `.cursor/hooks.json`.
4. **Verify hooks loaded:** Cursor Settings → **Customize** → **Hooks**, or **View → Output → Hooks** for errors.

### What kicks in each session

| Layer | When it runs | What you do |
|-------|----------------|-------------|
| **Cursor rule** (`maintain-project-state.mdc`, `alwaysApply: true`) | Every Agent message in this project | Nothing — automatic |
| **`sessionStart` hook** | When you open a **new** Agent chat | Click **New Agent** (or `Cmd+L` / `Cmd+I`) instead of continuing an old thread |
| **`stop` hook** | After Agent finishes a turn where code was edited | Nothing — auto follow-up if `PROJECT_STATE.md` was not updated |
| **`sessionEnd` hook** | When you close the Agent chat | Nothing — writes a local audit log |

**Important:** `sessionStart` fires per **new composer conversation**, not when you reopen Cursor or send another message in the same chat. For a fresh session, start a new Agent chat. The `alwaysApply` rule still applies if you continue an old chat, but the hook-injected context only runs on new chats.

Hooks apply to **Agent** mode only — not Tab completions or plain editor use.

### At session start

1. Read `.cursor/PROJECT_STATE.md` for current focus, recent changes, and open questions.
2. Skim `README.md` only if you need setup or architecture details not covered in the state file.

### During the session

- Follow existing patterns in `auth/`, `notes/`, `db/`, and `frontend/src/`.
- Prefer small, focused diffs. Match surrounding style.
- Do not commit unless the user asks.

### Before ending the session

Update `.cursor/PROJECT_STATE.md`:

- Set **Last updated** to today's date.
- Refresh **Current focus** and **Recent changes**.
- Add any new **Decisions**, **Known issues**, or **Open questions**.
- Remove stale items that are no longer true.

Keep the file factual and concise — aim for something an agent can scan in under a minute.

## Key conventions

- Cookie auth endpoints use the `-cookie` suffix (e.g. `/login-cookie`, `/notes-cookie`).
- API responses use the `success_response` helper in `utils/responses.py`.
- Regular users see only their notes; admins see all notes and can manage users.
- Backend env vars: `DATABASE_URL`, `SECRET_KEY`, optional `FRONTEND_URL`, `ACCESS_TOKEN_EXPIRE_MINUTES`.
- Start stack: `./restart-backend.sh` and `./restart-frontend.sh`.

## What not to do

- Do not read or commit `.env`.
- Do not force-push to `main`/`master`.
- Do not add unrelated refactors or drive-by cleanup.
