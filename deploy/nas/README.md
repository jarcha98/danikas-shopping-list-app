# NAS Docker deployment (Synology)

## Quick start

### 1. Build the frontend on your Mac

The NAS is not a great place to run `npm run build`. Build locally, then copy the repo to the NAS.

```bash
./scripts/build-for-nas.sh \
  --public-url http://192.168.1.20:3000 \
  --same-origin
```

Replace `192.168.1.20` with your NAS LAN IP. Use `--same-origin` so the browser only talks to port 3000 (nginx proxies `/api/` to the backend).

### 2. Copy app files to the NAS

Sync the whole repo (including `frontend/build/`) to:

```
/volume1/docker/wishlist/app/
```

**Recommended sync from Mac** (excludes macOS junk that breaks Alembic):

```bash
COPYFILE_DISABLE=1 tar czf - \
  --exclude='.git' \
  --exclude='node_modules' \
  --exclude='frontend/node_modules' \
  --exclude='.env' \
  --exclude='.env.swp' \
  --exclude='__pycache__' \
  --exclude='.pytest_cache' \
  --exclude='venv' \
  --exclude='._*' \
  --exclude='.DS_Store' \
  -C /path/to/shopping-list . \
  | ssh nas-wishlist 'tar xzf - -C /volume1/docker/wishlist/app'
```

`COPYFILE_DISABLE=1` stops macOS from creating `._*` AppleDouble files inside the archive.

### 3. Start the stack

Copy `deploy/nas/docker-compose.yml` to `/volume1/docker/wishlist/docker-compose.yml`, then in **Container Manager → Project → Create** use path `/volume1/docker/wishlist`.

### 4. Verify

From any device on the same Wi‑Fi:

```bash
curl http://192.168.1.20:8000/health
curl -I http://192.168.1.20:3000/
```

Browser: `http://192.168.1.20:3000`

---

## Troubleshooting

### "Sent back an empty page" / blank screen

1. **Check backend first** — open `http://<nas-ip>:8000/health`. You should see JSON with `"app": "shopping-list"`. If not, open **Container Manager → wishlist-backend → Logs**.
2. **Check frontend build exists on NAS** — `frontend/build/index.html` must be present under `/volume1/docker/wishlist/app/`. If missing, run the build step on your Mac and re-sync.
3. **Check wishlist-frontend logs** — nginx should start in seconds. If it restarts, the `frontend/build` mount path is probably wrong.
4. **Port conflict** — make sure nothing else on the NAS uses port 3000 (some DSM packages do).
5. **VPN** — disconnect VPN on your phone/laptop when testing LAN IPs.
6. **Recreate the project** — after changing `docker-compose.yml`, stop the project and start it again (or Recreate containers).

### Store lookup paused / no search results

Keyword search tries providers in order: **DuckDuckGo (free)** → **Brave** → **Serper**. DuckDuckGo often blocks NAS IPs; configure at least one paid fallback:

```yaml
BRAVE_SEARCH_API_KEY: your-key
# SERPER_API_KEY: your-key   # optional second fallback
```

Set a spend cap in the Brave/Serper dashboard. Users tap **Find stores** (one search per tap — not every keystroke).

Without API keys, **paste a product link** or **Add by name** still works.

### Backend: `SyntaxError: source code string cannot contain null bytes`

macOS `tar` over SSH often copies hidden `._filename` resource-fork files next to real `.py` files. Alembic tries to import every `*.py` in `alembic/versions/`, including those binary junk files.

**Fix on NAS** (SSH in):

```bash
find /volume1/docker/wishlist/app -name '._*' -delete
find /volume1/docker/wishlist/app -name '.DS_Store' -delete
find /volume1/docker/wishlist/app -type d -name '__pycache__' -exec rm -rf {} + 2>/dev/null
```

Then **restart** the `wishlist-backend` container in Container Manager.

**Prevent next time:** use the `COPYFILE_DISABLE=1 tar …` sync command above (see step 2).

### Backend: password authentication failed

`DATABASE_URL` and `POSTGRES_PASSWORD` must match exactly. If you changed the password after the DB volume was created:

1. Stop the project.
2. Delete `/volume1/docker/wishlist/data/postgres`.
3. Start the project again (fresh database).

### Login works on Mac but not from phone

Set `FRONTEND_URL` in compose to the exact URL you open in the browser (including `http://` and port).

---

## Files

| File | Purpose |
|------|---------|
| `docker-compose.yml` | Postgres + API + nginx static UI |
| `nginx-spa.conf` | React Router fallback (`try_files`) |
| `nginx.conf.example` | Optional reverse-proxy pattern (UI + API on one port) |

See also [docs/LAN_AND_NAS.md](../../docs/LAN_AND_NAS.md).
