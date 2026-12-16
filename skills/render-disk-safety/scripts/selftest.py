#!/usr/bin/env python3
"""Test render_disk.py. Everything is created, and deleted, inside one temporary folder.

Each safety rule gets a case that tries to break it; after every refusal the test
checks that the intermediate files are still there. Needs ffmpeg and ffprobe.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TOOL = Path(__file__).resolve().parent / "render_disk.py"
results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    if not ok:
        print(f"FAIL {name} {detail}")


def cli(*args):
    c = subprocess.run([sys.executable, "-B", str(TOOL)] + [str(a) for a in args],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return c.returncode, c.stdout + c.stderr


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + [str(a) for a in args], check=True)


def video(path, seconds, audio=True, width=160):
    args = ["-f", "lavfi", "-i", f"testsrc2=s={width}x90:r=10:d={seconds}"]
    if audio:
        args += ["-f", "lavfi", "-i", f"sine=d={seconds}", "-c:a", "aac", "-shortest"]
    ffmpeg(*args, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path)


def names(folder):
    return sorted(p.relative_to(folder).as_posix() for p in Path(folder).rglob("*") if p.is_file())


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("error: ffmpeg and ffprobe must be on PATH", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="render_selftest_", ignore_cleanup_errors=True) as tmp:
        root = Path(tmp).resolve()
        work = root / "work"
        for sub in ("runs", "clips"):
            (work / sub).mkdir(parents=True)
        video(work / "runs" / "R_1.mp4", 2)
        video(work / "runs" / "R_2.mp4", 2)
        video(work / "clips" / "S1.mp4", 1)
        (work / "list.txt").write_text("file 'runs/R_1.mp4'\nfile 'runs/R_2.mp4'\n", encoding="utf-8")
        final = root / "final.mp4"
        video(final, 4)
        video(root / "silent.mp4", 4, audio=False)
        video(root / "short.mp4", 1)
        good = final.read_bytes()
        (root / "cut.mp4").write_bytes(good[:len(good) // 2])
        damaged = bytearray(good)
        for i in range(len(damaged) // 2, len(damaged) // 2 + 6000):
            damaged[i] = (i * 37) % 256
        (root / "damaged.mp4").write_bytes(damaged)
        before = names(work)

        # ---- gate
        code, out = cli("gate", "--path", root / "not" / "yet" / "made", "--min-gb", 0)
        check("gate passes", code == 0 and "space ok" in out, out)
        code, out = cli("gate", "--path", root, "--min-gb", 10 ** 9)
        check("gate stops with exit 3", code == 3 and "NOT ENOUGH" in out, out)

        # ---- clean: listing and every refusal
        def clean(final_file=final, *extra, work_dir=work, patterns=("runs/*.mp4",),
                  length=("--concat-list", work / "list.txt")):
            args = ["clean", "--work", work_dir, "--final", final_file]
            for p in patterns:
                args += ["--pattern", p]
            return cli(*args, *length, *extra)

        code, out = clean()
        check("default only lists", code == 0 and "DRY RUN: 2 files" in out and names(work) == before, out)

        def refused(name, expect, result):
            code, out = result
            check(name, code == 2 and expect in out and names(work) == before, f"(exit {code}) {out}")

        refused("apply needs published", "--published", clean(final, "--apply"))
        refused("published alone needs a real final", "not found", clean(root / "nope.mp4", "--apply", "--published"))
        refused("truncated final", "REFUSED", clean(root / "cut.mp4", "--apply", "--published"))
        refused("damaged middle", "errors", clean(root / "damaged.mp4", "--apply", "--published"))
        refused("no audio", "no audio", clean(root / "silent.mp4", "--apply", "--published"))
        refused("wrong length", "length does not match", clean(root / "short.mp4", "--apply", "--published"))
        refused("wrong width", "expected 3840", clean(final, "--width", 3840, "--apply", "--published"))
        refused("pattern leaving the folder", "inside the work folder",
                clean(patterns=("../*.mp4",)))
        refused("absolute pattern", "inside the work folder", clean(patterns=(str(root / "*.mp4"),)))
        shutil.copy2(final, work / "inside.mp4")
        before = names(work)
        refused("final inside work folder", "inside the work folder", clean(work / "inside.mp4"))
        refused("home folder", "home folder", clean(work_dir=Path.home()))
        (work / "bad_list.txt").write_text("file 'runs/gone.mp4'\n", encoding="utf-8")
        before = names(work)
        refused("missing part", "missing", clean(length=("--concat-list", work / "bad_list.txt")))

        code, out = clean(root / "silent.mp4", "--no-audio")
        check("silent final allowed on request", code == 0 and "DRY RUN" in out, out)
        code, out = clean(final, length=("--duration", 4))
        check("expected duration instead of a list", code == 0 and "DRY RUN" in out, out)

        code, out = clean(final, "--keep", "clips", patterns=("**/*.mp4",))
        check("kept folder is not listed", code == 0 and "clips/" not in out and "runs/R_1.mp4" in out, out)

        outside = root / "outside"
        outside.mkdir()
        shutil.copy2(final, outside / "precious.mp4")
        linked = False
        try:
            os.symlink(outside, work / "link", target_is_directory=True)
            linked = True
        except OSError:
            if os.name == "nt":
                linked = subprocess.run(["cmd", "/c", "mklink", "/J", str(work / "link"), str(outside)],
                                        capture_output=True).returncode == 0
        if linked:
            code, out = clean(final, "--quick", patterns=("link/*.mp4", "runs/*.mp4"))
            check("linked folder is not followed", code == 0 and "precious" not in out and "DRY RUN: 2 files" in out, out)
            (work / "link").unlink() if (work / "link").is_symlink() else os.rmdir(work / "link")
        else:
            print("note: could not create a folder link here, that case was skipped")

        code, out = clean(final, "--keep", "clips", "--apply", "--published", patterns=("**/*.mp4",))
        after = names(work)
        check("apply deletes only the matches", code == 0 and after == ["bad_list.txt", "clips/S1.mp4", "list.txt"],
              f"{out} {after}")
        check("final and outside files survive", final.read_bytes() == good and (outside / "precious.mp4").exists())
        code, out = clean()
        check("second clean is refused", code == 2 and "already cleaned" in out, out)

        # ---- publish
        src_dir, dest = root / "mine", root / "shared"
        src_dir.mkdir()
        dest.mkdir()
        source = src_dir / "rules_v2.txt"
        source.write_text("new", encoding="utf-8")
        today = f"rules_v2_{time.strftime('%d%m%Y')}.txt"
        for old in ("rules_v2_01012024.txt", "rules_v2.txt", "rules_v1_01012024.txt", "rules_v2_99999999.txt",
                    "rules_v2_01012024.md", "rules_notes.txt", "other_01012024.txt"):
            (dest / old).write_text("old", encoding="utf-8")
        start = names(dest)

        code, out = cli("publish", source, dest)
        check("publish lists only", code == 0 and "DRY RUN" in out and names(dest) == start, out)
        code, out = cli("publish", source, dest, "--also-prefix", "r", "--apply")
        check("short prefix refused", code == 2 and names(dest) == start, out)
        code, out = cli("publish", dest / "rules_v2.txt", dest, "--apply")
        check("source inside destination refused", code == 2 and names(dest) == start, out)
        code, out = cli("publish", src_dir / "nope.txt", dest, "--apply")
        check("missing source refused", code == 2 and names(dest) == start, out)

        (dest / (today + ".part")).mkdir()          # makes the copy fail
        code, out = cli("publish", source, dest, "--apply")
        check("failed copy removes nothing", code == 1 and names(dest) == start, f"(exit {code}) {out}")
        (dest / (today + ".part")).rmdir()

        code, out = cli("publish", source, dest, "--apply")
        now = names(dest)
        check("same name copies are replaced", code == 0 and "rules_v2_01012024.txt" not in now
              and "rules_v2.txt" not in now and (dest / today).read_text(encoding="utf-8") == "new", f"{out} {now}")
        check("other names, types and non-dates stay", {"rules_v1_01012024.txt", "rules_v2_99999999.txt",
              "rules_v2_01012024.md", "rules_notes.txt", "other_01012024.txt"} <= set(now), str(now))

        code, out = cli("publish", source, dest, "--also-prefix", "rules_", "--apply")
        now = names(dest)
        check("prefix removes dated files only", code == 0 and "rules_v1_01012024.txt" not in now
              and "rules_notes.txt" in now and "rules_v2_01012024.md" in now and today in now, f"{out} {now}")
    print(f"SELFTEST {'OK' if all(results) else 'FAILED'} {sum(results)}/{len(results)}")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
