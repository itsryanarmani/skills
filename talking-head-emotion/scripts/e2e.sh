#!/usr/bin/env bash
# End-to-end check for rung 1 and rung 2. Synthetic clip. No network. No API key.
# Fails if: rate change shifts pitch; loudness misses the target; the preset
# makes no measurable change in the 3-5 kHz share; the re-record list flags a
# clean fact or misses a hedge. A CONTROL sped with asetrate must fail pitch.
# Rung 3 (splice, label, dry-run spend, cap, printed key) is not in this file.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
verdict="${1:-$work/verdict.json}"
[[ "$verdict" = /* ]] || verdict="$PWD/$verdict"
cd "$work"

if command -v say >/dev/null; then
  say -o speech.aiff "We shipped the fix today. The numbers are in the report."
else
  espeak -w speech.wav "We shipped the fix today. The numbers are in the report."
  ffmpeg -loglevel error -y -i speech.wav speech.aiff
fi
raw=$(ffprobe -v error -show_entries format=duration -of csv=p=0 speech.aiff)
# say writes digital silence. A real room does not. Add a pink-noise floor.
ffmpeg -loglevel error -y -i speech.aiff -f lavfi -i "anoisesrc=color=pink:amplitude=0.012:sample_rate=48000" \
  -filter_complex "[0:a]volume=-4dB,aresample=48000[s];[1:a]atrim=0:${raw}[n];[s][n]amix=inputs=2:duration=first:dropout_transition=0" \
  -ac 1 room.wav
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 room.wav)
ffmpeg -loglevel error -y -f lavfi -i "testsrc=size=640x360:rate=30:duration=${dur}" -i room.wav \
  -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest in.mp4

python3 -I "$here/energy.py" in.mp4 excited.mp4 --emotion excited > excited.json
python3 -I "$here/energy.py" in.mp4 calm.mp4 --emotion calm > calm.json
# Pitch control: the same speed change with asetrate, which moves pitch. The check must reject it.
ffmpeg -loglevel error -y -i in.mp4 -af "asetrate=48000*1.10,aresample=48000" -vn shifted.wav

cat > transcript.txt <<'EOF'
[   0.0] um I think we maybe should talk about the thing
[   4.0] The error rate fell from 4 percent to 1 percent.
EOF
python3 -I "$here/lines.py" transcript.txt --emotion confident > lines.txt
printf '%s\n' '[   0.0] The error rate fell from 4 percent to 1 percent.' > clean-src.txt
python3 -I "$here/lines.py" clean-src.txt --emotion confident > clean.txt

python3 -I - "$here/energy.py" "$verdict" <<'PY'
import importlib.util, json, subprocess, sys
spec = importlib.util.spec_from_file_location("energy", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
out = sys.argv[2]
ex, calm = json.load(open("excited.json")), json.load(open("calm.json"))
lines, clean = open("lines.txt").read(), open("clean.txt").read()

def stream_dur(path, sel):
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", sel, "-show_entries", "stream=duration",
                        "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(p.stdout.strip())

def av_gap(path):
    return abs(stream_dur(path, "v:0") - stream_dur(path, "a:0"))

pitch_in = ex["mean_pitch_hz_before"]
pitch_out = ex["mean_pitch_hz_after"]
pitch_bad = mod.mean_pitch("shifted.wav")
share_up = ex["band_share_db_after"] - ex["band_share_db_before"]
# Same numbers, no change: the presence check must fail. That is how a dead preset is caught.
flat_share = ex["band_share_db_before"] - ex["band_share_db_before"]
checks = {
    "pitch_measured": pitch_in > 50 and pitch_out > 50,
    "rate_kept_pitch (within 6 percent)": abs(pitch_out / pitch_in - 1) <= 0.06,
    "CONTROL: asetrate pitch check fails": abs(pitch_bad / pitch_in - 1) > 0.06,
    "excited_loudness_within_1lu": abs(ex["lufs_after"] - ex["lufs_target"]) <= 1.0,
    "calm_loudness_within_1lu": abs(calm["lufs_after"] - calm["lufs_target"]) <= 1.0,
    "CONTROL: untreated loudness check fails": abs(ex["lufs_before"] - ex["lufs_target"]) > 1.0,
    "presence_share_rose_at_least_1db": share_up >= 1.0,
    "CONTROL: a zero share change fails": not (flat_share >= 1.0),
    "excited_rate": ex["rate"] == 1.10,
    "calm_rate_in_band": 0.97 <= calm["rate"] <= 1.0,
    "av_sync_within_one_frame": av_gap("excited.mp4") < 1 / 30 and av_gap("calm.mp4") < 1 / 30,
    "excited_shorter_than_calm": ex["duration_s_after"] < calm["duration_s_after"],
    "hedged_line_flagged": "re-record" in lines and "i think" in lines.lower(),
    "clean_fact_kept": "Keep the take" in clean and "re-record" not in clean,
}
# The pace file is the handoff. Excited beats are shorter than a sad hold.
pace = json.load(open("excited.pace.json"))
sad_hold = mod.PRESET["sad"][5]
checks["pace_file_excited_beat_shorter_than_sad_hold"] = pace["sentence_beat_s"] < sad_hold
checks["pace_file_serious_hold_longer_than_excited"] = mod.PRESET["serious"][5] > pace["hold_s"]
verdict = {"checks": checks, "excited": ex, "calm_lufs": calm["lufs_after"],
           "pitch_hz": {"in": pitch_in, "atempo": pitch_out, "asetrate": round(pitch_bad, 1)},
           "pass": all(checks.values())}
json.dump(verdict, open(out, "w"), indent=2)
print(json.dumps({"checks": checks, "pass": verdict["pass"]}, indent=2))
sys.exit(0 if verdict["pass"] else 1)
PY
