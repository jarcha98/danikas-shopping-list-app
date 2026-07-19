# LAN and NAS hosting (before production deploy)

Use this path to let your wife try the app on her iPhone at home, then move the UI to your NAS while you pick Vercel/AWS/etc.

## Phase 1 — Same Wi‑Fi (fastest)

Everything runs on your Mac; she opens your Mac’s IP in Safari.

```bash
./scripts/lan-setup.sh          # prints URLs + .env lines
```

1. Update `.env` with the printed `FRONTEND_URL` (e.g. `http://192.168.1.5:3000`).
2. Keep `COOKIE_SECURE=false` and `COOKIE_SAMESITE=lax`.
3. Two terminals:

```bash
./restart-backend-lan.sh
./restart-frontend-lan.sh
```

4. On her phone (same Wi‑Fi): `http://<your-mac-ip>:3000`

**Signup emails** use `FRONTEND_URL` for the verify link — it must match what she opens in the browser.

**Face ID** does not work on plain HTTP; email + password is fine for a “do you like it?” test.

If the phone cannot connect, check macOS Firewall allows Node and Python on the local network.

---

## Phase 1b — UI on NAS, API on Mac (recommended interim)

Cookie auth needs the browser to see **one origin** for both the UI and `/api/v1`. Put the built SPA on the NAS and **reverse-proxy** `/api/` to your Mac.

### On your Mac

```bash
./restart-backend-lan.sh
```

Set in `.env`:

```env
FRONTEND_URL=http://wishlist.home:8080
COOKIE_SECURE=false
COOKIE_SAMESITE=lax
```

Use whatever URL the NAS will serve (hostname or IP + port).

### Build static files

```bash
./scripts/build-for-nas.sh --public-url http://wishlist.home:8080 --same-origin
```

Copy `frontend/build/` to the NAS web folder.

### On the NAS

- Enable a web site or reverse proxy (Synology Web Station, QNAP Web Server, nginx, etc.).
- Serve static files from the build folder.
- Proxy `/api/` → `http://<mac-lan-ip>:8000` (see `deploy/nas/nginx.conf.example`).

She bookmarks the NAS URL. Your Mac must stay on and running the API while she uses the app.

---

## Phase 2 — Production (Vercel, AWS, etc.)

- HTTPS everywhere.
- `COOKIE_SECURE=true`, `COOKIE_SAMESITE=none` (or `lax` if UI and API share one domain).
- `WEBAUTHN_RP_ID` = your real domain (Face ID / passkeys).
- Host Postgres + API where it makes sense; static UI on Vercel or CDN is fine if cookies/CORS are configured for one trusted origin.

---

## Quick reference

| Mode | She opens | API runs | Face ID |
|------|-----------|----------|---------|
| Localhost | `localhost:3000` | Mac | Dev only |
| LAN | `http://mac-ip:3000` | Mac | No |
| NAS + proxy | `http://nas:8080` | Mac (proxied) | No (unless NAS has HTTPS) |
| Production | `https://your-domain` | Cloud | Yes |
