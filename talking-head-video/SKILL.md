---
name: talking-head-video
description: "Use as the front door for a talking-head video. Route the ask to one stage: cut silences, set pauses by meaning, check where the speaker looks, soften jump cuts, change emotion, speed with pitch kept, or add graphics. Gives the fixed order, the project.json manifest, what a model may judge, and what the tools measure. Use when asked to edit a talking video, make it tighter or faster, change the energy, or add b-roll."
---

# talking-head-video

Start here. This skill picks the stage. It does not edit the picture.

Each other skill does one job. Run them in the order below. A stage that
changes length makes every older file stale.

## Which stage

| The ask | The stage |
| --- | --- |
| Remove silences. Cut the dead air. | cut (`talking-head-edit`) |
| Too many gaps. It feels slow. A bad take should go. | pace. Retake ranges live in `beats.json` `"cut"`. |
| The speaker looks away, or a thinking face. | look. A head turn is flagged. A thinking face needs a person to read the sheets. |
| The jump cuts look harsh. | jumpcut. It reads the `keep` list of the file it consumes, so it runs before speed. |
| Make it more exciting, or use another emotion. | emotion ladder |
| Make it faster. Keep the pitch. | speed, unless graphics is on. Then `render.sh --pace` gets `--rate`, else `recommended_rate`, else 1.10. |
| Add b-roll, titles, or graphics. | graphics |

One ask can use more than one row. Follow the order below. Do not start
with graphics.

## The order

| # | Stage | Changes timing? | Why it is here |
| --- | --- | --- | --- |
| 1 | cut | yes | Remove dead air first. Pace re-runs on the source, so this output feeds a later stage only when pace is disabled. |
| 2 | pace | yes | Set each remaining pause by its meaning. Apply `beats.json` `"cut"` once, on the source timeline. |
| 3 | look | no | Flag a head turn or a missing face. A person reads the sheets for a thinking face, which the tool cannot see. |
| 4 | jumpcut | no | Wide, then punch-in, on each segment in the pace `keep` list. After speed, nothing can write that list. |
| 5 | emotion | no | Never changes the overall speed. It only records `recommended_rate` (excited 1.10, warm 1.00, calm 0.98, sad 0.97). When emotion is enabled and has written that rate, and the person did not set `--rate`, speed uses it. `--rate` always wins, from 0.90 to 1.15, default 1.10. When graphics is enabled, that same rate goes to `render.sh --pace` and speed is skipped. `render.sh` accepts 0.9 to 1.15. Rung 3 is pending. |
| 6 | speed | yes | `--rate` from 0.90 to 1.15. Default 1.10. Uses `recommended_rate` when emotion wrote one and the person did not set `--rate`. `--rate` always wins. Pitch stays the same. The frame rate stays the source `r_frame_rate`. Skipped when graphics is enabled. |
| 7 | graphics | if you set `--end` | B-roll and type. `render.sh --pace` gets `--rate`, else `recommended_rate`, else 1.10. It accepts 0.9 to 1.15. The input is the pre-speed file. |
| 8 | qa | no | Measure the master. |

Cut, pace, and speed change timing. Graphics `--end` can change it too.
Emotion never changes the overall speed. It only records `recommended_rate`
(excited 1.10, warm 1.00, calm 0.98, sad 0.97). When emotion is enabled and
has written that rate, and the person did not set `--rate`, speed uses
`recommended_rate`. `--rate` always wins. Speed accepts `--rate` from 0.90
to 1.15, and the default is 1.10. When graphics is enabled, the speed stage
is skipped, and the same rate (`--rate`, else `recommended_rate`, else 1.10)
goes to `talking-head-graphics/scripts/render.sh --pace`. `render.sh` accepts
0.9 to 1.15. The next stage must read the new file. There is no retakes stage.

## Pause length and speed

Pace never makes a pause longer. A retake is not a pause. It is a `"cut"`
pair in `beats.json`. `pace.py` prints it as `--cut`. `tidy.sh` applies that
list on the original source, together with `--gap 30`. Do not apply the same
ranges again on the pace output. That timeline is shorter, so the second cut
lands in the wrong place.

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
The emotion, jumpcut, look, graphics, and qa stages of that CLI arrive with
scripts #917. Until then, the CLI stops with a clear message for a stage it
does not have.

A new project stops at look. Read the sheets, edit `beats.json`, rerun pace,
then continue.

```bash
talking-head init "Name, Role.mov" --dir project --skills "$TALKING_HEAD_SKILLS"
talking-head --dir project run --until look
# Read project/03-look/*.jpg. A thinking face is not in the flags.
# Add each flagged source span to beats.json "cut", then:
talking-head --dir project pace --beats project/beats.json
talking-head --dir project enable qa
talking-head --dir project run --until qa --accept-look
talking-head --dir project status
```

```bash
talking-head --dir project enable jumpcut
talking-head --dir project enable emotion --emotion warm
talking-head --dir project disable pace
```

A new project enables cut, pace, look, and speed. Jumpcut, emotion, graphics,
and qa stay off until `enable`. `enable emotion` requires `--emotion NAME`.
`run --until STAGE` runs each enabled stage up to that stage and skips the
rest. A stage with `"enabled": false` is skipped, and its old file is not the
next input. A missing script stops the run. The error names the path. Look
exits 1 when it flags a span. Add those source seconds to `beats.json`
`"cut"` and rerun pace. `--accept-look` lets the run continue anyway. The
sheets still need a person, because a thinking face is not a flag.

`TALKING_HEAD_SKILLS` or `--skills DIR` is the skills checkout. There is no
default path. `--skills` is saved in `project.json`. If neither is set and
the project has no saved path, the command stops.

Set `WHISPER_CPP_MODEL` to a ggml file you keep. `cut` writes `words.json`
with `whisper-cli` when that file exists, and with Python `whisper`
otherwise. The command passes the variable through. `~/.cache/hyperframes`
can be wiped. A path outside that cache survives.

The command never writes on the source file. It never writes `"pass": true`
for a stage it did not measure. A missing report is `not checked`.

## The project folder

```text
project/
  project.json
  beats.json
  words.json
  01-cut.mp4
  01-cut.report.json
  02-pace.mp4
  02-pace.report.json
  03-look/
  04-jumpcut.mp4
  05-emotion.mp4
  06-speed.mp4
  06-speed.verdict.json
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

`words.json` is whisper output on the source clock. The words only name the
pause. The cut edge comes from audio energy. Do not cut from word times.

`beats.json` `hold` and `tight` are source seconds inside a pause. Gap ids
from the table go in `hold_ids` and `tight_ids`, not in `hold`. `"cut"` is
the retake list, in source seconds. A model may fill these after it reads
the gap table.

```json
{"hold": [63.6], "tight": [21.4], "hold_ids": [12], "tight_ids": [7], "cut": [[118.6, 122.45]]}
```

## What a model judges

A model may read the transcript, the gap table, and the look flags. It does
not watch the film to find a thinking face. The sheets are for a person.

| Question | Model | Tool |
| --- | --- | --- |
| Which sentence is a restart? | yes, from the transcript | the range goes in `beats.json` `"cut"`, then pace |
| Which pause is a hold? | yes, from the gap table | `pace.py` proposes a class from punctuation |
| Where is the cut? | no | audio energy in `edit.py` |
| Did the head turn, or is the face gone? | no | `look.py`. Exit 1. The `source` seconds go in `"cut"`. |
| Is this a thinking face? | no. A person reads the sheets. | `look.py` cannot see eyes-only |
| Loudness, peak, joins | no | `verify.py` |
| Did speed change the pitch? | no | measure F0. Do not write "kept" unless you measured it. |
| Acting, taste, a risky claim | yes. Ask the speaker. | no |

Do not send frames or audio to a model to find silences.

## The members

| Stage | Where | Script |
| --- | --- | --- |
| cut, pace, look | [talking-head-edit](../talking-head-edit/SKILL.md) | `scripts/tidy.sh`, `scripts/pace.py`, `scripts/look.py` |
| speed | `talking-head speed` | ffmpeg `atempo`, frame rate from `r_frame_rate`, libx264 crf 18 |
| jumpcut | [talking-head-jumpcut](../talking-head-jumpcut/SKILL.md) | `scripts/jumpcut.py` |
| emotion | [talking-head-emotion](../talking-head-emotion/SKILL.md) | `scripts/energy.py`, `scripts/lines.py`. Rung 3 (`scripts/regen.py`) is pending (skills PR #1011). The CLI stops and prints that missing path until it lands. |
| graphics | [talking-head-graphics](../talking-head-graphics/SKILL.md) | `scripts/prep.sh`, `scripts/build.py`, `scripts/cutouts.sh`, `scripts/render.sh` |
| qa | [ad-audio-qa](https://github.com/itsryanarmani/scripts/blob/main/ad-audio-qa.md) | `ad-audio-qa`, plus each stage verdict |

Call each script by the path in the table. If the file is missing, stop.

### Calls the other stages must accept

Pace: `pace.py SRC WORDS.json [--beats beats.json] [--table gaps.txt]`.
`SRC` is the original source. Then `tidy.sh SRC OUT --gap 30` plus the
printed `--cut` arguments. `tidy.sh` writes `OUT.report.json` with a `keep`
list in source seconds.

Look: `look.py IN.mp4 --report REPORT --out DIR`. `REPORT` is the pace report
when pace is enabled, otherwise `01-cut.report.json`. Exit 1 means flags,
each with `source` seconds. The sheets are one tile per half second. A person
reads them for a thinking face.

Jumpcut: `jumpcut.py IN OUT --report REPORT [--emphasis emph.json]`. `REPORT`
is the pace report when pace is enabled, otherwise `01-cut.report.json`. It
is not a file the jumpcut stage creates.

Emotion, one rung at a time. Rung 1 never changes the overall speed. It only
records `recommended_rate` (excited 1.10, warm 1.00, calm 0.98, sad 0.97).
When emotion is enabled and has written that rate, and the person did not
set `--rate`, the speed stage uses `recommended_rate`. `--rate` always wins.
The speed stage accepts `--rate` from 0.90 to 1.15. Its default is 1.10.
When graphics is enabled, skip the speed stage and pass the same rate
(`--rate`, else `recommended_rate`, else 1.10) to
`talking-head-graphics/scripts/render.sh --pace`. `render.sh` accepts 0.9 to
1.15.

1. `energy.py SRC OUT --emotion NAME [--sections SECTIONS.json]` — `SRC` and `OUT` are videos. Writes `OUT` and `OUT.pace.json` (that file holds `recommended_rate`). No `--json` flag.
2. `lines.py TRANSCRIPT --emotion NAME` — `TRANSCRIPT` is the `.transcript.txt` or whisper word JSON the cut or pace stage wrote, not a video. No `--json` flag.
3. Rung 3 is pending. `regen.py` is not on main yet (skills PR #1011). The CLI stops and prints the missing script's path until it lands. It does not pass `--apply`.

Graphics: `prep.sh`, then edit `build.py`, then `cutouts.sh`, then
`render.sh --pace RATE`. `RATE` is `--rate` when the person set it, otherwise
`recommended_rate` when emotion wrote one, otherwise 1.10. `render.sh`
accepts 0.9 to 1.15. The input is the file from before speed. When graphics
is enabled, do not run the speed stage. A second speed stacks.

Speed, when graphics is off: `atempo` for audio, `setpts` for video, and
`fps` set to the input `r_frame_rate`. Not `fps=30`.

## Cost

These rows are from the member skills (November 2026, one Apple-silicon
laptop) unless the row says they are not measured.

| Stage | Time | Money |
| --- | --- | --- |
| cut | about 40 s for a 108 s video with whisper-cli. About 110 s when Python whisper runs both passes. | $0. The model reads one transcript. |
| pace | not measured | $0 on the laptop. The model reads the gap table only. |
| look | not measured here | $0. The sheets are local. A person reads them. |
| speed | ffmpeg only. $0. | $0 |
| jumpcut | not measured | $0 if the script stays local |
| emotion 1 and 2 | not measured | $0 |
| emotion 3 | a 99 s lip-sync was about $8 if the rate is $0.084 per second. The unit is not verified. | Ask the speaker first. |
| graphics | prep about 1 min. A full cutout 16 min. Build 1 s. Render 3.5 min. | Six images at $0.06 were $0.36. |
| qa | the audio rules on the master | $0 after earshot is installed. The first run downloads about 1.1 GB. |

## Traps

- Do not cut from word times. Word ends are 0.1 s to 0.5 s off. That cut clips the word.
- Do not apply a source-second cut on the pace output. Pace already applied it on the source.
- Do not run jumpcut after speed. The `keep` list is source seconds from the pace report. A sped-up file has no such list.
- Do not reuse a file from before a timing change. `status` prints `stale` when the input changed.
- Do not treat a disabled stage's old output as the next input.
- Do not change pitch. `atempo` keeps it. `asetrate` alone does not. Measure F0 before you say so.
- Do not force `fps=30`. Read `r_frame_rate` and keep that constant rate.
- Do not write the output on the source. Quote names like `Name, Role.mov`.
- Do not store the whisper model only under `~/.cache/hyperframes`. That cache can be wiped. Set `WHISPER_CPP_MODEL`.
- A missing script is an error that names the path. Do not skip that stage with no message.
- Do not guess a skills checkout path. Set `TALKING_HEAD_SKILLS` or pass `--skills`.
- `render.sh --pace` after the speed stage speeds the film twice. Skip speed when graphics is enabled.
- A model that finds no retake looks the same as a clean take. Plant one known retake before you trust a model. That check is not measured here.
- Look does not see a thinking face. Read the sheets.
