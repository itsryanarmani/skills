---
name: talking-head-jumpcut
description: "Use after talking-head-edit, and before talking-head-graphics, when a talking-head jump cut should look planned: punch in at each join and on a few emphasis lines. One local ffmpeg pass. Skip it when the picture already has graphics panels."
---

# talking-head-jumpcut
A jump cut looks like a mistake when both sides of the cut show the same frame
size. This skill changes the framing at each join. It reads the `keep` list
from a `talking-head-edit` report and writes one 1080p file.
Run `talking-head-edit` first. Run this before `talking-head-graphics`. A punch-in
crops a side panel and the words behind the speaker. If those graphics are
already in the picture, skip this skill.

## Run it
```bash
S=/path/to/skills/talking-head-jumpcut/scripts
python3 "$S/jumpcut.py" edited.mp4 punched.mp4 --report edited.report.json
python3 "$S/jumpcut.py" source.mp4 punched.mp4 --report source.report.json --emphasis emph.json --zoom 1.12 --face auto
python3 "$S/jumpcut.py" edited.mp4 punched.mp4 --report edited.report.json --ease
bash "$S/e2e.sh" verdict.json    # exit 0 and "pass": true
```
`keep` is a list of `[start, end]` source seconds. On the output timeline each
kept piece is wide (1.0) or punched in (`--zoom`, default 1.12). A piece shorter
than 1.2 s keeps a neighbour's framing. `emph.json` is a list of `[start, end]`
output seconds. Those ranges punch in to 1.22. `--face auto` finds the face
once. `--face x,y` sets the centre in pixels, or as fractions of the frame when
both numbers are from 0 to 1. `--ease` pushes in over 0.4 s. Without it, the
framing cuts. A pull back is always a cut.
The script prints JSON and exits 0 when the file is written. `face_method` is `given`, `vision`, `haar`, or `centre`. When the input is about as long as the sum of `keep` and `original_s` is longer, that file is the cut: the script zooms it and copies the audio. When the input is the source, it trims the `keep` ranges plus `audio_start_s`.

## Rules
1. **Change framing at every join of long pieces.** Two shots that meet must
   not share a framing, or the join is a jump cut again. Wide, then 1.12, then
   wide. A piece under 1.2 s stays with a neighbour, so a short cut does not flash.
2. **Keep the punch small.** Use 1.08 to 1.15. The default is 1.12. A larger
   punch fills the frame, and a head near the edge has little room. Emphasis
   uses 1.22, and only on the ranges you list.
3. **Centre on the face. Keep the head in the frame.** The crop is clamped to
   the picture. Detection runs once: macOS Vision (PyObjC, or a small Swift
   program), else an OpenCV Haar cascade if that library is installed, else the
   frame centre with an upper-third bias.
4. **Do not punch through graphics.** Run this before `talking-head-graphics`, or skip it.
5. **Leave the sound alone.** Audio is copied when the input is already the cut. A source with gaps is trimmed to the same `keep` ranges. Loudness is not changed. One ffmpeg pass, 1080p, lanczos, same frame rate, duration within one frame.

## Verify
```bash
bash scripts/e2e.sh verdict.json
```
The check builds a 1080p picture with an off-centre green face and a time code
in the grey field, then measures the frames. A run takes about 75 s. Exit 0
and `"pass": true`. A control at `--zoom 1.0` must fail the framing check.

## Traps
- **The same framing on both sides of a cut brings the jump back.** Zoom 1.0
  does this. The control run fails the framing check, so a weak check is caught.
- **A short piece with its own framing flickers.** Under 1.2 s, share a neighbour.
- **A punch-in after graphics crops the panel.** Run this skill first, or skip it.
- **Vision and Haar miss a turned head, a cartoon, or a flat test box.** Pass `--face x,y`. The centre fallback aims at the upper third and can crop a face in a corner.
- **`zoompan` without `d=1` changes the length.** This script crops and scales with lanczos, so the frame count stays put.
