# video-production-kit

<img src="assets/banner.jpg" alt="video-production-kit" width="770">

**A kit of 6 Claude Code skills that together take a narrated video from script to finished file, with your yes at the steps that cost money or cannot be undone.**

*Collection of Claude Code skills, each with a Python CLI*

A narrated video made with AI tools has a few steps where one mistake is expensive: paid narration, a long final render, render files deleted too early. Each skill takes one of those steps, checks its own result with a script, and leaves the costly or final decision to you.

![Words appearing one by one in a fixed line](skills/word-by-word-captions/examples/demo.gif)

**Needs:** Python 3 and ffmpeg for most skills. What each skill needs is in the table below.

**Tested with:** Python 3.12, Pillow and ffmpeg on Ubuntu (GitHub Actions runs the six self-tests on every push) and on Windows 11.

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg) ![Claude Code skills](https://img.shields.io/badge/Claude%20Code-6%20skills-582377.svg) ![Self-test](https://github.com/jenny-gecglr/video-production-kit/actions/workflows/selftest.yml/badge.svg)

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

Every skill also has a self test that needs no account and spends nothing; the narration test removes the API key and answers from a local stand-in server:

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

How the kit runs when all six skills are used on one video. Each tool box names the script that does the work.

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#4D1C2C","primaryTextColor":"#C7B3A3","primaryBorderColor":"#A3787B","lineColor":"#A3787B","tertiaryTextColor":"#C7B3A3","edgeLabelBackground":"#4D1C2C","secondaryColor":"#4D1C2C","tertiaryColor":"#1D0C15","clusterBkg":"#1D0C15","clusterBorder":"#A3787B","titleColor":"#C7B3A3"},"flowchart":{"nodeSpacing":25,"rankSpacing":25,"padding":8,"wrappingWidth":300}}}%%
flowchart TD
    I1["Script text"]
    I2["Your own pictures and clips"]
    ORC["Claude Code assistant follows each SKILL.md, runs the scripts and passes files on. The tools do not call each other"]
    GATE["approvals.py can-start reads steps.json and decisions.md. GO only when every earlier step has the user's phrase and a paid step has its own unused yes. A paid yes works once"]
    T1["tts.py without --run: chunks and price estimate, nothing sent"]
    H2["Human approval: voice and price"]
    A1["tts.py --run: Inworld TTS narration with word timestamps, refuses to start if the estimate is above --max-usd"]
    V1["Optional second opinion: whisper_words.py with faster-whisper, then compare_timings.py"]
    H3["Human approval: listen to names and unusual terms"]
    T4["scene_compiler.py: check, chapter preview, one cached clip per scene"]
    H5["Human approval: chapter preview, then a yes to the final render"]
    DSK["render_disk.py gate: stops with exit 3 if free space is below --min-gb"]
    FIN["scene_compiler.py --final --approve-final: final video"]
    T3["karaoke_ass.py: word by word captions, test clip, then full burn"]
    H4["Human approval: caption look, then the full burn"]
    H7["Human approval: video uploaded or delivered, delete list shown"]
    Q3["render_disk.py clean: probes and fully decodes the final video unless --quick, else REFUSED and nothing deleted"]
    T56["pick_images.py, quote_card.py, make_reel.py: unused pictures only, card, contact sheet, reel"]
    Q2["make_reel.py VERIFY: codec, pixel format, size, length and file size measured with ffprobe"]
    H6["Human approval: video ok after VERIFY (text ok and storyboard ok were given before rendering)"]
    E1["Error handling: exit 1 or 2 on failure, exit 3 for low disk space or too few unused pictures, BLOCKED or REFUSED records nothing. A rerun reuses cached TTS chunks and scene clips"]
    OUT1["Final video with narration and captions, joined audio, timestamps.json, subtitles.srt"]
    OUT2["Quote card or vertical reel"]

    I1 --> ORC
    I2 --> ORC
    ORC --> GATE
    GATE -->|"GO"| T1
    T1 --> H2
    H2 -->|"yes"| A1
    A1 --> H3
    H3 -.->|"optional"| V1
    H3 -->|"narration and timings"| T4
    T4 --> H5
    H5 --> DSK
    DSK -->|"space ok"| FIN
    FIN --> T3
    T3 --> H4
    H4 --> OUT1
    OUT1 --> H7
    H7 --> Q3
    GATE -.->|"optional"| T56
    T56 --> Q2
    Q2 --> H6
    H6 --> OUT2
    GATE -.-> E1
    A1 -.-> E1
    DSK -.-> E1
    Q3 -.-> E1

    class I1,I2,ORC,A1,E1 cBase
    class GATE,H2,H3,H5,DSK,H4,H7,Q3,Q2,H6 cGate
    class T1,T4,FIN,T3,T56,V1 cTool
    class OUT1,OUT2 cOut
    classDef cBase fill:#4D1C2C,stroke:#A3787B,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#A3787B,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#8F8E66,stroke:#C7B3A3,color:#1D0C15,stroke-width:1.5px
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
- Real narration needs a paid Inworld key, and burning captions into a video with word-by-word-captions needs an ffmpeg build with libass.

## License

MIT. See [LICENSE](LICENSE).
