---
name: talking-head-jumpcut
description: "Use after talking-head-edit, and before talking-head-graphics, when a talking-head jump cut should look planned: punch in at each join and on a few emphasis lines. One local ffmpeg pass. Skip it when the picture already has graphics panels."
---

# talking-head-jumpcut
A jump cut looks like a mistake when both sides show the same frame size. This skill changes the framing at each join. It reads the `keep` list from a `talking-head-edit` report and writes a file the same size as the input. Run `talking-head-edit` first, and this skill before `talking-head-graphics`. A punch-in crops a side panel. If those graphics are already in the picture, skip it.

## Run it
```bash
S=/path/to/skills/talking-head-jumpcut/scripts
python3 "$S/jumpcut.py" edited.mp4 punched.mp4 --report edited.report.json
python3 "$S/jumpcut.py" source.mp4 punched.mp4 --report source.report.json --emphasis emph.json --zoom 1.12 --face auto
bash "$S/e2e.sh" verdict.json    # exit 0 and "pass": true
```
`keep` is `[start, end]` source seconds. Long pieces alternate wide (1.0) and `--zoom` (default 1.12). A piece under 1.2 s keeps a neighbour's framing. `emph.json` is `[start, end]` output seconds; those punch in to 1.22. `--face auto` takes the median YuNet box over a few frames. `--face x,y` is pixels, or fractions of the frame when both numbers are 0 to 1. `--ease` pushes in over 0.4 s. A pull back is always a cut.

The script prints JSON and exits 0 when the file is written. `face_method` is `given`, `yunet`, or `centre`. When the input is about as long as the sum of `keep` and `original_s` is longer, that file is the cut: zoom it and copy the audio. When the input is the source, trim `keep` plus `audio_start_s`. If a keep range ends after the file (plus one frame), exit 2: the report does not belong to this file. `--zoom` below 1 exits 2. The picture stays the input width and height.

## Rules
1. **Change framing at every join of long pieces.** Wide, then 1.12, then wide. A piece under 1.2 s stays with a neighbour, so a short cut does not flash.
2. **Keep the punch small.** Use 1.08 to 1.15. The default is 1.12. Emphasis uses 1.22, and only on the ranges you list.
3. **Centre on the face. Keep the head in the frame.** OpenCV 5 YuNet (`cv2.FaceDetectorYN`). The model is cached in `~/.cache/talking-head/models` and checked by hash. No face: the frame centre, upper third. The crop is clamped to the picture, then scaled back to the input size.
4. **Do not punch through graphics.** Run this before `talking-head-graphics`, or skip it.
5. **Leave the sound alone.** Copy audio when the input is already the cut. Trim a source to the same `keep` ranges. One ffmpeg pass, lanczos, same frame rate, duration within one frame.

## Verify
```bash
bash scripts/e2e.sh verdict.json
```
Exit 0 and `"pass": true`. A control at `--zoom 1.0` must fail the framing check.

## Traps
- **The same framing on both sides of a cut brings the jump back.** Zoom 1.0 does this. The control run fails the framing check.
- **A short piece with its own framing flickers.** Under 1.2 s, share a neighbour.
- **A punch-in after graphics crops the panel.** Run this skill first, or skip it.
- **YuNet misses a turned head, a cartoon, or a flat test box.** Pass `--face x,y`. The centre fallback aims at the upper third and can crop a face in a corner.
- **A report from another file.** If `keep` ends after this input, the script stops. It does not guess and trim.
