---
name: scene-list-to-video
description: Turn pictures, clips and a narration into a video from a JSON scene list with ffmpeg, with per-scene caching and chapter previews. Use when someone wants to assemble, preview or re-edit a picture-based or narrated video without a video editor.
---

# scene-list-to-video

One scene is one cached clip. Edit the JSON, preview, ask, and only then render the final video.

## Setup check (first run)

| Tool | Check command | If missing |
|---|---|---|
| Python 3 | `python --version` | Install Python 3 |
| ffmpeg and ffprobe | `ffmpeg -version` and `ffprobe -version` | Install ffmpeg and open a new terminal |
| The compiler works here | `python ~/.claude/skills/scene-list-to-video/scripts/selftest.py` ends with `SELFTEST OK` | Read the FAIL lines; do not use it until it passes |

## Steps

1. **Collect the material.** Pictures (backgrounds, transparent PNG layers), video clips, the narration file, the target size and the chapter list. Do not invent missing files.
2. **Write `movie.json`** next to the material. The key tables are in `README.md`. Take each scene's `duration` from the narration timing. Keep at most three moving layers in a scene.
3. **Check it:** `python ~/.claude/skills/scene-list-to-video/scripts/scene_compiler.py movie.json --out build --check`
4. **Preview one chapter:** add `--chapter NAME` instead of `--check`. Look at a few frames yourself before showing it.
5. **Gate: ask the user to approve the chapter.** Change only what they ask for, then preview again.
6. **Preview the whole video:** the same command without `--chapter`.
7. **Gate: ask "Shall I start the final render?"** State the resolution and the number of scenes that will be rendered. Wait for a clear yes to that question.
8. **Final render:** `python ~/.claude/skills/scene-list-to-video/scripts/scene_compiler.py movie.json --out build --final --approve-final`
9. **Report** the output path, its length and how many scenes were rendered.

## Never

- Never pass `--approve-final` without a yes to the final render in the current conversation. Approval of a preview is not that yes.
- Never delete the build folder, old clips or source files without asking.
- Never overwrite the user's original pictures or audio.
- Never say the video looks right without having looked at frames from it.
