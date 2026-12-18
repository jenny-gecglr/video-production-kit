# render-disk-safety

**Intermediate render files are deleted only after the final video has been decoded and checked, and you have said it is delivered.**

*Python CLI and Claude Code skill*

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg) ![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-8A2BE2.svg) ![Language: Python](https://img.shields.io/badge/language-Python-blue.svg)

## See it in ten seconds

A run on a 60 second sample render with three part files (paths shortened):

```
$ render_disk.py gate --path render --min-gb 40
space ok: 64.2 GB free at ...\render (limit 40 GB)

$ render_disk.py clean --work render --final done/final.mp4 --concat-list render/list.txt --width 1920 --pattern parts/*.mp4 --keep clips
final verified: final.mp4, 60.0 s (expected 60.0), 1920 px wide, fully decoded
       37.2 MB  parts/part1.mp4
       46.4 MB  parts/part2.mp4
       27.8 MB  parts/part3.mp4
DRY RUN: 3 files, 0.11 GB would be deleted. Nothing was touched.

$ render_disk.py clean ... --apply
REFUSED (nothing was deleted): --apply also needs --published. Ask whether the video has been uploaded or delivered; a finished render alone is not a reason to delete.

$ render_disk.py publish notes.md shared
add: notes_13122026.md
remove: notes_01012026.md
remove: notes_05032026.md
DRY RUN: nothing was written or removed (2 older copies found).
```

## Why this exists

Video renders leave large intermediate files behind, and a render that runs out of space fails late. The usual fix is a cleanup line at the end of the render script. That line runs even when the final file is cut off, silent or missing a part, and then the only way back is to render everything again.

This tool separates the three decisions: is there room to start, is the final video really complete, and may the parts go now. It also covers a related habit: keeping only the newest dated copy of a working file in a shared folder, without removing the old one before the new one is in place.

## How it works

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart TD
    A["gate: enough free space?"]:::cTool --> B["render"]:::cBase
    B --> C{"video uploaded or delivered?"}:::cGate
    C -- no --> K["keep everything"]:::cOut
    C -- yes --> D["clean: verify streams, width, length, full decode"]:::cTool
    D -- any check fails --> K
    D --> E["list the matching files"]:::cTool
    E --> F{"delete this list?"}:::cGate
    F -- no --> K
    F -- yes --> G["--apply --published"]:::cTool
    G --> H["parts removed, final kept"]:::cOut
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#582377,stroke:#A3787B,color:#E6D9CC,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#8F8E66,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart LR
    A["working file"]:::cBase --> B["copy to a temporary name"]:::cTool
    B --> C{"identical to the source?"}:::cBase
    C -- no --> D["stop, old copies stay"]:::cOut
    C -- yes --> E["rename to name_DDMMYYYY"]:::cTool
    E --> F["remove older dated copies"]:::cTool
    F --> G["one current copy"]:::cOut
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#582377,stroke:#A3787B,color:#E6D9CC,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#8F8E66,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

## Quick start

```
git clone https://github.com/jenny-gecglr/video-production-kit
cd video-production-kit/skills/render-disk-safety
python scripts/selftest.py
python scripts/render_disk.py gate --path . --min-gb 40
```

For your own render, with `render` as the work folder and the finished video outside it:

```
python scripts/render_disk.py clean --work render --final done/final.mp4 --concat-list render/list.txt --pattern "parts/*.mp4" --keep clips
```

Read the list. When the video is delivered and the list is right, add `--apply --published`.

## Options

| Command and option | What it does |
|---|---|
| `gate --path DIR` | the folder the render writes to; its drive is checked (default: current folder) |
| `gate --min-gb N` | free space needed, default 40 |
| `clean --work DIR` | render work folder; only files inside it can be deleted |
| `clean --final FILE` | finished video, must be outside the work folder |
| `clean --pattern GLOB` | what to delete, relative to the work folder; repeatable, no default |
| `clean --keep NAME` | folder or file name pattern that is never deleted; repeatable |
| `clean --concat-list FILE` | ffmpeg concat list; the parts must add up to the final length |
| `clean --duration SEC` | expected length, when there is no concat list |
| `clean --tolerance SEC` | allowed difference, default 2 |
| `clean --width N` | expected picture width |
| `clean --no-audio` | the video is meant to be silent |
| `clean --quick` | read packets only instead of decoding every frame; faster, finds less damage |
| `clean --apply --published` | really delete |
| `publish SRC DEST` | list what would be added and removed |
| `publish --also-prefix P` | also remove dated files starting with `P`, for a renamed version (4 characters or more) |
| `publish --apply` | really copy and remove |

Exit codes: `0` done, `1` an operation failed, `2` refused or bad input, `3` not enough space.

In a script, stop on the gate: `python scripts/render_disk.py gate --min-gb 40 && ./render.sh`.

## Use it as a Claude Code skill

```bash
git clone https://github.com/jenny-gecglr/video-production-kit
mkdir -p ~/.claude/skills
cp -r video-production-kit/skills/render-disk-safety ~/.claude/skills/
```

Then ask for something like "check the disk before rendering" or "clean up the render files". [SKILL.md](SKILL.md) makes the agent show the list and ask before it deletes.

## What makes it different

- Deleting is never the default, and one flag is not enough.
- The final video is decoded from start to end before anything is removed.
- There is no default delete pattern.
- Links that lead out of the work folder are not followed.
- `publish` removes old copies only after the new one is written and compared byte for byte.
- Eight digits count as a date only if they are a real date, so `order_99999999.txt` is left alone.

## How it compares

| Alternative | Where it is stronger |
|---|---|
| `rm` or a cleanup line in the render script | shorter, no dependencies |
| Disk cleanup programs | find large files anywhere on the computer |
| Version history of a cloud drive, or git | keep old versions recoverable; `publish` removes them from the folder |
| This tool | ties deletion to proof that the output is complete and to a confirmation |

## Requirements

| Tool | Needed for | How to get it |
|---|---|---|
| Python 3 | everything | python.org (tested with 3.12 and 3.14) |
| ffmpeg and ffprobe | `clean` | ffmpeg.org, or `winget install Gyan.FFmpeg`, `brew install ffmpeg`, `apt install ffmpeg` |

`gate` and `publish` need Python only.

## Test it yourself

```
python scripts/selftest.py
```

It builds small videos and folders in a temporary directory and tries to break each rule: no confirmation, truncated or damaged final, no audio, wrong length or width, patterns that leave the folder, the home folder, a linked folder, a copy that fails. After each refusal it checks that the files are still there. The last line is `SELFTEST OK 30/30`.

## FAQ

**Are deleted files recoverable?** Do not count on it. `clean` and `publish` delete directly; they do not use the recycle bin.

**What does `--published` check?** Nothing. It is your statement that the video is uploaded or delivered. The tool cannot know that.

**Can the render script call `clean` by itself?** Do not do that. The point is that a person decides after the render.

## Limitations

- Tested on Windows 11 with ffmpeg 9.1. The linked folder case was run with a Windows junction or symlink.
- The checks prove that the final file decodes, has the expected streams and length. They cannot see that the picture is wrong, such as a black or frozen section.
- With `--duration`, the parts are not compared with the final video.
- `publish` works on folders. How a cloud sync program treats the removed files (its own trash, sharing links on the old file) depends on that program.
- A new copy is a new file: share links that point at an older copy do not follow it.
- Do not run it while a render is still writing into the work folder.

## License

MIT. See [LICENSE](LICENSE).
