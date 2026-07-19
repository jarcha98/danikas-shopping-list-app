#!/usr/bin/env bash
# Build the React app for hosting on a NAS (or any static web server).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
FRONTEND_DIR="$SCRIPT_DIR/frontend"
ENV_FILE="$FRONTEND_DIR/.env.production.local"

PUBLIC_URL=""
API_BASE=""
SAME_ORIGIN=false

usage() {
  cat <<EOF
Usage: $0 --public-url URL [options]

  --public-url URL   URL users open in the browser (e.g. http://nas.local:8080)
  --api-base URL     API origin (default: http://<mac-lan-ip>:8000)
  --same-origin      API is reverse-proxied on the same host as the SPA
                     (sets REACT_APP_API_BASE_URL empty — recommended for NAS)

Example (NAS reverse proxy to Mac API):
  $0 --public-url http://192.168.1.10:8080 --same-origin

Example (API directly on Mac, UI on NAS — only if same site won't work):
  $0 --public-url http://192.168.1.10:8080 --api-base http://192.168.1.5:8000

Output: frontend/build/ — copy to your NAS web folder.
Also set FRONTEND_URL in backend .env to --public-url before sending emails.
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --public-url)
      PUBLIC_URL="$2"
      shift 2
      ;;
    --api-base)
      API_BASE="$2"
      shift 2
      ;;
    --same-origin)
      SAME_ORIGIN=true
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if [ -z "$PUBLIC_URL" ]; then
  usage >&2
  exit 1
fi

if [ "$SAME_ORIGIN" = true ]; then
  API_BASE=""
elif [ -z "$API_BASE" ]; then
  # shellcheck source=scripts/lan-ip.sh
  source "$SCRIPT_DIR/scripts/lan-ip.sh"
  API_BASE="http://$(lan_ip):8000"
fi

rm -f "$ENV_FILE"
{
  echo "REACT_APP_API_BASE_URL=${API_BASE}"
} > "$ENV_FILE"

echo "Building frontend..."
echo "  Public URL:  $PUBLIC_URL"
if [ -n "$API_BASE" ]; then
  echo "  API base:    $API_BASE"
else
  echo "  API base:    (same origin — use reverse proxy /api/v1 → Mac:8000)"
fi
echo ""

cd "$FRONTEND_DIR"
npm run build
rm -f "$ENV_FILE"

cat <<EOF

✅ Build ready: frontend/build/

Copy contents to your NAS web root.

Backend .env (on your Mac):
  FRONTEND_URL=${PUBLIC_URL}
  COOKIE_SECURE=false
  COOKIE_SAMESITE=lax

Start API on the Mac (reachable from NAS):
  ./restart-backend-lan.sh

Reverse proxy example: deploy/nas/nginx.conf.example
Full guide: docs/LAN_AND_NAS.md

EOF
