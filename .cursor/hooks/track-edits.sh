#!/bin/bash
set -euo pipefail

INPUT=$(cat)

python3 - "$INPUT" <<'PY'
import json
import os
import sys

input_data = json.loads(sys.argv[1])
file_path = input_data.get("file_path", "")
project_root = os.getcwd()

if not file_path:
    sys.exit(0)

try:
    rel = os.path.relpath(file_path, project_root)
except ValueError:
    sys.exit(0)

state_path = os.path.join(project_root, ".cursor", ".hook_state", "session-context.json")
if not os.path.exists(state_path):
    sys.exit(0)

with open(state_path, encoding="utf-8") as f:
    state = json.load(f)

if rel in (".cursor/PROJECT_STATE.md", "PROJECT_STATE.md"):
    state["state_file_updated"] = True
elif rel.startswith(".cursor/hooks") or rel.startswith(".cursor/.hook_state"):
    pass
else:
    if rel not in state["files_edited"]:
        state["files_edited"].append(rel)

with open(state_path, "w", encoding="utf-8") as f:
    json.dump(state, f, indent=2)
PY
