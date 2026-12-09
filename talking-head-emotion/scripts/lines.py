#!/usr/bin/env python3
"""Print lines to re-record for one emotion. Heuristics only. No model.

Reads talking-head-edit .transcript.txt ("[  12.3] words") or whisper JSON
(segments, or a word list). A line with no direction is left alone.
"""
import argparse, json, re, sys

FILLER = {"um", "uh", "er", "ah", "maybe", "kinda", "basically"}
EMOTIONS = ["excited", "calm", "warm", "serious", "confident", "sad", "surprised"]


def words_of(text):
    return re.findall(r"[a-z0-9']+", text.lower())


def hedges(tokens):
    text = " ".join(tokens)
    return sum(token in FILLER for token in tokens) + text.count("kind of") + text.count("i think") + text.count("you know")


def load(path):
    raw = open(path).read()
    stripped = raw.lstrip()
    data = None
    # A transcript line also starts with "[". Only a file that parses is JSON.
    if stripped.startswith("{") or stripped.startswith("["):
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = None
    if data is not None:
        segs = data["segments"] if isinstance(data, dict) and "segments" in data else data
        # A word object may use "text" instead of "word". A segment is a longer line.
        if (segs and isinstance(segs, list) and "text" in segs[0] and "word" not in segs[0]
                and len(str(segs[0].get("text") or "").split()) > 2):
            return [(float(s.get("start", 0)), float(s.get("end", 0)), s.get("text", "").strip()) for s in segs]
        words = segs if segs and isinstance(segs, list) and ("word" in segs[0] or "text" in segs[0]) else data.get("words", [])
        lines, cur, t0, t1 = [], [], None, None
        for word in words:
            piece = (word.get("word") or word.get("text") or "").strip()
            start, end = float(word["start"]), float(word["end"])
            if cur and t1 is not None and start - t1 > 0.45:
                lines.append((t0, t1, " ".join(cur)))
                cur, t0 = [], None
            cur.append(piece)
            t0 = start if t0 is None else t0
            t1 = end
        if cur:
            lines.append((t0, t1, " ".join(cur)))
        return lines
    timed = re.findall(r"\[\s*([0-9.]+)\s*\]\s*(.+)", raw)
    # The next timestamp is the next line, including the pause. It is not this line's length.
    if timed:
        return [(float(start), float(start), text.strip()) for start, text in timed]
    return [(i, i, text.strip()) for i, text in enumerate(raw.splitlines()) if text.strip()]


def direction(emotion, text, wps):
    """Return a re-record line, or None to keep the take. These rules are guesses."""
    tokens, hedge, bang = words_of(text), hedges(words_of(text)), "!" in text
    if emotion == "excited" and (hedge or len(tokens) > 22 or (wps is not None and wps < 2.3)):
        return "Speak faster. Smile on the first word. Remove any filler."
    if emotion == "confident" and hedge:
        return "Remove the hedge. State the fact, then stop."
    if emotion == "calm" and (bang or (wps is not None and wps > 3.0)):
        return "Slow down. Leave a short pause at the end of the sentence."
    if emotion == "warm" and (hedge or (wps is not None and wps > 3.2)):
        return "Soften the first word. Smile, then speak."
    if emotion == "serious" and (bang or (wps is not None and wps > 2.8)):
        return "Drop the lift at the end. Hold the last word."
    if emotion == "sad" and (bang or (wps is not None and wps > 2.5)):
        return "Lower your energy. Leave a long pause after the line."
    if emotion == "surprised" and len(tokens) > 16 and "?" not in text:
        return "Lift the first word. Keep the rest of the line short."
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("transcript")
    ap.add_argument("--emotion", required=True, choices=EMOTIONS)
    args = ap.parse_args()
    print("These picks are heuristics. Listen, then decide.")
    shown = 0
    for start, end, text in load(args.transcript):
        span = end - start
        wps = (len(words_of(text)) / span) if span > 0.3 else None
        line = direction(args.emotion, text, wps)
        if not line:
            continue
        shown += 1
        clock = f"{start:6.1f}-{end:6.1f}" if span > 0.05 else f"line {shown}"
        print(f"[{clock}] re-record: {line}")
        print(f"  {text}")
    if shown == 0:
        print("No line failed the heuristic. Keep the take.")


if __name__ == "__main__":
    main()
