---
name: voice-music-ducking-mix
description: Mix a narration with per-chapter background music and optional sound effects, ducking the music from the narration's word timings and leaving the voice unprocessed.
---

# Voice and music ducking mix

## Setup check (first run)

Run these once. If something is missing, tell the user what to install and stop.

| Tool | Check | Needed for |
|---|---|---|
| Python 3.8 or newer | `python --version` | The scripts |
| ffmpeg 4.4 or newer | `ffmpeg -version` | Decoding, mixing, loudness measurement |
| ffprobe | `ffprobe -version` | Reading durations and channels |

Then run `python scripts/selftest.py`. The last line must start with `SELFTEST OK`.

## Inputs

- Narration audio file.
- Word timings as JSON, on the clock of the narration file: `[{"word": "Hello", "start": 0.0, "end": 0.4}]` (seconds), optionally wrapped as `{"words": [...]}`; other key names are refused.
- Plan file, one line per section: `start_seconds | music_file`. Lines starting with `#` are comments. Times use the narration clock. The first track also covers the lead-in. File paths are relative to the plan file.
- Optional effects JSON: `[{"at": 4.2, "file": "chime.wav", "db": -6}]`. File paths are relative to the effects file.

## Steps

1. **Gate 1, music rights.** List every music and effect file and ask the user to confirm they have the right to use each one in this project. Do not mix until they say yes.
2. Check that the word timings belong to this narration file. If there are none, ask for them; do not invent times.
3. Write the plan file with the user: which track starts at which second.
4. Run the mix with a new output name:

   ```
   python scripts/mix.py --narration voice.wav --words words.json --plan plan.txt --effect-cues effects.json --output mix_v1.wav
   ```

5. Show the whole report, including every warning. Exit code 0 means written, 1 means written with warnings, 2 means nothing was written.
6. **Gate 2, listening.** Ask the user to listen to the whole file. Do not deliver, upload or attach it to a video before they approve it.
7. If they want changes, adjust `--under-db`, `--pause-db`, `--pause`, `--ramp` or the plan, and write `mix_v2.wav`.

## Music and effects from Google Flow Studio (Flow Music)

Music and sound effects are made in Google Flow Studio (Flow Music) from a written prompt, then mixed here.

1. **Write the prompts** with `examples/flow-music-prompts.md`: one music prompt per section of the video, and one short prompt per effect (one sound, no music, a length in seconds).
2. **The user generates** each one in Flow Music, listens, and downloads the file. The result cannot be judged by numbers, so the user picks by ear.
3. **Approval gate: rights.** The user reads Flow's current terms and confirms the files may be used in this publication.
4. **Name and place:** `music-1.mp3`, `music-2.mp3` in play order, effects as `bell.wav` and so on, with an effect cue file listing where each one goes.
5. Go on with step 3 of the steps above (Mix).

## Never do

- Never mix before the user confirms the music rights.
- Never deliver a mix the user has not listened to.
- Never add EQ, compression or noise filtering to the voice.
- Never use the `loudnorm` filter on the result.
- Never overwrite an existing output or a source file.
- Never report a loudness, peak or level number that the script did not print.
