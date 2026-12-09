#!/usr/bin/env bash
# Rung 1 and rung 2. Synthetic clip. No network. No API key. Rung 3 is not here.
# Fails if pitch moves, loudness misses, the 3-5 kHz share does not rise, a gap
# or a silent file is accepted, or the re-record list is wrong. asetrate must fail.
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
python3 -I "$here/energy.py" in.mp4 serious.mp4 --emotion serious > serious.json
# 24/1 source, three sections. Concat used to rewrite this as an uneven rate.
ffmpeg -loglevel error -y -f lavfi -i "testsrc=size=320x180:rate=24:duration=${dur}" -i room.wav \
  -c:v libx264 -pix_fmt yuv420p -r 24/1 -enc_time_base 1/24 -c:a aac -shortest in24.mp4
d24=$(ffprobe -v error -show_entries format=duration -of csv=p=0 in24.mp4)
python3 -I -c 'import json,sys; d=float(sys.argv[1]); c=[0,d/3,2*d/3,d]; e=["excited","serious","sad"]; json.dump([{"start":round(c[i],3),"end":round(c[i+1],3),"emotion":e[i]} for i in range(3)], open("sections.json","w"))' "$d24"
python3 -I "$here/energy.py" in24.mp4 sec.mp4 --emotion excited --sections sections.json > sec.json
ffmpeg -loglevel error -y -i in.mp4 -af "asetrate=48000*1.10,aresample=48000" -vn shifted.wav

cat > transcript.txt <<'EOF'
[   0.0] um I think we maybe should talk about the thing
[   4.0] The error rate fell from 4 percent to 1 percent.
EOF
python3 -I "$here/lines.py" transcript.txt --emotion confident > lines.txt
printf '%s\n' '[   0.0] The error rate fell from 4 percent to 1 percent.' > clean-src.txt
python3 -I "$here/lines.py" clean-src.txt --emotion confident > clean.txt

python3 -I - "$here/energy.py" "$verdict" <<'PY'
import importlib.util, json, os, subprocess, sys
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
flat_share = mod.measure("in.mp4")["band_share_db"] - ex["band_share_db_before"]
def rates(path):
    line = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=r_frame_rate,avg_frame_rate", "-of", "csv=p=0", path], text=True).strip()
    return line.split(",")
src_r, src_avg = rates("in24.mp4")
out_r, out_avg = rates("sec.mp4")
sec = json.load(open("sec.pace.json"))
span = sum(s["end"] - s["start"] for s in sec["sections"])
mean = sum(s["rate"] * (s["end"] - s["start"]) for s in sec["sections"]) / span if span else 0
d = ex["duration_s_before"]
json.dump([{"start": 0, "end": round(d * 0.4, 3), "emotion": "calm"}, {"start": round(d * 0.55, 3), "end": round(d, 3), "emotion": "sad"}], open("gap.json", "w"))
gap = subprocess.run([sys.executable, sys.argv[1], "in.mp4", "gap.mp4", "--emotion", "excited", "--sections", "gap.json"], capture_output=True, text=True)
subprocess.check_call(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=160x120:rate=24:duration=1", "-an", "silent.mp4"])
silent = subprocess.run([sys.executable, sys.argv[1], "silent.mp4", "silent-out.mp4", "--emotion", "calm"], capture_output=True, text=True)
sample, true = mod.peaks("excited.mp4")
pace, serious = json.load(open("excited.pace.json")), json.load(open("serious.pace.json"))
checks = {
    "pitch_measured": pitch_in > 50 and pitch_out > 50,
    "rate_kept_pitch (within 6 percent)": abs(pitch_out / pitch_in - 1) <= 0.06,
    "CONTROL: asetrate pitch check fails": abs(pitch_bad / pitch_in - 1) > 0.06,
    "excited_loudness_within_1lu": abs(ex["lufs_after"] - ex["lufs_target"]) <= 1.0,
    "calm_loudness_within_1lu": abs(calm["lufs_after"] - calm["lufs_target"]) <= 1.0,
    "CONTROL: untreated loudness check fails": abs(ex["lufs_before"] - ex["lufs_target"]) > 1.0,
    "presence_share_rose_at_least_1db": share_up >= 1.0,
    "CONTROL: a zero share change fails": not (flat_share >= 1.0),
    "recommended_rate_excited": ex["recommended_rate"] == 1.10,
    "applied_rate_is_1": abs(ex["rate"] - 1) < 0.002 and abs(calm["rate"] - 1) < 0.002,
    "duration_unchanged": abs(ex["duration_s_after"] - ex["duration_s_before"]) < 0.2,
    "av_sync_within_one_frame": av_gap("excited.mp4") < 1 / 30 and av_gap("calm.mp4") < 1 / 30,
    "hedged_line_flagged": "re-record" in lines and "i think" in lines.lower(),
    "clean_fact_kept": "Keep the take" in clean and "re-record" not in clean,
    "sections_keep_source_frame_rate": src_r == "24/1" and out_r == "24/1" and out_avg == "24/1" and src_avg == "24/1",
    "section_mean_rate_is_1": abs(mean - 1) < 0.002 and max(s["rate"] for s in sec["sections"]) - min(s["rate"] for s in sec["sections"]) > 0.02,
    "gap_sections_refused": gap.returncode != 0 and "sections must cover the file once" in gap.stderr and not os.path.exists("gap.mp4"),
    "silent_video_refused": silent.returncode != 0 and "no audio stream" in silent.stderr and not os.path.exists("silent-out.mp4"),
    "sample_peak_at_or_under_minus_1_5": sample <= -1.5 and isinstance(true, float),
    "pace_file_serious_hold_longer_than_excited": serious["hold_s"] > pace["hold_s"],
    "CONTROL: excited hold is not the longer one": not (pace["hold_s"] > serious["hold_s"]),
}
verdict = {"checks": checks, "excited": ex, "calm_lufs": calm["lufs_after"], "true_peak_db": true,
           "sample_peak_db": sample, "frame_rate": {"source": src_r, "sections": out_r, "average": out_avg},
           "pitch_hz": {"in": pitch_in, "atempo": pitch_out, "asetrate": round(pitch_bad, 1)},
           "pass": all(checks.values())}
json.dump(verdict, open(out, "w"), indent=2)
print(json.dumps({"checks": checks, "pass": verdict["pass"]}, indent=2))
sys.exit(0 if verdict["pass"] else 1)
PY
