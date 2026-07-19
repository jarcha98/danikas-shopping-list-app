#!/usr/bin/env bash
# Print LAN URLs and .env lines for wife's phone test (does not edit .env).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
# shellcheck source=scripts/lan-ip.sh
source "$SCRIPT_DIR/scripts/lan-ip.sh"

IP="$(lan_ip)"

cat <<EOF
LAN test setup (same Wi‑Fi)
===========================

1. Add or update these lines in .env (then restart backend):

   FRONTEND_URL=http://${IP}:3000
   COOKIE_SECURE=false
   COOKIE_SAMESITE=lax

2. In two terminals:

   ./restart-backend-lan.sh
   ./restart-frontend-lan.sh

3. On her iPhone (Safari, same Wi‑Fi):

   http://${IP}:3000

4. If the phone cannot connect, allow incoming connections for Node/Python
   in macOS System Settings → Network → Firewall.

Face ID / passkeys need HTTPS (deploy or NAS with TLS later).
For NAS static hosting, see docs/LAN_AND_NAS.md

EOF
