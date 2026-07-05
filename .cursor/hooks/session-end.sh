#!/bin/bash
set -euo pipefail

INPUT=$(cat)

python3 - "$INPUT" <<'PY'
import json
import os
import sys
from datetime import datetime, timezone

input_data = json.loads(sys.argv[1])
project_root = os.getcwd()
state_dir = os.path.join(project_root, ".cursor", ".hook_state")
sessions_dir = os.path.join(state_dir, "sessions")
os.makedirs(sessions_dir, exist_ok=True)

session_id = input_data.get("session_id", "unknown")
ctx_path = os.path.join(state_dir, "session-context.json")
session_context = {}

if os.path.exists(ctx_path):
    with open(ctx_path, encoding="utf-8") as f:
        session_context = json.load(f)

summary = {
    "session_id": session_id,
    "ended_at": datetime.now(timezone.utc).isoformat(),
    "reason": input_data.get("reason", ""),
    "duration_ms": input_data.get("duration_ms", 0),
    "files_edited": session_context.get("files_edited", []),
    "state_file_updated": session_context.get("state_file_updated", False),
    "reminder_sent": session_context.get("reminder_sent", False),
}

safe_id = "".join(c if c.isalnum() or c in "-_" else "_" for c in session_id)
with open(os.path.join(sessions_dir, f"{safe_id}.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2)
PY
