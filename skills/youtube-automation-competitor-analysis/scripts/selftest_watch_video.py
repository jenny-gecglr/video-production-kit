#!/usr/bin/env python3
"""Self-test of watch_video.py and check_frames.py on fixtures built here, with a broken case per rule.

  python -I -X utf8 selftest_watch_video.py

The model CLI is replaced by a stand-in program, so nothing is uploaded and no account
is needed. ffmpeg and ffprobe are required: a short test video is generated with them.

Prints "SELFTEST OK n/n" and exits 0, or lists the failed cases and exits 1.
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import watch_video  # noqa: E402

# Behaviour is chosen by the MODE variable.
FAKE = r'''
import json, os, sys
a = sys.argv[1:]
assert a[0] == "-p" and a[2] == "--add-dir" and a[4] == "--print-timeout" and a[5].endswith("s")
prompt, folder, mode = a[1], a[3], os.environ.get("MODE", "good")
with open(os.environ["CALLS"], "a") as handle:
    handle.write(os.path.basename(folder) + "\n")
flag = os.path.join(folder, "seen")
if mode == "exit":
    sys.stderr.write("not signed in")
    sys.exit(3)
if mode == "empty":
    sys.exit(0)
if mode == "flaky" and not os.path.exists(flag):
    open(flag, "w").close()
    sys.exit(0)
assert "a test pattern" in prompt
when = "start" if mode == "nostamp" else "0:05-0:15"
print("| time | said | screen | transition |\n|---|---|---|---|")
print("| %s | a | b | none |" % when)
print("| 0:20-0:30 | c | d | cut |\n\nCuts: 1")
'''


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    return path


def read_bytes(path):
    with open(path, "rb") as handle:
        return handle.read()


def read(*parts):
    with io.open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


def main():
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("SELFTEST cannot run: ffmpeg and ffprobe are needed")
        return 1
    results = []

    def truth(name, value, detail="condition was false"):
        results.append((name, bool(value), detail))

    def case(name, got, code, *needles):
        truth(name, got[0] == code and all(n in got[1] for n in needles), "exit %s: %s" % (got[0], got[1][-700:]))

    with tempfile.TemporaryDirectory() as tmp:
        fake = write(os.path.join(tmp, "fake_cli.py"), FAKE)
        calls = os.path.join(tmp, "calls.txt")
        video = os.path.join(tmp, "test.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        "testsrc=duration=105:size=160x90:rate=5", "-f", "lavfi", "-i", "sine=duration=105",
                        "-shortest", "-pix_fmt", "yuv420p", video], check=True)

        def run(script, *args, mode="good"):
            env = dict(os.environ, MODE=mode, CALLS=calls)
            done = subprocess.run([sys.executable, "-B", os.path.join(HERE, script)] + [str(a) for a in args],
                                  capture_output=True, text=True, encoding="utf-8", env=env)
            return done.returncode, done.stdout + done.stderr

        def watch(work, mode="good", *extra):
            return run("watch_video.py", video, work, "--segment", "30", "--subject", "a test pattern",
                       "--cli", fake, "--stagger", "0", *extra, mode=mode)

        def called():
            text = read(calls) if os.path.exists(calls) else ""
            write(calls, "")
            return text.split()

        work = os.path.join(tmp, "work")
        case("watches every piece", watch(work), 0, "cut into 4 pieces", "4 of 4 jobs")
        pieces = json.loads(read(work, "pieces.json"))["pieces"]
        truth("pieces have the requested length", [round(p["start"]) for p in pieces] == [0, 30, 60, 90], str(pieces))
        timeline = read(work, "timeline.md")
        truth("times are shifted by the piece start",
              "| 0:35-0:45 |" in timeline and "| 1:20-1:30 |" in timeline, timeline)
        called()
        case("second run sends nothing", watch(work), 0, "already done")
        truth("no job was called again", called() == [])
        os.remove(os.path.join(work, "out", "piece001.txt"))
        watch(work)
        truth("only the missing piece is sent", called() == ["piece001"])

        case("check frames", run("check_frames.py", video, work, "--count", "4"), 0, "wrote 4 frames")
        truth("frame table has an empty verdict column", "| Correct? |" in read(work, "check", "CHECK.md"))
        case("check needs a timeline", run("check_frames.py", video, os.path.join(tmp, "none")), 2, "need the video")

        case("empty answers are retried", watch(os.path.join(tmp, "flaky"), "flaky"), 0, "try 2", "4 of 4 jobs")
        called()
        dead = os.path.join(tmp, "dead")
        case("three failures stop the run", watch(dead, "empty", "--workers", "1", "--segment", "30"), 1,
             "the first 3 jobs failed", "missing pieces")
        truth("failed pieces are marked in the timeline", read(dead, "timeline.md").count("NOT WATCHED") == 4)
        truth("the fourth job was never sent", "piece003" not in called())
        called()
        case("CLI error is shown", watch(os.path.join(tmp, "err"), "exit", "--attempts", "1"), 1, "exit 3 not signed in")
        nostamp = os.path.join(tmp, "nostamp")
        case("rows without a time are flagged", watch(nostamp, "nostamp"), 0)
        truth("flagged rows carry the piece start", "start after 0:30" in read(nostamp, "timeline.md"))
        case("other segment length is refused", watch(work, "good", "--segment", "40"), 2, "another video")
        # same name and same byte count, different content: must not reuse the old pieces
        twin = os.path.join(tmp, "twin", "test.mp4")
        os.makedirs(os.path.dirname(twin))
        shutil.copyfile(video, twin)
        with open(twin, "r+b") as handle:
            handle.seek(os.path.getsize(twin) // 2)
            byte = handle.read(1)
            handle.seek(-1, 1)
            handle.write(bytes([byte[0] ^ 0xFF]))
        truth("the twin has the same name and size but other content",
              os.path.getsize(twin) == os.path.getsize(video) and read_bytes(twin) != read_bytes(video))
        called()
        case("same name and size but other content is refused",
             run("watch_video.py", twin, work, "--segment", "30", "--subject", "a test pattern", "--cli", fake,
                 "--stagger", "0"), 2, "another video")
        truth("the twin was never sent to the model", called() == [])
        case("the real video still continues", watch(work), 0, "already done")
        old_work = os.path.join(tmp, "old_work")
        shutil.copytree(work, old_work)
        index = os.path.join(old_work, "pieces.json")
        data = json.loads(read(index))
        data["source"].pop("sha1", None)
        write(index, json.dumps(data))
        case("a folder from an older version is refused", watch(old_work), 2, "older version")
        case("missing video", run("watch_video.py", "nope.mp4", work, "--cli", fake), 2, "no such video")
        case("missing CLI", run("watch_video.py", video, os.path.join(tmp, "nocli"), "--cli", "no-such-program"), 2,
             "model CLI not found")
        case("segment too short", run("watch_video.py", video, work, "--segment", "5", "--cli", fake), 2, "at least 30")

        truth("short last piece needs fewer rows", watch_video.rows_needed(40) == 1 and watch_video.rows_needed(260) == 6)
        truth("header is not counted as a row",
              len(watch_video.table_rows("| a | b |\n|---|---|\n| 1 | 2 |\ntext")) == 1)
        truth("a repeated table is taken once",
              len(watch_video.table_rows("| a |\n|---|\n| 1 |\n\nagain\n| a |\n|---|\n| 1 |")) == 1)

    failed = [(n, d) for n, ok, d in results if not ok]
    for name, detail in failed:
        print("FAILED %s -> %s" % (name, detail))
    print("SELFTEST %s %d/%d" % ("OK" if not failed else "FAILED", len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
