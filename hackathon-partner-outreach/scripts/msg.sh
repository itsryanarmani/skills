#!/usr/bin/env bash
# msg.sh - print the outreach message for one company, from your profile.
# Use it for forms the autofill missed, or for email-only contacts.
# Usage: msg.sh "<Company>"     Env: PROFILE (default ~/.config/hackathon-outreach/profile.json)
set -euo pipefail
python3 - "$1" "${PROFILE:-$HOME/.config/hackathon-outreach/profile.json}" <<'PY'
import json, sys
company, path = sys.argv[1], sys.argv[2]
print(json.load(open(path))["message"].replace("{company}", company))
PY
