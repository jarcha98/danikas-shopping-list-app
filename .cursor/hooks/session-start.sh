#!/bin/bash
set -euo pipefail

INPUT=$(cat)

python3 - "$INPUT" <<'PY'
import json
import os
import sys
from datetime import datetime, timezone

input_data = json.loads(sys.argv[1])
session_id = input_data.get("session_id", "unknown")
project_root = os.getcwd()

state_dir = os.path.join(project_root, ".cursor", ".hook_state")
os.makedirs(state_dir, exist_ok=True)

state = {
    "session_id": session_id,
    "started_at": datetime.now(timezone.utc).isoformat(),
    "files_edited": [],
    "state_file_updated": False,
    "reminder_sent": False,
}

with open(os.path.join(state_dir, "session-context.json"), "w", encoding="utf-8") as f:
    json.dump(state, f, indent=2)

state_file = os.path.join(project_root, ".cursor", "PROJECT_STATE.md")
last_updated = "unknown"

if os.path.exists(state_file):
    with open(state_file, encoding="utf-8") as f:
        for line in f:
            if "Last updated" in line:
                last_updated = line.strip().lstrip(">").strip()
                break

context = (
    "## Session context (auto-injected)\n\n"
    "Read `AGENTS.md` and `.cursor/PROJECT_STATE.md` before making changes.\n"
    f"PROJECT_STATE last updated: {last_updated}\n"
)

print(json.dumps({"additional_context": context}))
PY
