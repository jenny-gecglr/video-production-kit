# voice-music-ducking-mix

**Music that steps back when the narrator speaks and comes up in the pauses, planned from the word timings, with the voice left alone.**

![License: MIT](https://img.shields.io/badge/License-MIT-green) ![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-8A2BE2) ![Language: Python](https://img.shields.io/badge/language-Python-blue)

## See it in ten seconds

The demo builds its own files. Tones stand in for the voice, two music tracks and a chime.

```
python examples/make_sample.py examples/sample
python scripts/mix.py --narration examples/sample/voice.wav --words examples/sample/words.json --plan examples/sample/plan.txt --effect-cues examples/sample/effects.json --output examples/sample/mix.wav
```

```
written:      mix.wav (12.40 s)
loudness:     -14.0 LUFS (target -14.0)
true peak:    -10.2 dB
applied:      one constant gain of -2.70 dB on the whole mix
music:        12.0 dB quieter under speech than in pauses (measured)
speech:       3 block(s); music rises in gaps of 1.50 s or more
voice offset: 0.50 s
warnings:     none
```

## Why this exists

A sidechain compressor reacts to the level of the voice. It can let the music swell in every short breath, and its behaviour depends on threshold, attack and release settings. If you already have word timings from your transcript or text-to-speech tool, you know exactly where the speech is. This skill draws the music volume curve from those times, so a half-second breath stays quiet and a real pause lets the music in.

## How it works

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart TD
    W["Word timings"]:::cBase --> C["Volume envelope in Python"]:::cTool
    P["Plan: start and track"]:::cBase --> B["Music bed with crossfades"]:::cTool
    G1{"Rights to the music confirmed?"}:::cGate --> P
    C --> D["Ducked bed"]:::cTool
    B --> D
    V["Narration"]:::cBase --> M["Sum with voice and effects"]:::cTool
    E["Effects list"]:::cBase --> M
    D --> M
    M --> L["Measure once, apply one gain"]:::cTool
    L --> R["New file and report"]:::cOut
    R --> G2{"User listens and approves"}:::cGate
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#582377,stroke:#A3787B,color:#E6D9CC,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#8F8E66,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

- **Music level.** `--under-db` while words are spoken, `--pause-db` in the lead-in, in gaps of at least `--pause` seconds and after the last word. Ramps are raised cosine curves that finish before the next word starts.
- **Lead-in.** The music plays alone for at least 0.5 s before the first word. The voice is delayed if its file starts sooner.
- **Voice.** No EQ, compressor or noise filter. It is converted to 48 kHz stereo (mono is copied to both sides) and receives the same constant gain as everything else.
- **Loudness.** The finished mix is measured with ffmpeg `ebur128`, then one gain moves it towards `--loudness`. If that would push the true peak above -1 dB, the gain is reduced and the report says so. `loudnorm` is not used.
- **The measured difference.** The script reads the music bed back before and after the volume curve and compares the two under speech and in pauses.

## Quick start

```
git clone https://github.com/jenny-gecglr/video-production-kit
cd video-production-kit/skills/voice-music-ducking-mix
python scripts/selftest.py
python examples/make_sample.py examples/sample
python scripts/mix.py --narration examples/sample/voice.wav --words examples/sample/words.json --plan examples/sample/plan.txt --effect-cues examples/sample/effects.json --output examples/sample/mix.wav
```

The plan file looks like this:

```
# start_seconds | music_file
0 | chapter1.wav
8.2 | chapter2.wav
```

Word timings are `[{"word": "Hello", "start": 0.0, "end": 0.4}]` (seconds), optionally wrapped as `{"words": [...]}`; other key names are refused with a message. Effects are `[{"at": 4.2, "file": "chime.wav", "db": -6}]`. All times use the clock of the narration file.

## Options

| Option | Meaning | Default |
|---|---|---|
| `--narration FILE` | Narration | required |
| `--words FILE` | JSON word timings | required |
| `--plan FILE` | `start_seconds \| music_file` per section | required |
| `--effect-cues FILE` | JSON list of sound effects | none |
| `--output FILE` | New `.wav` or `.flac` file | required |
| `--pause` | Gap that lets the music rise, seconds | 1.5 |
| `--loudness` | Loudness target, LUFS | -14 |
| `--under-db` | Music gain under speech, dB | -22 |
| `--pause-db` | Music gain in pauses, dB | -10 |
| `--ramp` | Ramp length, seconds | 0.35 |
| `--crossfade` | Crossfade between tracks, seconds | 1.0 |
| `--music-intro` | Music alone before the first word, seconds | 0.5 |
| `--tail` | Least time kept after the last word, seconds | 1.5 |

Exit codes: 0 written, 1 written with warnings, 2 error and nothing written.

## Use it as a Claude Code skill

```
# skip the clone if you already have it
git clone https://github.com/jenny-gecglr/video-production-kit
mkdir -p ~/.claude/skills
cp -r video-production-kit/skills/voice-music-ducking-mix ~/.claude/skills/
```

Then ask Claude Code to mix your narration with music. `SKILL.md` makes it ask you to confirm the music rights before mixing and to listen before anything is delivered.

## What makes it different

- The ducking follows word times, not signal level.
- Each section of the plan has its own track, with a short crossfade at the change.
- The voice gets no processing beyond format conversion and one gain shared with the whole mix.
- The report states a level difference read from the rendered audio, not just the setting you typed.
- It refuses to write over an existing file.
- Python standard library plus ffmpeg.

## Music and effects from Google Flow Studio (Flow Music)

Music and sound effects are made in Google Flow Studio (Flow Music) from a written prompt, then mixed here.

1. **Write the prompts** with `examples/flow-music-prompts.md`: one music prompt per section of the video, and one short prompt per effect (one sound, no music, a length in seconds).
2. **The user generates** each one in Flow Music, listens, and downloads the file. The result cannot be judged by numbers, so the user picks by ear.
3. **Approval gate: rights.** The user reads Flow's current terms and confirms the files may be used in this publication.
4. **Name and place:** `music-1.mp3`, `music-2.mp3` in play order, effects as `bell.wav` and so on, with an effect cue file listing where each one goes.
5. Go on with step 3 of the steps above (Mix).

## How it compares

| Alternative | Where it is stronger | What this adds |
|---|---|---|
| ffmpeg `sidechaincompress` | Needs no word timings, one filter line | Short breaths do not lift the music, and the curve is known in advance |
| Drawing volume automation in an audio editor | Full control by ear, any shape anywhere | Repeatable from a transcript, no hand work when the narration changes |
| Auto-ducking in a video editor | Visual timeline and instant preview | Runs from the command line with a written report |

## Requirements

| Tool | Needed for | How to get it |
|---|---|---|
| Python 3.8 or newer | The scripts | python.org |
| ffmpeg 4.4 or newer, with ffprobe | Audio work | ffmpeg.org |
| Claude Code | Only the skill use | Anthropic |

## Test it yourself

```
python scripts/selftest.py
```

It builds synthetic tones, mixes them and checks the levels in the result. It ends with `SELFTEST OK 18/18`.

## FAQ

**Where do word timings come from?**
From a speech-to-text tool with word timestamps, or from a text-to-speech service that returns them.

**Why is the peak far below -1 dB?**
-1 dB is a ceiling. The gain aims at the loudness target first and only backs off if the ceiling is in the way.

**Why did I not reach the target?**
The voice has peaks that would cross the ceiling. The mix is not compressed or limited, so the gain stops there.

**What if a track is shorter than its section?**
It loops and the report warns you. The loop point is not smoothed.

## Limitations

- `--under-db` and `--pause-db` are gains on each music file as delivered, so a loud master and a quiet one end up at different levels.
- Wrong word timings give wrong ducking. The script only warns when they run past the end of the narration.
- Output is 48 kHz stereo, `.wav` or `.flac`.
- It does not choose music or check licences.

## License

MIT. See [LICENSE](LICENSE).
