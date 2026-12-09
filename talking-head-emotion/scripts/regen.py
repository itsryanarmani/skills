#!/usr/bin/env python3
"""Regenerate one span in the speaker's cloned voice, then splice it back.
Dry run unless --spend. The key comes from WAVESPEED_API_KEY and is never printed.
The voice id is read from a JSON file and is never printed.
"""
import argparse, json, math, os, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lines as lines_mod  # same folder: transcript loader
TTS_MODEL = "minimax/speech-2.6-hd"
LIP_MODEL = "sync/lipsync-3"
TTS_PATH = "/api/v3/minimax/speech-2.6-hd"
LIP_PATH = "/api/v3/sync/lipsync-3"
# MiniMax has no excited/warm/calm/serious/confident. Verified 9 December 2026.
TO_MINIMAX = {
    "excited": "happy", "warm": "happy", "confident": "happy",
    "calm": "neutral", "serious": "neutral", "sad": "sad", "surprised": "surprised",
}
HIDDEN = []
# 5x7 glyphs. This ffmpeg build has no drawtext, so the caption is a bitmap.
GLYPH = {
    " ": (0, 0, 0, 0, 0, 0, 0), "-": (0, 0, 0, 31, 0, 0, 0),
    "A": (14, 17, 17, 31, 17, 17, 17), "I": (14, 4, 4, 4, 4, 4, 14),
    "V": (17, 17, 17, 17, 10, 10, 4),
    "a": (0, 0, 14, 1, 15, 17, 15), "c": (0, 0, 14, 16, 16, 17, 14),
    "d": (1, 1, 15, 17, 17, 17, 15), "e": (0, 0, 14, 17, 31, 16, 14),
    "g": (0, 15, 17, 17, 15, 1, 14), "i": (4, 0, 12, 4, 4, 4, 14),
    "l": (12, 4, 4, 4, 4, 4, 14), "n": (0, 0, 22, 25, 17, 17, 17),
    "o": (0, 0, 14, 17, 17, 17, 14), "p": (0, 0, 14, 17, 30, 16, 16),
    "r": (0, 0, 22, 25, 16, 16, 16), "t": (4, 4, 31, 4, 4, 4, 3),
    "y": (0, 0, 17, 17, 15, 1, 14),
}
CAPTION = "Voice partly AI-generated"

def write_caption(path):
    rows = [[] for _ in range(7)]
    for ch in CAPTION:
        for i, bits in enumerate(GLYPH[ch]):
            rows[i].extend((bits >> b) & 1 for b in (4, 3, 2, 1, 0))
            rows[i].append(0)
    width = len(rows[0])
    rgb = bytearray()
    for row in rows:
        for on in row:
            rgb += b"\xff\xff\xff" if on else b"\xff\x00\xff"
    open(path, "wb").write(f"P6\n{width} {len(rows)}\n255\n".encode() + rgb)

def hide(text):
    for secret in HIDDEN:
        if secret:
            text = text.replace(secret, "[redacted]")
    return text

def die(msg, code=1):
    sys.stderr.write(hide(msg) + "\n")
    sys.exit(code)

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        die(p.stderr[-1500:])
    return p

def dur(path):
    p = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    return float(p.stdout.strip())

def rms_db(path):
    p = run(["ffmpeg", "-hide_banner", "-i", path, "-af", "astats=measure_overall=1", "-f", "null", "-"])
    hits = [ln for ln in p.stderr.splitlines() if "RMS level dB:" in ln]
    if not hits:
        die("ffmpeg printed no RMS level")
    return float(hits[-1].rsplit(":", 1)[1])

def costs(text, seconds):
    tts = len(text) / 1000 * 0.10
    lip = math.ceil(max(seconds, 0.001)) * 0.135
    return tts, lip

def load_voice(path):
    data = json.load(open(path))
    voice = data.get("voice_id") or data.get("id") or data.get("custom_voice_id")
    if not voice:
        die("voice id file has no voice_id")
    HIDDEN.append(str(voice))
    return str(voice)

def request(url, key, data=None, content_type=None, auth=True):
    req = urllib.request.Request(url, data=data, method="POST" if data is not None else "GET")
    if auth and key:
        req.add_header("Authorization", "Bearer " + key)
    if content_type:
        req.add_header("Content-Type", content_type)
    host = urllib.parse.urlparse(url).netloc
    class Strip(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            new = super().redirect_request(req, fp, code, msg, headers, newurl)
            if new is not None and urllib.parse.urlparse(newurl).netloc != host:
                new.remove_header("Authorization")
            return new
    try:
        with urllib.request.build_opener(Strip).open(req, timeout=60) as res:
            raw = res.read()
    except urllib.error.HTTPError as err:
        die(f"HTTP {err.code} for {urllib.parse.urlparse(url).path}\n" + err.read().decode("utf-8", "replace")[:500])
    except urllib.error.URLError as err:
        die(f"request failed for {urllib.parse.urlparse(url).path}: {err.reason}")
    if raw[:1] in (b"{", b"["):
        body = json.loads(raw.decode())
        return body.get("data", body) if isinstance(body, dict) else body
    return raw

def upload(base, key, path):
    boundary = "----themoBoundary"
    payload = open(path, "rb").read()
    name = os.path.basename(path)
    body = b"".join([
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\n".encode(),
        b"Content-Type: application/octet-stream\r\n\r\n", payload, b"\r\n",
        f"--{boundary}--\r\n".encode(),
    ])
    data = request(base + "/api/v3/media/upload/binary", key, body, f"multipart/form-data; boundary={boundary}")
    url = data.get("download_url") or data.get("url")
    if not url:
        die("upload returned no download_url")
    return url

def submit_and_poll(base, key, path, payload, log_path, model, usd):
    # Submit once. A retry can bill a second task. Log the charge when the id exists.
    data = request(base + path, key, json.dumps(payload).encode(), "application/json")
    pred = data.get("id")
    if not pred:
        die("submit returned no prediction id")
    sys.stderr.write(f"prediction {pred}\n")
    charge(log_path, model, usd)
    for _ in range(180):
        got = request(f"{base}/api/v3/predictions/{pred}/result", key)
        status = got.get("status")
        if status == "completed":
            outs = got.get("outputs") or []
            if not outs:
                die(f"prediction {pred} completed with no outputs")
            return outs[0]
        if status in ("failed", "cancelled", "timeout", "deleted"):
            die(f"prediction {pred} ended {status}")
        time.sleep(2 if "wavespeed.ai" in base else 0.05)
    die(f"prediction {pred} did not finish; it may still be billed")

def download(url, dst):
    raw = request(url, "", auth=False) if isinstance(url, str) and url.startswith("http") else None
    if isinstance(raw, (bytes, bytearray)):
        open(dst, "wb").write(raw)
        return
    die("download URL did not return a file")

def charge(path, model, usd):
    with open(path, "a") as handle:
        handle.write(json.dumps({"model": model, "usd": round(usd, 4)}) + "\n")

def atempo_af(src_s, dst_s):
    # One atempo filter only accepts 0.5 to 2. Chain them so the length still matches.
    rate, parts = src_s / dst_s, []
    while rate > 2:
        parts.append("atempo=2"); rate /= 2
    while rate < 0.5:
        parts.append("atempo=0.5"); rate /= 0.5
    parts.append(f"atempo={rate:.5f}")
    return ",".join(parts)

def fit_audio(src, dst, seconds, neighbour):
    """Match the span length and the neighbour loudness. Keep a quiet noise floor only."""
    fitted = dst + ".fit.wav"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src,
         "-af", atempo_af(dur(src), seconds) + f",apad=whole_dur={seconds:.4f}",
         "-t", f"{seconds:.4f}", "-ar", "48000", "-ac", "1", fitted])
    voice_rms, room_rms = rms_db(fitted), rms_db(neighbour)
    delta = max(-20.0, min(20.0, room_rms - voice_rms))
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", fitted]
    if room_rms < voice_rms - 12:
        cmd += ["-i", neighbour, "-filter_complex",
                f"[0:a]volume={delta:.2f}dB[v];[1:a]aloop=loop=-1:size=19200,atrim=0:{seconds:.4f},volume=-30dB[r];"
                "[v][r]amix=inputs=2:duration=first:normalize=0"]
    else:
        cmd += ["-af", f"volume={delta:.2f}dB"]
    run(cmd + ["-ar", "48000", "-ac", "1", dst])
    os.remove(fitted)

def need_room(src, start, end):
    """Refuse a span that cannot be spliced, before any paid call."""
    total = dur(src)
    if end > total + 0.02:
        die("the line runs past the end of the file")
    fps = video_fps(src)
    pre = round(start * fps)
    span = round((end - start) * fps)
    post = round(total * fps) - pre - span
    if min(pre, span, post) < 1:
        die("the line needs picture before it and after it")

def video_fps(path):
    p = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", path])
    num, den = (p.stdout.strip().split("/") + ["1"])[:2]
    return float(num) / float(den)

def frame_size(path):
    p = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path])
    w, h = p.stdout.strip().split(",")
    return int(w), int(h)

def splice(src, dst, start, end, voice_wav, face_mp4, label):
    total, fps = dur(src), video_fps(src)
    width, height = frame_size(src)
    work = tempfile.mkdtemp(prefix="theregen-")
    try:
        pre_n, span_n = round(start * fps), round((end - start) * fps)
        total_n = round(total * fps)
        post_n = total_n - pre_n - span_n
        if min(pre_n, span_n, post_n) < 1:
            die("the span needs picture before it and after it")
        fade = 0.03
        mid_wav = os.path.join(work, "mid.wav")
        # 30 ms extra is the acrossfade overlap, so the heard span keeps its length.
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", voice_wav, "-af", f"apad=pad_dur={fade}",
             "-t", f"{(end - start) + fade:.4f}", "-ar", "48000", "-ac", "1", mid_wav])
        post_wav = os.path.join(work, "post.wav")
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-ss", f"{end - fade:.3f}", "-vn", "-ar", "48000", "-ac", "1", post_wav])
        pre_wav = os.path.join(work, "pre.wav")
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-t", f"{start:.4f}", "-vn", "-ar", "48000", "-ac", "1", pre_wav])
        mixed = os.path.join(work, "mix.wav")
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", pre_wav, "-i", mid_wav, "-i", post_wav,
             "-filter_complex", "[0:a][1:a]acrossfade=d=0.03:c1=tri:c2=tri[a];[a][2:a]acrossfade=d=0.03:c1=tri:c2=tri[out]",
             "-map", "[out]", "-ar", "48000", "-ac", "1", mixed])
        def cut(in_path, out_path, ss, frames, stretch):
            vf = f"scale={width}:{height},fps={fps:.5f},setpts=PTS-STARTPTS"
            if stretch:
                vf = (f"scale={width}:{height},fps={fps:.5f},"
                      f"setpts=PTS*{(end - start) / max(dur(in_path), 0.01):.6f},setpts=PTS-STARTPTS")
            cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", in_path]
            if ss is not None:
                cmd += ["-ss", f"{ss:.4f}"]
            cmd += ["-vf", vf, "-frames:v", str(frames), "-an", out_path]
            run(cmd)
        pre_v, mid_v, post_v = (os.path.join(work, n) for n in ("pre.mp4", "mid.mp4", "post.mp4"))
        cut(src, pre_v, 0, pre_n, False)
        cut(face_mp4, mid_v, None, span_n, True)
        cut(src, post_v, end, post_n, False)
        lst = os.path.join(work, "list.txt")
        with open(lst, "w") as handle:
            for part in (pre_v, mid_v, post_v):
                handle.write(f"file '{part}'\n")
        joined = os.path.join(work, "joined.mp4")
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", joined, "-i", mixed]
        if label:
            cap = os.path.join(work, "cap.ppm")
            write_caption(cap)
            cap_w = min(width - 16, 520)
            cmd += ["-i", cap, "-filter_complex",
                    f"[2:v]scale={cap_w}:-1:flags=neighbor[c];[0:v][c]overlay=8:H-h-8:enable='between(t,{start:.3f},{end:.3f})'[v]",
                    "-map", "[v]"]
        else:
            cmd += ["-map", "0:v"]
        cmd += ["-map", "1:a", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.4f}", dst]
        run(cmd)
    finally:
        shutil.rmtree(work, ignore_errors=True)

def main():
    ap = argparse.ArgumentParser(description="Regenerate one talking-head line. Dry run unless --spend.")
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--line", required=True, help="START-END seconds")
    ap.add_argument("--text", default="", help="words to speak; default is the transcript span")
    ap.add_argument("--transcript", help=".transcript.txt or whisper JSON")
    ap.add_argument("--emotion", required=True, choices=sorted(TO_MINIMAX))
    ap.add_argument("--voice-id-file", required=True)
    ap.add_argument("--spend", action="store_true")
    ap.add_argument("--cap-usd", type=float, default=0.50)
    ap.add_argument("--api-base", default="https://api.wavespeed.ai")
    ap.add_argument("--i-am-the-speaker", action="store_true")
    ap.add_argument("--no-label", action="store_true")
    ap.add_argument("--spend-log", default="spend.jsonl")
    args = ap.parse_args()
    start_s, end_s = (float(x) for x in args.line.split("-", 1))
    if end_s - start_s < 0.4 or start_s < 0:
        die("the line must be at least 0.4 s and start at or after 0")
    if end_s - start_s > 600:
        die("the line is longer than the 600 s price table")
    if not math.isfinite(args.cap_usd) or args.cap_usd < 0:
        die("the cap must be zero or a positive finite number of dollars")
    need_room(args.src, start_s, end_s)
    text = args.text.strip()
    if not text and args.transcript:
        bits = [t for s, e, t in lines_mod.load(args.transcript) if e > start_s and s < end_s]
        text = " ".join(bits).strip()
    if not text:
        die("pass --text, or --transcript with words inside the line")
    voice = load_voice(args.voice_id_file)
    tts_usd, lip_usd = costs(text, end_s - start_s)
    base = args.api_base.rstrip("/")
    print("plan")
    print(f"  models: {TTS_MODEL}, {LIP_MODEL}")
    print(f"  line: {start_s:.3f}-{end_s:.3f} s")
    print(f"  emotion: {args.emotion} -> {TO_MINIMAX[args.emotion]}")
    print(f"  text_chars: {len(text)}")
    print(f"  estimate_usd: tts {tts_usd:.4f}, lipsync {lip_usd:.4f}")
    print(f"  cap_usd: {args.cap_usd:.2f}")
    print("  label: off" if args.no_label else "  label: Voice partly AI-generated")
    print("  voice id: loaded, not printed")
    if not args.spend:
        print("dry run: no network, no charge")
        return
    if not args.i_am_the_speaker:
        die("Refusing. Pass --i-am-the-speaker. This puts a new voice on your face.", 2)
    if args.no_label:
        sys.stderr.write("warning: --no-label omits the on-screen line. Say in the description that the voice is partly AI-generated.\n")
    key = os.environ.get("WAVESPEED_API_KEY", "")
    if not key:
        die("WAVESPEED_API_KEY is not set", 2)
    HIDDEN.append(key)
    for usd, name in ((tts_usd, TTS_MODEL), (lip_usd, LIP_MODEL)):
        if usd > args.cap_usd + 1e-9:
            die(f"refusing {name} at ${usd:.4f}, over the ${args.cap_usd:.2f} cap")
    work = tempfile.mkdtemp(prefix="theregen-")
    try:
        span_v = os.path.join(work, "span.mp4")
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{start_s:.4f}", "-to", f"{end_s:.4f}", "-i", args.src, "-an", span_v])
        span_url = upload(base, key, span_v)
        if not str(span_url).startswith("http"):
            die("upload returned no http url")
        audio_url = submit_and_poll(base, key, TTS_PATH, {
            "text": text, "voice_id": voice, "emotion": TO_MINIMAX[args.emotion],
            "format": "wav", "channel": "1", "sample_rate": 44100, "english_normalization": False,
        }, args.spend_log, TTS_MODEL, tts_usd)
        voice_wav = os.path.join(work, "voice.wav")
        download(audio_url, voice_wav)
        kept = os.path.splitext(args.out)[0] + ".tts.wav"
        shutil.copy(voice_wav, kept)
        try:
            fitted = os.path.join(work, "fitted.wav")
            nb = os.path.join(work, "nb.wav")
            run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{max(0.0, start_s - 0.4):.3f}", "-t", "0.4",
                 "-i", args.src, "-vn", "-ar", "48000", nb])
            fit_audio(voice_wav, fitted, end_s - start_s, nb)
            fit_url = upload(base, key, fitted)
            face_url = submit_and_poll(base, key, LIP_PATH, {"video": span_url, "audio": fit_url},
                                       args.spend_log, LIP_MODEL, lip_usd)
            face = os.path.join(work, "face.mp4")
            download(face_url, face)
            splice(args.src, args.out, start_s, end_s, fitted, face, not args.no_label)
        except SystemExit:
            sys.stderr.write("kept the speech file for a retry\n")
            raise
        else:
            os.remove(kept)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f"wrote {args.out}")

if __name__ == "__main__":
    main()
