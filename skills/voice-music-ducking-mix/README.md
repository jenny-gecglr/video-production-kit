# voice-music-ducking-mix

**Narration, music and effects in one command, with the loudness and the ducking measured, not assumed.**

![License: MIT](https://img.shields.io/badge/License-MIT-green) ![Claude Code skill](https://img.shields.io/badge/Claude_Code-skill-582377) ![Python](https://img.shields.io/badge/language-Python-1F3026)

## See it in ten seconds

```
$ python scripts/mix.py --voice sample/voice.wav --music sample/music_a.wav sample/music_b.wav \
      --effects sample/cue.json --tail 6 --out mix.m4a
length      40.00 s (voice 34.00 s)  OK
loudness    -16.0 LUFS (target -16, +-1)  OK
true peak   -8.8 dBTP (limit -1)  OK
ducking     -8.00 dB in speech, +0.00 dB outside (setting -8 dB, 3 stretches)  OK
music       5 piece(s); effects: 2; loudnorm mode: dynamic
RESULT: PASS
```

(The first line of the real output, the full output path, is left out. The sample audio is generated tones.)

## Why this exists

Mixing by hand in an editor gives a slightly different result for every video, and "the music sounds low enough" is not a measurement. This script applies the same levels every time and then checks the file it wrote: overall loudness, true peak, length, and how many dB the music really dropped under speech.

## How it works

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart TD
    V["Narration"]:::cBase --> S["Find the speech<br/>(silence detection)"]:::cTool
    M["Music tracks"]:::cBase --> L["Level: 18 dB under the voice"]:::cTool
    E["Effect cue"]:::cBase --> X["Level: 15 dB under the voice"]:::cTool
    S --> D["Duck the music 8 dB"]:::cTool
    L --> D
    D --> A["Add voice and effects"]:::cBase
    X --> A
    A --> N["Two-pass loudness, -16 LUFS<br/>peak limiter"]:::cTool
    N --> R["Mix and measured report"]:::cOut
    R --> G{"Does it sound right?"}:::cGate
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#582377,stroke:#A3787B,color:#E6D9CC,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#8F8E66,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

The ducking is not a compressor reacting to the signal. The speech is located first, so the music can move early:

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart LR
    A["0.2 s before speech<br/>music starts to fall"]:::cBase --> B["During speech<br/>held 8 dB lower"]:::cOut --> C["After speech<br/>back over 0.8 s"]:::cBase
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

Pauses shorter than 0.35 s count as speech, and ramps that would overlap are joined, so the music does not pump between sentences.

Music: each track gets an equal share of the running time and repeats inside it. Every repeat ends with a fade-out and there is no fade-in, so each new start is clearly a start.

## Quick start

```bash
git clone https://github.com/jenny-gecglr/video-production-tools
cd video-production-tools/skills/voice-music-ducking-mix
python examples/make_sample.py --out sample
python scripts/mix.py --voice sample/voice.wav --music sample/music_a.wav sample/music_b.wav --effects sample/cue.json --tail 6 --out sample/mix.m4a
python scripts/check_mix.py --mix sample/mix.m4a --voice sample/voice.wav --tail 6 --cue sample/cue.json
```

```
M1 PASS loudness -16 +-1 LUFS              -16.0 LUFS
M2 PASS true peak at most -1 dBTP          -8.8 dBTP
M3 PASS length is voice + 6 s              40.00 s, expected 40.00 s
M4 PASS same effect at least 15 s apart    no early repeat
M5 PASS at most 6 effects in 60 s          2 in the busiest minute
SCORE 5/5 (0 skipped)
```

The effect cue:

```json
[{"t": 8.2, "file": "bell.wav"}, {"t": 33.0, "file": "bell.wav", "db": -17}]
```

Put the mix back onto a video:

```bash
ffmpeg -i video.mp4 -i mix.m4a -map 0:v -map 1:a -c copy final.mp4
```

## Options

`scripts/mix.py`:

| Option | Default | What it does |
|---|---|---|
| `--voice` | required | narration, audio or video file |
| `--music` | none | tracks, played in the order given |
| `--effects` | none | JSON cue; `file` is relative to the cue, `db` and `name` optional |
| `--out` | required | `.wav` (24 bit) or `.m4a` (AAC 320k), 48 kHz |
| `--music-db` | -18 | music level against the narration's mean level |
| `--duck-db` | 8 | extra cut during speech; 0 turns ducking off |
| `--effect-db` | -15 | effect level against the narration |
| `--target` | -16 | integrated loudness, LUFS |
| `--tail` | 0 | music only after the voice ends (the author's closing stretch is 10.5 s) |
| `--fade`, `--end-fade` | 5, 3 | fade-out per repeat and at the very end |
| `--voice-clean` | off | cut below 80 Hz and compress gently |
| `--stems` | off | also write the music with and without ducking |
| `--report` | `<out>.report.json` | where the report goes |
| `--force` | off | replace an existing output |

`scripts/check_mix.py`: `--mix`, `--voice`, `--tail`, `--cue`, `--target`, `--tolerance` (1), `--max-peak` (-1), `--min-gap` (15), `--per-minute` (6), `--json`. The effect spacing limits are starting values; tune them by ear.

Exit codes for both: `0` passed, `1` off target (or ffmpeg failed), `2` bad input.

## Use it as a Claude Code skill

```bash
# skip the clone if you already have it
git clone https://github.com/jenny-gecglr/video-production-tools
mkdir -p ~/.claude/skills
cp -r video-production-tools/skills/voice-music-ducking-mix ~/.claude/skills/
```

Then ask: *"mix my narration with these two tracks"*. See [SKILL.md](SKILL.md).

## What makes it different

- **The ducking depth is a number you set and a number you get back.** The report compares the music bed with and without ducking.
- **It moves before the voice does**, because the speech is found first.
- **Long narrations work.** ffmpeg 9.1 rejected a volume expression made of 99 or more terms added in a row. The terms here are grouped in pairs; 300 speech stretches are part of the self test.
- **Skipped checks say SKIP.** Nothing passes because its input was missing.
- **Standard library and ffmpeg only.**

## Lessons built in

- AAC is encoded with `-aac_pns 0 -aac_tns 0`: the author saw those two features produce clicks at full scale on some signals.
- Loudness normalisation aims at -2 dBTP so that the AAC encoder has room before the -1 dBTP limit.
- Placing every music repeat as its own delayed stream became far too slow on a long file. The repeats are now joined end to end: a 20 minute test with 300 speech stretches and 117 music pieces took about 2 minutes on the test machine.

## How it compares

| | A video editor or DAW | ffmpeg `sidechaincompress` | voice-music-ducking-mix |
|---|---|---|---|
| Hand-drawn automation, EQ, many tracks | best | no | no |
| Music falls before the first word | by hand | no, it reacts | yes |
| Fixed, known cut in dB | by hand | depends on the signal | yes |
| Measured report and pass or fail | meters, by eye | no | yes |
| Works on live audio | some | yes | no |

For a film mix, use a DAW. This is for spoken videos and podcasts that need the same result every time.

## Requirements

| Tool | Needed for | How to get it |
|---|---|---|
| Python 3 (developed and run with 3.12) | both scripts | python.org |
| ffmpeg and ffprobe (run with 9.1; long narrations need 7 or newer) | everything | ffmpeg.org |

## Test it yourself

```bash
python scripts/selftest.py
```

```
SELFTEST OK 14/14
```

## FAQ

**What does "loudnorm mode: dynamic" mean?** ffmpeg could not reach the target with one fixed gain (usually because of peaks or a wide loudness range), so it adjusted the level over time. Listen for level changes, or try a lower `--target`.

**The music is too quiet or too loud.** Change `--music-db`. It is measured against the average level of the whole narration file, pauses included.

**Where do I get music?** Anywhere you have the right to use it. No music is included.

**Can I give narration in several files?** Join them first, for example with ffmpeg's `concat`.

## Limitations

- Run on Windows 11 with ffmpeg 9.1 and Python 3.12.
- Tested with generated tones and one computer-generated voice.
- The ducking figure is measured on the music bed **before** the final loudness step. In dynamic mode that step can change the balance slightly.
- Speech is found by level. A noisy recording can be read as speech throughout.
- Effects are not ducked and are not leveled by their peak, only by their mean.
- Output is stereo at 48 kHz.

## License

MIT. See [LICENSE](LICENSE).
