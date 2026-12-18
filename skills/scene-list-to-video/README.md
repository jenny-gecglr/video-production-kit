# scene-list-to-video

**Describe your video as a list of scenes in JSON, and after an edit only the scenes you touched are rendered again.**

*Python CLI and Claude Code skill*

You write one JSON file with the scenes: pictures, moving layers, text and transitions. The tool renders one clip per scene with ffmpeg, keeps each clip under a fingerprint of everything that goes into it, and joins them into one video.

![Four frames of the demo video](examples/demo_frames.png)

**Needs:** Python 3 (standard library only), ffmpeg and ffprobe.

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg) ![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-8A2BE2.svg) ![Language: Python](https://img.shields.io/badge/language-Python-blue.svg)

## Try it, no pictures needed

The first script paints its own pictures and writes a movie file, the second renders a preview from it:

```bash
git clone https://github.com/jenny-gecglr/video-production-kit
cd video-production-kit/skills/scene-list-to-video
python scripts/make_demo.py demo
python scripts/scene_compiler.py demo/demo.json --out build
```

```
wrote demo\demo.json
preview 854x480 at 30 fps, 3 scenes, 12.00 s
  s1: rendered in 3.2 s, then fade 0.40 s
  s2: rendered in 4.1 s, then paper_wipe 0.90 s
  s3: rendered in 4.6 s
rendered 3 of 3 scenes; wrote ...\build\preview.mp4
```

### Change one scene, render again

After the first run, one caption in scene `s2` was changed and the same command was run again:

```
preview 854x480 at 30 fps, 3 scenes, 12.00 s
  s1: cached, then fade 0.40 s
  s2: rendered in 2.9 s, then paper_wipe 0.90 s
  s3: cached
rendered 1 of 3 scenes; wrote ...\build\preview.mp4
```

### Final render

A final render needs two flags:

```bash
python scripts/scene_compiler.py demo/demo.json --out build --final --approve-final
```

The results are `build/preview.mp4` and `build/final.mp4`. The 12 second result of the final render is in [examples/demo.mp4](examples/demo.mp4); the frames at the top are from it.

## Use it as a Claude Code skill

```bash
git clone https://github.com/jenny-gecglr/video-production-kit
mkdir -p ~/.claude/skills
cp -r video-production-kit/skills/scene-list-to-video ~/.claude/skills/
```

Then ask for something like "make a slideshow video from these pictures with a chapter preview first". [SKILL.md](SKILL.md) tells the agent to show previews and to ask before a final render.

## Why this exists

A long video made from pictures is edited many times: a caption is wrong, one character moves too fast, a scene needs another second. A single big ffmpeg command renders everything again for each of those. It also tends to lose sync: every crossfade makes the video a little shorter, so after thirty of them the pictures no longer match the narration.

This tool renders one clip per scene, names each clip by a fingerprint (hash) of everything that goes into it, and places every transition across the scene boundary, so scene start times never move.

## How it works

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart LR
    A["movie.json"]:::cBase --> B["validate"]:::cTool
    B --> C["one filtergraph per scene"]:::cTool
    C --> D{"clip with this hash exists?"}:::cBase
    D -- yes --> E["reuse it"]:::cBase
    D -- no --> F["render to a .part file, then rename"]:::cTool
    E --> G["join: stream copy at cuts, xfade at transitions"]:::cTool
    F --> G
    G --> H["lay the sound track under it"]:::cTool
    H --> I["preview.mp4 or final.mp4"]:::cOut
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#582377,stroke:#A3787B,color:#E6D9CC,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#8F8E66,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

The intended working order puts a person between the preview and the expensive render:

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart LR
    A["edit the movie file"]:::cBase --> B["preview one chapter"]:::cTool
    B --> C{"chapter approved?"}:::cGate
    C -- no --> A
    C -- yes --> D["preview the whole video"]:::cTool
    D --> E{"owner says final render?"}:::cGate
    E -- no --> A
    E -- yes --> F["--final --approve-final"]:::cTool
    F --> G["final.mp4"]:::cOut
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#582377,stroke:#A3787B,color:#E6D9CC,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#8F8E66,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

## The movie file

```json
{
  "width": 1280, "height": 720, "fps": 30, "audio": "narration.wav",
  "scenes": [
    {"id": "s1", "chapter": "morning", "duration": 4,
     "background": {"image": "day.png", "motion": "zoom_in"},
     "layers": [{"image": "balloon.png", "x": 500, "y": 170, "width": 230,
                 "move": {"from": {"y": 760}, "duration": 2.0, "ease": "backOut"},
                 "idle": [{"type": "float", "amplitude": 14, "frequency": 0.45}]}],
     "text": [{"text": "A JSON file in, a video out", "x": 70, "y": 90,
               "size": 58, "typewriter": 1.6}],
     "transition": "auto"},
    {"id": "s2", "chapter": "night", "duration": 4,
     "background": {"image": "night.png"}}
  ]
}
```

Positions and sizes are in the `width` x `height` space of the movie, so the preview and the final render look the same. `x` and `y` are the top left corner of a layer. File names are relative to the movie file.

| Where | Keys | Notes |
|---|---|---|
| movie | `width`, `height`, `fps`, `font`, `audio`, `scenes` | defaults 1920, 1080, 30 |
| scene | `id`, `chapter`, `duration`, `background`, `layers`, `text`, `transition` | `duration` in seconds |
| background | `image` or `video`, `motion`, `zoom`, `start` | motions: `zoom_in`, `zoom_out`, `pan_left`, `pan_right`, `pan_up`, `pan_down`, `none` |
| layer | `image`, `x`, `y`, `width`, `enter`, `exit`, `fade`, `rotate`, `pivot`, `move`, `leave`, `idle`, `parallax` | use PNG with transparency; `pivot: "top"` hangs the layer |
| eases | `linear`, `easeIn`, `easeOut`, `easeInOut`, `backOut`, `bounceOut`, `elastic`, `gravity` | for `move`, `leave`, `parallax` |
| idle types | `bob`, `float`, `breathe`, `sway`, `shake`, `orbit`, `spin`, `bounce`, `walk`, `spring`, `pendulum`, `drift`, `push`, `stretch`, `pulse` | with `amplitude`, `frequency`, `damping`, `axis`, `direction`, `start` |
| text | `text`, `x`, `y`, `size`, `color`, `outline_color`, `box`, `box_opacity`, `start`, `end`, `typewriter` | centred when `x` is left out; `typewriter` needs `x` |
| transition | `cut` (default), `auto`, ffmpeg xfade names, `paper_wipe`, `paper_wipe_rtl`, `paint_circle`, `diagonal_tear`, `blinds` | a string, or `{"type": ..., "duration": ...}`; it follows the scene it is written on |

`auto` picks a transition by how much moves next to it: three or more layers get a short soft fade, two get a paper wipe or a smooth slide, one or none gets one of the livelier shapes. The same one is not used twice in a row.

## Options

| Option | What it does |
|---|---|
| `--out DIR` | build folder for the cache and the output |
| `--check` | only validate the movie file |
| `--plan` | list which scenes are cached and which would render |
| `--chapter NAME` | render only that chapter, with the matching part of the sound track |
| `--audio FILE` | sound track, overrides the movie file |
| `--final` | full resolution; refused without `--approve-final` |
| `--approve-final` | explicit approval for the final render |
| `--hw` | final only: try NVENC, then Quick Sync, else libx264 |
| `--threads N` | ffmpeg threads, default 2, so the computer stays usable |

Exit codes: `0` done, `1` ffmpeg failed, `2` bad input or missing approval.

## What makes it different

- Transitions are centred on the scene boundary, so the total length is always the sum of the scene durations.
- A scene is cached under a hash of its filtergraph, input files and encoder settings.
- An unfinished render never enters the cache.
- Camera movement uses the `perspective` filter with cubic sampling, which moves in fractions of a pixel; `zoompan` steps in whole pixels and can jitter.
- A final render needs two flags.
- Unknown keys are errors, so a typo does not silently do nothing.
- Standard library only.

## How it compares

| Tool | Where it is stronger |
|---|---|
| A video editor such as Kdenlive or DaVinci Resolve | visual timeline, precise manual work, colour and audio tools |
| MoviePy | a full Python API; anything you can compute, you can draw |
| Remotion | rich layout, typography and web graphics with React |
| This tool | a small text format an agent or a script can write, per-scene caching, no packages to install |

## Requirements

| Tool | Needed for | How to get it |
|---|---|---|
| Python 3 | running the scripts | python.org (tested with 3.12) |
| ffmpeg and ffprobe | all rendering | ffmpeg.org, or `winget install Gyan.FFmpeg`, `brew install ffmpeg`, `apt install ffmpeg` |
| A TrueType font | on-screen text | found automatically in common places, or set `"font"` |

## Test it yourself

```
python scripts/selftest.py
```

It paints its own pictures in a temporary folder, feeds the validator broken movie files, renders, and reads pixels back to check the wipe direction and the length. The last line is `SELFTEST OK 44/44`.

## FAQ

**Why did a scene render again although I did not edit it?** Its clip includes the frames that neighbouring transitions overlap. If a neighbour's transition or duration changed, those frames changed too. A chapter preview starts and ends on a cut, so its first and last scene can also differ from the full preview.

**How do I keep narration in sync?** Set each scene's `duration` from the timing of the narration and give the recording as `audio`. Scene start times are rounded to whole frames.

**Can I delete the `clips` folder?** Yes. Everything in the build folder can be rebuilt. Old clips are never deleted by the tool.

## Limitations

- Tested on Windows 11 with ffmpeg 9.1 and Python 3.12.
- This is a compact rewrite of a private editing script.
- Transitions re-encode the clips they join, and very long transition chains are joined in stages, which re-encodes some frames twice.
- With `auto` transitions, adding or removing a scene can change later transition choices and re-render those scenes.
- One sound track only, with no mixing.
- No subtitles, shapes, particles or masks. Text is plain `drawtext`.
- Custom transitions are computed pixel by pixel and are slower than the built-in ones.

## License

MIT. See [LICENSE](LICENSE).
