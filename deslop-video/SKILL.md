---
name: deslop-video
description: "Make AI or AI-assisted video read as directed, not generated. A shot-plan checklist and a frame-level review gate with ffmpeg checks: morphing hands, identity drift in and between shots, physics drift, detail flicker, auto push-in on every shot, stock music swell, template captions, repeated transitions, dead first frames, long end cards. Use before you ship a launch video, demo, ad, reel or short. Part of the deslop family."
---

# deslop-video

Video adds time, so most video slop is drift, motion physics and editing templates.
Slop is a default nobody chose. Each check gives a lead; watch the frames to confirm.

Siblings: `deslop` (router), `deslop-image` (every still rule applies per frame),
`deslop-audio` (voice and music), `deslop-writing` (script and captions).
Adjacent: `ship-demo-video` (real footage first), `launch-video-screenwriting`,
`consistent-character-images`, `reverse-any-video`. Upstream motion gates:
Tejashmakwana/motionmaxxing.

## Before you generate

1. Storyboard first. Each shot buys one belief. Plan 8 to 10 shots for 20 to 26 seconds.
2. Plan real footage (screen capture, product, a person) for at least two thirds of runtime.
3. Use image-to-video with one locked reference per character. Use the model's identity feature.
4. Give each shot one primary motion: the subject or the camera, never both.
5. State the camera: "static tripod", "handheld follow", or a dolly with a reason.
6. Keep clips at 3 to 5 seconds. Keep continuous hand action under 2 seconds, and frame hands large.
7. Keep fine patterns and small text out of generated shots. Add text in the edit.
8. Reroll once with the same prompt before you rewrite it. Many artifacts are luck.
9. Plan sound: a voice track, music with silence in it, and room tone.
10. Plan captions in the brand font, timed to the words.

## Tells, checks and fixes

| Tell | Check | Fix |
|---|---|---|
| Morphing hands | Step frame by frame through each hand action | Large, named hands; short action; cut away; regenerate |
| Face drift inside a clip | `ffmpeg -i in.mp4 -vf fps=2 f_%03d.png`; compare 0, 25, 50, 75, 100% | Image-to-video anchor; shorter clip; less motion |
| Character drift between shots | Grid the first frame of each shot | Same reference set per shot; cut on action to hide change |
| Physics drift: floating, sliding feet | Does each motion have a cause? Does contact hold? | One primary motion; shorter clip |
| Detail flicker on text, hair, patterns | Diff sampled frames at 100% | Remove fine detail from the prompt; add text in post |
| Slow push-in on every shot | Does each camera move have a motive? | Mix locked-off, handheld and cut on action |
| Mostly generated footage | Tally generated seconds against real seconds | Cut in real capture, or label the video as AI |
| Stock music swell under everything | `ffmpeg -i in.mp4 -af silencedetect=noise=-40dB:d=0.3 -f null -`; any silence before a hit? | Silence before hits; duck music; end once |
| Flat mix, voice fights music | Compare stem levels | Duck music 12 to 18 dB under voice; add room tone |
| Template captions | Could the style belong to any creator? | Brand font and palette; 2 to 4 words per beat |
| Captions not word-timed | Compare to word timestamps from a transcript | Word-level timing from the real audio |
| Same transition on every cut | Cut list from `ffmpeg -i in.mp4 -vf "select='gt(scene,0.3)',showinfo" -f null -`, then look at each cut (soft dissolves can score under 0.3) | One transition grammar; cut on motion |
| Cliche b-roll: aerials, handshakes, typing | Does the shot say something about this product? | Real capture or one scripted, specific shot |
| Text walls, cuts too fast | Words per text frame; shots per second | At most 8 words per text frame; hold to read |
| Fade from black, blank frame 0 | `ffmpeg -i in.mp4 -vf blackdetect=d=0:pix_th=0.10 -f null -` (`d=0` reports even one black frame; the default ignores black under 2 s) | Frame 0 is a finished poster frame |
| Long end card | Length of the last unchanged picture | End card at most 1.4 seconds |
| Lip-sync off | Watch three spoken lines with sound | Native-audio model, a lip-sync pass, or b-roll over voice |
| Mixed color grades | View the contact sheet in one row | One grade over real and generated clips |
| Invented stats, UI or URLs | Can you trace each number and name? | Real names only; label scripted demos "scripted" |
| HUD chrome: corner labels, counters, timecodes | Any text sits in a corner? | Delete it |

## Review gate

Ship only when every box is true:

- [ ] You viewed a contact sheet (one frame per second) and stepped through hands and faces.
- [ ] `ffprobe` shows the expected duration, size, fps and an audio stream, and
      `ffmpeg -i in.mp4 -af volumedetect -f null -` shows a mean volume above -60 dB.
- [ ] Voice sits clearly above music. `ebur128=peak=true` shows true peak at -1 dBTP or lower.
- [ ] The cut list shows no repeated transition and no cut on rest.
- [ ] Captions are word-timed, in the brand font, inside the safe area.
- [ ] Frame 0 is a poster. `blackdetect` finds only intended black.
- [ ] No HUD chrome, no invented numbers.
- [ ] Generated footage is under a third of runtime, or the video carries an AI label.
- [ ] A person watched it once with sound.

## Provenance and honesty

- Label synthetic or altered video that a viewer could take for real (YouTube "Altered
  content", TikTok and Meta AI labels). Read the platform's own page before you quote a rule.
- Keep C2PA where present. Record model, prompt, seed and edits in the project log.
- Never show a real person's face or voice without written consent.
- Never use this skill to defeat an AI detector or remove a required label.

Sources: Tejashmakwana/motionmaxxing, rend.ai, aitoolsguidebook.com and dev.to guides on
AI video artifacts. Model names and clip limits are mid-2026; re-check them.
