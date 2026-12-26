---
name: talking-head-edit
description: "Use to clean up a single-camera talking-head video (application, intro, pitch, explainer; 1-10 min): cut dead air and filler sounds, set loudness, and check the cuts are smooth. One command, local tools, no model tokens for the edit. A model only reads the transcript to judge rambling. Use when asked to edit, tighten, cut the dead parts, fix the sound level, or process a folder of talking videos."
---

# talking-head-edit

One command edits a talking-head video: it cuts dead air, sets loudness, then
measures its own output. No model runs during the edit. Measured November 2026
on two 1080p ProRes files (97 s and 108 s), Apple-silicon laptop.

For short vertical ads use `ad-video-editing`; for product demos,
`ship-demo-video`. This skill adds no graphics. The full stage order is in [talking-head-video](../talking-head-video/SKILL.md).

## Run it

```bash
PROMPT="Name, Product, Company" bash scripts/tidy.sh "in.mov"    # -> in-edited.mp4
```

It writes `in-edited.mp4`, `.report.json` and `.transcript.txt` next to the
source and never changes the source. It prints a JSON verdict. Exit 0 means
every check passed. For a folder: `for f in *.mov; do bash scripts/tidy.sh "$f"; done`.

Time for a 108 s video: transcribe 5 s, cut and encode 22 s, re-transcribe and
verify 10 s. That is about 40 s and no model tokens. Transcription uses
`whisper-cli` (whisper.cpp on Metal) and the `small.en` model in
`~/.cache/hyperframes/whisper/models`, or `WHISPER_CPP_MODEL`. With neither, it
falls back to Python whisper, which takes 47 s per pass, so about 110 s in all.

## Pace pauses by meaning

The default rule shortens every silence over 0.5 s to 0.3 s. That leaves a
thinking pause inside a sentence as long as a beat after a key point, and a
breath or a lip click in a pause splits it into two kept beats: on one 208 s
video the 1.1x cut still had pauses of 0.8 to 1.5 s. `pace.py` gives each pause
a length from the words around it:

| Pause | Kept (source s) | Why |
| --- | --- | --- |
| Inside a sentence (`mid`) | 0.14 | A hesitation. The listener waits for the rest. |
| After a comma (`clause`) | 0.22 | A breath, not a stop. |
| After a sentence | 0.38 | Lets the sentence land. |
| `hold` (you choose) | 0.70 | A beat after a key number, before a topic change, before the ask. |

```bash
python3 scripts/pace.py in.mov words.json --table gaps.txt > cuts.txt   # read gaps.txt
# write beats.json: {"hold": [63.9, 95.0], "cut": [[118.6, 122.45]]}  (seconds inside a pause;
#   "hold_ids": [12] takes ids from gaps.txt instead; a time in no pause prints a warning)
python3 scripts/pace.py in.mov words.json --beats beats.json > cuts.txt
bash scripts/tidy.sh in.mov out.mp4 --gap 30 $(cat cuts.txt)              # --gap 30: pace.py owns pauses
```

`words.json` is the word JSON `tidy.sh` makes (`cpp2words.py` output). Use the
`whisper-cli` line in `tidy.sh`; any word times work, because they only set the class.

- **Speech is a run above floor + 20 dB that lasts 80 ms.** Everything between two
  speech runs is one pause. A breath (about +15 dB) or a click (one or two frames)
  stays inside it and goes when the pause is cut. A sound of 0.12 s or less between two (with no word end within 0.4 s)
  pauses with no word ending near it (a lip smack) joins them, or each side keeps its
  own beat: a 0.6 s hold was heard as 1.0 s.
- **Cut edges sit in true silence** (40 ms each side under floor + 10 dB). An edge
  moves inward until it does, or the cut is skipped. `edit.py` keeps such an edge
  where it is; before, its snap to the quietest frame could carry an edge to the
  end of the pause, next to a word.
- **Pauses are never made longer.** Holds are a judgment: read `gaps.txt`
  (about 60 lines for 3 min) and pick 3 to 6. A retake goes in `cut`.
- At 1.1x one 208 s video came out at 120 s: median pause 0.21 s, longest 0.86 s.

`bash scripts/pace-e2e.sh` (about 50 s) plants a 1.2 s hesitation, a 2 s sentence
end with a breath, a click and a 0.12 s smack in it, and a 2 s hold. It measures with
its own meter, not `pace.pauses()`: a test that uses the rule under test cannot fail. It checks each heard pause,
the word list and the tidy verdict. A control with the fixed rule must fail: it
leaves the breath pause at 1.1 s. `say` writes digital silence, so the test adds a
room floor; without it the floor reads about -180 dB and a breath counts as speech.

## What the agent does

1. Run `tidy.sh`. Read the verdict (about 20 lines).
2. Read `*.transcript.txt` once (about 1k tokens per 100 s). Judge it as in
   "What to trim". This is the only step that needs a model.
3. Run `look.py` on the output and read its flags and face sheets (see "Look at
   the speaker"). A turned head is flagged; a thinking face is not.
4. For a cut, add `--cut START-END` (transcript seconds), run again, and report
   what changed and what the speaker must decide.

Do not send audio to a model to find cut edges. Audio energy holds them. The face
sheets only decide *which* span goes; `--cut` still snaps its edges to silence.

## Look at the speaker

Audio checks cannot see a look-away: a silent head turn reads as a pause, and a
word said while turned away reads as speech. On one 208 s take the speaker turned
fully away for 0.9 s while saying "and", and paused with a thinking face (eyes up,
mouth half open) for 2 s. Every audio check passed on both.

```bash
python3 scripts/look.py in-edited.mp4 --report in-edited.report.json   # exit 1 = flags
```

- **Flags** a span where the head turns (nose offset from the eye midpoint, divided
  by the eye distance, over 0.4) or the face is gone. With `--report`, each flag
  carries `source` seconds for `--cut`. On the real take, talking to camera stayed
  within +-0.08 and the turn read 1.2 to 4.0: one flag, no false ones, 18 s for 208 s.
- **Writes face sheets** (`<name>-look/look-NN.jpg`): one tile per 0.5 s, a fixed
  crop around the face, the time on each tile, flagged tiles in red. 60 s a sheet.
  `--fps` must be a multiple of 2 so the tiles land on the 0.5 s grid.
- **Read every sheet before graphics.** Look for what the detector cannot see: eyes
  up or away while the head stays still (yaw read 0.0 through the thinking face),
  a mouth that moves with no sound, a hand across the face, a lean out of frame.
  Cut a span by its tile times mapped through the report, then run `look.py` again.
- Needs `opencv-python-headless` 5.x (`cv2.FaceDetectorYN`). Exit 2 means an error, never flags. OpenCV 5 dropped the
  Haar cascades. The YuNet model (233 KB) downloads once and is checked by SHA-256.

`bash scripts/look-e2e.sh` (about 10 s) builds a clip from two photos of an invented
person (front, then 1.5 s side, then front), and checks the flag, its times, the
source map, the sheet, a file name with spaces and commas, and the exit codes. A
control with the turn threshold out of reach must miss the turn.

## How the cuts stay smooth

Three bugs made earlier cuts abrupt. Each is fixed and tested.

- **Cut times come from audio energy, not from whisper.** Whisper word ends
  are off by 0.1 to 0.5 s, so cuts placed from them clip a word. The script
  cuts inside true silence (room floor + 10 dB) and keeps 0.15 s of pause on
  each side. In a test, voice was still sounding at the edge of 9 of 12
  whisper-placed cuts.
- **Add the audio start offset.** In real camera files the audio starts 0.12
  to 0.17 s after the video. Cuts measured on the audio clock but trimmed on
  the container clock land early, inside the previous word. The script adds
  the offset, minus any container start. Worst join: 27 dB above the room floor
  before, 6.5 dB after.
- **Fade every join by 15 ms** so no join clicks, and **snap every cut to the
  video frame grid** so audio and video cut at the same instants.

**Never cut from word times, even for a sound whisper skipped.** A rule that
cut "voiced gaps with no word" turned "subscriptions" into "systems": whisper
had ended the word early, so real speech looked untranscribed. Such sounds are
only flagged (`sound_without_word_to_review`, 0.8 s or more of voice with no
word). The flag needs `small.en` word times: `base.en` filled a known 1.1 s gap
and missed it. Listen, then cut it with `--cut`. A manual cut snaps to the quietest 10 ms
within 80 ms and warns if the edge is on voice.

## What the verdict checks

It measures the real output, not the plan:

| Check | Pass |
| --- | --- |
| Length equals plan | within 0.15 s |
| Audio and video length | within 0.07 s (two frames) |
| Loudness | within 1 LU of -16 LUFS |
| True peak | at or below -1 dBTP |
| Every join | at most 14 dB above the room floor (clipped words read 17 to 36) |
| Warnings | none |

`repeated_words_to_review` lists a word said twice in a row. Ask the speaker;
do not auto-cut it. It was empty on both test videos. Earlier doubled words came
from misaligned cuts, not from real stutters.

**Check word loss with `small.en`.** Diff the lower-cased word lists of source
and output. This caught the "systems" bug that every other check missed. Final:
217 words to 217 and 206 to 208 (two words the source pass missed). `base.en`
hears the same audio differently each run and gives false alarms.

## What to trim

Pauses are automatic. Words are a judgment. Flag, in this order:

1. A sentence the speaker restarts. Keep the better take.
2. A claim with no number or proof ("papers out there"). Ask for a count.
3. Jargon a stranger cannot parse.
4. A claim that may hurt the goal (risky tactics in a job application).
   **Flag it and ask. Do not cut it alone.**

Do not cut meaning without the speaker's approval. Pauses and sounds are safe.

`base.en` spells names wrong ("Feelout", "Brian"). `PROMPT` helps. Never copy a
name from the transcript into text a viewer reads. Ask the speaker.

## Cost

Tools cost $0 and about 2 min of laptop time per video. The model reads one
verdict and one transcript: a few thousand tokens (an estimate, not a bill).
A Haiku-class model could list restarts from the transcript. This is
**untested**. Plant one known restart first: a model that finds nothing looks
the same as a clean video. Give it the transcript, the goal, and the output
shape (`START-END reason`).

## Verify the skill

```bash
bash scripts/e2e.sh verdict.json    # exit 0 and "pass": true, about 35 s
```

It builds a clip with the audio delayed 0.3 s, runs the real flow, and checks
length, loudness, joins and word loss. A **control run with the offset fix off
must fail**, or the test cannot see the bug. The first version passed with the
fix off, because a join check at planned positions cannot see audio that is
short. The length check caught it. Needs `say` or `espeak`, and `numpy`.

## Traps

- **`silencedetect` at -35 dB found nothing** on a real voice. Use the file's own energy floor.
- **Convert to constant frame rate, then cut by frame number.** Raw frame numbers
  drifted 3 s on a file averaging 28.97 fps under a 30 fps label. Time cuts lost 7
  frames on a 28.76 fps file with gaps (0.23 s of drift). `-shortest` hid both.
  Without it, audio and video lengths show drift. Use `fps=30:start_time=0`: without
  `start_time=0` a video that starts late was cut about 9 frames off, while the lengths
  still matched. End the plan at the shorter track: audio 7.6 s past the video left a
  4.2 s gap. A stream with no `duration` (some mkv) falls back to the container length.
- **whisper-cli needs `-nfa -dtw MODEL -mc 0`.** Its plain word times smooth over
  a pause and hide the flag. `-dtw` restores them, but needs flash attention off.
  Then it dropped a whole phrase until `-mc 0`. `-mc 0` also hears "uh" and a
  doubled word that Python whisper smooths over, so read the transcript for both.
- **Do not rebuild a plan from a second whisper run:** a name hint changes the cuts. Read `keep` from the report.
