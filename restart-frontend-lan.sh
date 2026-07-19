#!/bin/bash
# Start frontend reachable on your home network (for phone testing on same Wi‑Fi).

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRONTEND_DIR="$SCRIPT_DIR/frontend"

LAN_IP="$("$SCRIPT_DIR/scripts/lan-ip.sh" 2>/dev/null || true)"

if [ -z "$LAN_IP" ]; then
  echo "❌ Could not detect LAN IP. Connect to Wi‑Fi and try again."
  exit 1
fi

export REACT_APP_API_BASE_URL=
export PROXY_TARGET="http://127.0.0.1:8000"

echo "🌐 LAN frontend mode (API proxied via /api — cookies work on :3000)"
echo "   Open on this Mac:  http://localhost:3000"
echo "   Open on her phone: http://${LAN_IP}:3000  (same Wi‑Fi)"
echo ""
echo "   Ensure .env has: FRONTEND_URL=http://${LAN_IP}:3000"
echo "   (verification email links use that URL)"
echo ""

echo "🧹 Cleaning up port 3000..."
PID=$(lsof -ti:3000)
if [ -n "$PID" ]; then
  echo "⚠️  Killing process on port 3000 (PID: $PID)"
  kill -9 $PID
fi

export HOST=0.0.0.0

echo "🚀 Starting frontend..."
cd "$FRONTEND_DIR" || exit 1
npm start
