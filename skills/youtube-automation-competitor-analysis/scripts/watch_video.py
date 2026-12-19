#!/usr/bin/env python3
"""Let a multimodal model CLI watch a local video piece by piece and build one timeline.

  python -I -X utf8 watch_video.py <video file> <work folder> [--subject "a cooking video"]

Steps: cut the video into pieces (ffmpeg), give each piece to the model with the prompt,
then shift every piece's times by its start and write <work folder>/timeline.md.
Run it again to continue: finished pieces are not sent again.

Exit codes: 0 all pieces done, 1 some pieces missing, 2 input error.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # python -I does not add the script folder itself
import model_jobs as jobs  # noqa: E402

DEFAULT_PROMPT = os.path.join(HERE, "..", "reference", "video-watch-prompt.txt")
TIME = re.compile(r"(?<![\d:])(\d{1,3}):([0-5]\d)(?![\d:])")


def tool(name):
    found = shutil.which(name)
    if not found:
        raise jobs.InputError("%s not found on PATH (it comes with ffmpeg)" % name)
    return found


def duration(path):
    done = subprocess.run([tool("ffprobe"), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                          capture_output=True, text=True)
    try:
        return float(done.stdout.strip())
    except ValueError:
        raise jobs.InputError("ffprobe cannot read %s" % path)


def fingerprint(path):
    """SHA-1 of the whole file, read in 1 MB parts. Two different videos can share a name and a size."""
    digest = hashlib.sha1()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def split(video, work, seconds, log):
    """Cut into pieces of the given length. pieces.json is written only after a complete cut."""
    index = os.path.join(work, "pieces.json")
    source = {"file": os.path.basename(video), "bytes": os.path.getsize(video), "segment": seconds,
              "sha1": fingerprint(video)}
    if os.path.exists(index):
        saved = json.loads(jobs.read(index))
        if "sha1" not in saved["source"]:
            raise jobs.InputError("%s was cut by an older version that did not record the video's content; "
                                  "use a new work folder" % work)
        if saved["source"] != source:
            raise jobs.InputError("%s belongs to another video (different name, content or size) or segment length; use a new work folder" % work)
        return saved["pieces"]
    temp = os.path.join(work, "cut")
    shutil.rmtree(temp, ignore_errors=True)
    os.makedirs(temp)
    # A key frame at every boundary makes the pieces the requested length.
    done = subprocess.run(
        [tool("ffmpeg"), "-y", "-loglevel", "error", "-i", video, "-vf", "scale=-2:'min(480,ih)'",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "30", "-force_key_frames",
         "expr:gte(t,n_forced*%d)" % seconds, "-c:a", "aac", "-b:a", "64k", "-f", "segment",
         "-segment_time", str(seconds), "-reset_timestamps", "1", os.path.join(temp, "p%03d.mp4")],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    made = sorted(glob.glob(os.path.join(temp, "p*.mp4")))
    if done.returncode != 0 or not made:
        raise jobs.InputError("ffmpeg could not cut the video: %s" % done.stderr.strip()[-300:])
    pieces, start = [], 0.0
    for number, path in enumerate(made):
        length = duration(path)
        if pieces and length < 1:  # a sliver left over at the very end
            continue
        name = "piece%03d" % number
        os.makedirs(os.path.join(work, "in", name), exist_ok=True)
        os.replace(path, os.path.join(work, "in", name, name + ".mp4"))
        pieces.append({"name": name, "start": round(start, 2), "seconds": round(length, 2)})
        start += length
    shutil.rmtree(temp, ignore_errors=True)
    jobs.write(index, json.dumps({"source": source, "pieces": pieces}, indent=1))
    log("cut into %d pieces" % len(pieces))
    return pieces


def table_rows(text):
    """Data rows of the first Markdown table in an answer (header and separator rows excluded).

    A model sometimes repeats the table in the same answer; only the first one counts.
    """
    lines = [line.strip() for line in text.splitlines()]
    rows = []
    for number, line in enumerate(lines):
        if rows and not line.startswith("|"):
            break
        if not line.startswith("|") or set(line) <= set("|-: "):
            continue
        following = lines[number + 1] if number + 1 < len(lines) else ""
        if following.startswith("|") and "-" in following and set(following) <= set("|-: "):
            continue
        rows.append(line)
    return rows


def rows_needed(seconds):
    """One row per 30 s is the least accepted, between 1 and 6, so a short last piece can pass."""
    return max(1, min(6, int(seconds // 30)))


def check_for(seconds):
    need = rows_needed(seconds)

    def problem(answer):
        found = len(table_rows(answer))
        return "" if found >= need else "table has %d rows, need %d" % (found, need)
    return problem


def clock(seconds):
    return "%d:%02d" % divmod(int(seconds), 60)


def shift_row(row, start):
    """Add the piece start to the times in the first cell. Returns (row, shifted?)."""
    parts = row.split("|")
    cell, count = TIME.subn(lambda m: clock(int(m.group(1)) * 60 + int(m.group(2)) + start), parts[1])
    if not count and start:
        cell = " %s after %s " % (parts[1].strip(), clock(start))
    parts[1] = cell
    return "|".join(parts), bool(count)


def merge(work, pieces):
    header, lines, notes, unshifted = "", [], [], 0
    for piece in pieces:
        path = os.path.join(work, "out", piece["name"] + ".txt")
        span = "%s to %s" % (clock(piece["start"]), clock(piece["start"] + piece["seconds"]))
        if not os.path.exists(path):
            lines.append("| %s | NOT WATCHED |" % span)
            continue
        text = jobs.read(path)
        rows = table_rows(text)
        for row in rows:
            moved, ok = shift_row(row, piece["start"])
            unshifted += not ok
            lines.append(moved)
        all_lines = text.splitlines()
        if not header:
            for number, line in enumerate(all_lines[:-1]):
                below = all_lines[number + 1].strip()
                if line.strip().startswith("|") and below and set(below) <= set("|-: "):
                    header = line.strip() + "\n" + below
                    break
        rest = "\n".join(l for l in all_lines if not l.strip().startswith("|")).strip()
        if rest:
            notes.append("### %s\n\n%s" % (span, rest))
    parts = ["# Timeline", "",
             "Made by a model watching the video. Treat every row as unchecked until you compare it with the video.",
             "Times in the first column are video times. Times written in other cells or in the notes count from the start of the piece.", ""]
    if unshifted:
        parts += ["%d row(s) had no m:ss time; they carry the piece start instead." % unshifted, ""]
    parts += [header] if header else []
    parts += lines
    if notes:
        parts += ["", "## Notes per piece", ""] + notes
    jobs.write(os.path.join(work, "timeline.md"), "\n".join(parts) + "\n")


def main(argv=None):
    jobs.utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video", help="local video file")
    parser.add_argument("work", help="folder for pieces, answers, log and timeline")
    parser.add_argument("--segment", type=int, default=260, help="piece length in seconds (default 260)")
    parser.add_argument("--prompt", default=DEFAULT_PROMPT, help="prompt file; {subject} is replaced")
    parser.add_argument("--subject", default="a YouTube video", help="what the video is, one short phrase")
    jobs.add_runner_options(parser, timeout=600)
    args = parser.parse_args(argv)
    try:
        if not os.path.isfile(args.video):
            raise jobs.InputError("no such video file: %s" % args.video)
        if args.segment < 30:
            raise jobs.InputError("--segment must be at least 30 seconds")
        try:
            prompt = jobs.read(args.prompt).replace("{subject}", args.subject)
        except (OSError, UnicodeDecodeError) as error:
            raise jobs.InputError("cannot read the prompt file: %s" % error)
        os.makedirs(args.work, exist_ok=True)
        log = jobs.Log(args.work)
        pieces = split(args.video, args.work, args.segment, log)
        pending = [{"name": p["name"], "folder": os.path.abspath(os.path.join(args.work, "in", p["name"])),
                 "prompt": prompt + "\nThe clip file in this folder: %s.mp4" % p["name"],
                 "out": os.path.join(args.work, "out", p["name"] + ".txt"), "problem": check_for(p["seconds"])}
                for p in pieces]
        missing = jobs.run_jobs(pending, args, log)
        merge(args.work, pieces)
    except jobs.InputError as error:
        print(error)
        return 2
    log("timeline: %s" % os.path.join(args.work, "timeline.md"))
    if missing:
        log("missing pieces: %s (run the same command again)" % ", ".join(missing))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
