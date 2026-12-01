#!/usr/bin/env bash
# chrome.sh - start real Chrome with a CDP port and a throwaway profile.
# Headless browsers fail Cloudflare Turnstile and similar checks, so drive a
# real window instead. The profile is new and empty: no saved logins leak in.
# Usage: chrome.sh [port]   (default 9333)
set -euo pipefail
PORT="${1:-${CDP_PORT:-9333}}"
DIR="$(mktemp -d "${TMPDIR:-/tmp}/outreach-chrome.XXXXXX")"
case "$(uname)" in
  Darwin) BIN="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ;;
  *)      BIN="$(command -v google-chrome || command -v google-chrome-stable)" ;;
esac
"$BIN" --remote-debugging-port="$PORT" --user-data-dir="$DIR" \
  --no-first-run --no-default-browser-check about:blank >/dev/null 2>&1 &
echo "Chrome on CDP port $PORT, profile $DIR (delete it when done)"
