---
name: talking-head-video
description: "Use as the front door for a talking-head video. Route the ask to one stage: cut silences, set pauses by meaning, speed with pitch kept, soften jump cuts, change emotion, or add graphics. Gives the fixed order, the project.json manifest, what a model may judge, and what the tools measure. Use when asked to edit a talking video, make it tighter or faster, change the energy, or add b-roll."
---

# talking-head-video

Start here. This skill picks the stage. It does not edit the picture.

Each other skill does one job. Run them in the order below. A stage that
changes length makes every older file stale.

## Which stage

| The ask | The stage |
| --- | --- |
| Remove silences. Cut the dead air. | cut (`talking-head-edit`) |
| Too many gaps. It feels slow. | pace, then speed |
| Make it more exciting, or use another emotion. | emotion ladder |
| The jump cuts look harsh. | jumpcut |
| Add b-roll, titles, or graphics. | graphics |

One ask can use more than one row. Follow the order below. Do not start
with graphics.

## The order

| # | Stage | Changes timing? | Why it is here |
| --- | --- | --- | --- |
| 1 | cut | yes | Remove dead air first. Later tools then see speech. |
| 2 | pace | yes | Set each remaining pause by its meaning. |
| 3 | retakes | yes | Remove a bad take after pace, so a retake is not kept as a pause. |
| 4 | speed | yes | 1.05 to 1.12 times. Pitch stays the same. Every later time moves. |
| 5 | jumpcut | no | Wide, then punch-in, on each kept segment. It must follow speed, or the punch-in hits the wrong frame. |
| 6 | emotion | rung 3 can | Presets, then a re-record list, then a cloned voice. Lip-sync follows the picture. |
| 7 | graphics | if you set `--end` | B-roll and type on the locked picture. |
| 8 | qa | no | Measure the master. |

Cut, pace, retakes, and speed change timing. Emotion rung 3 and graphics
`--end` can change it too. The next stage must read the new file.

## Pause length and speed

Pace never makes a pause longer.

| Class | Target before speed |
| --- | --- |
| mid (inside a sentence) | 0.14 s |
| clause | 0.22 s |
| sentence | 0.38 s |
| hold | 0.7 s |

Speed comes after pace. A 0.38 s sentence pause is heard as 0.35 s at 1.1x
(0.38 / 1.1 = 0.345). To hear 0.38 s after 1.1x, set 0.418 s before speed
(0.38 × 1.1). The command scales the targets by the speed when you did not
set `targets` yourself. It keeps your hold list and your cut list.

## What you run

Use `talking-head` from
[itsryanarmani/scripts](https://github.com/itsryanarmani/scripts).

```bash
talking-head init "Name, Role.mov" --dir project
talking-head --dir project cut
talking-head --dir project pace --beats project/beats.json
talking-head --dir project speed --rate 1.1
talking-head --dir project run --until qa
talking-head --dir project status
```

`run --until STAGE` runs each enabled stage up to that stage. A stage with
`"enabled": false` is skipped. A missing script stops the run. The error
names the path.

`TALKING_HEAD_SKILLS` is the skills repo. The default is
`~/Documents/Personal/skills`.

Set `WHISPER_CPP_MODEL` to a ggml file you keep. The command passes that
value through. `~/.cache/hyperframes` can be wiped. A path outside that
cache survives.

The command never writes on the source file.

## The project folder

```text
project/
  project.json
  beats.json
  01-cut.mp4
  01-cut.report.json
  02-pace.mp4
  03-retakes.mp4
  04-speed.mp4
  04-speed.verdict.json
  05-jumpcut.mp4
  06-emotion.mp4
  07-graphics.mp4
  08-qa.verdict.json
```

`project.json` holds the source, each stage output, `beats`, `emotion`,
`speed`, and the verdict paths.

```json
{
  "source": "/path/Name, Role.mov",
  "speed": 1.1,
  "emotion": null,
  "beats": null,
  "words": null,
  "stages": {
    "cut": {
      "enabled": true,
      "output": null,
      "verdict": null,
      "input": null,
      "input_token": null
    }
  }
}
```

`words` is a whisper JSON file. Its clock must match the file pace reads.
That file is the cut output. The words only name the pause. The cut edge
comes from audio energy. Do not cut from word times.

`beats.json` is `{"hold": [seconds or gap ids], "cut": [[a, b]]}`. A model
may fill `hold` and `cut` after it reads the gap table.

## What a model judges

A model may read the transcript and the gap table. Nothing else.

| Question | Model | Tool |
| --- | --- | --- |
| Which sentence is a restart? | yes, from the transcript | no |
| Which pause is a hold? | yes, from the gap table | `pace.py` proposes a class from punctuation |
| Where is the cut? | no | audio energy in `edit.py` |
| Loudness, peak, joins | no | `verify.py` |
| Did speed change the pitch? | no | `atempo` keeps pitch. Measure F0. |
| Acting, taste, a risky claim | yes. Ask the speaker. | no |

Do not send frames or audio to a model to find silences.

## The members

| Stage | Where | Script |
| --- | --- | --- |
| cut, pace, retakes | [talking-head-edit](../talking-head-edit/SKILL.md) | `scripts/tidy.sh`, `scripts/pace.py` |
| speed | `talking-head speed` | ffmpeg `atempo`, then libx264 crf 18 |
| jumpcut | [talking-head-jumpcut](../talking-head-jumpcut/SKILL.md) | `scripts/jumpcut.py` |
| emotion | [talking-head-emotion](../talking-head-emotion/SKILL.md) | `scripts/energy.py`, `scripts/lines.py`, `scripts/regen.py` |
| graphics | [talking-head-graphics](../talking-head-graphics/SKILL.md) | `scripts/prep.sh`, `scripts/build.py`, `scripts/cutouts.sh`, `scripts/render.sh` |
| qa | [ad-audio-qa](https://github.com/itsryanarmani/scripts/blob/main/ad-audio-qa.md) | `ad-audio-qa`, plus each stage verdict |

`pace.py`, jumpcut, and emotion may not be on the default branch yet.
Call them by these paths. If the file is missing, stop.

### Calls the other stages must accept

Pace: `pace.py SRC WORDS.json [--beats beats.json] [--table gaps.txt]`.
Then `tidy.sh` with `--gap 30` and the printed `--cut` arguments.

Jumpcut: `jumpcut.py IN OUT --report REPORT.json [--emphasis emph.json]`.
Wide and punch-in alternate on each kept segment.

Emotion, one rung at a time:

1. `energy.py IN --emotion NAME --json OUT.json` — rate, EQ, compression, pause targets.
2. `lines.py IN --emotion NAME --json OUT.json` — lines to re-record.
3. `regen.py IN OUT --emotion NAME` — cloned voice and lip-sync. Dry run is the default. It needs a cap, consent, and a synthetic-voice label. The command does not pass `--apply`.

Graphics: `prep.sh`, then edit `build.py`, then `cutouts.sh`, then
`render.sh`. If the speed stage already ran, the render pace is 1. A second
speed stacks.

## Cost

These rows are from the member skills (November 2026, one Apple-silicon
laptop) unless the row says they are not measured.

| Stage | Time | Money |
| --- | --- | --- |
| cut | about 40 s for a 108 s video with whisper-cli. About 110 s when Python whisper runs both passes. | $0. The model reads one transcript. |
| pace | not measured | $0 on the laptop. The model reads the gap table only. |
| retakes | the same command as cut | $0 |
| speed | ffmpeg only. $0. | $0 |
| jumpcut | not measured | $0 if the script stays local |
| emotion 1 and 2 | not measured | $0 |
| emotion 3 | a 99 s lip-sync was about $8 if the rate is $0.084 per second. The unit is not verified. | Ask the speaker first. |
| graphics | prep about 1 min. A full cutout 16 min. Build 1 s. Render 3.5 min. | Six images at $0.06 were $0.36. |
| qa | the audio rules on the master | $0 after earshot is installed. The first run downloads about 1.1 GB. |

## Traps

- Do not cut from word times. Word ends are 0.1 s to 0.5 s off. That cut clips the word.
- Do not reuse a file from before a timing change. `status` prints `stale` when the input changed.
- Do not change pitch. `atempo` keeps it. `asetrate` alone does not.
- Do not write the output on the source. Quote names like `Name, Role.mov`.
- Do not store the whisper model only under `~/.cache/hyperframes`. That cache can be wiped. Set `WHISPER_CPP_MODEL`.
- A missing script is an error that names the path. Do not skip that stage with no message.
- `render.sh --pace` after the speed stage speeds the film twice.
- A model that finds no retake looks the same as a clean take. Plant one known retake before you trust a model. That check is not measured here.
