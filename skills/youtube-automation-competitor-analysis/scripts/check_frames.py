#!/usr/bin/env python3
"""Pull still frames at timeline times, so the model's rows can be compared with the video.

  python -I -X utf8 check_frames.py <video file> <work folder> [--count 12]

Writes <work folder>/check/*.jpg and <work folder>/check/CHECK.md with one row per frame:
the time, what the model said, and an empty column for you (or a second reader).
The frames are spread over the whole timeline; the first 10 seconds and the last 30
seconds are always included.
"""
import argparse
import os
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I does not add it
import model_jobs as jobs  # noqa: E402
import watch_video as watch  # noqa: E402


def timed_rows(timeline):
    """(start second, end second or None, row) for timeline rows that begin with a time."""
    found = []
    for row in watch.table_rows(timeline):
        times = [int(m) * 60 + int(s) for m, s in watch.TIME.findall(row.split("|")[1])]
        if times:
            found.append((times[0], times[1] if len(times) > 1 else None, row))
    return found


def choose(rows, count):
    last_start = rows[-1][0]
    fixed = [i for i, r in enumerate(rows) if r[0] < 10] or [0]
    fixed = fixed[:1] + [i for i, r in enumerate(rows) if r[0] >= last_start - 30][-1:]
    step = (len(rows) - 1) / max(1, count - 1)
    spread = [round(i * step) for i in range(count)]
    chosen = list(dict.fromkeys(fixed + spread))[:max(count, 2)]
    return [rows[i] for i in sorted(chosen)]


def main(argv=None):
    jobs.utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video")
    parser.add_argument("work")
    parser.add_argument("--count", type=int, default=12, help="how many frames (default 12)")
    args = parser.parse_args(argv)
    try:
        timeline = os.path.join(args.work, "timeline.md")
        if not os.path.isfile(args.video) or not os.path.isfile(timeline):
            raise jobs.InputError("need the video file and a timeline.md made by watch_video.py")
        rows = timed_rows(jobs.read(timeline))
        if not rows:
            raise jobs.InputError("no rows with m:ss times in the timeline")
        length = watch.duration(args.video)
        folder = os.path.join(args.work, "check")
        shutil.rmtree(folder, ignore_errors=True)
        os.makedirs(folder)
        table = ["# Frame check", "", "Open each picture and write yes, no or partly in the last column.", "",
                 "| Time | Picture | What the model said | Correct? |", "|---|---|---|---|"]
        written = 0
        for number, (start, end, row) in enumerate(choose(rows, args.count), 1):
            at = (start + end) / 2 if end else start + 1
            at = max(0, min(at, length - 0.5))
            name = "frame%02d_%s.jpg" % (number, watch.clock(at).replace(":", "m"))
            subprocess.run([watch.tool("ffmpeg"), "-y", "-loglevel", "error", "-ss", "%.2f" % at, "-i", args.video,
                            "-frames:v", "1", "-vf", "scale=640:-2", os.path.join(folder, name)],
                           capture_output=True)
            if not os.path.exists(os.path.join(folder, name)):
                table.append("| %s | no frame | %s | |" % (watch.clock(at), said(row)))
                continue
            written += 1
            table.append("| %s | %s | %s | |" % (watch.clock(at), name, said(row)))
        jobs.write(os.path.join(folder, "CHECK.md"), "\n".join(table) + "\n")
    except jobs.InputError as error:
        print(error)
        return 2
    print("wrote %d frames and CHECK.md to %s" % (written, folder))
    return 0 if written else 1


def said(row):
    return " / ".join(c.strip() for c in row.strip().strip("|").split("|")[1:])


if __name__ == "__main__":
    sys.exit(main())
