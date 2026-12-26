#!/usr/bin/env bash
# Rung 3 fails when a bad spend entry counts as zero, the label runs past a portrait
# frame, a lip-sync POST that dies leaves no reservation, speech is bought before the
# plan and the fit are checked, the spend log follows the current folder, a redirect
# keeps Authorization, hide() leaves the key in the log, the new voice starts more
# than 5 ms off, --reuse-speech still calls speech, or polling stops before 10 minutes. Also when 65 characters over 6 s is refused or 4,000 over 3 s is bought, two reserves drop a row or the folded total disagrees, a read-only log uploads then traces, or a same-host scheme change keeps the key.
# Rung 1 and rung 2. Synthetic clip. No network. No API key.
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
flat_share = calm["band_share_db_after"] - calm["band_share_db_before"]
def rates(path):
    line = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=r_frame_rate,avg_frame_rate", "-of", "csv=p=0", path], text=True).strip()
    return line.split(",")
src_r, src_avg = rates("in24.mp4")
out_r, out_avg = rates("sec.mp4")
sec = json.load(open("sec.pace.json"))
span = sum(s["end"] - s["start"] for s in sec["sections"])
mean = sum((s["end"] - s["start"]) / s["rate"] for s in sec["sections"]) / span if span else 0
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
    "CONTROL: raw unnormalized section rates drift duration": abs(sum((s["end"] - s["start"]) / s["recommended_rate"] for s in sec["sections"]) - span) > 0.05,
}
verdict = {"checks": checks, "excited": ex, "calm_lufs": calm["lufs_after"], "true_peak_db": true,
           "sample_peak_db": sample, "frame_rate": {"source": src_r, "sections": out_r, "average": out_avg},
           "pitch_hz": {"in": pitch_in, "atempo": pitch_out, "asetrate": round(pitch_bad, 1)},
           "pass": all(checks.values())}
json.dump(verdict, open(out, "w"), indent=2)
print(json.dumps({"checks": checks, "pass": verdict["pass"]}, indent=2))
sys.exit(0 if verdict["pass"] else 1)
PY

# Rung 3. Local stub only. No call leaves the machine.
python3 -I - "$here/regen.py" "$verdict" <<'PY'
import array, importlib.util, json, os, subprocess, sys, threading, time; from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
regen, verdict_path = sys.argv[1], sys.argv[2]; KEY, VOICE, TEXT = "LEAK-TEST-KEY-99821", "VOICE-SECRET-SHOULD-NOT-PRINT", "Numbers are in now."
home = os.path.abspath("home"); os.makedirs(home)
def sh(*a):
    subprocess.check_call(["ffmpeg", "-loglevel", "error", "-y", *a])
sh("-f", "lavfi", "-i", "sine=frequency=220:duration=1.2", "-ar", "44100", "canned.wav")
sh("-f", "lavfi", "-i", "sine=frequency=220:duration=0.4", "-ar", "44100", "short.wav")
sh("-f", "lavfi", "-i", "color=c=blue:s=64x64:r=10:d=2", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-an", "canned.mp4")
sh("-f", "lavfi", "-i", "color=c=black:s=640x360:r=30:d=8,format=rgb24,geq=r='255*mod(T\\,1)':g=0:b=0",
   "-i", "room.wav", "-af", "apad=whole_dur=8", "-t", "8", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "face.mp4")
def portrait(path, w, h):
    sh("-f", "lavfi", "-i", f"color=c=black:s={w}x{h}:r=10:d=3.2", "-f", "lavfi", "-i", "sine=frequency=180:duration=3.2",
       "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", path)
portrait("p1080.mp4", 1080, 1920); portrait("p720.mp4", 720, 1280); json.dump({"voice_id": VOICE}, open("voice.json", "w"))
st = {"redirect": False, "leak": False, "fail_lip": False, "slow": False, "polls": [], "auth": "unset", "hit2": False}; hits = []
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): return
    def _raw(self, code, raw, **hdr):
        self.send_response(code)
        for k, v in {"Content-Length": str(len(raw)), **hdr}.items():
            self.send_header(k, v)
        self.end_headers(); self.wfile.write(raw)
    def _json(self, obj):
        self._raw(200, json.dumps({"data": obj}).encode(), **{"Content-Type": "application/json"})
    def do_GET(self):
        hits.append(self.path)
        if "/predictions/slow/" in self.path:
            st["polls"].append(time.monotonic()); done = len(st["polls"]) > 2
            self._json({"status": "completed", "outputs": [f"http://127.0.0.1:{port}/canned.wav"]} if done else {"status": "processing"})
        elif "/predictions/short/" in self.path: self._json({"status": "completed", "outputs": [f"http://127.0.0.1:{port}/short.wav"]})
        elif "/predictions/lip" in self.path: self._json({"status": "completed", "outputs": [f"http://127.0.0.1:{port}/canned.mp4"]})
        elif "/predictions/" in self.path: self._json({"status": "completed", "outputs": [f"http://127.0.0.1:{port}/canned.wav"]})
        elif self.path.startswith(("/short.wav", "/canned.wav", "/canned.mp4")): self._raw(200, open(self.path[1:].split("?")[0], "rb").read())
        else: self.send_error(404)
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", "0"))); hits.append(self.path)
        if self.path.endswith("/upload/binary"): self._json({"download_url": f"http://127.0.0.1:{port}/canned.wav"})
        elif self.path.endswith("/speech-2.6-hd") and st["redirect"]: self._raw(302, b"", Location=f"http://127.0.0.1:{port2}/landed")
        elif self.path.endswith("/speech-2.6-hd") and st["leak"]: self._raw(400, json.dumps({"error": KEY}).encode())
        elif self.path.endswith("/speech-2.6-hd"):
            self._json({"id": "slow" if st["slow"] else "short" if b"TOO-SHORT" in body else "tts1", "status": "created"})
        elif self.path.endswith("/lipsync-3") and st["fail_lip"]: self.send_error(502)
        elif self.path.endswith("/lipsync-3"): self._json({"id": "lip1", "status": "created"})
        else: self.send_error(404)
class H2(BaseHTTPRequestHandler):
    def log_message(self, *a): return
    def do_GET(self):
        st["auth"], st["hit2"] = self.headers.get("Authorization"), True; self.send_error(404)
    do_POST = do_GET
srv, srv2 = ThreadingHTTPServer(("127.0.0.1", 0), H), ThreadingHTTPServer(("127.0.0.1", 0), H2); port, port2 = srv.server_address[1], srv2.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start(); threading.Thread(target=srv2.serve_forever, daemon=True).start(); base = f"http://127.0.0.1:{port}"
def run(extra, out="x.mp4", line="1.0-2.2", text=TEXT, src="face.mp4", poll="0", cwd=None):
    env = os.environ.copy(); env.update(WAVESPEED_API_KEY=KEY, HOME=home, THEMO_TEST_MODE="1"); env.pop("THEMO_POLL_S", None) if poll is None else env.__setitem__("THEMO_POLL_S", poll)
    return subprocess.run([sys.executable, regen, src, out, "--line", line, "--text", text, "--emotion", "excited",
                           "--voice-id-file", "voice.json", "--api-base", base, *extra], capture_output=True, text=True, env=env, cwd=cwd)
def mark(): return len(hits)
def between(a, b, suffix): return any(p.endswith(suffix) for p in hits[a:b])
def frame(path, t):
    w, h = (int(x) for x in subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], text=True).split(","))
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-ss", f"{t:.3f}", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return w, h, raw
def label_box(path, t):
    w, h, raw = frame(path, t)
    if len(raw) < w * h * 3: return None
    xs, ys, dark, white, y0 = [], [], [], [], max(0, h - max(140, h // 4))
    for y in range(y0, h):
        for x in range(w):
            i = (y * w + x) * 3; r, g, b = raw[i], raw[i + 1], raw[i + 2]
            if r > 4 and g > 4 and b > 4 and abs(int(r) - int(b)) < 40:
                xs.append(x); ys.append(y); (white if min(r, g, b) > 180 else dark).append((r, g, b))
    if not xs: return None
    return min(xs), min(ys), max(xs), max(ys), w, h, dark, white
def contrast(box):
    if not box or not box[6] or not box[7]: return 0.0
    def lin(c):
        x = c / 255; return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    def Y(p): return 0.2126 * lin(p[0]) + 0.7152 * lin(p[1]) + 0.0722 * lin(p[2])
    lo, hi = sorted((Y(box[6][0]), Y(box[7][0]))); return (hi + 0.05) / (lo + 0.05)
def fits(path, t):
    box = label_box(path, t)
    if not box: return False
    x0, y0, x1, y1, w = box[0], box[1], box[2], box[3], box[4]; return x0 >= 16 and x1 <= w - 16 and (y1 - y0 + 1) >= 28 and contrast(box) >= 7
def onset(path):
    # The new voice is a 220 Hz tone. Speech in the band is much quieter.
    raw = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-i", path, "-ss", "0.90", "-t", "0.25",
                                   "-vn", "-af", "bandpass=f=220:width_type=h:w=30", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"])
    samples = array.array("h"); samples.frombytes(raw[:len(raw) // 2 * 2]); vals = [sum(v * v for v in samples[i:i + 40]) / 40 for i in range(0, len(samples) - 40, 8)]
    if not vals: return None
    peak = max(vals); thr = 0.2 * peak
    for i, v in enumerate(vals):
        if v > thr and 0.90 + i / 1000.0 > 0.96:
            prev = vals[i - 1] if i else 0; frac = 0 if v == prev else (thr - prev) / (v - prev)
            return 0.90 + (i - 1 + frac) / 1000.0
    return None
def rows(path):
    return [json.loads(ln) for ln in open(path) if ln.strip()] if os.path.exists(path) else []
def folded(path):
    book = {}
    for r in rows(path):
        if "usd" in r and r.get("id"): book[r["id"]] = dict(r)
        elif r.get("id") in book and "status" in r: book[r["id"]]["status"] = r["status"]
    return list(book.values())
def pix(path, t, x, y):
    w, h, raw = frame(path, t); i = (min(y, h - 1) * w + min(x, w - 1)) * 3; return raw[i]
spec = importlib.util.spec_from_file_location("regenmod", regen); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
delays = list(mod.poll_delays()); pay = ["--spend", "--i-am-the-speaker", "--cap-usd", "2"]
n0 = mark(); dry = run([])
caps = [run(["--spend", "--i-am-the-speaker", "--cap-usd", c]).returncode != 0 for c in ("0", "-1", "nan", "inf", "0.001")]
consent, edge = run(["--spend"]), run(pay, line="0-1.2"); http = run(["--api-base", "http://example.com"])
open("span.txt", "w").write("[   1.0] alpha starts here\n[   1.8] beta is next\n[   2.6] gamma stays out\n")
picked = run(["--transcript", "span.txt"], line="1.0-2.6", text=""); n1 = mark()
spend = run(pay, "out.mp4"); logp = os.path.join(home, ".local", "state", "talking-head", "spend.jsonl")
mode = os.stat(logp).st_mode & 0o777 if os.path.exists(logp) else 0; plain = run(pay + ["--no-label", "--spend-log", "plain.jsonl"], "nolabel.mp4")
a = mark(); short = run(pay + ["--spend-log", "fit.jsonl"], "short.mp4", text="TOO-SHORT voice"); b = mark()
plan = run(["--spend", "--i-am-the-speaker", "--cap-usd", "0.10", "--spend-log", "plan.jsonl"]); c = mark()
wide = run(["--spend", "--i-am-the-speaker", "--cap-usd", "5", "--spend-log", "wide.jsonl"], "wide.mp4", "0.8-3.8", "x" * 4000); d = mark()
waste = run(["--spend", "--i-am-the-speaker", "--cap-usd", "0.50", "--spend-log", "waste.jsonl"], "waste.mp4", "0.8-3.8", "x" * 4000); e = mark()
open("prior.jsonl", "w").write('{"usd": 0.45, "status": "charged"}\n')
prior = run(["--spend", "--i-am-the-speaker", "--cap-usd", "0.50", "--spend-log", "prior.jsonl"]); f = mark(); bad_ok = True
for body in ('{"usd": NaN}\n', '{"usd": -100}\n', '{}\n', 'nope\n', '{"id": "dup", "usd": 0.1}\n{"id": "dup", "usd": 0.1}\n', '{"id": "ghost", "status": "charged"}\n'):
    open("bad.jsonl", "w").write(body); bad_ok = bad_ok and run(pay + ["--spend-log", "bad.jsonl"]).returncode == 2
g = mark(); open("held.jsonl", "w").write('{"model": "minimax/speech-2.6-hd", "usd": 0.49, "status": "reserved"}\n')
held = run(["--spend", "--i-am-the-speaker", "--cap-usd", "0.50", "--spend-log", "held.jsonl"]); h = mark(); st["fail_lip"] = True
fail = run(pay + ["--spend-log", "lip.jsonl"], "fail.mp4"); st["fail_lip"] = False; i = mark(); st["redirect"] = True
redir = run(pay + ["--spend-log", "redir.jsonl"]); st["redirect"] = False; st["leak"] = True
leak = run(pay + ["--spend-log", "leak.jsonl"]); st["leak"] = False
j = mark(); reuse = run(pay + ["--reuse-speech", "canned.wav", "--spend-log", "reuse.jsonl"], "reuse.mp4"); k = mark(); st["slow"], st["polls"] = True, []
slow = run(pay + ["--spend-log", "slow.jsonl"], "slow.mp4", poll=None); st["slow"] = False
gaps = [st["polls"][n + 1] - st["polls"][n] for n in range(len(st["polls"]) - 1)]; os.makedirs("other", exist_ok=True)
os.makedirs(os.path.dirname(logp), exist_ok=True); open(logp, "w").write('{"usd": 10, "status": "reserved"}\n'); os.chmod(logp, 0o600); m = mark(); away = run(pay, cwd="other"); n = mark()
p1080 = run(pay + ["--spend-log", "p1080.jsonl"], "out1080.mp4", src="p1080.mp4"); p720 = run(pay + ["--spend-log", "p720.jsonl"], "out720.mp4", src="p720.mp4")
a65 = mark(); ok65 = run(pay + ["--spend-log", "ok65.jsonl"], "ok65.mp4", "0.4-6.4", "x" * 65); b65 = mark()
open("ro.jsonl", "w").close(); os.chmod("ro.jsonl", 0o400); aro = mark(); ro = run(pay + ["--spend-log", "ro.jsonl"]); bro = mark()
open("go.txt", "w").write("0"); renv = os.environ.copy(); renv["THEMO_TEST_MODE"] = "1"; renv["THEMO_RACE_S"] = "0.4"; renv["HOME"] = home
rcode = "import importlib.util,sys,time; s=importlib.util.spec_from_file_location('r',sys.argv[1]); m=importlib.util.module_from_spec(s); s.loader.exec_module(m)\nwhile open(sys.argv[5]).read().strip()!='1': time.sleep(0.01)\nm.reserve(sys.argv[2],'m',float(sys.argv[3]),float(sys.argv[4]),'m')"
rps = [subprocess.Popen([sys.executable, "-c", rcode, regen, "race.jsonl", "0.20", "0.30", "go.txt"], env=renv, stderr=subprocess.DEVNULL) for _ in range(2)]
time.sleep(0.5); open("go.txt", "w").write("1"); rcs = sorted(p.wait() for p in rps)
race_usd = sum(r["usd"] for r in rows("race.jsonl") if "usd" in r); race_fold = mod.fold("race.jsonl")
lip_rows = [r for r in folded("lip.jsonl") if r.get("model") == "sync/lipsync-3"]
logs = "".join(p.stdout + p.stderr for p in (dry, consent, edge, http, picked, spend, plain, short, plan, wide, waste, prior, fail, redir, leak, reuse, slow, away, ok65, ro))
src_d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", "face.mp4"], text=True))
def stream_dur(path, sel):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", sel, "-show_entries", "stream=duration", "-of", "csv=p=0", path], text=True))
heard = onset("out.mp4") if spend.returncode == 0 else None
checks = {
    "dry_run_makes_no_network_call": dry.returncode == 0 and "dry run" in dry.stdout and n1 == n0 and not os.path.exists("x.mp4"),
    "caps_of_0_negative_nan_inf_refuse": all(caps) and n1 == n0, "consent_required": consent.returncode != 0 and n1 == n0,
    "edge_span_refuses_before_any_call": edge.returncode != 0 and n1 == n0, "http_base_refused": http.returncode != 0 and "https" in http.stderr and n1 == n0,
    "span_keeps_the_line_at_the_start": f"text_chars: {len('alpha starts here beta is next')}" in picked.stdout,
    "bad_fit_refuses_before_lipsync": short.returncode != 0 and "narrower span" in short.stderr and between(a, b, "/speech-2.6-hd") and not between(a, b, "/lipsync-3"),
    "plan_cap_spends_nothing": plan.returncode != 0 and "total" in plan.stderr and c == b and not rows("plan.jsonl"), "fit_estimate_spends_nothing": wide.returncode != 0 and "chars/s" in wide.stderr and "wider span" in wide.stderr and d == c and not rows("wide.jsonl"),
    "oversize_text_under_half_dollar_spends_nothing": waste.returncode != 0 and e == d and not rows("waste.jsonl"), "spend_log_is_per_user_and_mode_600": mode == 0o600 and not os.path.exists("spend.jsonl") and away.returncode != 0 and n == m,
    "prior_spend_counts": prior.returncode != 0 and "total" in prior.stderr and f == e, "bad_spend_log_refuses": bad_ok and g == f,
    "reserved_counts_toward_cap": held.returncode != 0 and h == g, "redirect_strips_authorization": redir.returncode != 0 and st["hit2"] and st["auth"] is None,
    "reservation_survives_lipsync_502": fail.returncode != 0 and between(h, i, "/lipsync-3") and lip_rows and lip_rows[-1]["status"] == "failed-after-send" and lip_rows[-1]["usd"] > 0,
    "hide_removes_the_key": leak.returncode != 0 and "[redacted]" in leak.stderr and KEY not in leak.stderr,
    "reuse_skips_speech_call": reuse.returncode == 0 and not between(j, k, "/speech-2.6-hd") and between(j, k, "/lipsync-3") and not any("speech" in r.get("model", "") for r in rows("reuse.jsonl")),
    "poll_backs_off_for_ten_minutes": delays[0] == 1 and abs(delays[1] - 2) < 1e-9 and max(delays) == 5 and abs(sum(delays) - 600) < 1e-3 and len(gaps) >= 2 and gaps[0] > 0.7 and gaps[1] > 1.5,
    "portrait_label_fits": p1080.returncode == 0 and p720.returncode == 0 and fits("out1080.mp4", 1.5) and fits("out720.mp4", 1.5),
    "splice_keeps_duration_and_sync": spend.returncode == 0 and abs(stream_dur("out.mp4", "v:0") - stream_dur("out.mp4", "a:0")) < 1 / 30 and abs(stream_dur("out.mp4", "v:0") - src_d) < 1 / 30,
    "label_on_for_two_seconds": spend.returncode == 0 and fits("out.mp4", 1.5) and fits("out.mp4", 2.4) and label_box("out.mp4", 0.2) is None,
    "voice_within_5ms_of_picture": heard is not None and abs(heard - 1.0) <= 0.005, "key_and_voice_id_not_printed": KEY not in logs and VOICE not in logs,
    "CONTROL: no-label span fails the label check": plain.returncode == 0 and "private draft" in plain.stderr and label_box("nolabel.mp4", 1.5) is None,
    "frame_before_the_span_matches_its_time": spend.returncode == 0 and abs(pix("out.mp4", 0.2, 200, 40) - 255 * 0.2) <= 25, "frame_after_the_span_matches_its_time": spend.returncode == 0 and abs(pix("out.mp4", 2.5, 200, 40) - 255 * 0.5) <= 25,
    "CONTROL: a shifted expectation is rejected": spend.returncode == 0 and abs(pix("out.mp4", 2.5, 200, 40) - 255 * 0.2) > 25,
    "normal_65_over_6s_passes_precheck": between(a65, b65, "/speech-2.6-hd") and not between(a65, b65, "/lipsync-3"),
    "one_reserve_wins": rcs == [0, 1] and abs(race_fold - race_usd) < 1e-9 and abs(race_fold - 0.20) < 1e-9,
    "readonly_log_exits_2_before_upload": ro.returncode == 2 and "not writable" in ro.stderr and aro == bro,
    "scheme_change_strips_authorization": not mod.same_origin("https://api.example/a", "http://api.example/a") and mod.same_origin("http://127.0.0.1/a", "http://127.0.0.1/b"),
}
prior_v = json.load(open(verdict_path)); prior_v["checks"].update(checks); prior_v["pass"] = all(prior_v["checks"].values())
json.dump(prior_v, open(verdict_path, "w"), indent=2); failed = [name for name, ok in checks.items() if not ok]
print(f"{sum(prior_v['checks'].values())} checks passed" if prior_v["pass"] else "failed: " + ", ".join(failed) + f" heard={heard}")
if spend.returncode != 0: sys.stderr.write(spend.stderr[-800:])
sys.exit(0 if prior_v["pass"] else 1)
PY
