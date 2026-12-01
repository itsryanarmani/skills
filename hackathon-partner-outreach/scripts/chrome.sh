#!/usr/bin/env bash
# chrome.sh - start real Chrome with a CDP port and a throwaway profile.
# Many forms break or hide fields in headless mode, so drive a real window.
# This is not a way past bot checks: any challenge means stop and log it.
# The profile is new and empty, so no saved logins leak in.
# Usage: chrome.sh [port]   (default 9333)
set -euo pipefail
PORT="${1:-${CDP_PORT:-9333}}"
DIR="$(mktemp -d "${TMPDIR:-/tmp}/outreach-chrome.XXXXXX")"
case "$(uname)" in
  Darwin) BIN="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ;;
  *)      BIN="$(command -v google-chrome || command -v google-chrome-stable || true)" ;;
esac
[ -x "$BIN" ] || { echo "Chrome not found. Install it or edit BIN in $0." >&2; exit 1; }
"$BIN" --remote-debugging-port="$PORT" --user-data-dir="$DIR" \
  --no-first-run --no-default-browser-check about:blank >/dev/null 2>&1 &
echo "Chrome on CDP port $PORT, profile $DIR"
echo "It holds form data from the run. Quit Chrome, then: rm -rf '$DIR'"
