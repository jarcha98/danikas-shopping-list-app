#!/bin/bash
# Start backend reachable on your home network (for phone testing on same Wi‑Fi).

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR" || exit 1

LAN_IP="$("$SCRIPT_DIR/scripts/lan-ip.sh" 2>/dev/null || true)"

echo "🌐 LAN backend mode (listens on all interfaces)"
if [ -n "$LAN_IP" ]; then
  echo "   API URL for phones: http://${LAN_IP}:8000"
  echo "   Set in .env: FRONTEND_URL=http://${LAN_IP}:3000"
else
  echo "   ⚠️  Could not detect LAN IP — set FRONTEND_URL in .env manually"
fi
echo ""

exec "$SCRIPT_DIR/restart-backend.sh" --host 0.0.0.0
