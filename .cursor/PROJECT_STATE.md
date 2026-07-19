# Project state

> **Last updated:** 2026-07-19

## Summary

Wishlist app with email signup/verification, passkeys (Face ID on HTTPS), PWA polish, price alerts.

## Current focus

- **GitHub synced** from `wishlist.zip` (2026-07-19): notes-template repo replaced with full wishlist app source (no venv/node_modules/build/DB data).
- **README** rewritten for the live wishlist; added **Screenshots** gallery (`docs/screenshots/`) covering login, signup, forgot password, My List, item detail, overview, and admin.
- Local/NAS runtime status from earlier sessions may still apply; re-verify after pull.

### Resume here (NAS deploy)

**Done:**
1. Synced Mac → NAS (`/volume1/docker/wishlist/app/`)
2. Deleted `data/postgres` and recreated folder (fresh DB)
3. Fixed `SyntaxError: null bytes` — removed 877 macOS `._*` / `.DS_Store` files from NAS (Alembic was importing them as Python)

**You do now:**
1. **Container Manager → wishlist → wishlist-backend → Restart** (or stop/start whole project)
2. Wait 2–5 min; backend logs should show `Running upgrade -> 8f984660d3af` … `Application startup complete`
3. **Success check:** `http://192.168.1.20:8000/health` → JSON OK; `http://192.168.1.20:3000` → login page

**Future syncs:** use `COPYFILE_DISABLE=1 tar …` with `--exclude='._*'` (see `deploy/nas/README.md`).

**Key paths on NAS:**

| What | Path |
|------|------|
| Compose file | `/volume1/docker/wishlist/docker-compose.yml` |
| App code | `/volume1/docker/wishlist/app/` |
| DB data (delete to reset) | `/volume1/docker/wishlist/data/postgres/` |
| Frontend build | `/volume1/docker/wishlist/app/frontend/build/` |

## Recent changes

- **Removed Google CSE:** whole-web search no longer available for new Google engines (Jan 2026 policy). Provider chain is now DDG → Brave → Serper only.
- **Reusable `search_providers/` block:** budget ledger + cascade (free→paid); copy folder to other apps. See module docstring.
- **Store search provider chain:** DDG → Brave → Serper fallback; DDG cooldown no longer blocks paid APIs. My List uses **Find stores** button (one search per tap).
- **NAS null-bytes fix:** macOS `tar` copied `._*.py` AppleDouble files into `alembic/versions/` on NAS; Alembic crash-looped. Cleaned via SSH; sync command updated in `deploy/nas/README.md`.
- **NAS migration fix:** `8f984660d3af_initial_schema.py` now creates `users` and `notes` tables (was empty `pass`, causing `relation "users" does not exist` on fresh Postgres).

- **List tile polish:** every card shows shop (retailer or hostname); price column uses TradeMe-style watch labels (↓ Lower / ↑ Higher / — Same vs price when added) with was-price and coloured borders.
- **My List ownership filter:** `/list` now shows only the signed-in user's items (including admins); household visibility stays in admin views.
- **Lightweight + browser fallback fetching:** metadata/price extraction now tries fast HTTP first, then optional headless-browser fallback when details are sparse (for JS-heavy stores).
- **Watch readiness automation:** API now returns `watch_ready` per item (requires store link + baseline price + current price); My List shows a `Needs setup` badge when not ready.
- **Needs setup deep-link:** non-ready item cards open detail with `?setup=watch`, showing a setup callout and highlighted store section.
- **Tester guidance polish:** My List now shows a count alert for `Needs setup` items; source cards include `Copy link for support` helper text.
- **Build labeling:** footer now shows app version (`v0.0.1` by default, overridable via `REACT_APP_VERSION`).
- **Input hardening:** URL safety checks now reject localhost/private targets for fetchable links; Pydantic schema max lengths added for free-text/query/url fields.
- **Account management:** added logged-in `Change password` endpoint + dashboard form (current password + new password + strength checks).
- **Password recovery:** added `Forgot password` + `Reset password` token flow (backend endpoints, email/reset token handling, login/reset UI pages).
- **Session safety:** password change/reset now bumps a per-user `session_version`; old access/refresh cookies are rejected, effectively logging out other sessions after password updates.
- **Reset rate limit:** `POST /forgot-password` now rate limits per normalized email (5 requests / 15 minutes).
- **Profile security hint:** dashboard password section now shows `Last changed` timestamp (from `password_changed_at`).
- **Fix name from store link:** detail page button re-reads store URL (or infers from existing photo URL when the page is gone).
- **Draft rules:** enriched items (photo + price) with generic names stay on main list, not Drafts.
- **Categories:** optional single category per item; tap **+ Category** on any card to assign; filter chips on My List.
- **List UX:** drafts section for incomplete auto-adds (e.g. retailer-only titles); collapsed by default.
- **Product search rate limits:** per-user (10/min, 2s gap), global cap (24/min), 60s query cache; enrich throttled separately; frontend shows 429 messages and debounces 700ms.
- **Product search fixes:** clearer rate-limit vs empty notices; frontend no longer wipes quick results when enrich returns empty; enrich re-sorts only (no double-filter); optional `BRAVE_SEARCH_API_KEY` fallback when DuckDuckGo blocks.
- **Product search tidy-up:** one result per store, junk URL filter, quality sort, smarter titles, progressive enrich (quick results → photos/prices).
- **User role management:** search + role filters on users page; `PATCH /users-cookie/{id}/role`.
- **Add from link:** paste a product URL on My List → auto-fills name, photo, store, and price.
- **LAN scripts:** `restart-backend-lan.sh`, `restart-frontend-lan.sh`, `scripts/lan-setup.sh`.
- **NAS path:** `scripts/build-for-nas.sh`, `deploy/nas/nginx.conf.example`, `docs/LAN_AND_NAS.md`.
- **Auth overhaul:** email signup, verification before login, password rules, passkeys.

## Key files

| Area | Path |
|------|------|
| **Admin kit (portable)** | `frontend/src/admin/` — badge, menu, shell, banners |
| LAN / NAS guide | `docs/LAN_AND_NAS.md` |
| NAS nginx example | `deploy/nas/nginx.conf.example` |
| Verification | `auth/verification.py` |
| Signup UI | `frontend/src/pages/SignupPage.js` |

## Decisions

- **Admin role:** primary ops account is username `admin` (role `admin`). First signup on empty DB is auto-admin; rename to `admin` if desired. Username `admin` is reserved — no one can sign up with it via email flow.
- **Admin rescue:** `python scripts/promote_admin.py --username you` or `--demote`; `--list` for roles. UI: `/admin` → Users & roles.
- **Hosting roadmap:** NAS is **short-term feedback only** (wife + small tester group), not long-term production. Path: (1) NAS LAN, (2) NAS + Cloudflare Tunnel + Access for remote testers, (3) moderate cloud deploy when feedback validates the product (~$15–30/mo always-on).
- Phase 1b: NAS serves `frontend/build/` + reverse proxy `/api/` on same origin (cookies).
- Phase 2: Cloud deploy (Vercel/Render/etc.) for always-on production; tunnel is interim HTTPS, not a substitute long-term if NAS uptime is a concern.
- Signup does not auto-login — must verify email first.

## Known issues

- **Store search:** DuckDuckGo blocks trigger a 15-minute cooldown with live countdown in UI; optional `BRAVE_SEARCH_API_KEY` for reliable lookup.
- Face ID needs HTTPS (not plain HTTP LAN/NAS).
- Mac must stay on for NAS-interim setup (API on Mac).
- Frontend must be started with `./restart-frontend.sh` (not plain `npm start` from an old shell) so `setupProxy.js` loads and cookies work on `:3000`.

## Next steps

1. **NAS LAN:** sync + DB reset + restart → wife tests at `http://192.168.1.20:3000`.
2. **Remote testers:** Cloudflare Tunnel to NAS frontend + Access (email PIN allowlist); set `FRONTEND_URL` to public HTTPS URL.
3. **After feedback:** moderate cloud deploy (static UI + always-on API + managed Postgres).
