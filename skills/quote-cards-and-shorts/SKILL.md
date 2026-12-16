---
name: quote-cards-and-shorts
description: Make quote cards and short vertical videos from your own pictures without reusing an image or overwriting a file; use when the user asks for a quote card, a reel, a short or a vertical video with text.
---

# quote-cards-and-shorts

Three tools: an image picker that never offers a used picture, a quote card renderer and a vertical video builder. All run locally. Nothing is uploaded or published by this skill.

## Setup check (first run)

| Tool | Check | If missing |
|---|---|---|
| Python 3.8+ | `python --version` | Ask the user to install it |
| Pillow | `python -c "import PIL; print(PIL.__version__)"` | `python -m pip install Pillow` |
| FFmpeg and ffprobe (video only) | `ffmpeg -version` and `ffprobe -version` | Ask the user to install FFmpeg |
| A font | Georgia or DejaVu Serif is found automatically | Ask for a `.ttf` file and pass `--font` |
| The tools work | `python ~/.claude/skills/quote-cards-and-shorts/scripts/selftest.py` ends with `SELFTEST OK` | Stop and report the failing case |
| Image library and jobs folder | One folder with all pictures, one folder that receives a subfolder per piece | Ask the user which; do not guess |

## Steps

1. **Pick the images.** One new job folder per piece.

   ```
   python ~/.claude/skills/quote-cards-and-shorts/scripts/pick_images.py <library> --used <jobs> --need 4 --copy-to <jobs>/<date_topic>/images
   ```

   Exit code 3 means there are not enough unused images: **stop** and tell the user. Do not reuse one and do not generate new ones without being asked. Copying marks the images as used; if the user drops the piece, ask before removing the copies.

2. **Write the text.** Offer the user 3 candidate lines for a card, or a scene-by-scene table for a video (seconds, picture, text). **Gate: the user picks or says "text ok".** Do not change their wording afterwards without asking.

3. **Card:**

   ```
   python ~/.claude/skills/quote-cards-and-shorts/scripts/quote_card.py <image> <job>/card.jpg "Line one" "Line two"
   ```

4. **Video:** write `storyboard.json` in the job folder, then render the sheet only:

   ```
   python ~/.claude/skills/quote-cards-and-shorts/scripts/make_reel.py <job>/storyboard.json --sheet <job>/sheet.jpg
   ```

   Open the sheet yourself (cut-off faces, text over a face, wrong order), then show it. **Gate: "storyboard ok".**

5. **Assemble** and read the measured line:

   ```
   python ~/.claude/skills/quote-cards-and-shorts/scripts/make_reel.py <job>/storyboard.json --out <job>/reel.mp4
   ```

   Report `VERIFY OK` or each problem. **Gate: the user watches the file and says "video ok".**

6. **Publishing is the user's action.** Do not upload or post unless the user asks for that exact file, place and time. Remind them of the platform's disclosure rules for AI-generated pictures.

## Storyboard keys

Top: `accent`, `voice`, `music`, `scenes`. Scene: `seconds` (0.6 to 60, required), `image` or `video` (neither means a black card), `lines`, `fit` (`crop` or `blur`), `focus` (0 to 1), `text_y` (0 to 1, default 0.78), `font_size` (at 1080 px width, default 60), `label`.

## Never

- Never write over an existing file, and never edit files in the image library.
- Never reuse a picture because the library ran out.
- Never add a logo, a mascot or a page name the user did not ask for.
- Never use music, pictures or wording the user has no right to use.
- Never copy another creator's script or layout.
- Never report a video as good without opening the sheet and reading the verify line.
