---
name: script-to-google-flow-image-video-generator
description: Makes Google Flow images and videos from a video script, an idea, a short text, a scene list or a ready prompt file, and changes single scenes later. A script is optional. Opens with a short window of optional choices: one of 48 styles, the user's own style or a natural look, the mix of images and videos and the aspect ratio, shows a scene table for approval, writes and checks the prompt file, then drives Google Flow in a logged-in Chrome session to generate the scenes, name every output with a prompt number, download them, check for missing items, build a storyboard and a rough-cut preview. Use when someone says "turn this script into scenes", "make scenes from this idea", "change scene 7", "generate this in Flow", "run this prompt file", "make the scenes", or "storyboard".
---

# Script to Google Flow Image and Video Generator

Flow has no official API, so this skill drives the Flow web app through browser automation (for example Claude in Chrome) using the user's own logged-in session. Work one step at a time, at human speed.

> Check Google's terms of use and accept the account risk before automating Flow.

## Non-negotiable rules

1. **Ask before spending credits.** Any action that costs credits gets one short question: "This costs X credits. Approve?" Do not press Approve before a yes. **Never choose "always approve in project."** Free actions (for example image models at 0 credits) can start without asking.
2. **Target: images at 4K, video at 1080p. Never upscale video to 4K** (very expensive in credits). Upscale images outside Flow (see Download below). Do not use Flow's own bulk 4K download option, because its quality is lower; the project zip described below is fine.
3. **One Flow project per video.** Old or heavy projects freeze the browser tab.
4. **Always show the real cost.** Credit prices change by model and resolution. Read the price Flow displays and quote it; do not rely on remembered numbers. Reference points at the time of writing: a 6 second 720p video cost 18 credits, and a 4K video about 50, which is why video is never upscaled to 4K. When you see a new model or resolution, ask.
5. **Number every output after generating** (see below). Syncing with the script, the storyboard and the rough cut depends on it.
6. **Never delete or move files without asking.** Browsers add `(1)` copies on repeated downloads: list them, get a yes, then delete.

## Setup check (first run)

Before generating anything, check that each tool is available. For anything missing, say what it is and what it is for, then **ask before installing**. Never type passwords: the user stays signed in to Flow and Google in their own Chrome.

| Tool | Check | Install |
|---|---|---|
| Chrome with browser automation (for example Claude in Chrome) | the browser tools are listed and a tab opens | Install the extension and connect it |
| Flow account | `flow.google.com` opens signed in | The user signs in |
| `ffmpeg` | `ffmpeg -version` | Windows: `winget install Gyan.FFmpeg`. macOS: `brew install ffmpeg`. Linux: the package manager. |
| Python 3 (for the prompt check and the rough cut) | `python --version` | Install from python.org |
| 4K upscaler | a Colab notebook with Real-ESRGAN is ready | Free cloud GPU notebook (Google Colab, L4 GPU): upload the 1K images, run Real-ESRGAN 4x, download the results. In the author's tests: about 4 s per image. Large zips can be split, or moved through Drive. |
| Download extension (optional) | installed in Chrome | Only for the backup download route |

Local upscaling on a weak laptop gave poor results, so prefer the cloud notebook. Opening the notebook and approving Google's permission prompts is done together with the user.

## Input: what the user has

A script is optional. Do not ask for one when the user brings something else; pick the row that fits.

| The user has | Start at |
|---|---|
| A script, with or without narration audio and subtitles (SRT) | [Start from a script](#start-from-a-script), then the [Workflow](#workflow) |
| An idea, a short text, a list of scenes, or loose prompts without labels | [Start without a script](#start-without-a-script), then the [Workflow](#workflow) |
| A ready prompt file in the format below | The [Workflow](#workflow). Skip the script step. |
| Something already made, and one thing to change | [Change one thing](#change-one-thing) |
| A wish for one image or one video | [One image or one video](#one-image-or-one-video) |
| Finished files, and a wish for one step only | [Run one step on its own](#run-one-step-on-its-own) |

## The start window

At the start of every new set of scenes, with or without a script, ask these questions **in one window** with clickable options (the `AskUserQuestion` tool in Claude Code; without it, a short numbered list in the chat). Always show the window, because people may not know what they can choose. Nothing in it is required: the first option of each question is the default.

| Question | Options |
|---|---|
| **Style:** how should the pictures look? | **Continue normally** (a natural, realistic photo look) / **Pick one of the 48 styles** / **Describe my own style** (in words or with a reference image) |
| **Mix:** images or videos? | **Images only** / **Mostly images, some videos** / **Mostly videos**. Say in the option text that video usually costs credits, that images are free, and that videos guided by a good image come out better. |
| **Shape:** which aspect ratio? | **16:9** (wide) / **9:16** (vertical) / another one that Flow offers for the chosen model |
| **Scenes** (only without a script): how many? | **You decide** (Claude proposes a number in the table) / a number or a total length |

- Show `assets/style-gallery.jpg` before the window opens, or link to it, so that the user sees what the 48 styles are.
- If they pick "one of the 48", ask for the group next, then for a style in that group, as a numbered list in the chat, because the window holds at most 4 options per question. Names and descriptions are in [references/style-library.md](references/style-library.md).
- If they skip a question, close the window or say "just continue", use the defaults, say in one line which ones, and go on. Do not ask again.
- Leave out a question the user has already answered in the request.
- The window never replaces the two approvals that come later: the scene table, and the credit cost in rule 1.

A ready prompt file, a single change, one image or video, and one step on its own do not need this window.

## Try with images first

When videos are planned, tell the user in one or two lines: **making images in Flow is free, videos cost credits, and in the author's experience videos guided by an image you like come out better than videos made from text alone.** Only Flow's own 4K download of an image costs credits, and this skill does not use it unless the user asks (December 2026; Flow shows the price before it makes new images or videos).

Before the first video, make 3 test images from the planned scenes and show them. If the user does not like the look, change it here, while it is free. Then add the liked image to every message with videos ("Add to prompt") as the reference. Name the test images `test_1` to `test_3` and leave them out of the renaming and all later steps.

This is a tip and not a gate: if the user wants to go straight to video, do that.

## Start from a script

Nothing in this step spends credits. Write no prompt before the start window has been shown and answered or skipped, and generate nothing before the table is approved and the check prints `clean`.

1. **Collect the input.** The script is required. Narration audio and subtitles (SRT) are optional. Save the spoken words alone as `script.txt`, without headings or stage directions, because the check compares every word.
2. **Open [the start window](#the-start-window)** before writing anything.
3. **Set the style.** With no style chosen, select none in Flow's picker and append the natural look to **every** prompt: `natural photograph, realistic colors and textures, soft natural light, no stylized effect`. If the user's own text or reference image already describes a look, follow that instead. With a chosen style: if it still exists in Flow's own style picker (`+` in the prompt box, then Style), select it there, and look before every send that it is still selected. Otherwise append the library description to **every** prompt.
4. **Time the scenes.** Each scene shows the sentence being spoken at that moment.
   - *With an SRT:* use its real timings.
   - *With audio only:* take real timings from the audio. Ask for an SRT, or make a timed transcript with a speech-to-text tool the user has or agrees to install. Read the audio length with `ffprobe`.
   - *Without audio:* estimate from reading speed, about 2.5 words per second (words divided by 2.5 = seconds), and tell the user that it is an estimate. Set the timings again when the narration exists.
   - Scenes follow each other with no gap: the first starts at 0, each one holds through the pause until the next begins, and the last ends with the narration.
   - A long sentence can be split over several scenes and short ones can share a scene, but every script word belongs to exactly one scene.
   - A video scene is 3 to 15 seconds, and must fit the chosen model (see Durations and credits). Generate the video at the next length the model offers and trim it to the label in the edit; quote the price of the generated length.
5. **Show the "sentence -> scene" table and get approval.** One row per scene: number, sentence, what the picture shows, IMAGE or VIDEO, start-end, duration. Say whether the times are real or estimated, and wait for a yes. This approves the plan only; the credit question in rule 1 is still asked at generation.
6. **Write two files.**
   - `prompts.txt`: the prompt file, in the label format below, with the paragraph on the line directly under its label. If characters or symbols come back, put them in a shared "world vocabulary" block at the top.
   - `map.tsv`: one line per scene, `NNN<TAB>exact script words of that scene`.
7. **Run the check until it prints `clean`.** From the folder that holds the three files:

   ```bash
   python ~/.claude/skills/script-to-google-flow-image-video-generator/scripts/check_prompts.py --script script.txt --prompts prompts.txt --map map.tsv
   ```

   Use `python3` if `python` is not found. In Windows PowerShell write `$HOME` instead of `~`.

   Fix what it reports and run it again. If a fix changes the approved table, show the changed rows and get a new yes. Then go to the Workflow.

### What check_prompts.py checks

| Option | Meaning |
|---|---|
| `--prompts` | The prompt file. Always required. |
| `--script`, `--map` | The script and the map. Give both, or neither when there is no script. |
| `--srt subtitles.srt` | Also compares scene starts with the subtitle timings. Needs `--script` and `--map`. |
| `--audio-seconds 62.4` | Also compares the end of the last scene with the length of the narration, or of a music track, in seconds |
| `--selftest` | Runs the built-in test cases and needs no files |

- **Labels:** the format is right, numbers run 001, 002, 003 without a jump, and a paragraph follows each label.
- **Times:** each duration matches its time range and there is no gap or overlap between scenes (tolerance 0.15 s). Video scenes are 3 to 15 s.
- **Words:** the map covers the script word for word, in order. Capitals and punctuation are ignored. Every scene has one map row and no row is left over.
- **With `--srt`:** the subtitle words must equal the script words, and each scene starts within 1.5 s of the time its first word is spoken. The first scene is exempt, because it always starts at 0 even if music or silence comes before the voice. Subtitle tags are ignored, and a file with no subtitles in it is reported. Times inside a subtitle are spread evenly over its words.
- **With `--audio-seconds`:** the scenes end within 1 s of the audio length.
- **Without a script:** the labels, the times and `--audio-seconds` are checked, the words are not, and a clean result reads `clean (N scenes, labels and times only, no script to compare)`. Compare N with the approved table. If the user does have a script, that line means it was left out of the command: run it again with `--script` and `--map`.

Exit code 0 means clean, 1 means problems found, 2 means the options do not fit together or a file could not be read. It does not judge the prompts themselves, whether a picture suits its sentence, or the style: the approved scene table is for that.

## Start without a script

For an idea, a theme, a text that nobody will read aloud, a list of scenes, or prompts without labels. As with a script, nothing here spends credits, and nothing is generated before the table is approved and the check is clean.

1. **Take what the user has.** Do not write a script or a narration unless they ask. If there is narration but no written text, make a transcript first and use it as the script in [Start from a script](#start-from-a-script).
2. **Open [the start window](#the-start-window),** with the question about the number of scenes. Set the style as in step 3 of Start from a script.
3. **Show the scene table and get approval.** One row per scene: number, what the picture shows, IMAGE or VIDEO, start-end, duration. Use 6 seconds per scene unless the user wants another length, or fit the scenes to a music track they give. Keep video scenes at 3 to 15 seconds and at a length the chosen model offers. For a list of scenes or loose prompts, keep the user's order and wording, and point out what you add.
4. **Write `prompts.txt` only,** in the label format below. There is no `script.txt` and no `map.tsv`. Put each paragraph on the line directly under its label, and characters or symbols that come back in a shared "world vocabulary" block at the top.
5. **Run the check until it is clean:**

   ```bash
   python ~/.claude/skills/script-to-google-flow-image-video-generator/scripts/check_prompts.py --prompts prompts.txt
   ```

   With a music track, add `--audio-seconds` and its length. Then go to the Workflow; every step works the same.

If a script turns up later, write `script.txt` and `map.tsv` for the scenes that exist, set the times again, and run the full check.

## Change one thing

Change only what the user names and leave every other scene as it is. Show the old and the new wording side by side and get a yes before generating; the credit question in rule 1 comes on top of that.

| The user wants to change | Do this |
|---|---|
| The picture of one scene | Rewrite only that paragraph in `prompts.txt`, run the check, generate only that number |
| A detail in a finished image | Right-click the image, "Add to prompt", describe only the change and say that everything else stays |
| A detail in a finished video | The "Describe how to edit this video..." box. It shows no price and starts at once, so quote the estimate first (see Lessons learned) |
| A sentence of the script | Change it in `script.txt` and in its row of `map.tsv`. Generate again only if the picture no longer fits. With narration, that sentence has to be recorded again and the times set from the new audio. Without it, estimate that scene's time again and move the later ones. |
| The length of a scene, or a still into a video | Change the label. Without narration, move the times of the later scenes. With narration the total stays the same: take the time from a neighboring scene or split the scene, and run the check with `--srt` or `--audio-seconds`. A longer video has to be generated again. |
| The style | Every scene changes. Show one scene in the new style first, then quote the price for the rest. |

**Work in the video's existing Flow project** and do not create a new one; if you cannot find it, ask. Send only the changed scene and download only that item, for which its own download arrow is fine. Then upscale it as usual.

When a scene is generated again from its prompt, send the "world vocabulary" block, the style and any character reference with it, so that it matches its neighbors. For an edit of a finished image or video, describe only the change.

Save the new version next to the old one, for example `007_v2`, and let the user choose. Use the chosen version from then on, and keep the other file until the user says it can go. Then rebuild only the storyboard sheet with that scene, and the rough cut if there is one.

If the prompt file is not at hand, ask for the picture or its number in the Flow project; one change does not need the whole file.

## Run one step on its own

Each step of the [Workflow](#workflow) also works with files the user already has, as long as every name starts with its number (`001`, `002`, ...). If the names have no numbers, show the order you would give them and ask before renaming.

| Step | What it needs |
|---|---|
| Upscale | The images or videos |
| Check for gaps | The numbered files and the expected number of scenes |
| Storyboard | The numbered files. Type and time come from the prompt file; without one, label the sheets with number and type only. |
| Rough cut | The numbered files, and durations from the prompt file or from the user. Narration and subtitles are optional. |

## The prompt file

The prompt file is written in one of the two start steps above, or brought by the user. Each prompt has a label of the form `NNN | IMAGE or VIDEO | start-end | duration` (for example `001 | IMAGE | 00:00.0-00:06.0 | 6.0 s`), followed by a single paragraph. Prompts come in groups of 24 with blank lines between groups. A trailing `CHECK` line (a closing note, not a scene) is not a prompt. For a rough cut with sound you also need the narration audio track and, optionally, its subtitles.

If the file starts with a shared "world vocabulary" block (the characters, symbols and visual style used by every scene), paste that block before **every** group. Flow does not remember it between submissions.

## Workflow

1. **Generate.** Open `flow.google.com`, create a new project. If there are video scenes, begin with [Try with images first](#try-with-images-first). Put the vocabulary block plus one 24-prompt group on the clipboard (verify the clipboard content) and paste with Ctrl+V into the agent box (do not type long text). Prefix: "For each block, generate an IMAGE (16:9) or a silent VIDEO (6 seconds by default) by its label, tell me the credit cost, and wait for my approval. The number is a file name only: never write it inside the picture." Replace 16:9 with the aspect ratio the user chose, and give the video lengths if they are not 6 seconds. Show the cost to the user, wait for a yes, then press only Approve (the plain button, never "always approve"). If the displayed cost is 0 credits, skip the question and start.
2. **Rename.** Ask the agent to rename all items with their prompt number (001, 002, ...). It handles at most 24 items at a time, so use "Rename first 24" and "Rename remaining" in turn, then verify the list.
3. **Download.**
   - *Main route:* project menu, then download the project zip. It contains images at 1K and video at 720p. Upscale the images to 4K outside Flow (for example Real-ESRGAN 4x on a free cloud GPU notebook) and bring the videos to 1080p with `ffmpeg`. Keep the prompt number in every file name after upscaling.
   - *Backup route:* an optional Chrome extension that downloads the project's items, which the user starts with "download now" or schedules overnight. Only this route can deliver larger sizes directly; if a size is not available it falls back from 4K to 2K to 1K for images and from 1080p to 720p for video. Set images to 1K, the free size, and upscale them outside Flow as in the main route. Flow's own 4K download costs credits: use it only if the user asks for it and says yes to the question in rule 1, and never schedule it overnight without that yes. Without such an extension, use the main route.
   - *Cautions:* do not download files by hand in the browser. Do not download in parallel: Flow shows reCAPTCHA and "one upscale at a time" warnings. Files typically arrive in the Downloads folder as `NNN_hash.ext`.
4. **Check for gaps.** Count the numbered files and report missing numbers. Flow's own 4K upscale takes about 25 s per image (300 files is roughly 2 to 2.5 hours), so do not run upscales in parallel.
5. **Storyboard.** Make 640 px previews with `ffmpeg`, label each with number, type and time, and compose them into sheets of 24. Missing items appear as gray boxes. Keep prompt order. Display the finished sheets to the user (open or attach the images): two sheets of 24 for 48 items. If you also publish a design page, set it to fill the page rather than using a canvas view, because the canvas view disappears in the side panel.
6. **Rough cut.** Write a Python script that drives `ffmpeg` and:
   - take durations from the prompt labels;
   - use lightweight 1920 px preview copies (4K freezes low-memory machines);
   - cut audio from the narration track with the same time ranges and check it against the subtitle timings; without narration audio, make a silent preview from the label durations and tell the user that it is silent, or lay a music track under it if the user gives one;
   - add a gentle Ken Burns move with 0.25 s fade in and out, and keep videos muted;
   - write a preview video file, check its length with `ffprobe` against the narration (or against the label durations if there is none), look at frames from it, and then show it to the user.
   By default only this preview is made, with no final render, and large files are not copied to cloud storage; switch to full-resolution files only if the user asks for a final render.

## One image or one video

No script, table or prompt file is needed. Ask for the aspect ratio if it is not clear.

Prerequisites: Chrome is open, the user is logged in to Flow, and the browser automation is connected. For "generate this one image": open a project, give the prompt to the agent (if you name the image, add that the code is a file name only and must not be written in the picture), start it if it costs 0 credits, download the image when done (project menu or the optional extension), upscale it to 4K outside Flow if needed, and show the result. For one video, suggest [trying with images first](#try-with-images-first), agree on the length, the aspect ratio and the model, then quote the price and wait for a yes; bring the video to 1080p with `ffmpeg`. It is not instant: an image takes about 10-20 s to generate, plus upscaling time.

## Durations and credits (a snapshot)

Prices and models change, so this is a snapshot of what Flow showed when we checked (November 2026). The rule above still holds: read the price Flow displays, quote it, and ask before generating.

- **Omni 1.2 Flash:** 3 to 15 seconds, second by second. Flow's own model description lists it as the best quality model (picture quality, smoothness of motion, consistency over time, fidelity to a reference image).
- **Veo 3.1 Lite, Fast and Quality:** 4, 6 or 8 seconds only. Flow describes Veo 3.1 Quality as the best of the Veo family and the Omni models as better overall.
- **Video Extension** lengthens an existing video second by second.

Credits for Omni 1.2 Flash at 720p: 3 s = 9, 4 s = 12, 5 s = 15, 6 s = 18, 7 s = 21, 8 s = 24, 9 s = 27, 10 s = 30, 11 s = 36, 12 s = 42, 13 s = 48, 14 s = 54, 15 s = 60 (the price per second rises above 10 seconds). At 360p the price per second is lower (6 s = 6 credits, 15 s = 20). Veo 3.1 at 720p is a fixed price per generation: Lite 5, Fast 10, Quality 100.

Generate video at 720p (Flow's download gives the 720p original, not a scaled version) and bring it to 1080p afterwards with `ffmpeg` (so the 1080p video is an upscale of the 720p original); always show the user the model, the duration and the total credits before generating, and never generate without approval.

## Lessons learned

- **A code in the request can end up in the picture.** When you ask Flow for several named images, say that the code is a file name only and must never be written inside the picture. Without that line it happened in 3 of 48 images. Look for stray codes when you check the storyboard, and make the affected images again.
- The Flow agent handles 24 items per run, and the bottom strip shows only that group.
- Local upscaling on a weak laptop gave poor or unusable results: plain `ffmpeg` Lanczos scaling took 1.7 s but looked low quality, and Real-ESRGAN on an integrated GPU took 103 s per image and left a black band. Use a free cloud GPU notebook instead (a paid cloud GPU would be about $0.005 per image).
- A separate automated browser (Playwright) never finished Flow's own upscale step; the real Chrome profile worked.
- Browser tabs freeze with lots of media. If screenshots time out, read the page text or use JavaScript, then reload.
- **Splatter and confetti come from the wording.** A style block with "rough sponge-spatter edges", or a prompt with "sparks, flung paint lines, scattered streaks", produces splatter. Write "clean painted edges, no splatter, no confetti, no scattered specks; dusty paper grain on every surface" into the style block and describe marks as drawn with a single brush stroke.
- **Colors come out darker than the hex you write.** An orange background requested as `#E4572E` measured about `#B35F3C` to `#BE653D`. Correcting the tone with an edit command ("lighter orange") did not work (measured, and credits were spent), so do not spend credits on tone corrections; approve the first tone you like.
- **Fixing a video.** The "Describe how to edit this video..." box on the video page produces a corrected version of the same video (it fixed confetti artifacts). It starts without a credit prompt (about 15 credits for 5 seconds in our run), so quote the cost to the user before you press it; the box shows no price, so give the table estimate and say it is an estimate. Download through the arrow, then "720p Original size" (free); the file is named `NAME_<code>.mp4`, so give it its prompt number again afterwards.
- **The chat panel.** Use "New session" at the top of the panel for a new chat session inside the same project (not a new project). Paste a long prompt through the clipboard (`Set-Clipboard` then Ctrl+V on Windows). Enter may not send; click the arrow at the bottom right. Several image prompts in a row work in the same session, an image name is given by writing "name it X" in the prompt, images were free in our run (Nano Banana 2.1), and 3 images took about a minute.
- **Side by side comparison.** The Images tab lists new images first, from left to right, newest to oldest. Capture a region with zoom and save it to disk, label the pieces with PIL, and show the result to the user.
- **Batch generation.** 12 scenes in one message worked without problems (24 items is the maximum per run, 12 was the size we proved) and took about 90 to 120 seconds. When the style or a character comes from a reference image, every message needs its REFERENCE: a single collage reference (for example 4 liked examples in one JPG in Uploads, right-click, "Add to prompt"), or a character reference (Characters, the character, right-click, "Add to prompt"). The reference drops out of the prompt after every send, so add it again in every message. In that case a generation without its reference counts as invalid. If the style comes from Flow's picker or from a written description and no character reference is used, no reference image is needed.
- **Matching images to prompt numbers.** With several prompts in one message Flow does not rename the images to your numbers; it titles them from the content (the "name it X" trick above works for a single image), so the numbering comes from this matching. The `<img alt>` of the chat gallery carries the full prompt, so take a unique 50 character fingerprint from each scene's prompt and match it by scrolling the chat (the gallery shows at most about 6 thumbnails per message). Regenerate the missing ones in messages of 6 or fewer, and say again in each message that the code is a file name only and must not be written in the picture.
- **Browser traps.** A project page with hundreds of media can freeze the renderer: `screenshot` times out but `find` and JavaScript still work, so continue with reference-based clicks. JavaScript calls last about 45 seconds at most, so start long loops without awaiting them, and a JavaScript item is not accepted inside a `browser_batch`. A `fetch` to a localhost address hangs in Chrome (a local network permission); to get a file, use `fetch(src)`, then a blob and an `a[download]` link to save it into Downloads (webp at 1376x768 in our run). Strings that contain URLs or cookies are blocked as tool results, so do the matching inside the page.
