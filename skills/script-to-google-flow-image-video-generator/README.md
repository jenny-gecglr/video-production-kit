# Script to Google Flow Image and Video Generator

<img src="assets/banner.jpg" alt="Script to Google Flow Image and Video Generator" width="770">

**Hand Claude a script, or just an idea, pick a style if you like, and get back numbered images upscaled to 4K and Flow's 720p video scaled to 1080p, with a storyboard and a rough cut (silent if you have no narration). Nothing that costs credits starts without your yes.**

**What it costs in Flow:** images are free (only Flow's own 4K download costs credits). Videos cost credits, and the price per video depends on the model, the length and the resolution. Claude tells you the price before anything that costs credits.

*Claude Code skill*

Claude opens a short window with your choices (style, images or videos, shape), all of them optional, then shows you a table of the scenes. Once you approve, it writes the prompts, checks them, and works the Flow web app in your own signed-in Chrome. With a script, the check compares every word. Without one, start from an idea, a short text, a scene list or your own prompts, or [change a single scene](#no-script-start-here) of something you already made.

## Pick a style, or skip it: 48 in the library

One example of each style, all made in Flow with Nano Banana, at 0 credits in our run. Click the picture to see it in full size.

[![Style gallery: 48 styles in six groups, one example image each](assets/style-gallery.jpg)](assets/style-gallery.jpg)

Choosing one is optional: skip it and the pictures get a natural, realistic photo look. If you want a style, you choose a group, then a style. 45 of them were seen in Flow's own style list in December 2026 and 3 are extras. If Flow still offers the style, Claude selects it there; if not, the written description from the [style library](references/style-library.md) goes into every prompt. You can also describe a style of your own or give a reference image.

## Example: what Flow produced

Eight short 1080p excerpts with sound from finished English videos whose pictures and videos all came from Google Flow, with narration captions burned in word by word; each one plays right here.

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

The voice is the narration of the finished video over a quiet, newly generated royalty-free instrumental bed (the original music is licensed separately and not included); descriptions of every excerpt are in [examples/](examples/README.md).

**Needs:** Claude Code with Claude in Chrome, your own Google Flow account (generation can spend your Flow credits), Python 3 and `ffmpeg`. Optional: a free cloud GPU notebook for 4K images. Details in [Requirements](#requirements).

![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-blueviolet)
![Credit approval](https://img.shields.io/badge/credits-ask%20first-brightgreen)

> **Heads up:** Flow has no official API. This skill drives the Flow web app in your own logged-in Chrome session through browser automation. Check Google's terms of use and accept the account risk before using it.

## Try it in two steps

This is a skill, so it runs inside Claude Code. Generating uses your Flow account, with Chrome connected and you signed in to Flow.

1. Put the skill in your Claude skills folder:

   ```bash
   git clone https://github.com/jenny-gecglr/script-to-google-flow-image-video-generator.git ~/.claude/skills/script-to-google-flow-image-video-generator
   ```

2. Give Claude what you have and ask. With a script, add the narration audio or subtitles if they exist:

   ```text
   Turn this script into scenes and generate them in Flow.
   ```

   Without a script:

   ```text
   Make 8 scenes in Flow about a lighthouse keeper's last night. No script.
   ```

Claude opens [the start window](#the-start-window), shows the scene table and waits. After your yes it writes and checks the prompts, opens a new Flow project and stops again at Flow's price. With a ready prompt file in the [format below](#the-prompt-file), ask "Generate this prompt file in Flow" and the planning step is skipped. See the [example conversation](#example-conversation).

**Contents:** [Styles](#pick-a-style-or-skip-it-48-in-the-library) · [Example](#example-what-flow-produced) · [Why](#why-this-exists) · [Start window](#the-start-window) · [Images before video](#tip-try-with-images-before-video) · [No script?](#no-script-start-here) · [Script to rough cut](#script-to-rough-cut) · [Sentence to scene](#sentence-to-scene) · [What makes it different](#what-makes-it-different) · [4K without the credit bill](#4k-without-the-credit-bill) · [How it works](#how-it-works) · [The prompt file](#the-prompt-file) · [Credit safety](#credit-safety) · [Quality targets](#quality-targets) · [Guardrails](#guardrails) · [Requirements](#requirements) · [Install](#install) · [Example prompts](#example-prompts) · [Example conversation](#example-conversation) · [FAQ](#faq) · [Limitations](#limitations) · [Credits](#credits) · [License](#license)

## What's new in v2.1.0

- **A script is optional.** Start from an idea, a short text, a scene list or loose prompts and use the same line from table to rough cut.
- **A start window.** Clickable questions show what you can choose: one of the 48 styles, your own style, or just continue. Every question can be skipped.
- **Images before video.** Claude makes 3 test images before the first video, and the one you like guides the videos.
- **Change one thing.** Ask for a new picture, a fixed detail, another sentence or another length in one scene; the pictures of the other scenes stay as they are.
- **Run one step on its own.** Upscale, gap check, storyboard and rough cut also work with files you already have.
- **The check works without a script.** Give `check_prompts.py` the prompt file alone and it looks at labels and times. With a script it still compares every word.

Earlier versions: see the GitHub Releases page.

## Why this exists

Producing hundreds of scenes by hand in Flow is slow and easy to get wrong. Every sentence needs a picture and a prompt, numbering gets lost, character descriptions are forgotten between batches, downloads arrive in the wrong size, and credits get spent by accident. Most people end up babysitting a browser tab for hours.

This skill gives Claude one strict, repeatable routine for the whole line, so you hand over a script or an idea, approve the plan and review the result instead of clicking through it.

| | By hand | **With this skill** |
|---|---|---|
| Planning scenes | Decide and write each prompt yourself | One table of all scenes for you to approve |
| Matching the script | Skipped sentences found in the edit | Checked word for word before generating |
| Submitting prompts | Paste, wait, repeat for every scene | Groups of 24, with your shared vocabulary block pasted before every group |
| File names | Whatever Flow gives you | Every item renamed with its prompt number (001, 002, ...) |
| Credits | Easy to spend by accident | Price quoted first, nothing spent without your yes, "always approve" never chosen |
| Image size | The size Flow hands you | Upscaled to 4K outside Flow |
| Missing items | Found late, by eye | Counted and reported by number |
| Review | Scroll through hundreds of files | Labeled storyboard sheets, then a rough cut |

## The start window

Every new set of scenes begins with a few clickable questions, so you see what you can choose. None of them is required: skip one and Claude uses the default and tells you so.

| Question | If you skip it | You can also choose |
|---|---|---|
| Style | A natural, realistic photo look | One of the 48 styles, or a style you describe yourself |
| Images or videos | Images only | Some videos, or mostly videos |
| Shape | 16:9 | 9:16, or another one that Flow offers |
| Number of scenes (without a script) | Claude proposes it | Your own number or total length |

You still approve the scene table, and the price if there is one, before anything is generated.

## Tip: try with images before video

Making images in Flow is free; videos cost credits. So before the first video, Claude makes 3 test images. If the look is wrong, you change it while it is free. The image you like then guides the videos, which in the author's experience gives better results than text alone. Want to go straight to video? Just say so.

Only Flow's own 4K download of an image costs credits, and this skill upscales outside Flow instead. This is how it was in December 2026; Flow shows the price before it makes new images or videos, and Claude checks it each time.

## No script? Start here

The whole line works without a script. Say what you have:

| You have | What Claude does |
|---|---|
| An idea or a short text | Opens the start window, proposes the scenes in a table, then writes the prompts |
| A list of scenes, or your own prompts | Keeps your order and wording, adds the numbers and times |
| A finished prompt file | Goes straight to Flow |
| One scene to change | Shows the old and new wording, generates only that scene, and keeps the old version until you say it can go |
| A finished image or video with one wrong detail | Edits that detail in Flow |
| One image or one video to make | Makes it, with no table and no files to prepare |
| Files that are already made | Runs only the step you ask for: upscale, gap check, storyboard or rough cut |

Scenes without a script are 6 seconds long unless you want another length or bring a music track to fit. The check then looks at the labels and the times:

```bash
python ~/.claude/skills/script-to-google-flow-image-video-generator/scripts/check_prompts.py --prompts prompts.txt
```

## Script to rough cut

1. **Bring the script.** Choose in the start window, or skip it, and approve the scene table. Claude writes the prompt file and runs the check until it is clean.
2. **Let Claude run the line.** It generates in Flow, asks before any credit is spent, numbers every output and downloads the project.
3. **Check and review.** A gap check, storyboard sheets and a Python + ffmpeg rough cut show you what you have before you edit.

## Sentence to scene

With a script, each scene shows the sentence being spoken at that moment. An illustration, for a script without audio:

| Scene | Sentence | Picture | Type | Time (estimated) |
|---|---|---|---|---|
| 001 | Every clock in the station stopped at the same second. | A station hall, all clocks at the same time | IMAGE | 0:00.0 to 0:04.0 |
| 002 | Nobody on the platform noticed. | Travelers looking at their phones | IMAGE | 0:04.0 to 0:06.0 |
| 003 | Then the lights went out, one by one, from the far end. | Platform lamps going dark toward the camera | VIDEO | 0:06.0 to 0:10.8 |

| You bring | Where the times come from |
|---|---|
| Script only | Reading speed, about 2.5 words per second. Claude tells you it is an estimate, and the rough cut is a silent preview. |
| Script and subtitles (SRT) | The real subtitle timings |
| Script and narration audio | The real timings, from an SRT or a timed transcript of the audio |

After your yes, Claude writes the prompt file and `map.tsv`, which lists the exact script words of every scene, and runs the check:

```bash
python ~/.claude/skills/script-to-google-flow-image-video-generator/scripts/check_prompts.py --script script.txt --prompts prompts.txt --map map.tsv
```

Run it from the folder that holds the three files. Use `python3` if `python` is not found, and in Windows PowerShell write `$HOME` instead of `~`.

| It checks | Details |
|---|---|
| Labels | Format, numbers in order, a paragraph under each label |
| Times | Durations match, no gap or overlap, video scenes 3 to 15 s |
| Words | The map covers the script word for word, in order |
| Subtitles, with `--srt FILE` | Same words as the script, and each scene starts within 1.5 s of its first word. The first scene is exempt, because it always starts at 0. |
| Narration or music, with `--audio-seconds N` | The scenes end within 1 s of the audio length |

It prints `clean` or a list of problems. It checks the structure and not the quality of the pictures. `--selftest` runs its built-in test cases.

## 4K without the credit bill

Flow's project download gives images at 1K and video at 720p, and its own bulk 4K download is lower quality. This skill closes that gap on purpose:

- **Images** are upscaled to **4K outside Flow** (for example Real-ESRGAN on a free cloud GPU notebook), keeping the prompt number in every file name.
- **Video** comes out of the project zip at **720p** and is scaled to **1080p** with `ffmpeg`. This only resizes the 720p file: it adds no detail the 720p original does not have. Video is never upscaled to 4K, because that is very expensive in credits.
- The result: 4K images and 1080p videos scaled from the 720p originals, with the conversion done outside Flow.

## What makes it different

These are the methods at the heart of the skill. The Flow ones were found by trial and error:

- **If there is a script, it leads.** Every scene belongs to exact words of the script, and a Python check finds skipped, repeated or changed words before you generate.
- **One change stays one change.** A new version of scene 7 does not touch the other scenes.
- **You approve the plan, then the price.** The scene table and the credit cost are two separate questions.
- **A style that does not depend on Flow's menu.** Flow's own style is used while it exists, and a written description stands in for it when it does not.
- **File names stay out of the pictures.** Flow wrote the code into 3 of 48 images, so every request says it is a file name only.
- **Groups of 24 with the vocabulary block repeated.** Flow forgets the world vocabulary between submissions, so it is pasted before every group of 24 prompts.
- **Rename by prompt number.** Every output gets its prompt number, so scenes, narration and files stay in sync.
- **Project zip, then upscale outside Flow.** The zip is the reliable route; images go to 4K on a free cloud GPU, video to 1080p with `ffmpeg`. Video is never upscaled to 4K.
- **Credit gate.** The displayed price is quoted, you say yes, and "always approve" is never chosen.
- **One project per video.** Heavy projects freeze the tab, so each video gets a fresh one.
- **Real Chrome, not a test browser.** A separate automated browser never finished Flow's upscale step; the real Chrome profile worked.

## How it works

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#582377","primaryTextColor":"#C7B3A3","primaryBorderColor":"#A3787B","lineColor":"#A3787B","tertiaryTextColor":"#C7B3A3","edgeLabelBackground":"#582377"}}}%%
flowchart TD
    A["Your script<br/>audio and SRT optional"]:::cBase --> B{"Start window<br/>style, mix, shape"}:::cGate
    B --> C["Scene table"]:::cBase
    C --> D{"You approve<br/>the table"}:::cGate
    D --> E["Write prompt file,<br/>map.tsv with a script"]:::cBase
    Q["Idea, short text,<br/>scene list"]:::cBase --> B
    E --> F["check_prompts.py"]:::cTool
    F -- "problems" --> E
    F -- "clean" --> G["Submit to Flow<br/>groups of 24"]:::cTool
    P["Ready prompt file"]:::cBase --> G
    G --> H{"Costs credits?<br/>You approve"}:::cGate
    H -- "yes, or 0 credits" --> I["Generate, then rename<br/>with prompt numbers"]:::cTool
    I --> J["Download<br/>project zip"]:::cTool
    J --> K["Upscale images,<br/>video to 1080p"]:::cTool
    K --> L["Gap check"]:::cBase
    L --> M["Storyboard"]:::cOut
    M --> N["Rough cut<br/>preview"]:::cOut
    classDef cBase fill:#582377,stroke:#A3787B,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#A3787B,stroke:#C7B3A3,color:#1D0C15,stroke-width:1.5px
    classDef cTool fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
    classDef cOut fill:#8F8E66,stroke:#C7B3A3,color:#1D0C15,stroke-width:1.5px
```

| # | Step | What happens |
|---|---|---|
| 0 | Script or idea to prompts | The start window, the scene table, your approval, then the prompt file and the check. Skipped if you bring a prompt file. |
| 1 | Generate | A new Flow project per video. The shared vocabulary block plus one group of 24 prompts is pasted for each submission, and the credit cost is shown to you first. |
| 2 | Rename | Every item is renamed with its prompt number (001, 002, ...), 24 at a time. |
| 3 | Download | Main route: the project zip. Backup route: an optional download extension. Images are upscaled to 4K outside Flow, videos are scaled from 720p to 1080p with `ffmpeg`. |
| 4 | Check for gaps | Numbered files are counted and missing numbers reported. |
| 5 | Storyboard | Labeled 640 px previews in sheets of 24; missing items show as gray boxes. |
| 6 | Rough cut | A Python + ffmpeg preview with durations from your prompt labels, light previews, narration cut to the same time ranges (silent without narration audio), gentle Ken Burns motion and short fades. |

## The prompt file

Claude writes this file from your script or idea, or you bring your own. Each prompt starts with a label, followed by one paragraph:

```text
001 | IMAGE | 00:00.0-00:06.0 | 6.0 s
<one paragraph describing the scene>
```

- Prompts come in groups of 24, with blank lines between groups.
- A trailing `CHECK` line (a closing note) is not a prompt.
- A shared "world vocabulary" block at the top of the file (the characters, symbols and visual style used by every scene) is pasted before **every** group, because Flow does not remember it between submissions.
- For a rough cut with sound you also need the narration audio and, optionally, its subtitles.

## Credit safety

| Situation | What the skill does |
|---|---|
| The scene table is not approved | Generates nothing |
| An action costs credits | Quotes the price Flow displays, asks "Approve?", and presses Approve only after your yes |
| An action costs 0 credits | Starts without asking |
| "Always approve in project" is offered | Never chooses it |
| Prices change with model or resolution | Always reads the displayed price; remembered numbers are used only as labeled snapshots or estimates |

## Quality targets

- **Images:** 4K.
- **Video:** 1080p, scaled from the 720p video in Flow's project zip with `ffmpeg`, so it holds no more detail than the 720p file. Video is never upscaled to 4K, because it is very expensive in credits.
- Flow's own bulk 4K download is not used; its quality is lower.

## Guardrails

- One Flow project per video; old or heavy projects freeze the browser tab.
- Every output is numbered after generating; syncing with the script depends on it.
- No deleting or moving files without asking (browser `(1)` duplicates are listed first).
- No parallel downloads; Flow shows reCAPTCHA and "one upscale at a time" warnings.
- Work happens one step at a time, at human speed.

## Requirements

Everything below is checked on the first run, and the skill offers to install what is missing (it always asks first).

| Needed | For | How it is set up |
|---|---|---|
| Claude Code with browser automation (for example Claude in Chrome) | Driving Flow | Install the extension and connect it |
| A Google Flow account, signed in through Chrome | Generation | You sign in yourself |
| Python 3 | The prompt check and the rough-cut preview | Install from python.org |
| `ffmpeg` | Previews and 1080p video | `winget install Gyan.FFmpeg` (Windows), `brew install ffmpeg` (macOS) |
| A free cloud GPU notebook with Real-ESRGAN (recommended) | Upscaling images to 4K | Google Colab with an L4 GPU: upload the 1K images, run the 4x upscale, download. About 4 s per image in the author's tests. |
| Optional: subtitles (SRT), or a speech-to-text tool that makes them | Real timings for a narrated script | Export the SRT from your voice or caption tool |
| Optional: a Chrome download extension | The backup download route | Install it in Chrome |

## Install

```bash
git clone https://github.com/jenny-gecglr/script-to-google-flow-image-video-generator.git ~/.claude/skills/script-to-google-flow-image-video-generator
```

Or download the folder and place it at `~/.claude/skills/script-to-google-flow-image-video-generator`.

## Example prompts

- "Turn this script into scenes and generate them in Flow."
- "Here are the script, the narration and the subtitles. Make the scenes."
- "Generate this prompt file in Flow."
- "Make 8 scenes in Flow from this idea. No script."
- "Change only scene 7: make it night."
- "Make the storyboard for the scenes we just generated."
- "Generate this one image in Flow."

## Example conversation

An illustration of the flow (the numbers are made up; real prices are whatever Flow displays):

```text
You:    Turn this script into scenes and generate them in Flow.
Claude: [window] Style: continue normally, pick one of the 48, or describe your
        own? Images or videos? 16:9 or 9:16?
You:    One of the 48. Mostly images, some videos. 16:9.
Claude: Which group: light and color, camera and framing, photo and print,
        space and decor, drawing and material, or extra styles?
You:    Extra styles, watercolor.
Claude: Here is the sentence to scene table: 48 scenes, 20 videos and 28
        images. There is no audio, so the times are estimates at about 2.5
        words per second. Approve the table?
You:    Yes.
Claude: The prompt file and map.tsv are written and the check prints clean.
        I created a new Flow project. Here are 3 free test images before we
        pay for video. Is the look right?
You:    Yes, I like the second one.
Claude: I will use it to guide the videos.
        I pasted the first group of 24 prompts (10 videos, 14 images). Flow shows a cost of 180 credits. Approve?
You:    Yes.
Claude: Approved with the plain Approve button. Generation is running. When it
        finishes I will rename all 24 items 001 to 024 and then continue with
        the next group.
You:    Make the storyboard when everything is downloaded.
Claude: 48 of 48 files found, no missing numbers. Here are the two sheets of
        24 previews.
```

## FAQ

**Will it spend my credits automatically?** No. Anything that costs credits waits for your explicit yes.

**Do I need a script?** No. An idea, a short text, a scene list or your own prompts work too. See [No script? Start here](#no-script-start-here).

**Can I change just one scene?** Yes. Only that scene is generated again, and you see the price first if it costs credits.

**Do I need a prompt file?** No. Claude writes it. If you already have one, the planning step is skipped.

**Do I have to pick a style?** No. Without one, Claude uses a natural, realistic photo look.

**What if Flow removes a style?** The style library has a written description of each one, and Claude adds it to every prompt instead.

**Can I start before the narration is recorded?** Yes. The times are then estimates, so set them again when the audio exists.

**Why groups of 24?** The Flow agent handles at most 24 items per run, and its bottom strip shows only that group.

**Why not upscale video to 4K?** It is very expensive in credits. Video stays at 1080p.

**Why upscale images outside Flow?** Flow's own bulk 4K download is lower quality, and local upscaling on a weak laptop gave poor results. A free cloud GPU notebook worked.

**Is this an official Google tool?** No. It automates the Flow web app and is not affiliated with Google.

## Limitations

- Timings without audio are estimates and will differ from the real narration.
- Flow's style list can change. The library shows what was there in December 2026.
- Browser automation depends on Flow's interface; a redesign can break steps.
- It is deliberately slow and sequential, not a bulk-generation tool.
- Browser tabs freeze with lots of media. If screenshots time out, the skill reads the page text or uses JavaScript, then reloads.

## Credits

The visual identity of this repository (its color palette and art direction) is the author's own. The style gallery images were generated in Google Flow with Nano Banana. The banner illustration was generated with Google Flow (Nano Banana) from original prompts, and the lettering was added afterwards. The title is set in Cinzel Decorative, the script line in Pinyon Script and the subtitle in Cormorant Garamond, all under the SIL Open Font License.

## License

MIT. See [LICENSE](LICENSE).
