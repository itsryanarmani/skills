#!/usr/bin/env bash
# End-to-end check for look.py. Ways it can fail, written before the code:
#   F1 a head turn is not flagged (the speaker looks away and the cut keeps it)
#   F2 a frontal face is flagged (noise: the editor stops trusting the flags)
#   F3 a flag has the wrong times (the editor cuts the wrong span)
#   F4 the map back to source seconds is wrong (--cut needs source times)
#   F5 the face sheets are missing or hold the wrong number of tiles
#   F6 a path with spaces and commas breaks it (real names: "Name, Role.mov")
#   F7 the exit code does not tell flags (1) from a clean video (0)
# The clip is two still photos of an invented person (fixtures/), front and side:
# 3 s front, 1.5 s side (3.0-4.5 s), 3 s front. A CONTROL run with the turn threshold
# set out of reach must fail F1, or the test cannot see a missed turn.
# Needs ffmpeg and python3 with numpy and opencv-python-headless (5.x has FaceDetectorYN).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT; verdict="${1:-$work/verdict.json}"
[[ "$verdict" = /* ]] || verdict="$PWD/$verdict"
cd "$work"
fx="$here/fixtures"
ffmpeg -loglevel error -y -loop 1 -t 3 -i "$fx/face-front.jpg" -loop 1 -t 1.5 -i "$fx/face-side.jpg" \
  -loop 1 -t 3 -i "$fx/face-front.jpg" -f lavfi -t 7.5 -i "sine=f=220:r=48000" \
  -filter_complex "[0][1][2]concat=n=3:v=1:a=0,scale=1280:720,fps=30,format=yuv420p[v]" \
  -map "[v]" -map 3:a -c:v libx264 -c:a aac "Name, Role clip.mp4"
ffmpeg -loglevel error -y -loop 1 -t 4 -i "$fx/face-front.jpg" -vf "scale=1280:720,fps=30,format=yuv420p" \
  -c:v libx264 front-only.mp4
echo '{"keep": [[0, 2], [5, 12]]}' > report.json      # output 3.0 s = source 6.0 s

set +e
python3 "$here/look.py" "Name, Role clip.mp4" --out "sheets dir" --report report.json > turn.json; rc_turn=$?
python3 "$here/look.py" front-only.mp4 --out front > front.json; rc_front=$?
python3 "$here/look.py" "Name, Role clip.mp4" --out ctl --yaw 99 > ctl.json; rc_ctl=$?
set -e

python3 - "$verdict" "$rc_turn" "$rc_front" "$rc_ctl" <<'PY'
import json, os, sys
out, rc_turn, rc_front, rc_ctl = sys.argv[1], *map(int, sys.argv[2:])
def load(p):
    try: return json.load(open(p))
    except Exception: return {"flags": [], "sheets": [], "samples": 0}
t, f, c = load("turn.json"), load("front.json"), load("ctl.json")
turned = [x for x in t["flags"] if x["end"] > 3.0 and x["start"] < 4.5]
def covers(flags):
    return any(x["start"] <= 3.3 and x["end"] >= 4.2 for x in flags)
outside = [x for x in t["flags"] if x["end"] < 2.75 or x["start"] > 4.75]
src = turned[0].get("source") if turned else None
tiles = sum(n for _, n in t.get("sheet_tiles", []))
checks = {
  "F1 head turn 3.0-4.5 s flagged": covers(t["flags"]),
  "F2 no flag on the frontal parts": not outside and not f["flags"],
  "F3 flag times within 0.3 s": bool(turned) and abs(turned[0]["start"] - 3.0) <= 0.3 and abs(turned[0]["end"] - 4.5) <= 0.3,
  "F4 source map: 3.0 s -> 6.0 s": bool(src) and abs(src[0] - 6.0) <= 0.3,
  "F5 sheet written with one tile per 0.5 s": len(t["sheets"]) >= 1 and all(os.path.exists(p) for p in t["sheets"]) and tiles == 15,
  "F6 path with spaces and commas works": t["samples"] > 0,
  "F7 exit 1 with flags, 0 when clean": rc_turn == 1 and rc_front == 0,
  "CONTROL: an unreachable turn threshold misses the turn": not covers(c["flags"]),
}
res = {"turn": t["flags"], "front_flags": f["flags"], "control_flags": c["flags"], "checks": checks, "pass": all(checks.values())}
json.dump(res, open(out, "w"), indent=2)
print(json.dumps(res, indent=2))
sys.exit(0 if res["pass"] else 1)
PY
