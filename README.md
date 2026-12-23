# video-production-kit

<img src="assets/banner.jpg" alt="video-production-kit" width="770">

**A kit of 7 Claude Code skills that together take a narrated video from a script to a finished file, with your yes at the steps that cost money or cannot be undone.**

*Collection of Claude Code skills: six production skills with a Python CLI and a self-test, and a Google Flow skill that works in your own Chrome*

A narrated video made with AI tools goes from a script to pictures and videos, narration, a render and captions. A few of these steps are expensive when one thing goes wrong: Flow credits, paid narration, a long final render, render files deleted too early. Each skill takes one part of that line, checks its own result with code where the result can be measured, and leaves the costly or final decision to you.

## Example: excerpts of finished videos

Eight short 1080p excerpts with sound from finished English videos made with this kind of line (script, Google Flow pictures and videos, narration with word timing, word-by-word captions, ffmpeg render); each one plays right here.

**Gravity explainer** (flat vector illustration style, 19:46 in full)

Intro hook, 0:00 to 0:58

https://github.com/user-attachments/assets/02e1941a-e915-4e60-a150-5cd03a7bdf36

Falling cabin, 7:40 to 8:44

https://github.com/user-attachments/assets/a9620912-6984-4eb9-8c55-3d6f2e15bb29

Why the apple falls, 11:23 to 12:22

https://github.com/user-attachments/assets/3b0eedb9-20d0-46e4-8b84-220ff27da9fa

Closing, 18:58 to 19:46

https://github.com/user-attachments/assets/5aa9e96c-e3c7-41a7-aea1-a78ed7e485e8

**Two depth psychology videos** (painted baroque-style pictures, 18:17 and 18:58 in full)

First video, opening, 0:00 to 0:58

https://github.com/user-attachments/assets/0b122402-cd8b-4d09-96b6-830020c34fff

First video, closing, 17:17 to 18:10

https://github.com/user-attachments/assets/fda21e4c-0ecd-4e3a-89ac-89103a429bd7

Second video, opening, 0:00 to 1:00

https://github.com/user-attachments/assets/0a220b98-def2-4c6e-8907-88766f8ee768

Second video, closing, 18:10 to 18:58

https://github.com/user-attachments/assets/ce92bd80-99e3-4de6-84df-ffbad71a13d0

The voice is the narration of the finished video over a quiet, newly generated royalty-free instrumental bed (the original music is licensed separately and not included); descriptions of every excerpt are in [examples/gravity-video-excerpts/](examples/gravity-video-excerpts/README.md) and [examples/psychology-video-excerpts/](examples/psychology-video-excerpts/README.md).

**Bonus: Jenny & Claude, the musical** (paper cut-outs animated with code, 0:30, complete)

https://github.com/user-attachments/assets/3d750bf9-1283-47ea-9f14-f5ff18d34138

This one was made separately, not with the skills in this kit. I gave Claude a short brief and my own AI-generated pictures; it wrote the story and the lyrics, moved the still pictures with code and had the song generated in Google Flow Music. It is sung in Turkish; the English lyrics are on [my profile](https://github.com/jenny-gecglr).

**No script yet?** Try [youtube-automation-competitor-analysis](https://github.com/jenny-gecglr/youtube-automation-competitor-analysis) first: it studies a competitor channel from its link and ends with a channel setup, an audited master prompt and the script of your first video, which you can then bring to this kit.

![Words appearing one by one in a fixed line](skills/word-by-word-captions/examples/demo.gif)

**Needs:** Python 3 and ffmpeg for most skills. The Flow skill also works through Chrome and the Google Flow account described in its own README. What each skill needs is in the table below.

**Tested with:** Python 3.12, Pillow and ffmpeg on Ubuntu and on Windows 11. GitHub Actions runs the self-tests of the six production skills (gated-video-production-pipeline to render-disk-safety in the table) on every push.

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg) ![Claude Code skills](https://img.shields.io/badge/Claude%20Code-7%20skills-582377.svg) ![Self-test](https://github.com/jenny-gecglr/video-production-kit/actions/workflows/selftest.yml/badge.svg)

## The skills

| Skill | What it does | Needs |
|---|---|---|
| [script-to-google-flow-image-video-generator](skills/script-to-google-flow-image-video-generator/) | Turns a script, an idea or your own prompts into numbered images and videos in Google Flow. Script and style are optional: pick one of 48 styles or just continue, then approve the scene table. A Python check looks at the prompts, and with a script it compares every word. You can also change a single scene later. Quotes the credit price and waits for your yes, then checks for gaps and makes a storyboard and a rough cut | Python 3, ffmpeg, browser automation such as Claude in Chrome, a Google Flow account signed in through Chrome; a cloud GPU notebook for 4K images recommended |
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

Each of the six production skills also has a self test that needs no account and spends nothing; the narration test removes the API key and answers from a local stand-in server:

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

Making a narrated video from a script with AI tools has a few steps where one mistake is expensive: Flow credits spent by accident, paid narration, a long final render, render files deleted before the video is safe, an assistant that builds on a script nobody approved. Each skill here takes one of those steps, checks its own result with code where the result can be measured, and leaves the costly or final decision to you.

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

Nothing in the kit is compulsory, and the order below is the full line, not a rule. Start at any step: if you already have a script, begin at the first box; if you have your own pictures and videos, skip Flow. The approval steps of gated-video-production-pipeline are a list you write yourself in `steps.json`, so you can shorten it to the steps you use.

How the kit runs when all seven skills are used on one video, from a script to the finished file. For the six production skills, each tool box names the script that does the work.

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#4D1C2C","primaryTextColor":"#C7B3A3","primaryBorderColor":"#A3787B","lineColor":"#A3787B","tertiaryTextColor":"#C7B3A3","edgeLabelBackground":"#4D1C2C","secondaryColor":"#4D1C2C","tertiaryColor":"#1D0C15","clusterBkg":"#1D0C15","clusterBorder":"#A3787B","titleColor":"#C7B3A3"},"flowchart":{"nodeSpacing":25,"rankSpacing":25,"padding":8,"wrappingWidth":300}}}%%
flowchart TD
    I1["Script text"]
    FL["Google Flow images and videos, numbered, credit price shown first. From a script or an idea: you approve the scene table, then check_prompts.py checks the prompts. A ready prompt file skips that part"]
    H1["Human approval: your yes before any credit is spent"]
    I2["Numbered pictures and videos from Flow, or your own pictures"]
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

    I1 -->|"script or ready prompt file"| FL
    FL --> H1
    H1 -->|"yes"| I2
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
    class GATE,H1,H2,H3,H5,DSK,H4,H7,Q3,Q2,H6 cGate
    class FL,T1,T4,FIN,T3,T56,V1 cTool
    class OUT1,OUT2 cOut
    classDef cBase fill:#4D1C2C,stroke:#A3787B,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#A3787B,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#8F8E66,stroke:#C7B3A3,color:#1D0C15,stroke-width:1.5px
```

gated-video-production-pipeline sits around the production steps: it keeps the record of which step you approved. The Flow skill asks for your decisions inside its own step.

## Related repositories

| Repository | How it relates |
|---|---|
| [youtube-automation-competitor-analysis](https://github.com/jenny-gecglr/youtube-automation-competitor-analysis) | A separate repository, no longer inside this kit. Try it before this kit when you have no script yet: it studies a competitor channel and ends with a master prompt and the script of your first video. |
| [script-to-google-flow-image-video-generator](https://github.com/jenny-gecglr/script-to-google-flow-image-video-generator) | Also published as its own repository; in this kit it is `skills/script-to-google-flow-image-video-generator`. Its earlier name was `google-flow-video-image-generator`. |
| [pick-the-right-animation-tool](https://github.com/jenny-gecglr/pick-the-right-animation-tool) | Helps choose a code-based animation tool for a scene. |

## Limits

- The tools do not call each other. You, or your assistant, pass the files from one step to the next.
- Nothing here posts to a video or social platform.
- Real narration needs a paid Inworld key, and burning captions into a video with word-by-word-captions needs an ffmpeg build with libass.
- Google Flow has no official API. script-to-google-flow-image-video-generator drives the Flow web app in your own logged-in Chrome session through browser automation. Check Google's terms of use and accept the account risk before using it. A redesign of Flow's interface can break steps.

## License

MIT. See [LICENSE](LICENSE).
