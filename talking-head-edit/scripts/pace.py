#!/usr/bin/env python3
"""Plan pauses by meaning, not by one length: a pause inside a sentence is a
hesitation and shrinks most, a sentence end keeps a short beat, and a pause the
speaker uses for effect (a "hold") stays long. Pauses are never lengthened.

  pace.py SRC WORDS.json [--beats beats.json] [--table gaps.txt] [--json plan.json]

Prints `--cut A-B` arguments for edit.py / tidy.sh (run those with --gap 30 so
edit.py does not apply its own fixed rule on top). WORDS.json is the Python
whisper word shape that cpp2words.py writes.

Pause edges come from audio energy, never from word times: whisper word ends
are 0.1 to 0.5 s off. Words only decide the class of a pause. A breath inside
a pause is part of the pause; anything near speech level splits it.

beats.json (all keys optional), written by a person or a model that read the
gap table:
  {"hold": [63.6, 95.0], "tight": [21.4], "hold_ids": [12], "tight_ids": [7],
   (hold/tight: source seconds inside a pause; *_ids: ids from the gap table) "cut": [[118.6, 122.45]],
   "targets": {"mid": 0.14, "clause": 0.22, "sentence": 0.38, "hold": 0.7}}
"""
import argparse, json, re, subprocess, sys

import numpy as np

FR = 160  # 10 ms at 16 kHz, the same framing as edit.py
TARGETS = {"mid": 0.14, "clause": 0.22, "sentence": 0.38, "hold": 0.70, "tight": 0.10}
FILLERS = {"um", "uh", "erm", "hmm", "ah"}


def energy_db(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-map", "0:a:0", "-f", "f32le",
                          "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    n = len(x) // FR
    return 20 * np.log10(np.sqrt((x[:n * FR].reshape(n, FR) ** 2).mean(1)) + 1e-9)


def runs(mask, min_len):
    d = np.diff(np.concatenate(([0], mask.astype(int), [0])))
    return [(int(s), int(e)) for s, e in zip(np.where(d == 1)[0], np.where(d == -1)[0]) if e - s >= min_len]


def pauses(db, words, speech_margin=20, min_speech=0.08, max_click=0.12, word_reach=0.4):
    """Stretches between real speech, in 10 ms frames. Speech is a run above floor+20 dB
    that lasts 80 ms or more, so a breath (about +15 dB) or a lip click (one or two
    frames) sits inside a pause instead of splitting it. Splitting made one heard pause
    out of two kept beats plus the breath: about 1 s where 0.4 s was planned."""
    floor = float(np.percentile(db, 10))
    speech = np.zeros(len(db), bool)
    for s, e in runs(db > floor + speech_margin, int(min_speech * 100)):
        speech[s:e] = True
    voiced = [db[int(w["start"] * 100):int(w["end"] * 100) + 1] for w in words]
    voice = float(np.median(np.concatenate([v for v in voiced if len(v)]))) if voiced else floor + 35
    # a sound of 0.12 s or less between two pauses with no word ending within 0.4 s (a click,
    # a lip smack) joins them: otherwise each side keeps its own beat and the listener hears
    # both plus the sound (1.0 s heard after a 0.6 s hold). A short word ("and", 0.15-0.25 s)
    # is longer, and whisper ends drift up to 0.5 s, so the reach is wide on purpose.
    ends = [w["end"] for w in words]
    out = []
    for s, e in runs(~speech, 12):
        if out and (s - out[-1][1]) / 100 <= max_click and not any(
                out[-1][1] / 100 - word_reach <= t <= s / 100 + word_reach for t in ends):
            out[-1] = (out[-1][0], e)
        else:
            out.append((s, e))
    return out, floor, voice


def quiet_edge(db, t, lo, hi, floor, step):
    """Nearest frame from t, moving by step (+1 inward from the start, -1 from the end),
    whose 40 ms on each side is true silence (floor+10). None if there is none in lo..hi."""
    i = int(round(t * 100))
    while lo <= i <= hi:
        if db[max(i - 4, 0):i + 4].max() < floor + 10:
            return i / 100
        i += step
    return None


def classify(t0, t1, words):
    """Class from the words around the pause: the last word that ends before its middle."""
    mid = (t0 + t1) / 2
    prev = [w for w in words if w["end"] <= mid]
    nxt = [w for w in words if w["end"] > mid]
    if not prev:
        return "lead", "", " ".join(w["word"].strip() for w in nxt[:6])
    if not nxt:
        return "tail", " ".join(w["word"].strip() for w in prev[-6:]), ""
    p = prev[-1]["word"].strip()
    n = re.sub(r"\W", "", nxt[0]["word"]).lower()
    before = " ".join(w["word"].strip() for w in prev[-6:])
    after = " ".join(w["word"].strip() for w in nxt[:6])
    if n in FILLERS or re.sub(r"\W", "", p).lower() in FILLERS:
        return "mid", before, after
    if re.search(r"[.?!]$", p):
        return "sentence", before, after
    if re.search(r"[,;:—-]$", p):
        return "clause", before, after
    return "mid", before, after


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("src")
    ap.add_argument("words")
    ap.add_argument("--beats", help="JSON with hold/tight gap ids, extra cuts, target overrides")
    ap.add_argument("--table", help="write the gap table (id, time, length, class, context) here")
    ap.add_argument("--json", help="write the full plan as JSON here")
    ap.add_argument("--lead", type=float, default=0.3)
    ap.add_argument("--tail", type=float, default=0.5)
    ap.add_argument("--min-save", type=float, default=0.06, help="skip a cut that saves less than this")
    a = ap.parse_args()

    beats = json.load(open(a.beats)) if a.beats else {}
    targets = {**TARGETS, **beats.get("targets", {})}
    hold, tight = beats.get("hold", []), beats.get("tight", [])
    def parse_ids(raw, label):
        out = set()
        for v in raw:
            if isinstance(v, bool) or not isinstance(v, int):
                print(f"pace: warning: {label} entry {v!r} is not an integer gap id; ignored", file=sys.stderr)
            else:
                out.add(v)
        return out
    hold_ids = parse_ids(beats.get("hold_ids", []), "hold_ids")
    tight_ids = parse_ids(beats.get("tight_ids", []), "tight_ids")
    words = [w for s in json.load(open(a.words))["segments"] for w in s.get("words", [])]
    db = energy_db(a.src)
    found, floor, voice = pauses(db, words)

    gaps, cuts = [], []
    for i, (s, e) in enumerate(found):
        t0, t1 = s / 100, e / 100
        cls, before, after = classify(t0, t1, words)
        def picked(secs, ids):  # seconds inside the pause (+-0.3 s), or a gap id from the table
            return i in ids or any(t0 - 0.3 <= float(x) <= t1 + 0.3 for x in secs)
        want = cls if cls in ("lead", "tail") else ("hold" if picked(hold, hold_ids) else "tight" if picked(tight, tight_ids) else cls)
        length = t1 - t0
        if want == "lead":
            cut = (0.0, t1 - a.lead) if t0 < 0.05 and length > a.lead + a.min_save else None
        elif want == "tail":  # after the last word: keep a.tail, drop the rest of the file
            if any(g["class"] == "tail" for g in gaps):
                cut = None
            else:
                end = len(db) / 100
                cut = (t0 + a.tail, end) if end - t0 > a.tail + a.min_save else None
        else:
            keep = min(targets[want], length)
            c0 = quiet_edge(db, t0 + keep / 2, s, e, floor, +1)
            c1 = quiet_edge(db, t1 - keep / 2, s, e, floor, -1)
            cut = (c0, c1) if c0 is not None and c1 is not None and c1 - c0 > a.min_save else None
        if cut:
            cuts.append(cut)
        gaps.append({"id": i, "at": round(t0, 2), "len": round(length, 2), "class": cls, "use": want,
                     "kept": round(length - (cut[1] - cut[0]) if cut else length, 2),
                     "before": before, "after": after})
    cuts += [tuple(c) for c in beats.get("cut", [])]
    valid_ids = {g["id"] for g in gaps}
    for label, ids in (("hold_ids", hold_ids), ("tight_ids", tight_ids)):
        for gid in sorted(ids - valid_ids):
            print(f"pace: warning: {label} id {gid} matched no pause", file=sys.stderr)
        for g in gaps:
            if g["id"] in ids and g["class"] in ("lead", "tail"):
                print(f"pace: warning: {label} id {g['id']} is in {g['class']} pause; ignored", file=sys.stderr)
    for x in hold + tight:  # a time that is in no pause is a typo: say so, do not drop it quietly
        hits = [g for g in gaps if g["at"] - 0.3 <= float(x) <= g["at"] + g["len"] + 0.3]
        if not hits:
            print(f"pace: warning: {x} s is not inside any pause; nothing held or tightened there", file=sys.stderr)
        elif all(g["class"] in ("lead", "tail") for g in hits):
            print(f"pace: warning: {x} s is inside a {hits[0]['class']} pause; ignored", file=sys.stderr)

    if a.table:
        with open(a.table, "w") as f:
            f.write(f"# floor {floor:.1f} dB, voice {voice:.1f} dB. id at len class -> kept | context\n")
            for g in gaps:
                f.write(f"{g['id']:>3} {g['at']:>7.2f} {g['len']:.2f} {g['class']:<8}-> {g['kept']:.2f} "
                        f"| ...{g['before'][-40:]} || {g['after'][:40]}...\n")
    if a.json:
        json.dump({"floor_db": floor, "voice_db": voice, "targets": targets, "gaps": gaps,
                   "cuts": [[round(x, 3), round(y, 3)] for x, y in cuts]}, open(a.json, "w"), indent=1)
    saved = sum(y - x for x, y in cuts)
    by = {}
    for g in gaps:
        by.setdefault(g["use"], []).append(g["len"])
    print(json.dumps({"pauses": len(gaps), "cuts": len(cuts), "saved_s": round(saved, 2),
                      "by_class": {k: {"n": len(v), "median_len": round(float(np.median(v)), 2)} for k, v in by.items()}}),
          file=sys.stderr)
    print(" ".join(f"--cut {x:.3f}-{y:.3f}" for x, y in sorted(cuts)))


if __name__ == "__main__":
    main()
