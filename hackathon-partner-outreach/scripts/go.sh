#!/usr/bin/env bash
# go.sh - open a partner form, fill it from your profile, remove overlays,
# and print the fill report plus any submit buttons or iframes.
# It does not submit. You read the report, finish the form, then submit.
# Usage: go.sh <form-url> "<Company>" [wait-seconds]
# Env:   PROFILE (default ~/.config/hackathon-outreach/profile.json), CDP_PORT (default 9333),
#        AB_SESSION (default outreach)
set -euo pipefail
URL="$1"; CO="$2"; WAIT="${3:-8}"
HERE="$(cd "$(dirname "$0")" && pwd)"
PROFILE="${PROFILE:-$HOME/.config/hackathon-outreach/profile.json}"
[ -f "$PROFILE" ] || { echo "No profile at $PROFILE. Copy profile.example.json." >&2; exit 1; }
c() { agent-browser --session "${AB_SESSION:-outreach}" --cdp "${CDP_PORT:-9333}" "$@"; }

c open "$URL" >/dev/null
sleep "$WAIT"
c get url
CO_JSON="$(python3 -c 'import json,sys; print(json.dumps(sys.argv[1]))' "$CO")"
# Remove overlays first: a consent dialog can mark the form aria-hidden.
c eval "$(cat "$HERE/declutter.js")" >/dev/null
# The profile travels on the agent-browser command line, so other local
# users can see it in the process list. Run this on a single-user machine.
c eval "window.__PROFILE=$(cat "$PROFILE"); window.__CO=$CO_JSON; $(cat "$HERE/autofill.js")" |
  python3 -c 'import json,sys; print(json.load(sys.stdin))'
c eval "$(cat "$HERE/declutter.js")" >/dev/null  # again, for late overlays
SNAP="$(mktemp)"
trap 'rm -f "$SNAP"' EXIT  # the snapshot holds filled personal data
c snapshot -i >"$SNAP"
grep -nE 'Iframe|button "(Submit|Send|Contact|Get in|Talk|Request)' "$SNAP" | head -5 || true
