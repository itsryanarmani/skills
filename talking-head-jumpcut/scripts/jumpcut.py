#!/usr/bin/env python3
"""Punch in on talking-head jump cuts. One ffmpeg pass. Copy audio on a cut file; trim a longer source."""
import argparse, hashlib, json, os, subprocess, sys, tempfile
from fractions import Fraction
from shutil import which
OUT_W, OUT_H, MIN_SEG, EMPH_Z = 1920, 1080, 1.2, 1.22
# Vision origin is the bottom left. Print the centre as top-left fractions.
VISION = """import Foundation
import Vision
import AppKit
let p = CommandLine.arguments[1]
guard let img = NSImage(contentsOf: URL(fileURLWithPath: p)),
      let tiff = img.tiffRepresentation, let rep = NSBitmapImageRep(data: tiff),
      let cg = rep.cgImage else { exit(2) }
let req = VNDetectFaceRectanglesRequest()
do { try VNImageRequestHandler(cgImage: cg, options: [:]).perform([req]) } catch { exit(2) }
let faces = (req.results as? [VNFaceObservation]) ?? []
guard let f = faces.max(by: { $0.boundingBox.width * $0.boundingBox.height < $1.boundingBox.width * $1.boundingBox.height }) else { exit(3) }
print(String(format: "%.6f %.6f", f.boundingBox.midX, 1.0 - f.boundingBox.midY))
"""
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
        spans.append([acc, acc + dur, zed])
        acc += dur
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
def input_ranges(keep, report, in_dur):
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
    return [(s + a0, e + a0) for s, e in keep], False, a0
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
    if x + cw > iw:
        x = iw - cw
    if y + ch > ih:
        y = ih - ch
    if fx < x:
        x = max(0, int(fx) // 2 * 2)
    if fy < y:
        y = max(0, int(fy) // 2 * 2)
    if fx > x + cw - 1:
        x = min(iw - cw, max(0, int(fx - cw + 2) // 2 * 2))
    if fy > y + ch - 1:
        y = min(ih - ch, max(0, int(fy - ch + 2) // 2 * 2))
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
def vision_pyobjc(jpg):
    try:
        import Vision
        from Foundation import NSURL
        from Quartz import CIImage
        image = CIImage.imageWithContentsOfURL_(NSURL.fileURLWithPath_(jpg))
        req = Vision.VNDetectFaceRectanglesRequest.alloc().init()
        ok, _err = Vision.VNImageRequestHandler.alloc().initWithCIImage_options_(image, None).performRequests_error_([req], None)
        faces = list(req.results() or []) if ok and image is not None else []
        box = max(faces, key=lambda f: f.boundingBox().size.width * f.boundingBox().size.height).boundingBox()
        return box.origin.x + box.size.width / 2, 1 - (box.origin.y + box.size.height / 2)
    except Exception:
        return None
def vision_swift(jpg):
    if not which("swiftc"):
        return None
    binary = os.path.join(tempfile.gettempdir(), "thj-face-" + hashlib.sha256(VISION.encode()).hexdigest()[:12])
    if not os.path.isfile(binary):
        open(binary + ".swift", "w").write(VISION)
        if subprocess.run(["swiftc", "-O", "-o", binary, binary + ".swift"], capture_output=True, timeout=120).returncode:
            return None
    proc = subprocess.run([binary, jpg], capture_output=True, text=True, timeout=30)
    if proc.returncode or not proc.stdout.strip():
        return None
    x, y = proc.stdout.split()[:2]
    return float(x), float(y)
def haar(jpg):
    try:
        import cv2
        frame = cv2.imread(jpg)
        cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        found = [] if frame is None or cascade.empty() else cascade.detectMultiScale(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), 1.1, 4)
        if len(found) == 0:
            return None
        x, y, w, h = max(found, key=lambda b: b[2] * b[3])
        return (x + w / 2) / frame.shape[1], (y + h / 2) / frame.shape[0]
    except Exception:
        return None
def find_face(src, spec, iw, ih, seek):
    if spec != "auto":
        x, y = (float(v) for v in spec.split(","))
        if 0 <= x <= 1 and 0 <= y <= 1:
            x, y = x * iw, y * ih
        return min(max(x, 0), iw - 1), min(max(y, 0), ih - 1), "given"
    jpg = None
    try:
        fd, jpg = tempfile.mkstemp(suffix=".jpg")
        os.close(fd)
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{seek:.3f}", "-i", src, "-frames:v", "1", jpg])
        for fn in (vision_pyobjc, vision_swift):
            hit = fn(jpg)
            if hit:
                return hit[0] * iw, hit[1] * ih, "vision"
        hit = haar(jpg)
        if hit:
            return hit[0] * iw, hit[1] * ih, "haar"
    except (subprocess.TimeoutExpired, OSError, ValueError):
        pass
    finally:
        if jpg and os.path.isfile(jpg):
            os.remove(jpg)
    return iw / 2.0, ih / 3.0, "centre"  # frame centre, upper third
def build_filter(ranges, spans, iw, ih, fx, fy, fps, ease, cmd_path, cut, has_audio):
    rate = float(fps)
    events = crop_events(spans, iw, ih, fx, fy, fps, ease)
    cw, ch, x, y = events[0][1]
    write_sendcmd(cmd_path, events)
    zoom = (f"sendcmd=f={fesc(cmd_path)},crop={cw}:{ch}:{x}:{y},"
            f"scale={OUT_W}:{OUT_H}:flags=lanczos,setsar=1,format=yuv420p[v]")
    head = f"[0:v]fps={fps.numerator}/{fps.denominator}:start_time=0"
    if not cut:
        return head + "," + zoom
    pieces = []
    for start, end in ranges:
        f0, f1 = max(0, int(round(start * rate))), int(round(end * rate))
        if f1 > f0:
            pieces.append((f0, f1))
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
    if os.path.abspath(args.src) == os.path.abspath(args.out):
        raise SystemExit("refusing to overwrite the source")
    zoom = args.zoom if args.zoom >= 1 else 1.0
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
    ranges, edited, a0 = input_ranges(keep, report, in_dur)
    cut = needs_cut(ranges, in_dur, fps)
    spans = zoom_spans(keep, zoom, load_emphasis(args.emphasis))
    fx, fy, method = find_face(args.src, args.face, iw, ih, (ranges[0][0] + ranges[0][1]) / 2)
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
        "planned_s": round(sum(e - s for s, e in keep), 3),
        "spans": [[round(a, 3), round(b, 3), round(z, 3)] for a, b, z in spans],
    }, indent=2))
    return 0
if __name__ == "__main__":
    sys.exit(main())
