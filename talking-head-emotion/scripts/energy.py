#!/usr/bin/env python3
"""EQ and loudness for one emotion. Does not change the overall speed.
Writes recommended_rate for the speed stage, and OUT.pace.json.
"""
import argparse, array, json, os, shutil, subprocess, sys, tempfile

# rate, eq, compression, LUFS, sentence beat s, hold s, bpm, mode, duck dB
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
def frame_rate(path):
    raw = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", path]).stdout.strip()
    num, den = (raw.split("/") + ["1"])[:2]
    return int(float(num)), int(float(den))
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
        scores = [sum(chunk[j] * chunk[j + lag] for j in range(0, 320 - lag, 2)) for lag in range(22, 114)]
        best = max(range(len(scores)), key=scores.__getitem__)
        if scores[best] <= energy * 0.12:
            continue
        found.append(8000.0 / (22 + best))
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
def render_span(src, dst, start, end, rate, eq, comp, num, den):
    chain = (
        f"[0:v]trim=start={start:.4f}:end={end:.4f},setpts=PTS-STARTPTS,setpts=PTS/{rate},fps={num}/{den}:start_time=0[v];"
        f"[0:a]atrim=start={start:.4f}:end={end:.4f},asetpts=PTS-STARTPTS,atempo={rate},{eq},{comp}[a]"
    )
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-filter_complex", chain,
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
         "-r", f"{num}/{den}", "-fps_mode", "cfr", "-enc_time_base", f"{den}/{num}",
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
def peaks(path):
    err = run(["ffmpeg", "-hide_banner", "-i", path, "-af", "astats=measure_overall=1,ebur128=peak=true", "-f", "null", "-"]).stderr
    sample = float([ln for ln in err.splitlines() if "Peak level dB:" in ln][-1].rsplit(":", 1)[1])
    true = float(err[err.rindex("True peak:"):].split("Peak:", 1)[1].split()[0])
    return round(sample, 2), round(true, 2)
def loudnorm_to(src, dst, target):
    tmp = dst + ".norm.mov"
    apply_loudnorm(src, tmp, target)
    delta = target - lufs(tmp)
    if abs(delta) > 0.4:
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", tmp, "-af", f"volume={delta:.2f}dB,alimiter=limit=0.750:level=false",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", dst])
        os.remove(tmp)
    else:
        os.replace(tmp, dst)
    # alimiter caps sample peak. A whole-file cut to chase true peak misses the LUFS target.
    sample, _true = peaks(dst)
    if sample <= -1.5:
        return
    limited = dst + ".pk.mp4"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", dst, "-af", "alimiter=limit=0.750:level=false",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", limited])
    os.replace(limited, dst)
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
    total, num, den = dur(args.src), *frame_rate(args.src)
    sections = json.load(open(args.sections)) if args.sections else [{"start": 0, "end": total, "emotion": args.emotion}]
    sections = sorted(sections, key=lambda s: float(s["start"]))
    try:
        raw_rates = [PRESET[(s.get("emotion") or args.emotion)][0] for s in sections]
    except KeyError as err:
        sys.exit(f"unknown emotion: {err.args[0]}")
    spans = [float(s["end"]) - float(s["start"]) for s in sections]
    mean = sum(r * d for r, d in zip(raw_rates, spans)) / sum(spans)
    rates = [1.0] if len(sections) == 1 else [r / mean for r in raw_rates]
    before, work, pace_sections, parts = measure(args.src), tempfile.mkdtemp(prefix="themo-"), [], []
    try:
        cursor = out_at = 0.0
        for i, sec in enumerate(sections):
            emotion = sec.get("emotion") or args.emotion
            rate = rates[i]
            _preset, eq, comp, _lufs, beat, hold, _bpm, _mode, _duck = PRESET[emotion]
            start, end = float(sec["start"]), float(sec["end"])
            if start > cursor + 0.05 or start < cursor - 0.02 or end - start < 0.4:
                sys.exit("sections must cover the file once, in order, each at least 0.4 s")
            if i == len(sections) - 1 and abs(end - total) > 0.05:
                sys.exit("sections must run from the start of the file to the end")
            cursor = end
            part = os.path.join(work, f"p{i}.mov")
            render_span(args.src, part, start, end, rate, EQ[eq], COMP[comp], num, den)
            parts.append(part)
            span_out = (end - start) / rate
            pace_sections.append({"start": round(start, 3), "end": round(end, 3), "emotion": emotion,
                                  "rate": round(rate, 4), "recommended_rate": raw_rates[i],
                                  "sentence_beat_s": beat, "hold_s": hold,
                                  "output_start": round(out_at, 3), "output_end": round(out_at + span_out, 3)})
            out_at += span_out
        list_path, joined = os.path.join(work, "list.txt"), os.path.join(work, "joined.mov")
        with open(list_path, "w") as handle:
            handle.write("".join(f"file '{part}'\n" for part in parts))
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", list_path,
             "-fps_mode", "cfr", "-r", f"{num}/{den}", "-enc_time_base", f"{den}/{num}",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-c:a", "pcm_s16le", "-ar", "48000", joined])
        loudnorm_to(joined, args.out, PRESET[args.emotion][3])
    finally:
        shutil.rmtree(work, ignore_errors=True)
    after = measure(args.out)
    sample_peak, true_peak = peaks(args.out)
    _rate, _eq, _comp, target, beat, hold, bpm, mode, duck = PRESET[args.emotion]
    weighed = sum(r * d for r, d in zip(rates, spans)) / sum(spans)
    pace_path = os.path.splitext(args.out)[0] + ".pace.json"
    json.dump({"emotion": args.emotion, "recommended_rate": PRESET[args.emotion][0],
               "sentence_beat_s": beat, "hold_s": hold, "sections": pace_sections}, open(pace_path, "w"), indent=2)
    json.dump({
        "emotion": args.emotion, "recommended_rate": PRESET[args.emotion][0], "rate": round(weighed, 4),
        "lufs_target": target,
        "lufs_before": before["lufs"], "lufs_after": after["lufs"],
        "band_3_5khz_db_before": before["band_3_5khz_db"], "band_3_5khz_db_after": after["band_3_5khz_db"],
        "band_share_db_before": before["band_share_db"], "band_share_db_after": after["band_share_db"],
        "mean_pitch_hz_before": before["mean_pitch_hz"], "mean_pitch_hz_after": after["mean_pitch_hz"],
        "sample_peak_db": sample_peak, "true_peak_db": true_peak,
        "duration_s_before": round(total, 3), "duration_s_after": round(dur(args.out), 3),
        "music": {"bpm": bpm, "mode": mode, "duck_db": duck, "do": "guidance only, not mixed in"},
        "pace": "wrote " + os.path.basename(pace_path) + "; output times are this file, before the speed stage",
    }, sys.stdout, indent=2)
    sys.stdout.write("\n")

if __name__ == "__main__":
    main()
