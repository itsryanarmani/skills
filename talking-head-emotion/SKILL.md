---
name: talking-head-emotion
description: "Use to change the felt emotion of a real talking-head video (excited, warm, calm, serious, confident, sad, surprised). Start with the real take: playback rate with pitch kept, voice EQ, pause targets, and a re-record list. A cloned voice on the real face is a later step, and it is the wrong step for a job application or a sales video. Run talking-head-edit first."
---

# talking-head-emotion

Change how a real talking-head video feels. Do not change the words.
Stop at the lowest rung that works.

Run `talking-head-edit` first. Run this skill next. Run `talking-head-graphics`
after the pace is chosen. Graphics times follow the spoken beats. Rule 13
there says: pace first, clone last.

## Rung 1. The real take

No AI voice.

```bash
python3 scripts/energy.py in.mp4 out.mp4 --emotion excited
python3 scripts/energy.py in.mp4 out.mp4 --emotion calm --sections sections.json
```

`--emotion` is `excited`, `calm`, `warm`, `serious`, `confident`, `sad`, or
`surprised`. `sections.json` must list `{start, end, emotion}` for the whole
file, in order, with no gap and no overlap. A gap drops words. An overlap
plays them twice. A section under 0.4 s is refused. The loudness target is
the `--emotion` value, even when a section names another emotion.

| Emotion | Rate | Voice | Compression | LUFS | Beat | Hold |
| --- | --- | --- | --- | --- | --- | --- |
| excited | 1.10 | +4 dB at 4 kHz | 4:1 | -14 | 0.15 s | 0.22 s |
| confident | 1.06 | +4 dB at 4 kHz | 4:1 | -14 | 0.20 s | 0.30 s |
| surprised | 1.08 | +4 dB at 4 kHz | 4:1 | -14 | 0.12 s | 0.24 s |
| warm | 1.00 | +3.5 dB at 250 Hz, -2 dB at 4.5 kHz | 1.6:1 | -16 | 0.28 s | 0.40 s |
| calm | 0.98 | +3.5 dB at 250 Hz, -2 dB at 4.5 kHz | 1.6:1 | -16 | 0.35 s | 0.50 s |
| serious | 0.98 | -1 dB at 4 kHz | 2.5:1 | -16 | 0.30 s | 0.60 s |
| sad | 0.97 | +3.5 dB at 250 Hz, -2 dB at 4.5 kHz | 1.6:1 | -16 | 0.40 s | 0.80 s |

The rate uses `atempo`, so the pitch stays. Do not use `asetrate`.
Excited stays inside 1.08 to 1.12. Calm stays inside 0.97 to 1.00.
The 4 kHz bell is 1.8 kHz wide, so it covers 3 kHz to 5 kHz.
The picture keeps the source frame rate.

The script writes `out.pace.json` (excited beat 0.15 s, sad hold 0.80 s).
`start` and `end` are times in the source. `output_start` and `output_end`
are times in the sped-up file. Use the output times for graphics.
`pace.py` is not in this repo, so this script does not call it.
Music below is guidance only. The script does not mix it in.

| Emotion | Tempo | Mode | Duck |
| --- | --- | --- | --- |
| excited | 120-132 BPM | major | -18 dB |
| confident | 100-118 BPM | major | -18 dB |
| surprised | 110-126 BPM | major | -16 dB |
| warm | 80-96 BPM | major | -20 dB |
| calm | 70-84 BPM | major | -22 dB |
| serious | 76-92 BPM | minor | -20 dB |
| sad | 60-76 BPM | minor | -24 dB |

The report gives rate, LUFS, the 3-5 kHz band, and mean pitch, before
and after. `band_share_db` is the band minus the full-band level. Use
the share. A louder file is not more presence.

## Rung 2. Lines to re-record

```bash
python3 scripts/lines.py in.transcript.txt --emotion confident
```

The file is a `talking-head-edit` `.transcript.txt` or a whisper JSON
file (segments, or a word list). The picks are heuristics. The script
says so. Listen, then decide. A hedged line ("I think", "maybe") is
flagged for `confident`. A clean fact line is kept.

## Rung 3. A cloned voice. Not in this change

There is no `regen.py` here. Do not call WaveSpeed by hand.

For a job application, a sales video, or any video a viewer trusts to
be real, do not put a synthetic voice on a real face. Stay on rung 1
or rung 2. A later script that regenerates a line must burn a readable
"Voice partly AI-generated" label on that span.

Verified 9 December 2026 from the WaveSpeed doc pages:

- Speech: `POST /api/v3/minimax/speech-2.6-hd`. A cloned MiniMax `voice_id` is accepted. `emotion` allows `happy`, `sad`, `angry`, `fearful`, `disgusted`, `surprised`, `neutral` (default `happy`). There is no `excited`. Map excited, warm, and confident to `happy`. Map calm and serious to `neutral`. `sad` and `surprised` keep those names. Price is $0.10 per 1,000 characters. Maximum text is 10,000 characters. The `sample_rate` table lists 8000, 16000, 22050, 24000, 32000, 44100. The prose also names 48000. Use 44100. Send `format` `wav` and `channel` `"1"`.
- Lip-sync: `POST /api/v3/sync/lipsync-3` with `video` and `audio`. Price is $0.135 per second of input audio, rounded up. The price table lists up to 600 s ($81.00). The request schema states no maximum. Do not send a longer span.
- Submit once. Poll `GET /api/v3/predictions/{id}/result` until `data.status` is `completed`. Read `data.outputs`. Do not retry the submit. Same shape as `launch-video-generation`.

## Verify

```bash
bash scripts/e2e.sh verdict.json    # exit 0 and "pass": true
```

The test builds a synthetic clip (`say`, a pink-noise floor, a test pattern). A control sped with `asetrate` must fail the pitch check. On 9 December 2026 one run went from -27.2 LUFS to -14.1 LUFS. `atempo` held 175.0 Hz at 176.1 Hz. `asetrate` at the same 1.10 moved it to 192.5 Hz. The 3-5 kHz share moved from -19.0 dB to -16.0 dB. This is not a camera-file measurement.

## Traps

- `asetrate` raises pitch. `atempo` does not. See the 175.0 Hz to 192.5 Hz control above.
- One `loudnorm` pass missed -14 by 1.4 LU after the +4 dB presence boost. The true-peak limiter pulled the level down. The script trims that gap. Read `lufs_after`.
- `band_3_5khz_db` rises when the whole file gets louder. Use `band_share_db`.
- `say` writes digital silence. The test adds a noise floor. Do not judge a join on a silent file.
- This ffmpeg takes a linear compressor threshold. 0.10 is about -20 dB. A `dB` suffix on `threshold` is rejected.
- Do not print a WaveSpeed key or a voice id. Do not send an `emotion` value that is not in the list above.
