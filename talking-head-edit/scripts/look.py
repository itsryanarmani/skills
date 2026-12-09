#!/usr/bin/env python3
"""Look at the speaker, not only listen. Flags spans where the head turns away or the
face is gone, and writes face sheets (one tile per 0.5 s, with times) for a person or
a model to read for what a detector cannot see: a thinking face, eyes off camera, a
stray hand. Audio checks cannot find any of these: a silent look-away reads as a pause.

  look.py IN.mp4 [--out DIR] [--report IN.report.json] [--yaw 0.4] [--fps 4]

Prints a JSON report. Exit 0: no flags. Exit 1: flags (each with start, end, kind,
and with --report the source seconds for `tidy.sh --cut`). Exit 2: error.

Head turn = nose offset from the eye midpoint, divided by the eye distance (YuNet face
landmarks). On a real 1080p take, talking to camera stayed within +-0.08 and a head
turn read 1.2 to 4.0. Eyes that move while the head stays still read 0, so a thinking
face is NOT flagged: read the sheets.
"""
import argparse, hashlib, json, os, subprocess, sys, urllib.request


def die(msg):
    """Exit 2 on any error: exit 1 means flags, and a caller must never read an error as head turns."""
    print(f"look: {msg}", file=sys.stderr)
    sys.exit(2)


try:  # a missing library is an error (2), not "flags" (1)
    import cv2
    import numpy as np
    cv2.FaceDetectorYN
except (ImportError, AttributeError) as e:
    die(f"needs numpy and opencv-python-headless 5.x with cv2.FaceDetectorYN ({e})")

MODEL_URL = "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"
MODEL_SHA256 = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"
W = 640  # detection width; faces in a talking-head frame are large


def model_path(given):
    p = given or os.path.expanduser("~/.cache/talking-head/models/face_detection_yunet_2023mar.onnx")
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        try:
            urllib.request.urlretrieve(MODEL_URL, p + ".part")
        except OSError as e:
            die(f"cannot download the YuNet model ({e}); pass --model FILE")
        os.replace(p + ".part", p)
    if hashlib.sha256(open(p, "rb").read()).hexdigest() != MODEL_SHA256:
        die(f"{p} does not match the pinned YuNet model; delete it to download again")
    return p


def frames(path, fps):
    """Frames at a fixed rate through ffmpeg (handles variable frame rate and any file name)."""
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True)
    try:
        w, h = map(int, probe.stdout.strip().split(",")[:2])
    except ValueError:
        die(f"cannot read a video stream in {path}")
    H = int(round(h * W / w / 2) * 2)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={fps}:start_time=0,scale={W}:{H}",
                          "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
    n = W * H * 3
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    if p.wait() != 0:  # a decode that stops early would check only part of the film
        die(f"ffmpeg stopped with exit {p.returncode} while reading {path}")


def source_of(t, keep, start=False):
    """Output second -> source second through edit.py's keep list. On an exact join a start
    maps to the next segment's start, an end to the previous segment's end."""
    acc = 0.0
    for a, b in keep:
        if t < acc + (b - a) or (not start and t == acc + (b - a)):
            return a + (t - acc)
        acc += b - a
    return keep[-1][1] if keep else t


def main():
    try:
        run()
    except SystemExit:
        raise
    except Exception as e:  # any crash is an error (2), never "flags" (1)
        die(f"{type(e).__name__}: {e}")


def run():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("src")
    ap.add_argument("--out", help="folder for the face sheets (default: next to the video)")
    ap.add_argument("--report", help="edit.py report (its keep list maps flags to source seconds)")
    ap.add_argument("--yaw", type=float, default=0.4, help="head-turn threshold (nose offset / eye distance)")
    ap.add_argument("--fps", type=float, default=4.0, help="samples per second, a multiple of 2 (default 4)")
    ap.add_argument("--model", help="YuNet ONNX file (default: download once to ~/.cache/talking-head/models)")
    a = ap.parse_args()
    if a.fps < 2 or abs(a.fps / 2 - round(a.fps / 2)) > 1e-9:  # tiles sit on the sample grid
        die("--fps must be a whole multiple of 2 (2, 4, 6, ...) so tiles land every 0.5 s")

    det, rows, imgs = None, [], []
    for i, fr in enumerate(frames(a.src, a.fps)):
        if det is None:
            det = cv2.FaceDetectorYN.create(model_path(a.model), "", (fr.shape[1], fr.shape[0]), 0.6)
        _, faces = det.detect(fr)
        t = i / a.fps
        if faces is None:
            rows.append({"t": t, "face": None, "yaw": None})
        else:
            x = max(faces, key=lambda r: r[2] * r[3])
            re, le, nose = x[4:6], x[6:8], x[8:10]
            axis = le - re
            eye = float(np.linalg.norm(axis)) or 1.0
            # along the eye axis, so a tilted head (roll) does not read as a turn
            yaw = float(np.dot(nose - (re + le) / 2, axis / eye) / eye)
            rows.append({"t": t, "face": [float(v) for v in x[:4]], "yaw": yaw})
        if t + 1e-6 >= len(imgs) * 0.5:  # one tile per 0.5 s at any --fps; kept small, not full frames
            imgs.append((t, cv2.resize(fr, (320, fr.shape[0] * 320 // fr.shape[1]))))
    if not rows:
        die(f"no frames read from {a.src}")

    bad = [r["face"] is None or abs(r["yaw"]) > a.yaw for r in rows]
    flags, i, step = [], 0, 1 / a.fps
    while i < len(rows):
        if bad[i]:
            j = i
            while j + 1 < len(rows) and bad[j + 1]:
                j += 1
            ys = [abs(r["yaw"]) for r in rows[i:j + 1] if r["yaw"] is not None]
            f = {"start": round(max(0.0, rows[i]["t"] - step / 2), 2), "end": round(rows[j]["t"] + step / 2, 2),
                 "kind": "no_face" if not ys else "head_turned", "worst_yaw": round(max(ys), 2) if ys else None}
            flags.append(f)
            i = j + 1
        else:
            i += 1
    if a.report:
        keep = json.load(open(a.report)).get("keep", [])
        for f in flags:
            f["source"] = [round(source_of(f["start"], keep, start=True), 2), round(source_of(f["end"], keep), 2)]

    # face sheets: one fixed crop around the median face, one tile per 0.5 s, 12 x 10 per sheet
    boxes = np.array([r["face"] for r in rows if r["face"]]) if any(r["face"] for r in rows) else None
    H, Wd = imgs[0][1].shape[:2]
    if boxes is not None:
        x, y, w, h = np.median(boxes, axis=0) * (Wd / W)   # detector boxes are at W px; tiles at 320
        cw, ch = min(Wd, w * 2.6), min(H, h * 2.2)
        x0, y0 = int(np.clip(x + w / 2 - cw / 2, 0, Wd - cw)), int(np.clip(y + h / 2 - ch / 2, 0, H - ch))
    else:
        x0, y0, cw, ch = 0, 0, Wd, H
    out = a.out or os.path.splitext(a.src)[0] + "-look"
    os.makedirs(out, exist_ok=True)
    flagged = lambda t: any(f["start"] <= t <= f["end"] for f in flags)
    tw = 160; th = int(tw * ch / cw)
    sheets, counts = [], []
    for s in range(0, len(imgs), 120):
        part = imgs[s:s + 120]
        sheet = np.full((th * ((len(part) + 11) // 12), tw * 12, 3), 20, np.uint8)
        for k, (t, fr) in enumerate(part):
            tile = cv2.resize(fr[y0:y0 + int(ch), x0:x0 + int(cw)], (tw, th))
            if flagged(t):
                cv2.rectangle(tile, (0, 0), (tw - 1, th - 1), (0, 0, 255), 4)
            label = f"{int(t // 60)}:{t % 60:04.1f}"
            cv2.putText(tile, label, (4, th - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 3, cv2.LINE_AA)
            cv2.putText(tile, label, (4, th - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
            r, c = divmod(k, 12)
            sheet[r * th:(r + 1) * th, c * tw:(c + 1) * tw] = tile
        p = os.path.join(out, f"look-{s // 120:02d}.jpg")
        cv2.imwrite(p, sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
        sheets.append(p); counts.append((p, len(part)))

    found = sum(r["face"] is not None for r in rows)
    print(json.dumps({"samples": len(rows), "fps": a.fps, "faces_found": found, "yaw_threshold": a.yaw,
                      "flags": flags, "sheets": sheets, "sheet_tiles": counts, "pass": not flags}, indent=1))
    sys.exit(1 if flags else 0)


if __name__ == "__main__":
    main()
