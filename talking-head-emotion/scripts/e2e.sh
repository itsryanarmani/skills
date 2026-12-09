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

# Rung 3. The stub returns canned audio and video. No call leaves the machine.
python3 -I - "$here/regen.py" "$verdict" <<'PY'
import json, os, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
regen, verdict_path = sys.argv[1], sys.argv[2]
KEY, VOICE = "LEAK-TEST-KEY-99821", "VOICE-SECRET-SHOULD-NOT-PRINT"
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", "room.wav"], text=True))
subprocess.check_call(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
    f"color=c=black:s=640x360:r=30:d={dur:.3f},format=rgb24,geq=r='255*mod(T\\,1)':g=0:b=0",
    "-i", "room.wav", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", "face.mp4"])
subprocess.check_call(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=220:duration=0.4", "-ar", "44100", "canned.wav"])
subprocess.check_call(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=blue:s=640x360:r=30:d=2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", "canned.mp4"])
json.dump({"voice_id": VOICE}, open("voice.json", "w"))
hits, port = [], None

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        return
    def _json(self, obj):
        raw = json.dumps({"data": obj}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def _file(self, name):
        raw = open(name, "rb").read()
        self.send_response(200); self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def do_GET(self):
        hits.append(self.path)
        if "/predictions/tts" in self.path: self._json({"status": "completed", "outputs": [f"http://127.0.0.1:{port}/canned.wav"]})
        elif "/predictions/lip" in self.path: self._json({"status": "completed", "outputs": [f"http://127.0.0.1:{port}/canned.mp4"]})
        elif self.path.startswith("/canned.wav"): self._file("canned.wav")
        elif self.path.startswith("/canned.mp4"): self._file("canned.mp4")
        else: self.send_error(404)
    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", "0")))
        hits.append(self.path)
        if self.path.endswith("/upload/binary"): self._json({"download_url": f"http://127.0.0.1:{port}/canned.wav"})
        elif self.path.endswith("/speech-2.6-hd"): self._json({"id": "tts1", "status": "created"})
        elif self.path.endswith("/lipsync-3"): self._json({"id": "lip1", "status": "created"})
        else: self.send_error(404)

srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{port}"

def run(extra, out, line="1.0-2.2"):
    env = os.environ.copy(); env["WAVESPEED_API_KEY"] = KEY
    return subprocess.run([sys.executable, regen, "face.mp4", out, "--line", line, "--text", "The numbers are in the report.",
                           "--emotion", "excited", "--voice-id-file", "voice.json", "--api-base", base, *extra], capture_output=True, text=True, env=env)

def sample(path, t, x=16, y=340):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", path, "-frames:v", "1",
                          "-vf", f"crop=2:2:{x}:{y},format=rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
    return raw
def magenta(path, t):
    r, g, b = sample(path, t)[:3]
    return r > 200 and b > 200 and g < 40
def stream_dur(path, sel):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", sel, "-show_entries", "stream=duration", "-of", "csv=p=0", path], text=True))

dry = run([], "dry.mp4"); n0 = len(hits)
cap = run(["--spend", "--cap-usd", "0.01", "--i-am-the-speaker"], "cap.mp4"); n1 = len(hits)
consent = run(["--spend"], "no.mp4"); n2 = len(hits)
edge = run(["--spend", "--i-am-the-speaker", "--cap-usd", "2"], "edge.mp4", "0-1.2"); n3 = len(hits)
badcap = run(["--spend", "--i-am-the-speaker", "--cap-usd", "nan"], "nan.mp4"); n4 = len(hits)
spend = run(["--spend", "--i-am-the-speaker", "--cap-usd", "2"], "out.mp4")
plain = run(["--spend", "--i-am-the-speaker", "--cap-usd", "2", "--no-label"], "nolabel.mp4")
logs = "".join(p.stdout + p.stderr for p in (dry, cap, consent, edge, badcap, spend, plain))
if os.path.exists("spend.jsonl"):
    logs += open("spend.jsonl").read()
red = sample("out.mp4", 0.2, 200, 40)[0] if spend.returncode == 0 else 0
after = sample("out.mp4", 2.5, 200, 40)[0] if spend.returncode == 0 else 0
src = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", "face.mp4"], text=True))
checks = {
    "dry_run_makes_no_network_call": dry.returncode == 0 and "dry run" in dry.stdout and n0 == 0 and not os.path.exists("dry.mp4"),
    "cap_refuses_before_any_call": cap.returncode != 0 and n1 == 0,
    "consent_required": consent.returncode != 0 and n2 == n1,
    "edge_span_refuses_before_any_call": edge.returncode != 0 and n3 == n2,
    "nan_cap_refuses_before_any_call": badcap.returncode != 0 and n4 == n3,
    "splice_keeps_duration_and_sync": spend.returncode == 0 and abs(stream_dur("out.mp4", "v:0") - stream_dur("out.mp4", "a:0")) < 1 / 30 and abs(stream_dur("out.mp4", "v:0") - src) < 1 / 30,
    "label_on_regenerated_span": spend.returncode == 0 and magenta("out.mp4", 1.5) and not magenta("out.mp4", 0.2),
    "CONTROL: no-label span fails the label check": plain.returncode == 0 and "warning" in plain.stderr and not magenta("nolabel.mp4", 1.5),
    "frame_before_the_span_matches_its_time": abs(red - 255 * 0.2) <= 25,
    "frame_after_the_span_matches_its_time": abs(after - 255 * 0.5) <= 25,
    "CONTROL: a shifted expectation is rejected": abs(after - 255 * 0.2) > 25,
    "key_and_voice_id_not_printed": KEY not in logs and VOICE not in logs,
}
prior = json.load(open(verdict_path))
prior["checks"].update(checks)
prior["pass"] = all(prior["checks"].values())
json.dump(prior, open(verdict_path, "w"), indent=2)
print(json.dumps({"rung3": checks, "pass": prior["pass"]}, indent=2))
if spend.returncode != 0:
    sys.stderr.write(spend.stderr[-1500:])
sys.exit(0 if prior["pass"] else 1)
PY
