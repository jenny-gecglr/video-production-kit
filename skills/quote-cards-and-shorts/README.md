# quote-cards-and-shorts

**Quote cards and short vertical videos from your own pictures, without using a picture twice or writing over a file.**

*Python CLI and Claude Code skill*

`pick_images.py` finds pictures in your library that no earlier job folder has used, `quote_card.py` writes your lines on one of them, and `make_reel.py` builds a vertical video from a storyboard file and measures the result with ffprobe.

```text
$ python scripts/pick_images.py sample/library --used sample/jobs --need 3 --copy-to sample/jobs/day1
library: 4 | used: 0 | UNUSED: 4
copied sample/jobs/day1/dawn_203001011200.jpg
copied sample/jobs/day1/dusk_203001031200.jpg
copied sample/jobs/day1/night_203001041200.jpg

$ python scripts/pick_images.py sample/library --used sample/jobs --need 3
library: 4 | used: 3 | UNUSED: 1
NOT ENOUGH: 3 needed, 1 unused. Stop and add new images; do not reuse one.

$ python scripts/make_reel.py sample/storyboard.json --out sample/reel.mp4
storyboard OK: 4 scene(s), 12 s
video: sample/reel.mp4
h264 High, yuv420p, 1080x1920, 12.00 s, audio none, 0.6 MB
VERIFY OK
```

**Needs:** Python 3.8+ and Pillow. FFmpeg and ffprobe, with libx264, only for the video.

![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-blueviolet)
![Python: Pillow and FFmpeg](https://img.shields.io/badge/python-Pillow%20and%20FFmpeg-informational)

## Try it, no pictures needed

`make_sample.py` makes a sample library of four generated pictures and a storyboard. The next line copies three unused ones into a job folder:

```bash
git clone https://github.com/jenny-gecglr/video-production-kit
cd video-production-kit/skills/quote-cards-and-shorts
python -m pip install Pillow
python examples/make_sample.py sample
python scripts/pick_images.py sample/library --used sample/jobs --need 3 --copy-to sample/jobs/day1
```

```
sample written to sample
library: 4 | used: 0 | UNUSED: 4
copied sample/jobs/day1/dawn_203001011200.jpg
copied sample/jobs/day1/dusk_203001031200.jpg
copied sample/jobs/day1/night_203001041200.jpg
```

### A card, a contact sheet and a video

```bash
python scripts/quote_card.py sample/library/night_203001041200.jpg sample/card.jpg "You do not have to hurry." "Start where you are." --footer "your name"
python scripts/make_reel.py sample/storyboard.json --sheet sample/sheet.jpg
python scripts/make_reel.py sample/storyboard.json --out sample/reel.mp4
```

```
sample/card.jpg (1080x1350)
storyboard OK: 4 scene(s), 12 s
sheet: sample/sheet.jpg
storyboard OK: 4 scene(s), 12 s
video: sample/reel.mp4
h264 High, yuv420p, 1080x1920, 12.00 s, audio none, 0.6 MB
VERIFY OK
```

The last command needs FFmpeg. To add sound, put `"voice": "voice.mp3"` or `"music": "music.mp3"` in the storyboard. Voice plays at its own level, with no level change. Music is mixed under it at a fixed gain set with `--music-gain` (dB, default -18) and fades in and out; it is looped or cut to the video length.

## Use it as a Claude Code skill

```bash
# skip the clone if you already have it
git clone https://github.com/jenny-gecglr/video-production-kit
mkdir -p ~/.claude/skills
cp -r video-production-kit/skills/quote-cards-and-shorts ~/.claude/skills/
```

Then ask, for example, "make a quote card from my library". [SKILL.md](SKILL.md) makes the assistant stop for your approval of the text, the storyboard and the finished file, and it never posts anything on its own.

## Why this exists

A page that posts every day runs into small, dull mistakes. A picture from two weeks ago shows up again. A new card silently replaces yesterday's. A line of text runs off the edge. The video looks fine on your screen and is refused, or too large, at upload. These tools turn each of those into a check with a clear message.

## How it works

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart LR
    L["Image library"]:::cBase --> P["pick_images.py"]:::cTool
    P -->|"enough unused"| T{"You approve<br/>the text"}:::cGate
    P -->|"not enough"| S["Stop: add pictures"]:::cOut
    T --> C["quote_card.py"]:::cTool --> CARD["card.jpg"]:::cOut
    T --> SH["make_reel.py --sheet"]:::cTool --> OK{"You approve<br/>the storyboard"}:::cGate
    OK --> V["make_reel.py --out"]:::cTool --> R["reel.mp4, measured"]:::cOut
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#582377,stroke:#A3787B,color:#E6D9CC,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#8F8E66,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

How one picture is recognised as already used:

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart TD
    A["Picture in the library"]:::cBase --> N["Same file name in a used folder?"]:::cBase
    N -->|no| B["Same bytes, any name?"]:::cBase
    B -->|no| I["Same id in the name?<br/>(only with --id-regex)"]:::cBase
    I -->|no| U["Unused"]:::cOut
    N -->|yes| X["Used"]:::cOut
    B -->|yes| X
    I -->|yes| X
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

There is no database. The copies in your job folders are the record.

## Options

| Tool | Option | Default | Meaning |
|---|---|---|---|
| `pick_images.py` | `--used DIR` | required | Folder holding used copies; repeatable |
| | `--need N` | 0 | Exit 3 when fewer than N are unused |
| | `--copy-to DIR` | off | Copy N images into a job folder |
| | `--id-regex R` | off | Id inside names, such as `_(\d{12,14})\.` |
| | `--name-regex R` | off | Only consider matching library files |
| | `--list` | first 15 | Print all unused images |
| `quote_card.py` | `--size` | `1080x1350` | Card size |
| | `--accent` | `#E8B45A` | Glow, rails, footer |
| | `--footer` | empty | Signature line |
| | `--font`, `--font-size` | Georgia or DejaVu Serif, 72 | Lettering |
| | `--focus-y` | 0 | Which part of a tall photo stays |
| `make_reel.py` | `--sheet FILE` | off | Contact sheet, no FFmpeg needed |
| | `--out FILE` | off | Build the video |
| | `--size` | `1080x1920` | Frame |
| | `--zoom` | 0.06 | Slow zoom on still pictures |
| | `--max-seconds` | 90 | Refuse longer storyboards |
| | `--music-gain` | -18 | Music level in dB under a voice (or alone); the voice is never changed |
| | `--max-mb` | 10 | Fail verification above this size, 0 for none |

Exit codes: 0 ok, 1 the video failed verification, 2 bad input, 3 not enough unused images.

## What makes it different

- **Nothing is replaced.** Every output is opened in exclusive mode; a second run makes `_v2`.
- **Running out is a stop, not a repeat.** The picker exits with code 3 and copies nothing.
- **Lines are never silently shrunk or wrapped.** A long line is an error that names the line, so you decide where it breaks.
- **The whole storyboard is checked before rendering**, including misspelled keys.
- **The result is measured** with ffprobe: codec, profile, pixel format, frame size, duration and file size.
- **Wide pictures are not cut** when you ask for `"fit": "blur"`.

## How it compares

| | This skill | Visual editors (Canva, CapCut and similar) | Video libraries (Remotion, MoviePy) | FFmpeg by hand |
|---|---|---|---|---|
| Design freedom and templates | One card layout, one text style | Far more | Anything you program | Anything you can write |
| Motion and effects | Slow zoom and fades | Far more | Far more | Far more |
| Repeatable from a text file | Yes | Limited | Yes | Yes |
| Tracks which pictures were used | Yes | Not that we know of | No | No |
| Never overwrites | Yes | Depends | Your code decides | Your flags decide |

If you want attractive templates or animated captions, use an editor. This skill is for a plain, repeatable daily format.

## Requirements

| Tool | Needed for | How to get it |
|---|---|---|
| Python 3.8+ | Everything | [python.org](https://www.python.org/downloads/) |
| Pillow | Everything | `python -m pip install Pillow` |
| FFmpeg and ffprobe, with libx264 | Video assembly and verification | [ffmpeg.org](https://ffmpeg.org/download.html) |
| A serif `.ttf` font | Text | Georgia or DejaVu Serif is found automatically; otherwise `--font` |

## Test it yourself

```bash
python scripts/selftest.py
```

It makes its own pictures, sound and storyboards, breaks each rule on purpose and ends with `SELFTEST OK 59/59`. Without FFmpeg the five video cases are skipped and it says so.

## FAQ

**Does it post to any platform?**
No. It only writes files.

**Can the text be in another language?**
Yes, if the font has the characters.

**Why not wrap long lines automatically?**
Where a short line breaks changes how it reads, so that stays your decision.

**Why is there a size limit of 10 MB?**
The author once hit a 10 MB upload limit on a social platform. Limits differ and change; set `--max-mb` for yours. The encoder is capped at about 2.8 Mbit/s.

## Limitations

- "Used" is judged by name, bytes or id. A resized or re-saved copy with a new name and no matching id looks new. There is no visual similarity check.
- The generic version in this repository was run on Windows 11 with Python 3.12, Pillow 13 and FFmpeg 9.1, on generated test pictures.
- Platform safe areas (buttons and captions covering the picture) are not checked. Move text with `text_y`.
- A video clip shows as a grey box on the contact sheet.
- A clip shorter than its scene loops.
- No word-by-word captions, no crossfades, no subtitle timing from a voiceover.
- Sound levels are not analysed or normalised: the voice keeps its own level and the music gain is one fixed number, so check the mix by ear.

## License

MIT. See [LICENSE](LICENSE).
