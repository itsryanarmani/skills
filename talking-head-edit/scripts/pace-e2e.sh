#!/usr/bin/env bash
# End-to-end check for pace.py. Builds a spoken clip with three planted pauses
# (a hesitation inside a sentence, a sentence end with a breath and a lip click
# inside it, and a pause marked as a hold), runs pace.py + tidy.sh, then
# measures each heard pause in the output. A control run with the fixed-length
# rule (no planner) must FAIL, or the test cannot see what it guards.
# Needs macOS `say`, ffmpeg, python3 + numpy, and whisper (Python) for word times.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT; verdict="${1:-$work/verdict.json}"
[[ "$verdict" = /* ]] || verdict="$PWD/$verdict"
cd "$work"
command -v say >/dev/null || { echo "pace-e2e: needs macOS say on PATH" >&2; exit 2; }

# pauses: 1.2 s hesitation after "show you", 2.0 s sentence end after "new", 2.0 s hold after "time",
# and a short real word ("and") alone between two 0.7 s pauses: it must survive (F5), not pass for a smack.
# F8 checks the same case exactly, with whisper's word end 0.3 s late, which say+whisper rarely produce.
say -o s.aiff 'Today I want to show you [[slnc 1200]] something new. [[slnc 2000]] It saves you time. [[slnc 2000]] It costs nothing [[slnc 700]] and [[slnc 700]] it is fast.'
ffmpeg -loglevel error -y -i s.aiff -ar 48000 -ac 1 -af volume=-10dB speech.wav
command -v whisper >/dev/null || { echo "pace-e2e: needs Python whisper on PATH (pip install openai-whisper)" >&2; exit 2; }
asr() { whisper "$1" --model base.en --language en --word_timestamps True --output_format json \
          --output_dir "$2" --verbose False >/dev/null 2>&1; }
asr speech.wav sw
# a room floor (say writes digital silence, which no camera does), then a breath (about +15 dB
# over the floor), a 20 ms lip click and a 0.12 s lip smack inside the sentence-end pause
python3 -I - <<'PY'
import json, wave, struct, random
w = [x for s in json.load(open("sw/speech.json"))["segments"] for x in s["words"]]
new = next(x for x in w if x["word"].strip().lower().startswith("new"))["end"]
r = wave.open("speech.wav"); n, sr = r.getnframes(), r.getframerate()
x = list(struct.unpack(f"<{n}h", r.readframes(n)))
random.seed(1)
x = [v + int(random.gauss(0, 40)) for v in x]                                  # room floor, about -58 dBFS
b0 = int((new + 0.8) * sr)
for i in range(int(0.25 * sr)): x[b0 + i] += int(random.gauss(0, 230))          # breath, about +15 dB
c0 = int((new + 1.3) * sr)
for i in range(int(0.02 * sr)): x[c0 + i] += int(random.gauss(0, 2500))         # lip click
k0 = int((new + 1.6) * sr)
for i in range(int(0.12 * sr)): x[k0 + i] += int(random.gauss(0, 2500))         # 0.12 s smack: speech-loud, no word
x = [max(-32768, min(32767, v)) for v in x]
o = wave.open("planted.wav", "w"); o.setnchannels(1); o.setsampwidth(2); o.setframerate(sr)
o.writeframes(struct.pack(f"<{n}h", *x)); o.close()
json.dump({"hold_after": next(x for x in w if x["word"].strip().lower().startswith("time"))["end"]}, open("t.json", "w"))
PY
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 planted.wav)
ffmpeg -loglevel error -y -f lavfi -i "color=c=0x335577:s=640x360:r=30:d=$dur" -i planted.wav \
  -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest in.mp4
ffmpeg -loglevel error -y -i in.mp4 -vn -ac 1 -ar 16000 a.wav; asr a.wav src
hold=$(python3 -c "import json;print(json.load(open('t.json'))['hold_after'] + 0.8)")
echo "{\"hold\": [$hold]}" > beats.json
python3 -I "$here/pace.py" in.mp4 src/a.json --beats beats.json --json plan.json > cuts.txt
# shellcheck disable=SC2046  # one --cut argument per word
bash "$here/tidy.sh" in.mp4 paced.mp4 --gap 30 $(cat cuts.txt) > paced.json 2>/dev/null || true
bash "$here/tidy.sh" in.mp4 fixed.mp4 > fixed.json 2>/dev/null || true      # CONTROL: fixed-length rule only
for v in paced fixed; do ffmpeg -loglevel error -y -i $v.mp4 -vn -ac 1 -ar 16000 $v.wav; asr $v.wav $v; done

python3 -I - "$verdict" "$here" <<'PY'
import json, sys
import numpy as np
sys.path.insert(0, sys.argv[2]); import pace
def heard(js, wav):
    """Heard pause (between real speech runs) after each planted word, and the word list."""
    w = [x for s in json.load(open(js))["segments"] for x in s["words"]]
    # own speech rule, not pace.pauses() (it reuses only the energy and run helpers): a test that
    # measures with the rule under test cannot fail.
    # A listener hears speech as a run >= 0.15 s above floor+20 dB; a click or smack is part of the pause.
    db = pace.energy_db(wav); fl = float(np.percentile(db, 10)); sp = np.zeros(len(db), bool)
    for a, b in pace.runs(db > fl + 20, 15):
        sp[a:b] = True
    runs = pace.runs(~sp, 12)
    out = {}
    for key in ("you", "new", "time"):
        end = next(x for x in w if x["word"].strip().lower().strip(".,") == key)["end"]
        # whisper word ends drift late into the pause: take the longest pause within 0.5 s of it
        near = [(e - s) / 100 for s, e in runs if s / 100 < end + 0.5 and e / 100 > end - 0.5]
        out[key] = round(max(near), 2) if near else 0.0
    return out, [x["word"].strip().lower().strip(".,") for x in w]
src, sw = heard("src/a.json", "a.wav")
got, gw = heard("paced/paced.json", "paced.wav")
ctl, _ = heard("fixed/fixed.json", "fixed.wav")
v = json.load(open("paced.json"))
def ok(p):  # F1 hesitation shrinks, F2 sentence end keeps a beat, F3 hold stays, F4 breath+click do not split
    return p["you"] <= 0.28 and 0.3 <= p["new"] <= 0.6 and p["time"] >= 0.65
checks = {
  "planted pauses are long in the source (test is meaningful)": min(src.values()) >= 1.0,
  # bands do not overlap: mid <= 0.28 < sentence 0.3..0.6 < hold >= 0.65, so a pause put in
  # the wrong class fails its own check
  "F1 hesitation inside a sentence: heard <= 0.28 s": got["you"] <= 0.28,
  # the meter counts a word's fading tail (< 0.15 s) as pause, so a 0.38 s beat reads about 0.55 s
  "F2+F4 sentence end with breath, click and smack: heard 0.3..0.6 s": 0.3 <= got["new"] <= 0.6,
  "F3 hold: heard >= 0.65 s": got["time"] >= 0.65,
  "F5 no word lost or added": sw == gw,
  "F6 tidy verdict passes (joins in silence, no edge warnings)": v.get("pass") is True,
  "F7 no pause got longer": all(got[k] <= src[k] + 0.02 for k in src),
  "CONTROL: the fixed-length rule fails the pause checks": not ok(ctl),
}
# F8, exact: a 0.2 s word at speech level between two 0.7 s pauses, whisper's end 0.3 s late.
# It must stay speech (two pauses). The old rule (0.25 s, 0.15 s reach) merged it away.
def split_kept(**kw):
    db = np.full(400, -60.0); db[100:170] = -20; db[240:260] = -20; db[330:400] = -20
    w = [{"word": " it", "start": 1.0, "end": 1.7}, {"word": " and", "start": 2.4, "end": 2.9},
         {"word": " fast", "start": 3.3, "end": 4.0}]
    runs, _, _ = pace.pauses(db, w, **kw)
    return sum(1 for a, b in runs if 170 <= a and b <= 330)
checks["F8 a short word between pauses is not merged as a smack"] = split_kept() == 2
checks["CONTROL: the old merge rule (0.25 s, 0.15 s reach) eats it"] = split_kept(max_click=0.25, word_reach=0.15) < 2
res = {"source": src, "paced": got, "control": ctl, "checks": checks, "pass": all(checks.values())}
json.dump(res, open(sys.argv[1], "w"), indent=2)
print(json.dumps(res, indent=2))
sys.exit(0 if res["pass"] else 1)
PY
