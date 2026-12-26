#!/usr/bin/env python3
"""Punch in on talking-head jump cuts. One ffmpeg pass. Copy audio on a cut file; trim a longer source."""
import argparse, hashlib, json, math, os, statistics, subprocess, sys, tempfile, urllib.request
from fractions import Fraction
MIN_SEG, EMPH_Z = 1.2, 1.22
MODEL_URL = "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"
MODEL_SHA256 = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"
def run(cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.stderr.write((proc.stderr or "")[-4000:])
        raise SystemExit(proc.returncode or 1)
    return proc
def ffprobe(path, entries, stream=None):
    cmd = ["ffprobe", "-v", "error"] + (["-select_streams", stream] if stream else [])
    cmd += ["-show_entries", entries, "-of", "csv=p=0", path]
    return run(cmd).stdout.strip().splitlines()
def fesc(path):
    out = path.replace("\\", "\\\\").replace(":", "\\:")
    return "".join("\\" + ch if ch in "',;[]" else ch for ch in out)
def load_keep(path):
    report = json.load(open(path))
    keep = [(float(s), float(e)) for s, e in report["keep"]]
    if not keep or any(e <= s for s, e in keep):
        raise SystemExit("report keep is empty or a segment ends before it starts")
    return report, keep
def load_emphasis(path):
    if not path:
        return []
    data = json.load(open(path))
    rows = data.get("ranges", data.get("emphasis", data)) if isinstance(data, dict) else data
    return [(float(a), float(b)) for a, b in rows]
def assign(durations, zoom):
    # Long pieces alternate wide, punch, wide. A short piece copies a neighbour so it does not flash.
    chosen, arm = [None] * len(durations), 0
    for i, dur in enumerate(durations):
        if dur >= MIN_SEG:
            chosen[i] = 1.0 if arm % 2 == 0 else zoom
            arm += 1
    for i, dur in enumerate(durations):
        if chosen[i] is not None:
            continue
        prev = next((chosen[j] for j in range(i - 1, -1, -1) if chosen[j] is not None), None)
        nxt = next((chosen[j] for j in range(i + 1, len(durations)) if chosen[j] is not None), None)
        chosen[i] = prev if prev is not None else (nxt if nxt is not None else 1.0)
    return chosen
def zoom_spans(keep, zoom, emphasis):
    acc, spans = 0.0, []
    for dur, zed in zip((e - s for s, e in keep), assign([e - s for s, e in keep], zoom)):
        spans.append([acc, acc + dur, zed]); acc += dur
    if emphasis:
        points = [t for pair in emphasis for t in pair]
        split = []
        for t0, t1, zed in spans:
            marks = sorted({t0, t1, *[t for t in points if t0 < t < t1]})
            for u, v in zip(marks, marks[1:]):
                hit = any(u >= a - 1e-6 and v <= b + 1e-6 for a, b in emphasis)
                split.append([u, v, EMPH_Z if hit else zed])
        spans = split
    merged = []
    for t0, t1, zed in spans:
        if t1 <= t0 + 1e-4:
            continue
        if merged and abs(merged[-1][2] - zed) < 1e-3 and abs(merged[-1][1] - t0) < 1e-3:
            merged[-1][1] = t1
        else:
            merged.append([t0, t1, zed])
    return merged
def input_ranges(keep, report, in_dur, fps):
    total = sum(e - s for s, e in keep)
    a0 = float(report.get("audio_start_s") or 0)
    original = float(report.get("original_s") or 0)
    src_end = max(e + a0 for _, e in keep)
    # Length matches the kept pieces, but the stamps belong to a longer source: this file is the cut.
    edited = abs(in_dur - total) <= 0.2 and (original >= in_dur + 0.15 or src_end > in_dur + 0.5)
    if edited:
        acc, ranges = 0.0, []
        for start, end in keep:
            ranges.append((acc, acc + (end - start)))
            acc += end - start
        return ranges, True, a0
    ranges = [(s + a0, e + a0) for s, e in keep]
    if (original > 0 and abs(original - in_dur) > 0.5) or any(end > in_dur + 1.0 / float(fps) for _, end in ranges):
        print("this report does not belong to this file", file=sys.stderr); raise SystemExit(2)
    return ranges, False, a0
def needs_cut(ranges, in_dur, fps):
    tol = max(0.75 / float(fps), 1e-3)
    if abs(ranges[0][0]) > tol:
        return True
    prev = 0.0
    for start, end in ranges:
        if abs(start - prev) > tol:
            return True
        prev = end
    return abs(prev - in_dur) > max(tol, 1.0 / float(fps))
def crop_for(iw, ih, fx, fy, zoom):
    iw, ih = iw - iw % 2, ih - ih % 2  # even pixels; the window is clamped onto the face below
    if zoom <= 1.001:
        return iw, ih, 0, 0
    cw, ch = min(iw, max(2, int(iw / zoom) // 2 * 2)), min(ih, max(2, int(ih / zoom) // 2 * 2))
    x = max(0, min(int(round(fx - cw / 2.0)), iw - cw))
    y = max(0, min(int(round(fy - ch / 2.0)), ih - ch))
    x, y = x - x % 2, y - y % 2
    if x + cw > iw: x = iw - cw
    if y + ch > ih: y = ih - ch
    if fx < x: x = max(0, int(fx) // 2 * 2)
    if fy < y: y = max(0, int(fy) // 2 * 2)
    if fx > x + cw - 1: x = min(iw - cw, max(0, int(fx - cw + 2) // 2 * 2))
    if fy > y + ch - 1: y = min(ih - ch, max(0, int(fy - ch + 2) // 2 * 2))
    return cw, ch, x, y
def crop_events(spans, iw, ih, fx, fy, fps, ease):
    events, prev = [], spans[0][2]
    for i, (t0, t1, zed) in enumerate(spans):
        if i == 0 or not ease or zed <= prev + 1e-3:
            events.append((t0, crop_for(iw, ih, fx, fy, zed)))
        else:
            dur = min(0.4, max(t1 - t0, 1.0 / float(fps)))  # push in only; a pull back is a cut
            steps = max(1, int(round(dur * float(fps))))
            for step in range(1, steps + 1):
                u = step / steps
                events.append((t0 + dur * u, crop_for(iw, ih, fx, fy, prev + (zed - prev) * u)))
        prev = zed
    return events
def write_sendcmd(path, events):
    # x and y go to 0 before the window grows, so the crop never hangs off the frame.
    lines = [f"{max(t, 0):.4f} crop x 0, crop y 0, crop w {cw}, crop h {ch}, crop x {x}, crop y {y};"
             for t, (cw, ch, x, y) in events]
    open(path, "w").write("\n".join(lines) + "\n")
def yunet_model():
    p = os.path.expanduser("~/.cache/talking-head/models/face_detection_yunet_2023mar.onnx")
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        urllib.request.urlretrieve(MODEL_URL, p + ".part"); os.replace(p + ".part", p)
    if hashlib.sha256(open(p, "rb").read()).hexdigest() != MODEL_SHA256:
        sys.exit(f"{p} does not match the pinned YuNet model; delete it to download again")
    return p
def find_face(src, spec, iw, ih, ranges):
    if spec != "auto":
        x, y = (float(v) for v in spec.split(","))
        if 0 <= x <= 1 and 0 <= y <= 1: x, y = x * iw, y * ih
        return min(max(x, 0), iw - 1), min(max(y, 0), ih - 1), "given"
    try:
        import cv2
    except ImportError:
        return iw / 2.0, ih / 3.0, "centre"  # frame centre, upper third
    t0, t1 = ranges[0][0], ranges[-1][1]
    times = [t0 + max(t1 - t0, 1e-3) * (i + 0.5) / 5 for i in range(5)]
    boxes, det = [], None
    for t in times:
        fd, jpg = tempfile.mkstemp(suffix=".jpg"); os.close(fd)
        try:
            run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", jpg])
            frame = cv2.imread(jpg)
            if frame is None: continue
            size = (frame.shape[1], frame.shape[0])
            try:
                det = det or cv2.FaceDetectorYN.create(yunet_model(), "", size, 0.6)
            except Exception as err:
                print(f"yunet unavailable ({err}); falling back to centre crop", file=sys.stderr)
                return iw / 2.0, ih / 3.0, "centre"
            det.setInputSize(size)
            _n, faces = det.detect(frame)
            if faces is not None and len(faces):
                box = max(faces, key=lambda r: float(r[2]) * float(r[3]))
                boxes.append([float(v) for v in box[:4]])
        finally:
            if os.path.isfile(jpg): os.remove(jpg)
    if not boxes:
        return iw / 2.0, ih / 3.0, "centre"
    x, y, w, h = (statistics.median(col) for col in zip(*boxes))
    return min(max(x + w / 2.0, 0), iw - 1), min(max(y + h / 2.0, 0), ih - 1), "yunet"
def build_filter(ranges, spans, iw, ih, fx, fy, fps, ease, cmd_path, cut, has_audio):
    rate = float(fps)
    events = crop_events(spans, iw, ih, fx, fy, fps, ease)
    cw, ch, x, y = events[0][1]
    write_sendcmd(cmd_path, events)
    ow, oh = iw - iw % 2, ih - ih % 2  # crop uses the input aspect; scale back to that size
    zoom = (f"sendcmd=f={fesc(cmd_path)},crop={cw}:{ch}:{x}:{y},"
            f"scale={ow}:{oh}:flags=lanczos,setsar=1,format=yuv420p[v]")
    head = f"[0:v]fps={fps.numerator}/{fps.denominator}:start_time=0"
    if not cut:
        return head + "," + zoom
    pieces = [(f0, f1) for start, end in ranges if (f1 := int(round(end * rate))) > (f0 := max(0, int(round(start * rate))))]
    if not pieces:
        raise SystemExit("keep ranges contain no frames")
    n = len(pieces)
    chain = []
    if n == 1:
        f0, f1 = pieces[0]
        chain.append(f"{head},trim=start_frame={f0}:end_frame={f1},setpts=PTS-STARTPTS[cat]")
    else:
        chain.append(head + f",split={n}" + "".join(f"[s{i}]" for i in range(n)))
        chain += [f"[s{i}]trim=start_frame={f0}:end_frame={f1},setpts=PTS-STARTPTS[v{i}]" for i, (f0, f1) in enumerate(pieces)]
        chain.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[cat]")
    chain.append(f"[cat]{zoom}")
    if has_audio and n == 1:
        f0, f1 = pieces[0]
        chain.append(f"[0:a]atrim=start={f0 / rate:.6f}:end={f1 / rate:.6f},asetpts=PTS-STARTPTS[a]")
    elif has_audio:
        chain.append("[0:a]asplit=" + str(n) + "".join(f"[a{i}]" for i in range(n)))
        chain += [f"[a{i}]atrim=start={f0 / rate:.6f}:end={f1 / rate:.6f},asetpts=PTS-STARTPTS[b{i}]" for i, (f0, f1) in enumerate(pieces)]
        chain.append("".join(f"[b{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[a]")
    return ";".join(chain)
def main():
    parser = argparse.ArgumentParser(description="Punch-in zoom at talking-head jump cuts")
    parser.add_argument("src")
    parser.add_argument("out")
    parser.add_argument("--report", required=True)
    parser.add_argument("--emphasis", help="JSON list of [start, end] output seconds")
    parser.add_argument("--zoom", type=float, default=1.12)
    parser.add_argument("--face", default="auto", help="auto, or x,y in pixels (fractions if both are 0 to 1)")
    parser.add_argument("--ease", action="store_true", help="push in over 0.4 s; a pull back stays a hard cut")
    args = parser.parse_args()
    if os.path.exists(args.out) and os.path.samefile(args.out, args.src):
        raise SystemExit("refusing to overwrite the source")
    if not math.isfinite(args.zoom) or args.zoom < 1:
        print(f"zoom {args.zoom} is invalid or below 1", file=sys.stderr); raise SystemExit(2)
    zoom = args.zoom
    if abs(zoom - 1.0) > 1e-3 and not 1.08 <= zoom <= 1.15:
        print(f"zoom {zoom} is outside 1.08-1.15; 1.12 is the usual punch", file=sys.stderr)
    report, keep = load_keep(args.report)
    size = ffprobe(args.src, "stream=width,height", "v:0")[0].split(",")
    iw, ih = int(size[0]), int(size[1])
    fps = Fraction(ffprobe(args.src, "stream=r_frame_rate", "v:0")[0].strip() or "30/1")
    if fps <= 0:
        raise SystemExit("video has no frame rate")
    in_dur = float(ffprobe(args.src, "format=duration")[0])
    has_audio = any("audio" in line for line in ffprobe(args.src, "stream=codec_type", "a") or [])
    ranges, edited, a0 = input_ranges(keep, report, in_dur, fps)
    cut = needs_cut(ranges, in_dur, fps)
    spans = zoom_spans(keep, zoom, load_emphasis(args.emphasis))
    fx, fy, method = find_face(args.src, args.face, iw, ih, ranges)
    with tempfile.TemporaryDirectory(prefix="thj-") as tmp:
        graph = build_filter(ranges, spans, iw, ih, fx, fy, fps, args.ease, os.path.join(tmp, "c.cmd"), cut, has_audio)
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", args.src, "-filter_complex", graph, "-map", "[v]"]
        if has_audio and not cut:
            cmd += ["-map", "0:a", "-c:a", "copy"]
        elif has_audio:
            cmd += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
        cmd += ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", args.out]
        run(cmd)
    print(json.dumps({
        "face_method": method, "face_xy": [round(fx, 1), round(fy, 1)], "edited_input": edited,
        "audio_copy": bool(has_audio and not cut), "audio_start_s": a0, "zoom": zoom, "ease": bool(args.ease),
        "planned_s": round(sum(e - s for s, e in keep), 3), "spans": [[round(a, 3), round(b, 3), round(z, 3)] for a, b, z in spans],
    }, indent=2))
    return 0
if __name__ == "__main__":
    sys.exit(main())
