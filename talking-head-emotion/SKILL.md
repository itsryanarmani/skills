---
name: talking-head-emotion
description: "Use for the emotion stage of a talking-head video (excited, warm, calm, serious, confident, sad, surprised), after jumpcut and before speed. Changes EQ, loudness, and pause targets on the real take. Does not change the overall speed. A cloned voice on the real face is rung 3: opt-in, capped, and labelled, and the wrong step for a job application or a sales video."
---

# talking-head-emotion

Change how a real talking-head video feels. Do not change the words.
Stop at the lowest rung that works.

This is the emotion stage, after jumpcut and before speed. The order is
cut, pace, look, jumpcut, emotion, speed, graphics, qa.
Cut and look are `talking-head-edit` (`scripts/pace.py`, `scripts/look.py`).
Jumpcut is `talking-head-jumpcut`. Speed, or
`talking-head-graphics/scripts/render.sh --pace`, applies `recommended_rate` once.

## Rung 1. The real take

No AI voice. One emotion keeps the file the same length.

```bash
python3 scripts/energy.py in.mp4 out.mp4 --emotion excited
python3 scripts/energy.py in.mp4 out.mp4 --emotion calm --sections sections.json
```

`--emotion` is `excited`, `calm`, `warm`, `serious`, `confident`, `sad`, or
`surprised`. `sections.json` is `{start, end, emotion}` for the whole file,
in order, with no gap and no overlap. A gap drops words. An overlap plays
them twice. A section under 0.4 s is refused. Loudness follows `--emotion`.

| Emotion | Rate | Voice | Compression | LUFS | Beat | Hold |
| --- | --- | --- | --- | --- | --- | --- |
| excited | 1.10 | +4 dB at 4 kHz | 4:1 | -14 | 0.15 s | 0.22 s |
| confident | 1.06 | +4 dB at 4 kHz | 4:1 | -14 | 0.20 s | 0.30 s |
| surprised | 1.08 | +4 dB at 4 kHz | 4:1 | -14 | 0.12 s | 0.24 s |
| warm | 1.00 | +3.5 dB at 250 Hz, -2 dB at 4.5 kHz | 1.6:1 | -16 | 0.28 s | 0.40 s |
| calm | 0.98 | +3.5 dB at 250 Hz, -2 dB at 4.5 kHz | 1.6:1 | -16 | 0.35 s | 0.50 s |
| serious | 0.98 | -1 dB at 4 kHz | 2.5:1 | -16 | 0.30 s | 0.60 s |
| sad | 0.97 | +3.5 dB at 250 Hz, -2 dB at 4.5 kHz | 1.6:1 | -16 | 0.40 s | 0.80 s |

Rate is `recommended_rate` (excited 1.10, calm 0.98). Rung 1 does not apply
it. With no `--sections` the applied rate is 1.0. With `--sections`, rates
are divided by their length-weighted mean, so that mean is 1.0. Section
timing uses `atempo` (pitch stays). Do not use `asetrate`. The 4 kHz bell
is 1.8 kHz wide. The picture keeps the source `r_frame_rate`, including
with sections. The limiter holds sample peak at or under -1.5 dBFS.
`ebur128=peak=true` reports `true_peak_db`. That number is not a dBTP cap.

`out.pace.json` holds the beat and the hold. `output_start` and `output_end`
are times in this file, before speed. Pause targets are for
`talking-head-edit/scripts/pace.py`. This script does not call it.
Music is guidance only and is not mixed in. Excited 120-132 BPM major
at -18 dB, confident 100-118 major -18, surprised 110-126 major -16,
warm 80-96 major -20, calm 70-84 major -22, serious 76-92 minor -20,
sad 60-76 minor -24.

The report gives `recommended_rate`, applied `rate`, LUFS, the 3-5 kHz
band, mean pitch, and both peaks. `band_share_db` is the band minus the
full-band level. Use the share. A louder file is not more presence.

## Rung 2. Lines to re-record

```bash
python3 scripts/lines.py in.transcript.txt --emotion confident
```

The file is a `talking-head-edit` `.transcript.txt` or a whisper JSON
file (segments, or a word list). The picks are heuristics. Listen, then
decide. A hedged line ("I think", "maybe") is flagged for `confident`.
A clean fact line is kept.

## Rung 3. One line, in your own cloned voice

Own voice only, after rung 1 and rung 2, always labelled. A synthetic voice on a real face must always be disclosed. A job or a sales video stays on rung 1 or 2. `--no-label` is a private draft. Dry run unless `--spend --i-am-the-speaker`.

```bash
python3 scripts/regen.py in.mp4 out.mp4 --line 12.4-14.6 --emotion excited \
  --voice-id-file voice.json --text "The numbers are in the report."
```

`--cap-usd` (default 0.50) is speech plus lip-sync plus `~/.local/state/talking-head/spend.jsonl` (mode 600, `--spend-log` overrides), checked before any paid call. Lip-sync is `ceil(seconds) * 0.135`, so the default blocks any span over about 3.4 s (`0.50 / 0.135` is about 3.7, and 4 billed seconds cost $0.54). A missing or deleted log counts as $0, so deleting it resets the cap. A bad `usd` refuses with no request. `--reuse-speech FILE` skips speech. `--api-base` is https unless loopback, and a redirect drops the key when the host or the scheme changes. Estimate speech at 14 characters per second. Before the speech call, refuse only an estimate outside 0.5 to 1.6 of the span. The real speech length must sit inside 0.85 to 1.15 before lip-sync. Too short says to use longer text or a narrower span. Too long says to use shorter text or a wider span. The label is at least 28 px, inside 16 px margins, for at least 2 s, white on near-black (7:1). Polls start at 1 s, back off to 5 s, and stop at 10 minutes. Verified 9 December 2026 from the WaveSpeed docs:

- Speech: `POST /api/v3/minimax/speech-2.6-hd`. A cloned MiniMax `voice_id` is accepted. `emotion` allows `happy`, `sad`, `angry`, `fearful`, `disgusted`, `surprised`, `neutral` (default `happy`). There is no `excited`. Map excited, warm, and confident to `happy`. Map calm and serious to `neutral`. `sad` and `surprised` keep those names. Price is $0.10 per 1,000 characters. Maximum text is 10,000 characters. The `sample_rate` table lists 8000, 16000, 22050, 24000, 32000, 44100. The prose also names 48000. Use 44100. Send `format` `wav` and `channel` `"1"`.
- Lip-sync: `POST /api/v3/sync/lipsync-3` with `video` and `audio`. Price is $0.135 per second of input audio, rounded up. The price table lists up to 600 s ($81.00). The request schema states no maximum. Do not send a longer span.
- Submit once. Poll `GET /api/v3/predictions/{id}/result` until `data.status` is `completed`. Read `data.outputs`. Do not retry the submit. Same shape as `launch-video-generation`.

## Verify

```bash
bash scripts/e2e.sh verdict.json    # exit 0 and "pass": true
```

The clip is synthetic. An `asetrate` control must fail the pitch check.

## Traps

- `asetrate` raises pitch. `atempo` does not. Use `band_share_db`, not the raw band.
- This ffmpeg takes a linear compressor threshold. 0.10 is about -20 dB.
- Do not print a WaveSpeed key or a voice id.
