---
name: deslop-audio
description: "Make AI voiceover, narration and podcast audio sound like a person read it. A script-for-the-ear checklist and a review gate with transcript diff, silence and loudness checks: metronome pacing, missing breaths, flat pitch, cheerful-host intonation, fixed gaps, mispronounced names and numbers, read-aloud tags, dry studio-less sound, music that fights the voice. Use before you ship any TTS or cloned-voice audio. Part of the deslop family."
---

# deslop-audio

Most TTS slop starts in the script. A script written for the eye sounds robotic in
any engine. Fix the words first, then the settings, then the mix.

Siblings: `deslop` (router), `deslop-writing` (the script), `deslop-video` (the picture).
Tools: `mcp__viberadio__narrate`, `mcp__openrouter__generate-speech`, and
`mcp__openrouter__transcribe-audio` for the transcript diff.

## Before you generate

1. Audition voices on a real paragraph. Pick the voice for the register first; it matters most.
2. Write for the ear: contractions, short lines, one idea per line, no parentheses or lists.
3. Read it aloud once. Mark where you breathe.
4. Spell numbers, dates, currency, names and acronyms the way they sound.
5. Use at most one or two delivery tags per beat. Never stack tags that conflict.
6. Set stability per engine. Too high sounds flat; too low invents words.
7. Plan room tone and music ducking before you mix.

## Tells, checks and fixes

| Tell | Check | Fix |
|---|---|---|
| Metronome pacing | `ffmpeg -i vo.wav -af silencedetect=noise=-35dB:d=0.1 -f null -`; words per second per sentence | Vary sentence length and punctuation |
| No breaths, or breaths in odd places | Do pauses fall where a person breathes? | Breath lines in the script; short breath samples if the engine has none |
| Flat pitch, no emphasis | Does stress land on the key word? | Lower stability; put the key word at the end of the sentence |
| Cheerful-host tone on every line | Does a sad line sound like a game show? | Choose the voice for the register; a short delivery note per line |
| Identical gaps between sentences | Gap histogram from `silencedetect` | 200 to 500 ms micro-pauses; longer at paragraph breaks |
| Dead pauses at stitched joins | `silencedetect` with `d=1.0` | Trim; regenerate with context |
| Mispronounced names, acronyms, numbers | Transcribe the output and diff it against the script | Phonetic spelling, IPA where supported, numbers as words |
| Tags or markup read aloud | Transcript diff | Use a model that acts on tags and does not speak them; strip stray markup |
| Extra words or laughs | Transcript diff | Raise stability a little; clarify the line |
| Dry, studio-less silence | Noise floor in gaps far below -80 dBFS | Room tone at about -50 to -60 dB under the voice |
| Loudness off or clipping | `ffmpeg -i vo.wav -af ebur128=peak=true -f null -` (without `peak=true` it does not report true peak) | Normalize; true peak at -1 dBTP or lower |
| Music fights the voice | Compare stem levels | Duck music 12 to 18 dB; choose a bed with room for speech |
| Watery, over-denoised voice | Listen on headphones for warble | Less denoise; no double processing |
| Same voice and hook in every video | Compare the last five scripts | Vary the hook; one brand voice, chosen on purpose |

## Review gate

Ship only when every box is true:

- [ ] The transcript diff against the script is clean.
- [ ] The silence histogram varies, and no join has a dead pause.
- [ ] Loudness sits near your target (about -16 LUFS for podcasts, -14 for online video) with no clipping.
- [ ] You listened to the whole read once at 1x, on headphones.
- [ ] A second listener heard a voice, not a robot, or the synthetic voice is disclosed.

## Honesty

- Never clone or imitate a real person's voice without written consent.
- Disclose synthetic voice where the platform or the context requires it.
- Never use this skill to defeat an AI detector.

Sources: ElevenLabs, echovox.in, silentcut.studio and picassoia guides on natural TTS.
The loudness targets and pitch checks are working defaults, not standards; adjust per platform.
