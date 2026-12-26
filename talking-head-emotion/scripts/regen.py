#!/usr/bin/env python3
import argparse, fcntl, json, math, os, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lines as lines_mod  # same folder: transcript loader
TTS_MODEL, LIP_MODEL = "minimax/speech-2.6-hd", "sync/lipsync-3"; TTS_PATH, LIP_PATH = "/api/v3/minimax/speech-2.6-hd", "/api/v3/sync/lipsync-3"
TO_MINIMAX = {"excited": "happy", "warm": "happy", "confident": "happy", "calm": "neutral",
              "serious": "neutral", "sad": "sad", "surprised": "surprised"}
HIDDEN, CAPTION, CPS = [], "Voice partly AI-generated", 14.0
GLYPH = {  # 5x7 bitmap. This ffmpeg has no drawtext.
    " ": (0,0,0,0,0,0,0), "-": (0,0,0,31,0,0,0), "A": (14,17,17,31,17,17,17), "I": (14,4,4,4,4,4,14),
    "V": (17,17,17,17,10,10,4), "a": (0,0,14,1,15,17,15), "c": (0,0,14,16,16,17,14), "d": (1,1,15,17,17,17,15),
    "e": (0,0,14,17,31,16,14), "g": (0,15,17,17,15,1,14), "i": (4,0,12,4,4,4,14), "l": (12,4,4,4,4,4,14),
    "n": (0,0,22,25,17,17,17), "o": (0,0,14,17,17,17,14), "p": (0,0,14,17,30,16,16), "r": (0,0,22,25,16,16,16),
    "t": (4,4,31,4,4,4,3), "y": (0,0,17,17,15,1,14)}
class Sent(Exception): pass  # the POST left this machine; the caller updates the spend log
def hide(text):
    for secret in HIDDEN:
        if secret: text = text.replace(secret, "[redacted]")
    return text
def die(msg, code=1): sys.stderr.write(hide(msg) + "\n"); sys.exit(code)
def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True); return p if p.returncode == 0 else die(p.stderr[-1500:])
def ff(*args): run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args])
def dur(path): return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).stdout)
def probe(path, entries, select=None):
    cmd = ["ffprobe", "-v", "error"] + (["-select_streams", select] if select else []); return run(cmd + ["-show_entries", entries, "-of", "csv=p=0", path]).stdout.strip()
def costs(text, seconds): return len(text) / 1000 * 0.10, math.ceil(max(seconds, 0.001)) * 0.135
def default_log(): return os.path.join(os.path.expanduser("~"), ".local", "state", "talking-head", "spend.jsonl")
def ensure_log(path):
    if os.path.dirname(path): os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    if not os.path.exists(path): os.close(os.open(path, os.O_CREAT | os.O_WRONLY, 0o600)); os.chmod(path, 0o600)
def add_usd(row, n, total, seen):
    try: usd = float(row["usd"])
    except (TypeError, ValueError): die(f"spend log line {n} is not a finite non-negative amount", 2)
    if isinstance(row.get("usd"), bool) or not math.isfinite(usd) or usd < 0: die(f"spend log line {n} is not a finite non-negative amount", 2)
    rid = row.get("id")
    if rid is None: return total + usd, seen
    if rid in seen: die(f"spend log line {n} repeats a reservation", 2)
    seen[rid] = usd; return total, seen
def fold_text(text):
    total, seen = 0.0, {}  # one usd per id; a later status row does not add dollars
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip(): continue
        try: row = json.loads(line)
        except json.JSONDecodeError: die(f"spend log line {n} is unreadable", 2)
        if not isinstance(row, dict) or ("usd" not in row and (not isinstance(row.get("id"), str) or not isinstance(row.get("status"), str) or row["id"] not in seen)): die(f"spend log line {n} is unreadable", 2)
        if "usd" in row: total, seen = add_usd(row, n, total, seen)
    return total + sum(seen.values())
def fold(path):
    if not os.path.exists(path): return 0.0
    try: return fold_text(open(path).read())
    except OSError: die("the spend log is not writable", 2)
def lock(path):
    try: ensure_log(path); handle = open(path, "a+")
    except OSError: die("the spend log is not writable", 2)
    fcntl.flock(handle.fileno(), fcntl.LOCK_EX); return handle
def release(handle): fcntl.flock(handle.fileno(), fcntl.LOCK_UN); handle.close()
def touch_log(path): release(lock(path))
def test_env(name):
    return os.environ.get(name) if os.environ.get("THEMO_TEST_MODE") == "1" else None
def reserve_plan(path, items, cap, name):
    handle = lock(path)
    try:
        handle.seek(0); so_far = fold_text(handle.read())
        total = sum(usd for _model, usd in items)
        if so_far + total > cap + 1e-9: die(f"refusing {name} at ${total:.4f}; logged ${so_far:.4f} plus this call is over the ${cap:.2f} total cap")
        if test_env("THEMO_RACE_S"): time.sleep(float(test_env("THEMO_RACE_S")))  # tests open the race window between check and append
        rids = []
        handle.seek(0, os.SEEK_END)
        for idx, (model, usd) in enumerate(items):
            rid = f"{os.getpid()}-{time.time_ns()}-{idx}"
            handle.write(json.dumps({"id": rid, "model": model, "usd": round(usd, 4), "status": "reserved"}) + "\n")
            rids.append(rid)
        handle.flush(); os.fsync(handle.fileno())
        return rids
    finally: release(handle)
def reserve(path, model, usd, cap, name):
    return reserve_plan(path, [(model, usd)], cap, name)[0]
def mark(path, rid, status):
    handle = lock(path)
    try: handle.write(json.dumps({"id": rid, "status": status}) + "\n"); handle.flush(); os.fsync(handle.fileno())
    finally: release(handle)
def request(url, key, data=None, content_type=None, auth=True, trap=False):
    req = urllib.request.Request(url, data=data, method="POST" if data is not None else "GET")
    if auth and key: req.add_header("Authorization", "Bearer " + key)
    if content_type: req.add_header("Content-Type", content_type)
    class Strip(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            new = super().redirect_request(req, fp, code, msg, headers, newurl)
            if new is not None and not same_origin(req.get_full_url(), newurl): new.remove_header("Authorization")
            return new
    try:
        with urllib.request.build_opener(Strip).open(req, timeout=60) as res: raw = res.read()
    except urllib.error.HTTPError as err:
        msg = f"HTTP {err.code} for {urllib.parse.urlparse(url).path}\n" + err.read().decode("utf-8", "replace")[:500]
        if trap: raise Sent(msg)
        die(msg)
    except urllib.error.URLError as err:
        die(f"request failed for {urllib.parse.urlparse(url).path}: {err.reason}")
    if raw[:1] in (b"{", b"["):
        body = json.loads(raw.decode()); return body.get("data", body) if isinstance(body, dict) else body
    return raw
def same_origin(a, b): pa, pb = map(urllib.parse.urlparse, (a, b)); return (pa.scheme, pa.netloc) == (pb.scheme, pb.netloc)
def upload(base, key, path):
    boundary, payload, name = "----themoBoundary", open(path, "rb").read(), os.path.basename(path)
    body = b"".join([f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\n".encode(),
                     b"Content-Type: application/octet-stream\r\n\r\n", payload, b"\r\n", f"--{boundary}--\r\n".encode()])
    data = request(base + "/api/v3/media/upload/binary", key, body, f"multipart/form-data; boundary={boundary}")
    url = data.get("download_url") or data.get("url")
    if not url: die("upload returned no download_url")
    return url
def poll_delays():  # start at 1s, back off to 5s, stop at 10 minutes
    delay, waited = 1.0, 0.0
    while waited < 600 - 1e-9:
        step = min(delay, 5.0, 600 - waited); yield step; waited += step; delay = min(5.0, delay * 2)
def pause(delay):
    raw = test_env("THEMO_POLL_S"); time.sleep(delay if raw is None else float(raw))  # tests set 0
def submit_and_poll(base, key, path, payload, log_path, model, usd, cap, rid=None):
    rid = rid or reserve(log_path, model, usd, cap, model)  # check and reserve under one lock, before the POST
    try:
        data = request(base + path, key, json.dumps(payload).encode(), "application/json", trap=True)
    except Sent as err:
        mark(log_path, rid, "failed-after-send"); die(str(err))
    pred = data.get("id") if isinstance(data, dict) else None
    if not pred: mark(log_path, rid, "failed-after-send"); die("submit returned no prediction id")
    mark(log_path, rid, "charged"); sys.stderr.write(f"prediction {pred}\n")
    for delay in poll_delays():
        got = request(f"{base}/api/v3/predictions/{pred}/result", key); status = got.get("status")
        if status == "completed":
            outs = got.get("outputs") or []
            if not outs: die(f"prediction {pred} completed with no outputs")
            return outs[0]
        if status in ("failed", "cancelled", "timeout", "deleted"): die(f"prediction {pred} ended {status}")
        pause(delay)
    die(f"prediction {pred} did not finish; it may still be billed")
def download(url, dst):
    raw = request(url, "", auth=False) if isinstance(url, str) and url.startswith("http") else None
    open(dst, "wb").write(raw) if isinstance(raw, (bytes, bytearray)) else die("download URL did not return a file")
def atempo_af(src_s, dst_s):
    rate, parts = src_s / dst_s, []
    while rate > 2: parts.append("atempo=2"); rate /= 2
    while rate < 0.5: parts.append("atempo=0.5"); rate /= 0.5
    parts.append(f"atempo={rate:.5f}"); return ",".join(parts)
def rms_db(path):
    p = run(["ffmpeg", "-hide_banner", "-i", path, "-af", "astats=measure_overall=1", "-f", "null", "-"])
    hits = [ln for ln in p.stderr.splitlines() if "RMS level dB:" in ln] or die("ffmpeg printed no RMS level")
    return float(hits[-1].rsplit(":", 1)[1])
def fit_audio(src, dst, seconds, neighbour):
    fitted = dst + ".fit.wav"
    ff("-i", src, "-af", atempo_af(dur(src), seconds) + f",apad=whole_dur={seconds:.4f}",
       "-t", f"{seconds:.4f}", "-ar", "48000", "-ac", "1", fitted)
    delta = max(-20.0, min(20.0, rms_db(neighbour) - rms_db(fitted)))
    if rms_db(neighbour) < rms_db(fitted) - 12:
        ff("-i", fitted, "-i", neighbour, "-filter_complex",
           f"[0:a]volume={delta:.2f}dB[v];[1:a]aloop=loop=-1:size=19200,atrim=0:{seconds:.4f},volume=-30dB[r];"
           "[v][r]amix=inputs=2:duration=first:normalize=0", "-ar", "48000", "-ac", "1", dst)
    else:
        ff("-i", fitted, "-af", f"volume={delta:.2f}dB", "-ar", "48000", "-ac", "1", dst)
    os.remove(fitted)
def glyph_rows(text):
    rows = [[] for _ in range(7)]
    for ch in text:
        for i, bits in enumerate(GLYPH[ch]): rows[i].extend((bits >> b) & 1 for b in (4, 3, 2, 1, 0)); rows[i].append(0)
    return rows
def label_layout(frame_w, frame_h):
    avail, target = frame_w - 32, max(28, int(round(frame_h * 0.04)))  # shrink, or wrap, never under 28 px
    def drawn(text, px): return round(len(text) * 6 * px / 7)
    def pick(px, lines): return px >= 28 and all(drawn(text, px) <= avail for text in lines)
    if pick(target, [CAPTION]): return [CAPTION], target
    shrunk = int(avail * 7 / (len(CAPTION) * 6))
    if pick(shrunk, [CAPTION]): return [CAPTION], shrunk
    cut = min((i for i, ch in enumerate(CAPTION) if ch == " "), key=lambda i: abs(i - len(CAPTION) / 2))
    lines, px = [CAPTION[:cut], CAPTION[cut + 1:]], target
    while px > 28 and not pick(px, lines): px -= 1
    if not pick(px, lines): die("the label does not fit this frame")
    return lines, px
def write_caption(path, lines):
    blocks, stacked = [glyph_rows(text) for text in lines], []; width = max(len(block[0]) for block in blocks)
    for n, block in enumerate(blocks):
        if n: stacked.append([0] * width)
        stacked.extend(row + [0] * (width - len(row)) for row in block)
    rgb = bytearray()
    for row in stacked: rgb += b"".join(b"\xff\xff\xff" if on else b"\x08\x08\x08" for on in row)
    open(path, "wb").write(f"P6\n{width} {len(stacked)}\n255\n".encode() + rgb); return len(stacked)
def need_room(src, start, end):
    total, fps = dur(src), video_fps(src)
    if end > total + 0.02: die("the line runs past the end of the file")
    pre, span = round(start * fps), round((end - start) * fps)
    if min(pre, span, round(total * fps) - pre - span) < 1: die("the line needs picture before it and after it")
def video_fps(path):
    num, den = (probe(path, "stream=r_frame_rate", "v:0").split("/") + ["1"])[:2]; return float(num) / float(den)
def frame_size(path):
    w, h = probe(path, "stream=width,height", "v:0").split(","); return int(w), int(h)
def fit_hint(ratio, lo, hi):
    return "" if lo <= ratio <= hi else "longer text or a narrower span" if ratio < lo else "shorter text or a wider span"
def splice(src, dst, start, end, voice_wav, face_mp4, label):
    total, fps, width, height = dur(src), video_fps(src), *frame_size(src)
    work = tempfile.mkdtemp(prefix="theregen-")
    try:
        pre_n, span_n = round(start * fps), round((end - start) * fps); post_n = round(total * fps) - pre_n - span_n
        if min(pre_n, span_n, post_n) < 1: die("the span needs picture before it and after it")
        fade = 0.03  # same length as the crossfade, so the voice meets the picture
        mid, post, pre = (os.path.join(work, name) for name in ("mid.wav", "post.wav", "pre.wav"))
        ff("-i", voice_wav, "-af", f"adelay={int(fade * 1000)}:all=1,apad=pad_dur={fade}", "-ar", "48000", "-ac", "1", mid)
        ff("-i", src, "-ss", f"{end:.4f}", "-vn", "-ar", "48000", "-ac", "1", post)
        ff("-i", src, "-t", f"{start:.4f}", "-vn", "-ar", "48000", "-ac", "1", pre)
        mixed = os.path.join(work, "mix.wav")
        ff("-i", pre, "-i", mid, "-i", post, "-filter_complex",
           "[0:a][1:a]acrossfade=d=0.03:c1=tri:c2=tri[a];[a][2:a]acrossfade=d=0.03:c1=tri:c2=tri[out]",
           "-map", "[out]", "-ar", "48000", "-ac", "1", mixed)
        def cut(in_path, out_path, ss, frames, stretch):
            scale = f"scale={width}:{height},fps={fps:.5f},"
            vf = scale + (f"setpts=PTS*{(end - start) / max(dur(in_path), 0.01):.6f}," if stretch else "") + "setpts=PTS-STARTPTS"
            ff(*( ["-i", in_path] if ss is None else ["-i", in_path, "-ss", f"{ss:.4f}"] ), "-vf", vf, "-frames:v", str(frames), "-an", out_path)
        pre_v, mid_v, post_v = (os.path.join(work, name) for name in ("pre.mp4", "mid.mp4", "post.mp4"))
        cut(src, pre_v, 0, pre_n, False); cut(face_mp4, mid_v, None, span_n, True); cut(src, post_v, end, post_n, False)
        lst, joined = os.path.join(work, "list.txt"), os.path.join(work, "joined.mp4")
        open(lst, "w").write("".join(f"file '{part}'\n" for part in (pre_v, mid_v, post_v)))
        ff("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined); cmd = ["-i", joined, "-i", mixed]
        if label:
            cap, lines, px = os.path.join(work, "cap.ppm"), *label_layout(width, height)
            out_h = max(px, int(round(px * write_caption(cap, lines) / 7))); extra = max(0.0, 2.0 - (end - start)) / 2
            show_a, show_b = max(0.0, start - extra), min(total, end + extra)
            if show_b - show_a < 2.0 and total >= 2.0: show_a, show_b = (0.0, 2.0) if show_a <= 0 else (total - 2.0, total)
            cmd += ["-i", cap, "-filter_complex",
                    f"[2:v]scale=-1:{out_h}:flags=neighbor[c];[0:v][c]overlay=16:H-h-16:enable='between(t,{show_a:.3f},{show_b:.3f})'[v]", "-map", "[v]"]
        else:
            cmd += ["-map", "0:v"]
        ff(*cmd, "-map", "1:a", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.4f}", dst)
    finally:
        shutil.rmtree(work, ignore_errors=True)
def load_voice(path):
    data = json.load(open(path)); voice = data.get("voice_id") or data.get("id") or data.get("custom_voice_id")
    if not voice: die("voice id file has no voice_id")
    HIDDEN.append(str(voice)); return str(voice)
def main():
    ap = argparse.ArgumentParser(description="Regenerate one talking-head line. Dry run unless --spend.")
    ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--line", required=True)
    ap.add_argument("--text", default=""); ap.add_argument("--transcript"); ap.add_argument("--emotion", required=True, choices=sorted(TO_MINIMAX))
    ap.add_argument("--voice-id-file", required=True); ap.add_argument("--spend", action="store_true")
    ap.add_argument("--cap-usd", type=float, default=0.50); ap.add_argument("--api-base", default="https://api.wavespeed.ai")
    ap.add_argument("--i-am-the-speaker", action="store_true"); ap.add_argument("--no-label", action="store_true")
    ap.add_argument("--spend-log", default=None); ap.add_argument("--reuse-speech", help="skip the speech call and its cost")
    args = ap.parse_args(); log_path = args.spend_log or default_log()
    start_s, end_s = (float(x) for x in args.line.split("-", 1)); span = end_s - start_s
    if span < 0.4 or start_s < 0: die("the line must be at least 0.4 s and start at or after 0")
    if span > 600: die("the line is longer than the 600 s price table")
    if not math.isfinite(args.cap_usd) or args.cap_usd < 0: die("the cap must be zero or a positive finite number of dollars")
    need_room(args.src, start_s, end_s); text = args.text.strip()
    if not text and args.transcript: text = " ".join(t for s, _e, t in lines_mod.load(args.transcript) if start_s <= s < end_s).strip()
    if not text and not args.reuse_speech: die("pass --text, or --transcript with words inside the line")
    voice = load_voice(args.voice_id_file); tts_usd, lip_usd = costs(text, span)
    if args.reuse_speech: tts_usd = 0.0
    base, parsed = args.api_base.rstrip("/"), urllib.parse.urlparse(args.api_base)
    host = (parsed.hostname or "").strip("[]")
    if parsed.scheme != "https" and host not in ("127.0.0.1", "localhost", "::1"): die("--api-base must be https unless the host is loopback")
    print(f"plan\n  models: {TTS_MODEL}, {LIP_MODEL}\n  line: {start_s:.3f}-{end_s:.3f} s\n"
          f"  emotion: {args.emotion} -> {TO_MINIMAX[args.emotion]}\n  text_chars: {len(text)}\n"
          f"  estimate_usd: tts {tts_usd:.4f}, lipsync {lip_usd:.4f}\n  cap_usd: {args.cap_usd:.2f}\n"
          f"  label: {'off' if args.no_label else CAPTION}\n  voice id: loaded, not printed")
    if not args.spend: print("dry run: no network, no charge"); return
    if not args.i_am_the_speaker: die("Refusing. Pass --i-am-the-speaker. This puts a new voice on your face.", 2)
    if args.no_label: sys.stderr.write("warning: --no-label is only for a private draft. A synthetic voice on a real face must always be disclosed.\n")
    key = os.environ.get("WAVESPEED_API_KEY", "")
    if not key: die("WAVESPEED_API_KEY is not set", 2)
    HIDDEN.append(key)
    if args.reuse_speech:
        ratio = dur(args.reuse_speech) / span; hint = fit_hint(ratio, 0.85, 1.15)
        if hint: die(f"the voice is {dur(args.reuse_speech):.2f}s on a {span:.2f}s span (rate {ratio:.2f}). Use {hint}.")
    else:
        ratio = (len(text) / CPS) / span; hint = fit_hint(ratio, 0.5, 1.6)
        if hint: die(f"the text is {len(text)} characters on a {span:.2f}s span ({len(text) / span:.1f} chars/s, rate {ratio:.2f}). Use {hint}.")
    plan_items = [(LIP_MODEL, lip_usd)] if args.reuse_speech else [(TTS_MODEL, tts_usd), (LIP_MODEL, lip_usd)]
    plan_rids = reserve_plan(log_path, plan_items, args.cap_usd, "the plan")  # reserve full plan under one lock before any network call
    tts_rid, lip_rid = (None, plan_rids[0]) if args.reuse_speech else (plan_rids[0], plan_rids[1])
    work = tempfile.mkdtemp(prefix="theregen-")
    try:
        span_v, voice_wav = os.path.join(work, "span.mp4"), os.path.join(work, "voice.wav")
        kept = os.path.splitext(args.out)[0] + ".tts.wav"
        ff("-ss", f"{start_s:.4f}", "-to", f"{end_s:.4f}", "-i", args.src, "-an", span_v)
        span_url = upload(base, key, span_v)
        if not str(span_url).startswith("http"): die("upload returned no http url")
        if args.reuse_speech: shutil.copy(args.reuse_speech, voice_wav)
        else:
            audio_url = submit_and_poll(base, key, TTS_PATH, {
                "text": text, "voice_id": voice, "emotion": TO_MINIMAX[args.emotion],
                "format": "wav", "channel": "1", "sample_rate": 44100, "english_normalization": False,
            }, log_path, TTS_MODEL, tts_usd, args.cap_usd, rid=tts_rid); download(audio_url, voice_wav)
        shutil.copy(voice_wav, kept)
        try:
            voice_s, fit = dur(voice_wav), dur(voice_wav) / span; hint = fit_hint(fit, 0.85, 1.15)
            if not args.reuse_speech and hint: die(f"the voice is {voice_s:.2f}s on a {span:.2f}s span (rate {fit:.2f}). Use {hint}.")
            nb, fitted = os.path.join(work, "nb.wav"), os.path.join(work, "fitted.wav")
            ff("-ss", f"{max(0.0, start_s - 0.4):.3f}", "-t", "0.4", "-i", args.src, "-vn", "-ar", "48000", nb)
            fit_audio(voice_wav, fitted, span, nb)
            face_url = submit_and_poll(base, key, LIP_PATH, {"video": span_url, "audio": upload(base, key, fitted)},
                                       log_path, LIP_MODEL, lip_usd, args.cap_usd, rid=lip_rid)
            face = os.path.join(work, "face.mp4"); download(face_url, face)
            splice(args.src, args.out, start_s, end_s, fitted, face, not args.no_label)
        except SystemExit:
            sys.stderr.write(f"kept the speech file for a retry: {kept}\n"); raise
        else:
            os.remove(kept)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f"wrote {args.out}")
if __name__ == "__main__": main()
