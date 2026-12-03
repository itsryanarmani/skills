---
name: video-reference-forensics
description: "Use when a finished video has to be reverse-engineered and recreated shot for shot: how many shots it really has, how each one was made, the framing and camera move, the wardrobe and set, the cut rhythm, and the remake plan. Covers the rea-video/VIDEO.md breakdown, a fast FFmpeg + vision extractor, adversarial cross-checking with two models and a judge, the measurements that beat eyeballing (motion, face presence, identity), and how to map a breakdown onto generation without the framing drifting. Triggers: 'reverse engineer this video', 'shot by shot', 'recreate this 1:1', 'break down this reference', 'how was this shot made', 'VIDEO.md', 'rea-video'."
---

# video-reference-forensics

"Make it like this one" is not a brief. A shot list with timings, framing, camera move and set is.
This is the method that turns a reference into that list, and the numbers that decide whether the
remake actually matches.

## When to use

- **Triggers:** 'reverse engineer this video', 'shot by shot', 'recreate it 1:1', 'break down this
  reference', 'how was this made', 'VIDEO.md'.
- Pairs with `ship-demo-video` (turning the result into a deliverable).

## 1. Two tools, cross-checked

| Tool | Strength | Watch |
|---|---|---|
| **`JuneYaooo/rea-video`** (agent-native CLI, outputs VIDEO.md) | deep: live/AI/3D/code classification per shot, reverse-engineered prompt per shot, audio stems, captions, remake plans, `videomd check` for the format | heavy install (Python 3.10–3.12, onnxruntime, a 67 MB + 149 MB model); needs a vision endpoint for the best calls |
| **a ~200-line extractor you keep in the project** (ffmpeg scene detect + per-shot frames + vision JSON; §1a) | fast, cheap, no install, runs anywhere ffmpeg does | cut detection is threshold-driven; it cannot tell live from generated |

Run both on the same file. They **disagree**, and that is useful: a 516 s reference came out as
**165 shots** from rea-video and **132** from a 0.22 scene threshold. Merge them with a **±0.2 s
tolerance** (two lists never land on identical timestamps; a naive union double-counts every cut),
then inspect the added rows by hand. Every statistic below is stated with the count it came from.

### 1a. The extractor, in the fewest lines that work

```bash
# cut list (threshold is a knob: 0.15 catches dissolves, 0.25 misses soft cuts; 0.22 is a start)
ffmpeg -v info -i in.mp4 -filter:v "select='gt(scene,0.22)',showinfo" -f null - 2>&1 | grep -o 'pts_time:[0-9.]*'
# per shot: 6 frames (face-presence needs ≥6), plus an objective motion value
ffmpeg -ss <start+10%> -i in.mp4 -frames:v 1 -vf scale=512:-2 shot.jpg
# motion = mean abs difference between the first and last frame (blend=all_mode=difference)
```

`rea-video` installs as a Python package (`git clone https://github.com/JuneYaooo/rea-video`,
`uv venv --python 3.12`, `uv pip install -e .` — verified 2026-12); `decompose` writes the breakdown, `summary` reads it, and `videomd check` validates
the VIDEO.md package.

Field set to extract per shot: `start`, `end`, `seconds`, `framing`, `camera_move`, `camera_height`,
`subject_count`, `pov`, `wardrobe`, `action`, `position`, `lighting`, `intensity` (1–5), `set`,
`audio_cue`, plus measured `motion` and `face_present`.

## 2. Report the distribution, never just the average

The 132-shot list of a 516 s reference averages 15.3 cuts/min, but its first 90 s ran at **27.9
cuts/min** (a montage intro) while the body's median shot was **4.58 s**. The intro is 17 % of the
runtime; an average alone would have set the wrong rhythm for the other 83 %.

Always emit: cuts/min **and** the shot-length histogram **and** p10/median/p90. Then segment:
where the fast section starts and ends, and what the slow section is doing differently.

## 3. Measure instead of eyeballing

| Metric | How | Read |
|---|---|---|
| motion | mean abs pixel difference between first and last decoded frame (0–255) | <15 still · 15–35 body motion · 35+ camera travel |
| face presence | is a face in frame at 6 evenly spaced samples | fail under 70 % — but 3 samples quantise to 0/33/67/100 %, so sample ≥6 |
| identity | pairwise "same person?" on **head crops** (top ~25 %) | score only answered pairs; a refusal is *unscored*, not different |
| audio | loudness per second + stem separation | music-only vs voice vs mixed changes the edit |

A vision model called an orbiting shot "static" while its frame difference read 58.6/255. Trust the
metric for motion, the model for subject matter.

The 15/35 thresholds are **starting values to calibrate on your own footage**, not constants: a
first-vs-last difference also reads "still" for a shot that returns to its opening pose, so pair it
with a mid-clip sample before calling a shot static.

## 4. Adversarial review, because the shot list is the spec

One model produces a plausible list whether or not it is right. Run **two independent readings**
(different models, same questionnaire, no sight of each other) and a **judge** that reconciles them.
Report an agreement rate and the disputed shots with both readings attached.

Refusals are model failures: retry down a chain of vision models (measured 2026-12: `grok-4.3` and
`kimi-k3` describe frames that a default Gemini endpoint refuses), and count a refusal as *unscored*.

Re-**read** the disputed shots by hand (a reading dispute, never a re-shoot) before trusting the list.

## 5. VIDEO.md is the handoff format

`rea-video` writes a `VIDEO.md` package that an agent reads layer by layer instead of the raw data —
cheaper on context and stable across tools. Validate with `pip install videomd && videomd check
out/ref`. Keep the machine JSON next to it; the JSON is what a recreation script consumes, the
markdown is what a human or an agent reads.

## 6. Mapping a breakdown onto generation

| Breakdown field | Becomes |
|---|---|
| `framing` + `camera_height` | the shot's opening phrase ("closeup, low angle") |
| `camera_move` | a **key** in a camera library, not an adjective — `push-in`, `orbit-left`, `truck-right`, `crane-up`, `rack-focus`, `handheld`, `static`, each with the physical phrasing a camera LoRA was trained on |
| `intensity` | an energy level 1–5 appended to the prompt |
| `wardrobe` + `set` | locked blocks, verbatim, one per scene |
| `action` | the motion clause; keep it to one action per shot |
| `subject_count` | 1 per generation — **two faces in one call merge** (measured on MiniMax H3 reference-to-video, 2026-12); build a POV pair instead (two single-character shots joined by matched eyelines) |

Three traps that cost a render each:

- **Reference-to-video defaults to 16:9** (WaveSpeed `minimax-h3/reference-to-video-lora`, 2026-12).
  Pass the aspect explicitly or a vertical build silently returns landscape.
- **Bucketing shots into one generation loosens framing.** A 30 s window rendered in 2 s buckets
  matched the reference's framing class on **1 of 2 sampled frames**; per-shot generation removes
  the merge, at the cost of one clip per cut.
- **A concat list resolves relative paths against its own directory**, and the demuxer needs
  `-safe 0` for absolute ones. Without both, assembly fails after every clip has already rendered.

## 7. A verifiable definition of "1:1"

1. every cut lands within **±0.2 s** of the reference — which means **trimming each generated clip
   to the reference duration** (generators return fixed lengths; the intro cuts every ~2 s);
2. **≥80 %** of sampled shots match the reference's framing class;
3. **≥80 %** match the camera-move class;
4. **≥80 %** of shots match the pose family (derive it from `position` + `action`: standing / seated /
   back-to-camera / walking);
5. identity: **≥0.8** on answered head-crop pairs with reference images (prompt-only local renders
   score lower and are accepted as *approximate*, not as 1:1).

Run the extractor on your remake and diff it against the **reference list from the same extractor at
the same threshold** (not the union — a threshold-driven list will disagree with itself), and that
diff is the acceptance test, not a side-by-side glance.

## 8. Cost and wall-clock, measured

Measured ratio: 165 shots per 516 s ≈ **19 shots/min**, so a 9-minute reference is ~170 shots.

| Path | Per 5 s shot | ~170 shots (9 min) | With ~40 % retakes |
|---|---|---|---|
| Local 1.3B, 480p, per shot (measured 2.5–4 min/clip) | $0 | ~7–11 h GPU | — |
| Cloud, 480p (WaveSpeed H3, 2026-12 pricing) | ~$0.25 | ~$43 | ~$60 |
| Cloud, 768p | ~$0.50 | ~$85 | ~$120 |

The 40 % retake row is an **assumption**, not a measurement: it is the usual share of shots that miss
the framing or identity gate on a first pass.

Prices and durations are from a 2026-12 run; re-check the vendor's rate card before budgeting.

Do the structure pass locally (rhythm, framing mix, camera classes), then spend on the hero pass
with reference images — never the other way round.
