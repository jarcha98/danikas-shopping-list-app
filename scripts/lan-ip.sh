#!/usr/bin/env bash
# Print this machine's LAN IPv4 (Wi‑Fi/Ethernet). Used by LAN and NAS scripts.

set -euo pipefail

lan_ip() {
  local ip=""
  for iface in en0 en1 en2; do
    ip="$(ipconfig getifaddr "$iface" 2>/dev/null || true)"
    if [ -n "$ip" ]; then
      echo "$ip"
      return 0
    fi
  done
  return 1
}

if [ "${BASH_SOURCE[0]}" = "${0}" ]; then
  lan_ip || {
    echo "Could not detect a LAN IP. Connect to Wi‑Fi and try again." >&2
    exit 1
  }
fi
