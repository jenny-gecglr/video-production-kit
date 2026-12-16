---
name: voice-music-ducking-mix
description: Use when narration has to be mixed with background music and sound effects, ducked under speech, normalised to -16 LUFS and measured before delivery.
---

# voice-music-ducking-mix

One command from narration, music and effects to a measured mix.

## Setup check (first run)

| Tool | Check command | If missing |
|---|---|---|
| Python 3 | `python --version` | Install Python 3 from python.org |
| ffmpeg and ffprobe | `ffmpeg -version` and `ffprobe -version` | Install ffmpeg (long files need version 7 or newer) |
| The scripts work here | `python ~/.claude/skills/voice-music-ducking-mix/scripts/selftest.py` ends with `SELFTEST OK` | Stop and show the failing lines |

## Steps

1. **Collect the files:** the narration, the music tracks in the order they should play, and an effect cue if there are effects. Ask where the music comes from.
2. **Approval gate: rights.** The user confirms they may use each track and effect in this publication. Do not fetch music yourself.
3. **Mix.**
   ```bash
   python ~/.claude/skills/voice-music-ducking-mix/scripts/mix.py --voice voice.wav --music one.mp3 two.mp3 --effects cue.json --out mix.m4a
   ```
4. **Read the report** to the user: loudness, true peak, ducking depth, warnings, and the loudnorm mode.
5. **Approval gate: ears.** Numbers cannot say whether the music fits. The user listens to the start, one quiet passage and the end, then sets `--music-db` and `--duck-db`.
6. **Check the delivered file** (after it has been put into the video):
   ```bash
   python ~/.claude/skills/voice-music-ducking-mix/scripts/check_mix.py --mix final.mp4 --voice voice.wav --tail 0 --cue cue.json
   ```

## Never do

- Never report a pass for a rule that printed SKIP.
- Never widen a tolerance to turn a FAIL into a PASS without the user's say.
- Never overwrite an earlier mix or the source files.
- Never add licensed music or effects to a repository or share them.
