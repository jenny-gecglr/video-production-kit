---
name: render-disk-safety
description: Check free disk space before a video render, delete intermediate render files only after the final video is verified and the user confirms, and keep just the latest dated copy of a file in a shared folder. Use before a long render, when a disk is filling with render files, or when publishing a newer version of a file.
---

# render-disk-safety

Nothing is deleted on a guess. List first, ask, then apply.

## Setup check (first run)

| Tool | Check command | If missing |
|---|---|---|
| Python 3 | `python --version` | Install Python 3 |
| ffmpeg and ffprobe | `ffmpeg -version` and `ffprobe -version` | Install ffmpeg; needed for `clean` |
| The tool works here | `python ~/.claude/skills/render-disk-safety/scripts/selftest.py` ends with `SELFTEST OK` | Do not delete anything with it until it passes |

## Steps

### Before a render
1. `python ~/.claude/skills/render-disk-safety/scripts/render_disk.py gate --path <render folder> --min-gb 40`
2. Exit code 3 means do not start. Tell the user the free space and what is needed. Do not free space on your own.

### After a render
1. Do not clean up yet. Tell the user where the final video is.
2. **Gate: ask "Has the video been uploaded or delivered?"** If no, stop here.
3. List, without `--apply`: `python ~/.claude/skills/render-disk-safety/scripts/render_disk.py clean --work <work> --final <final> --concat-list <list> --pattern "<intermediates>" --keep <folder>`
4. If it says REFUSED, report the reason. Do not loosen the checks to get past it.
5. **Gate: show the file list and size, say it cannot be undone, and ask whether to delete it.**
6. Only after a yes, run the same command with `--apply --published`.

### Publishing a newer version
1. `python ~/.claude/skills/render-disk-safety/scripts/render_disk.py publish <file> <folder>`
2. **Gate: show the "add" and "remove" lines and ask.**
3. Only after a yes, add `--apply`.

## Never

- Never pass `--published` because a render finished. It is the user's statement, not yours.
- Never call `clean --apply` from a render script or a scheduled job.
- Never add `--quick`, `--no-audio` or a larger `--tolerance` just to make a refusal go away.
- Never delete render files by hand to work around the tool.
- Never widen `--pattern` or `--also-prefix` beyond what the user saw in the list.
