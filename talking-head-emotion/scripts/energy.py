#!/usr/bin/env python3
"""Change the felt emotion of a real talking-head video. ffmpeg only.
Pitch stays put because the speed change is atempo, not asetrate.
Prints rate, LUFS, the 3-5 kHz band, and mean pitch. Writes OUT.pace.json.
"""
import argparse, array, json, os, shutil, subprocess, sys, tempfile

# rate, eq, compression, LUFS, sentence beat s, hold s, bpm, mode, duck dB
# excited is inside 1.08-1.12. calm is inside 0.97-1.0.
PRESET = {
    "excited":   (1.10, "presence", "tight",  -14, 0.15, 0.22, "120-132", "major", -18),
    "confident": (1.06, "presence", "tight",  -14, 0.20, 0.30, "100-118", "major", -18),
    "surprised": (1.08, "presence", "tight",  -14, 0.12, 0.24, "110-126", "major", -16),
    "warm":      (1.00, "warm",     "gentle", -16, 0.28, 0.40, "80-96",   "major", -20),
    "calm":      (0.98, "warm",     "gentle", -16, 0.35, 0.50, "70-84",   "major", -22),
    "serious":   (0.98, "flat",     "firm",   -16, 0.30, 0.60, "76-92",   "minor", -20),
    "sad":       (0.97, "warm",     "gentle", -16, 0.40, 0.80, "60-76",   "minor", -24),
}
EQ = {
    "presence": "equalizer=f=4000:t=h:w=1800:g=4",
    "warm": "equalizer=f=250:t=h:w=220:g=3.5,equalizer=f=4500:t=h:w=1600:g=-2",
    "flat": "equalizer=f=4000:t=h:w=1800:g=-1",
}
# This ffmpeg takes a linear threshold (1 = 0 dBFS), not a dB string.
COMP = {
    "tight":  "acompressor=threshold=0.100:ratio=4:attack=5:release=50:makeup=1.2",
    "gentle": "acompressor=threshold=0.250:ratio=1.6:attack=20:release=220:makeup=1",
    "firm":   "acompressor=threshold=0.150:ratio=2.5:attack=10:release=90:makeup=1.1",
}

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        sys.stderr.write(p.stderr[-2000:])
        sys.exit(p.returncode or 1)
    return p

def dur(path):
    p = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    return float(p.stdout.strip())

def fps_of(path):
    p = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", path])
    num, den = (p.stdout.strip().split("/") + ["1"])[:2]
    return float(num) / float(den)

def has_audio(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", path], capture_output=True, text=True)
    if not p.stdout.strip():
        sys.exit("the file has no audio stream")

def rms_db(path, extra=""):
    af = (extra + "," if extra else "") + "astats=measure_overall=1"
    p = run(["ffmpeg", "-hide_banner", "-i", path, "-af", af, "-f", "null", "-"])
    hits = [ln for ln in p.stderr.splitlines() if "RMS level dB:" in ln]
    if not hits:
        sys.exit("ffmpeg printed no RMS level")
    return float(hits[-1].rsplit(":", 1)[1])

def lufs(path):
    p = run(["ffmpeg", "-hide_banner", "-i", path, "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    blob = p.stderr
    return float(json.loads(blob[blob.rindex("{"):blob.rindex("}") + 1])["input_i"])

def mean_pitch(path):
    """Mean fundamental in Hz. Silence and noise are skipped."""
    raw = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
        capture_output=True, check=True).stdout
    samples = array.array("h")
    samples.frombytes(raw[: len(raw) // 2 * 2])
    if sys.byteorder != "little":
        samples.byteswap()
    found = []
    for i in range(0, len(samples) - 440, 160):
        chunk = samples[i:i + 320]
        energy = sum(x * x for x in chunk)
        if energy < 8_000_000:
            continue
        # Lags 22..113 are 70 Hz to 360 Hz at 8 kHz. Every other sample is enough.
        scores = [sum(chunk[j] * chunk[j + lag] for j in range(0, 320 - lag, 2)) for lag in range(22, 114)]
        best = max(range(len(scores)), key=scores.__getitem__)
        if scores[best] <= energy * 0.12:
            continue
        delta = 0.0
        if 0 < best < len(scores) - 1:
            left, mid, right = scores[best - 1], scores[best], scores[best + 1]
            den = left - 2 * mid + right
            delta = 0.5 * (left - right) / den if den else 0.0
        found.append(8000.0 / (22 + best + delta))
    if not found:
        return 0.0
    found.sort()
    mid = found[len(found) // 2]
    kept = [hz for hz in found if mid * 0.75 <= hz <= mid * 1.25]
    return sum(kept) / len(kept)

def measure(path):
    band, full = rms_db(path, "highpass=f=3000,lowpass=f=5000"), rms_db(path)
    return {"lufs": round(lufs(path), 2), "band_3_5khz_db": round(band, 2),
            "band_share_db": round(band - full, 2), "mean_pitch_hz": round(mean_pitch(path), 1)}

def render_span(src, dst, start, end, rate, eq, comp, fps):
    # setpts and atempo use the same rate, so the picture and the voice stay together.
    chain = (
        f"[0:v]trim=start={start:.4f}:end={end:.4f},setpts=PTS-STARTPTS,setpts=PTS/{rate},fps={fps:.5f}:start_time=0[v];"
        f"[0:a]atrim=start={start:.4f}:end={end:.4f},asetpts=PTS-STARTPTS,atempo={rate},{eq},{comp}[a]"
    )
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-filter_complex", chain,
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
         "-c:a", "pcm_s16le", "-ar", "48000", dst])

def apply_loudnorm(src, dst, target):
    probe = run(["ffmpeg", "-hide_banner", "-i", src, "-af",
                 f"loudnorm=I={target}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    blob = probe.stderr
    measured = json.loads(blob[blob.rindex("{"):blob.rindex("}") + 1])
    af = (f"loudnorm=I={target}:TP=-1.5:LRA=11:measured_I={measured['input_i']}:"
          f"measured_TP={measured['input_tp']}:measured_LRA={measured['input_lra']}:"
          f"measured_thresh={measured['input_thresh']}:offset={measured['target_offset']}:linear=true")
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-af", af,
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", dst])

def loudnorm_to(src, dst, target):
    # The presence boost makes the true-peak limiter miss -14 by more than 1 LU. Trim the rest.
    tmp = dst + ".norm.mov"
    apply_loudnorm(src, tmp, target)
    delta = target - lufs(tmp)
    if abs(delta) <= 0.4:
        os.replace(tmp, dst)
        return
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", tmp, "-af", f"volume={delta:.2f}dB,alimiter=limit=0.841:level=false",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", dst])
    os.remove(tmp)

def main():
    ap = argparse.ArgumentParser(description="Change talking-head emotion with ffmpeg.")
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--emotion", required=True, choices=sorted(PRESET))
    ap.add_argument("--sections", help="JSON list of {start, end, emotion?}")
    args = ap.parse_args()
    if os.path.exists(args.out) and os.path.samefile(args.out, args.src):
        sys.exit("refusing to overwrite the source")
    has_audio(args.src)
    total, fps = dur(args.src), fps_of(args.src)
    sections = json.load(open(args.sections)) if args.sections else [{"start": 0, "end": total, "emotion": args.emotion}]
    sections = sorted(sections, key=lambda s: float(s["start"]))
    before, work, pace_sections, parts = measure(args.src), tempfile.mkdtemp(prefix="themo-"), [], []
    try:
        cursor = out_at = 0.0
        for i, sec in enumerate(sections):
            emotion = sec.get("emotion") or args.emotion
            if emotion not in PRESET:
                sys.exit(f"unknown emotion: {emotion}")
            rate, eq, comp, _lufs, beat, hold, _bpm, _mode, _duck = PRESET[emotion]
            start, end = float(sec["start"]), float(sec["end"])
            if start > cursor + 0.05 or start < cursor - 0.02 or end - start < 0.4:
                sys.exit("sections must cover the file once, in order, each at least 0.4 s")
            if i == len(sections) - 1 and abs(end - total) > 0.05:
                sys.exit("sections must run from the start of the file to the end")
            cursor = end
            part = os.path.join(work, f"p{i}.mov")
            render_span(args.src, part, start, end, rate, EQ[eq], COMP[comp], fps)
            parts.append(part)
            span_out = (end - start) / rate
            pace_sections.append({"start": round(start, 3), "end": round(end, 3), "emotion": emotion,
                                  "rate": rate, "sentence_beat_s": beat, "hold_s": hold,
                                  "output_start": round(out_at, 3), "output_end": round(out_at + span_out, 3)})
            out_at += span_out
        list_path, joined = os.path.join(work, "list.txt"), os.path.join(work, "joined.mov")
        with open(list_path, "w") as handle:
            handle.write("".join(f"file '{part}'\n" for part in parts))
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
             "-i", list_path, "-c", "copy", joined])
        loudnorm_to(joined, args.out, PRESET[args.emotion][3])
    finally:
        shutil.rmtree(work, ignore_errors=True)
    after = measure(args.out)
    rate, _eq, _comp, target, beat, hold, bpm, mode, duck = PRESET[args.emotion]
    pace_path = os.path.splitext(args.out)[0] + ".pace.json"
    json.dump({"emotion": args.emotion, "sentence_beat_s": beat, "hold_s": hold, "sections": pace_sections},
              open(pace_path, "w"), indent=2)
    pace_note = "wrote " + os.path.basename(pace_path) + "; start/end are source times, output_* are the sped-up file"
    json.dump({
        "emotion": args.emotion, "rate": rate, "lufs_target": target,
        "lufs_before": before["lufs"], "lufs_after": after["lufs"],
        "band_3_5khz_db_before": before["band_3_5khz_db"], "band_3_5khz_db_after": after["band_3_5khz_db"],
        "band_share_db_before": before["band_share_db"], "band_share_db_after": after["band_share_db"],
        "mean_pitch_hz_before": before["mean_pitch_hz"], "mean_pitch_hz_after": after["mean_pitch_hz"],
        "duration_s_before": round(total, 3), "duration_s_after": round(dur(args.out), 3),
        "music": {"bpm": bpm, "mode": mode, "duck_db": duck, "do": "guidance only, not mixed in"},
        "pace": pace_note,
    }, sys.stdout, indent=2)
    sys.stdout.write("\n")

if __name__ == "__main__":
    main()
