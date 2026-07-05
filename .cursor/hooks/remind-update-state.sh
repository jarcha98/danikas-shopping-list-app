#!/bin/bash
set -euo pipefail

INPUT=$(cat)

python3 - "$INPUT" <<'PY'
import json
import os
import sys

input_data = json.loads(sys.argv[1])
status = input_data.get("status", "")
loop_count = input_data.get("loop_count", 0)

if status != "completed" or loop_count >= 1:
    print("{}")
    sys.exit(0)

state_path = os.path.join(os.getcwd(), ".cursor", ".hook_state", "session-context.json")
if not os.path.exists(state_path):
    print("{}")
    sys.exit(0)

with open(state_path, encoding="utf-8") as f:
    state = json.load(f)

if state.get("state_file_updated") or not state.get("files_edited") or state.get("reminder_sent"):
    print("{}")
    sys.exit(0)

state["reminder_sent"] = True
with open(state_path, "w", encoding="utf-8") as f:
    json.dump(state, f, indent=2)

followup = (
    "Before ending this session, update `.cursor/PROJECT_STATE.md`:\n"
    "- Refresh **Last updated**, **Current focus**, and **Recent changes**\n"
    "- Add any new **Decisions**, **Known issues**, or **Open questions**\n"
    "- Remove outdated entries\n\n"
    "Keep it factual and brief."
)

print(json.dumps({"followup_message": followup}))
PY
