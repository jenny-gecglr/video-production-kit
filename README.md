# video-production-kit

<img src="assets/banner.jpg" alt="video-production-kit" width="770">

**A kit of 6 Claude Code skills that together take a narrated video from script to finished file, with your yes at the steps that cost money or cannot be undone.**

*Collection of Claude Code skills, each with a Python CLI*

A narrated video made with AI tools has a few steps where one mistake is expensive: paid narration, a long final render, render files deleted too early. Each skill takes one of those steps, checks its own result with a script, and leaves the costly or final decision to you.

![Words appearing one by one in a fixed line](skills/word-by-word-captions/examples/demo.gif)

**Needs:** Python 3 and ffmpeg for most skills. What each skill needs is in the table below.

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg) ![Claude Code skills](https://img.shields.io/badge/Claude%20Code-6%20skills-582377.svg)

## The skills

| Skill | What it does | Needs |
|---|---|---|
| [gated-video-production-pipeline](skills/gated-video-production-pipeline/) | Lets a step start only after your own approval sentence is in a decision log; the yes for a paid step works once | Python 3 |
| [voiceover-with-word-timing](skills/voiceover-with-word-timing/) | Narrates a script with word timestamps and shows the price first | Python 3, ffmpeg, an Inworld key for real voice |
| [scene-list-to-video](skills/scene-list-to-video/) | Renders a video from a JSON list of scenes, re-rendering only what changed | Python 3, ffmpeg |
| [word-by-word-captions](skills/word-by-word-captions/) | Burns in captions that appear word by word and stay in place | Python 3, ffmpeg with libass |
| [quote-cards-and-shorts](skills/quote-cards-and-shorts/) | Makes quote cards and short vertical videos from your own pictures | Python 3, Pillow, ffmpeg |
| [render-disk-safety](skills/render-disk-safety/) | Checks free space and deletes render leftovers only after the result is verified | Python 3, ffmpeg |

Every skill folder has its own `README.md` (examples, options, limits) and `SKILL.md`.

## Try it, one command

The captions in the GIF above come from word-by-word-captions. From the kit folder, one command writes the subtitle file from the example word timings:

```bash
git clone https://github.com/jenny-gecglr/video-production-kit
cd video-production-kit
python skills/word-by-word-captions/scripts/karaoke_ass.py --words skills/word-by-word-captions/examples/words.json -o captions.ass
```

```
OK: 20 words, 3 sentences, 1920x1080 -> captions.ass
```

Every skill also has a self test that needs no account and spends nothing:

```bash
cd skills/gated-video-production-pipeline
python scripts/selftest.py
```

```
SELFTEST OK 27/27
```

## Install as Claude Code skills

```bash
git clone https://github.com/jenny-gecglr/video-production-kit
mkdir -p ~/.claude/skills
cp -r video-production-kit/skills/gated-video-production-pipeline ~/.claude/skills/
```

Change the skill name for another one, or copy all of them with `cp -r video-production-kit/skills/* ~/.claude/skills/`. The commands are written for bash; on Windows use Git Bash.

## Why this exists

A narrated video made with AI tools has a few steps where one mistake is expensive: paid narration, a long final render, render files deleted before the video is safe, an assistant that builds on a script nobody approved. Each skill here takes one of those steps, checks its own result with a script, and leaves the costly or final decision to you.

## More examples

Four frames of the demo video that scene-list-to-video builds from a JSON list of scenes:

![Four frames of the demo video](skills/scene-list-to-video/examples/demo_frames.png)

gated-video-production-pipeline asked for the final render in a fresh clone, then given a vague yes and the real one:

```
$ python scripts/approvals.py can-start render --steps examples/steps.json
BLOCKED: render cannot start, no yes yet for: topic, research, script, voice, pictures, preview
$ python scripts/approvals.py approve topic --said "ok looks good" --steps examples/steps.json
REFUSED: the words do not contain the phrase "topic okay". Nothing recorded.
$ python scripts/approvals.py approve topic --said "topic okay" --steps examples/steps.json
RECORDED: yes for topic
$ python scripts/approvals.py can-start research --steps examples/steps.json
GO: research may start
```

## Where each one fits

Each skill works on its own. You do not need the others to use one.

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart LR
    S["Your script"] --> A{"You approve"}
    A --> T["voiceover-with-word-timing"]
    T --> K["word-by-word-captions"]
    I["Pictures and clips"] --> F["scene-list-to-video"]
    I --> Q["quote-cards-and-shorts"]
    F --> B["Put picture, sound and captions together"]
    K --> B
    B --> V{"You watch it"}
    V --> D["render-disk-safety"]
    D --> O["Finished video"]
    Q --> R["Card or short video"]
    class S,I,B cBase
    class A,V cGate
    class T,K,F,Q,D cTool
    class O,R cOut
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#582377,stroke:#A3787B,color:#E6D9CC,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#8F8E66,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

gated-video-production-pipeline sits around the whole flow: it keeps the record of which step you approved.

## Related repositories

| Repository | How it relates |
|---|---|
| [google-flow-video-image-generator](https://github.com/jenny-gecglr/google-flow-video-image-generator) | Generates the pictures and clips in Google Flow that you can then assemble with this kit. |
| [pick-the-right-animation-tool](https://github.com/jenny-gecglr/pick-the-right-animation-tool) | Helps choose a code-based animation tool for a scene. |

## Limits

- The tools do not call each other. You, or your assistant, pass the files from one step to the next.
- Nothing here posts to a video or social platform.

## License

MIT. See [LICENSE](LICENSE).
