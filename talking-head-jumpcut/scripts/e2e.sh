#!/usr/bin/env bash
# Ways this check can fail:
# - framing equal across a join (two long segments share a zoom)
# - segment boundaries drift from the report
# - crop cuts off the face
# - audio changed or shifted
# - duration changes by more than one frame
# - short-segment flicker
# - a vertical 1080x1920 clip is stretched (output must stay 1080x1920)
# - a report from a different file is applied (keep ends after the input; exit 2)
# - zoom below 1 is accepted (0.9 must exit 2)
# - face detection misses an off-centre face (crop centre within 10% of width)
# A control run with --zoom 1.0 must fail the framing check.
# Needs ffmpeg, python3, and opencv (cv2.FaceDetectorYN). YuNet downloads once.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
verdict="${1:-$work/verdict.json}"; [[ "$verdict" = /* ]] || verdict="$PWD/$verdict"
export PYTHONDONTWRITEBYTECODE=1
python3 - "$here" "$work" "$verdict" <<'PY'
import json, subprocess, sys
here, work, verdict = sys.argv[1:]
FPS, W, H = 30, 1920, 1080
def sh(cmd):
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode:
        sys.stderr.buffer.write(proc.stderr[-2000:]); raise SystemExit(proc.returncode)
    return proc
def jc(*args):
    return sh(["python3", f"{here}/jumpcut.py", *args])
def make(path, seconds, box):
    x, y, bw, bh = box
    graph = (f"color=c=0x303030:s={W}x{H}:r={FPS}:d={seconds},format=rgb24,"
             f"geq=r='255*mod(T\\,1)':g='255*mod(T\\,1)':b='255*mod(T\\,1)',"
             f"drawbox=x={x}:y={y}:w={bw}:h={bh}:color=0x00ff00:t=fill")
    sh(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", graph,
        "-f", "lavfi", "-i", f"aevalsrc=0.45*sin(2*PI*(90+7*t)*t):s=48000:d={seconds}", "-shortest",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "veryfast", "-c:a", "aac", "-b:a", "192k", path])
def rgb(path, n):
    raw = sh(["ffmpeg", "-v", "error", "-i", path, "-vf", f"select=eq(n\\,{n})",
              "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]).stdout
    if len(raw) != W * H * 3: raise SystemExit(f"frame {n} of {path} is {len(raw)} bytes")
    return raw
def green(raw):
    pts = [(x, y) for y in range(0, H, 2) for x in range(0, W, 2)
           if (g := raw[(i := y * W * 3 + x * 3) + 1]) > 140 and g > raw[i] + 30 and g > raw[i + 2] + 30]
    return None if not pts else (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
def luma(raw):
    vals = [raw[i] for i in range(0, len(raw), 3 * 64)
            if not (raw[i + 1] > 140 and raw[i + 1] > raw[i] + 30 and raw[i + 1] > raw[i + 2] + 30)]
    vals.sort(); return vals[len(vals) // 2]
def packets(path):
    return int(sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", path]).stdout)
def pcm(path):
    return sh(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]).stdout
def samples(buf, t0, t1, rate=16000):
    view = memoryview(buf).cast("h"); return list(view[max(0, int(t0 * rate)):max(0, int(t1 * rate))])
def corr(a, b):
    n = min(len(a), len(b))
    if n < 50: return 0.0
    ma, mb = sum(a[:n]) / n, sum(b[:n]) / n
    num = den_a = den_b = 0.0
    for i in range(n):
        x, y = a[i] - ma, b[i] - mb; num += x * y; den_a += x * x; den_b += y * y
    return 0.0 if den_a < 1 or den_b < 1 else num / (den_a ** 0.5 * den_b ** 0.5)
def src_at(t, keep):
    acc = 0.0
    for s, e in keep:
        if t <= acc + (e - s) + 1e-6: return s + (t - acc)
        acc += e - s
    return keep[-1][1]
def wh(path):
    return sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path]).stdout.decode().strip()
make(f"{work}/in.mp4", 9, (20, 400, 200, 240))  # face sits left; a centre crop at 1.12 cuts it
keep = [[0.0, 2.0], [2.0, 4.0], [4.0, 4.6], [5.2, 7.2], [7.2, 9.0]]
json.dump({"original_s": 9.0, "audio_start_s": 0, "keep": keep}, open(f"{work}/rep.json", "w"))
json.dump([[0.30, 0.90]], open(f"{work}/emph.json", "w"))
jc(f"{work}/in.mp4", f"{work}/out.mp4", "--report", f"{work}/rep.json", "--emphasis", f"{work}/emph.json", "--face", "120,520")
jc(f"{work}/in.mp4", f"{work}/flat.mp4", "--report", f"{work}/rep.json", "--zoom", "1.0", "--face", "120,520")
make(f"{work}/edit.mp4", 4, (860, 420, 200, 240))
json.dump({"original_s": 40, "audio_start_s": 0.15, "keep": [[2, 4], [10, 12]]}, open(f"{work}/edit.json", "w"))
copy = json.loads(jc(f"{work}/edit.mp4", f"{work}/copy.mp4", "--report", f"{work}/edit.json").stdout)
durs = [e - s for s, e in keep]
mids = [sum(durs[:i]) + d * 0.7 for i, d in enumerate(durs)]
def widths(path):
    return [None if (b := green(rgb(path, int(round(t * FPS))))) is None else b[2] - b[0] for t in mids]
wide, flat = widths(f"{work}/out.mp4"), widths(f"{work}/flat.mp4")
pairs = [i for i in range(len(durs) - 1) if durs[i] >= 1.2 and durs[i + 1] >= 1.2]
face_ok, times, wrong = [], [], []
for t in mids:
    box = green(rgb(f"{work}/out.mp4", int(round(t * FPS))))
    face_ok.append(bool(box) and box[0] >= 8 and box[1] >= 8 and box[2] <= W - 8 and box[3] <= H - 8)
    got = luma(rgb(f"{work}/out.mp4", int(round(t * FPS))))
    times.append(abs(got - luma(rgb(f"{work}/in.mp4", int(round(src_at(t, keep) * FPS))))))
    shifted = int(round((src_at(t, keep) + 0.27) * FPS)) % (9 * FPS)
    wrong.append(abs(got - luma(rgb(f"{work}/in.mp4", shifted))))
emph, base = green(rgb(f"{work}/out.mp4", 18)), green(rgb(f"{work}/out.mp4", 45))
src_pcm, out_pcm = pcm(f"{work}/in.mp4"), pcm(f"{work}/out.mp4")
audio_ok = True
for t in (0.6, 3.1, 5.2):
    best, best_lag = -1.0, 9
    for lag_ms in range(-40, 45, 5):
        lag = lag_ms / 1000.0
        score = corr(samples(out_pcm, t, t + 0.35), samples(src_pcm, src_at(t, keep) + lag, src_at(t, keep) + lag + 0.35))
        if score > best: best, best_lag = score, lag
    bad = corr(samples(out_pcm, t, t + 0.35), samples(src_pcm, src_at(t, keep) + 0.27, src_at(t, keep) + 0.27 + 0.35))
    audio_ok = audio_ok and best > 0.75 and abs(best_lag) <= 1 / FPS + 0.01 and best > bad + 0.15
edit_pcm, copy_pcm = pcm(f"{work}/edit.mp4"), pcm(f"{work}/copy.mp4")
n = min(len(edit_pcm), len(copy_pcm))
audio_delta = max((abs(a - b) for a, b in zip(edit_pcm[:n], copy_pcm[:n])), default=999)
copy_w = [green(rgb(f"{work}/copy.mp4", n)) for n in (30, 90)]
copy_widths = [None if b is None else b[2] - b[0] for b in copy_w]
size = wh(f"{work}/out.mp4")
shorts = [i for i, dur in enumerate(durs) if dur < 1.2]
sh(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=0x303030:s=1080x1920:r=30:d=2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", f"{work}/vert.mp4"])
json.dump({"original_s": 2.0, "audio_start_s": 0, "keep": [[0.0, 1.5]]}, open(f"{work}/vert.json", "w"))
jc(f"{work}/vert.mp4", f"{work}/vert-out.mp4", "--report", f"{work}/vert.json", "--face", "540,640", "--zoom", "1.12")
zoom_low = subprocess.run(["python3", f"{here}/jumpcut.py", f"{work}/in.mp4", f"{work}/low.mp4", "--report", f"{work}/rep.json", "--zoom", "0.9", "--face", "120,520"], capture_output=True, text=True)
json.dump({"original_s": 90, "audio_start_s": 0, "keep": [[0.0, 40.0]]}, open(f"{work}/other.json", "w"))
foreign = subprocess.run(["python3", f"{here}/jumpcut.py", f"{work}/in.mp4", f"{work}/nope.mp4", "--report", f"{work}/other.json", "--face", "120,520"], capture_output=True, text=True)
sh(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-loop", "1", "-i", f"{here}/fixtures/face-front.jpg", "-f", "lavfi", "-i", "color=c=0x202020:s=1280x720:r=30:d=2",
    "-filter_complex", "[1][0]overlay=40:40:shortest=1", "-frames:v", "60", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "18", f"{work}/face.mp4"])
json.dump({"original_s": 2.0, "audio_start_s": 0, "keep": [[0.0, 1.5]]}, open(f"{work}/face.json", "w"))
face = json.loads(jc(f"{work}/face.mp4", f"{work}/face-out.mp4", "--report", f"{work}/face.json").stdout)  # jpg face x≈318, overlay x=40
checks = {
    "framing_differs_at_every_long_join": all(wide[i] is not None and abs(wide[i] - wide[i + 1]) >= 12 for i in pairs),
    "CONTROL_zoom_1_framing_check_fails": not all(flat[i] is not None and abs(flat[i] - flat[i + 1]) >= 12 for i in pairs),
    "boundaries_match_report": all(err <= 22 for err in times),
    "CONTROL_shifted_time_is_rejected": all(err > 40 for err in wrong),
    "face_not_cropped": all(face_ok),
    "short_segment_does_not_flicker": all(min(abs(wide[i] - wide[i - 1]) if i else 99, abs(wide[i] - wide[i + 1]) if i + 1 < len(wide) else 99) <= 10 for i in shorts),
    "emphasis_punches_harder": emph and base and (emph[2] - emph[0]) >= (base[2] - base[0]) + 10,
    "audio_matches_keep": audio_ok,
    "audio_copy_is_identical": audio_delta == 0 and copy.get("audio_copy") is True,
    "duration_within_one_frame": abs(packets(f"{work}/out.mp4") - int(round(sum(durs) * FPS))) <= 1 and abs(packets(f"{work}/copy.mp4") - packets(f"{work}/edit.mp4")) <= 1,
    "output_is_1080p30": "1920,1080" in size and None not in copy_widths and abs(copy_widths[0] - copy_widths[1]) >= 12,
    "face_method_reported": copy.get("face_method") in {"yunet", "centre"},
    "vertical_keeps_1080x1920": wh(f"{work}/vert-out.mp4") == "1080,1920",
    "foreign_report_exits_2": foreign.returncode == 2 and "this report does not belong to this file" in foreign.stderr,
    "zoom_below_1_exits_2": zoom_low.returncode == 2 and "below 1" in zoom_low.stderr,
    "face_detector_centres_crop": face.get("face_method") == "yunet" and abs(face["face_xy"][0] - 358) <= 1280 * 0.10,
}
json.dump({"pass": all(checks.values()), "checks": checks}, open(verdict, "w"), indent=2)
print(json.dumps({"pass": all(checks.values()), "checks": checks}, indent=2))
sys.exit(0 if all(checks.values()) else 1)
PY
