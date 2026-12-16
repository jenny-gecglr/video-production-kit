#!/usr/bin/env python3
"""Keep a video render pipeline from filling the disk or deleting the wrong thing.

  gate     stop before a render if the disk does not have enough free space
  clean    after the final video is verified, remove intermediate render files
  publish  copy a file under a dated name and remove the older dated copies

clean and publish only list what they would do. Nothing is deleted or written
without --apply, and clean also needs --published.

Exit codes: 0 done, 1 an operation failed, 2 refused or bad input, 3 not enough space.
"""
import argparse
import filecmp
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

GB = 1024 ** 3
STAMP = re.compile(r"_(\d{8})$")


class Refused(Exception):
    pass


# ---------------------------------------------------------------- gate
def gate(a):
    path = Path(a.path).resolve()
    while not path.exists() and path != path.parent:
        path = path.parent                    # the render folder may not exist yet
    free = shutil.disk_usage(path).free / GB
    if free < a.min_gb:
        print(f"NOT ENOUGH SPACE: {free:.1f} GB free at {path}, at least {a.min_gb:g} GB needed. Do not start the render.")
        return 3
    print(f"space ok: {free:.1f} GB free at {path} (limit {a.min_gb:g} GB)")
    return 0


# ---------------------------------------------------------------- clean
def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def duration(path):
    c = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    try:
        return float(c.stdout.strip())
    except ValueError:
        raise Refused(f"cannot read the duration of {path}")


def concat_parts(listing):
    """File names from an ffmpeg concat list, relative names resolved against the list's folder."""
    if not listing.is_file():
        raise Refused(f"concat list not found: {listing}")
    names = re.findall(r"^file\s+'(.*)'\s*$", listing.read_text(encoding="utf-8-sig"), re.M)
    if not names:
        raise Refused(f"concat list has no parts: {listing}")
    parts = []
    for name in names:
        part = Path(name.replace("'\\''", "'"))
        part = part if part.is_absolute() else listing.parent / part
        if not part.is_file():
            raise Refused(f"a part named in the concat list is missing (already cleaned?): {part}")
        parts.append(part)
    return parts


def verify_final(a, final):
    """Raise Refused unless the final video is complete enough to delete its building blocks."""
    if not final.is_file():
        raise Refused(f"final video not found: {final}")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise Refused("ffmpeg and ffprobe must be on PATH")
    c = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width", "-of", "compact=p=0:nk=0",
             str(final)])
    streams = [dict(f.split("=", 1) for f in line.split("|") if "=" in f) for line in c.stdout.splitlines()]
    widths = [int(s["width"]) for s in streams if s.get("codec_type") == "video" and s.get("width", "").isdigit()]
    if c.returncode != 0 or not widths:
        raise Refused(f"the final file has no readable video stream: {final.name}")
    if a.width and max(widths) != a.width:
        raise Refused(f"final video is {max(widths)} pixels wide, expected {a.width}")
    if not a.no_audio and not any(s.get("codec_type") == "audio" for s in streams):
        raise Refused("final video has no audio stream (use --no-audio if it is meant to be silent)")
    expected = a.duration
    if a.concat_list:
        expected = sum(duration(p) for p in concat_parts(Path(a.concat_list).resolve()))
    actual = duration(final)
    if abs(expected - actual) > a.tolerance:
        raise Refused(f"length does not match: expected {expected:.1f} s, final is {actual:.1f} s")
    test = ["ffmpeg", "-v", "error", "-i", str(final), "-map", "0"]
    if a.quick:
        test += ["-c", "copy"]
    c = run(test + ["-f", "null", "-"])
    if c.returncode != 0 or c.stderr.strip():
        raise Refused(f"reading the final video from start to end reported errors: {c.stderr.strip()[:300]}")
    mode = "packets read" if a.quick else "fully decoded"
    print(f"final verified: {final.name}, {actual:.1f} s (expected {expected:.1f}), {max(widths)} px wide, {mode}")


def select(work, patterns, keep, protected):
    """Files under work that match a pattern. Links, protected files and kept folders are left out."""
    found = []
    for pattern in patterns:
        if Path(pattern).is_absolute() or pattern.startswith(("/", "\\")) or ".." in Path(pattern).parts:
            raise Refused(f"pattern must stay inside the work folder: {pattern}")
        for p in work.glob(pattern):
            if p in found or p.is_symlink() or not p.is_file():
                continue
            real = p.resolve()
            if work not in real.parents:          # reached through a linked folder
                continue
            relative = p.relative_to(work)
            if any(relative.match(k) or any(Path(part).match(k) for part in relative.parts[:-1]) for k in keep):
                continue
            if any(os.path.samefile(p, q) for q in protected):
                continue
            found.append(p)
    return sorted(found)


def clean(a):
    work, final = Path(a.work).resolve(), Path(a.final).resolve()
    home = Path.home().resolve()
    if not work.is_dir():
        raise Refused(f"work folder not found: {work}")
    if work == Path(work.anchor) or work == home or work in home.parents:
        raise Refused(f"refusing to clean a drive root or a home folder: {work}")
    if final == work or work in final.parents:
        raise Refused("the final video is inside the work folder; move it out first")
    if a.apply and not a.published:
        raise Refused("--apply also needs --published. Ask whether the video has been uploaded or delivered; "
                      "a finished render alone is not a reason to delete.")
    verify_final(a, final)
    protected = [final] + ([Path(a.concat_list).resolve()] if a.concat_list else [])
    files = select(work, a.pattern, a.keep, protected)
    total = sum(p.stat().st_size for p in files)
    for p in files:
        print(f"  {p.stat().st_size / 1024 ** 2:9.1f} MB  {p.relative_to(work).as_posix()}")
    if not a.apply:
        print(f"DRY RUN: {len(files)} files, {total / GB:.2f} GB would be deleted. Nothing was touched.")
        return 0
    failed, freed, done = [], 0, 0
    for p in files:
        size = p.stat().st_size
        try:
            p.unlink()
            freed, done = freed + size, done + 1
        except OSError as e:
            failed.append(f"{p.name}: {e}")
    print(f"deleted {done} files, {freed / GB:.2f} GB. Final video kept: {final}")
    for line in failed:
        print(f"  could not delete {line}")
    return 1 if failed else 0


# ---------------------------------------------------------------- publish
def base_name(stem):
    """The name without a trailing _DDMMYYYY stamp. Eight digits that are not a date stay part of the name."""
    m = STAMP.search(stem)
    if m:
        try:
            time.strptime(m.group(1), "%d%m%Y")
            return stem[:m.start()]
        except ValueError:
            pass
    return stem


def older_copies(source, dest, target, prefix):
    base, suffix = base_name(source.stem), source.suffix.lower()
    old = []
    for f in sorted(dest.iterdir()):
        if f.name.lower() == target.name.lower() or f.is_symlink() or not f.is_file() or f.suffix.lower() != suffix:
            continue
        same_name = base_name(f.stem).lower() == base.lower()
        # the prefix only ever reaches files that carry a date stamp
        renamed = prefix and f.name.lower().startswith(prefix.lower()) and base_name(f.stem) != f.stem
        if same_name or renamed:
            old.append(f)
    return old


def publish(a):
    source, dest = Path(a.source).resolve(), Path(a.dest).resolve()
    if not source.is_file():
        raise Refused(f"source file not found: {source}")
    if not dest.is_dir():
        raise Refused(f"destination folder not found: {dest}")
    if source.parent == dest:
        raise Refused("the source is inside the destination folder; keep the working copy somewhere else")
    if a.also_prefix and len(a.also_prefix) < 4:
        raise Refused("--also-prefix needs at least 4 characters, so it cannot sweep up half the folder")
    target = dest / f"{base_name(source.stem)}_{time.strftime('%d%m%Y')}{source.suffix}"
    old = older_copies(source, dest, target, a.also_prefix)
    verb = "replace" if target.exists() else "add"
    print(f"{verb}: {target.name}")
    for f in old:
        print(f"remove: {f.name}")
    if not a.apply:
        print(f"DRY RUN: nothing was written or removed ({len(old)} older copies found).")
        return 0
    part = target.with_name(target.name + ".part")
    try:
        shutil.copyfile(source, part)         # copyfile fails on a folder; copy2 would copy into it
        if not filecmp.cmp(source, part, shallow=False):
            raise OSError("the copy differs from the source")
        os.replace(part, target)
    except OSError as e:
        if part.is_file():
            part.unlink()
        print(f"FAILED: {e}. No older copy was removed.")
        return 1
    failed = []
    for f in old:
        try:
            f.unlink()
        except OSError as e:
            failed.append(f"{f.name}: {e}")
    print(f"published {target.name} (identical to the source); removed {len(old) - len(failed)} older copies")
    for line in failed:
        print(f"  could not remove {line}")
    return 1 if failed else 0


# ---------------------------------------------------------------- command line
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)

    g = sub.add_parser("gate", help="check free disk space before a render")
    g.add_argument("--path", default=".", help="folder the render will write to (default: here)")
    g.add_argument("--min-gb", type=float, default=40, help="free space needed, in GB (default 40)")
    g.set_defaults(func=gate)

    c = sub.add_parser("clean", help="verify the final video, then remove intermediate files")
    c.add_argument("--work", required=True, help="render work folder")
    c.add_argument("--final", required=True, help="finished video, outside the work folder")
    c.add_argument("--pattern", required=True, action="append",
                   help="intermediate files to remove, relative to --work, for example runs/*.mp4 (repeatable)")
    c.add_argument("--keep", action="append", default=[],
                   help="folder or file name pattern that is never deleted, for example clips (repeatable)")
    length = c.add_mutually_exclusive_group(required=True)
    length.add_argument("--concat-list", help="ffmpeg concat list; the parts must add up to the final length")
    length.add_argument("--duration", type=float, help="expected length of the final video in seconds")
    c.add_argument("--tolerance", type=float, default=2.0, help="allowed length difference in seconds (default 2)")
    c.add_argument("--width", type=int, help="expected picture width, for example 3840")
    c.add_argument("--no-audio", action="store_true", help="the final video is meant to have no sound")
    c.add_argument("--quick", action="store_true", help="read packets instead of decoding every frame")
    c.add_argument("--apply", action="store_true", help="really delete (default is a list)")
    c.add_argument("--published", action="store_true", help="confirms the video was uploaded or delivered")
    c.set_defaults(func=clean)

    p = sub.add_parser("publish", help="keep only the latest dated copy of a file in a folder")
    p.add_argument("source", help="working file")
    p.add_argument("dest", help="folder that should hold only the latest copy, such as a synced cloud folder")
    p.add_argument("--also-prefix", help="also remove dated files starting with this (after a version rename)")
    p.add_argument("--apply", action="store_true", help="really copy and remove (default is a list)")
    p.set_defaults(func=publish)

    a = ap.parse_args(argv)
    try:
        return a.func(a)
    except Refused as e:
        print(f"REFUSED (nothing was deleted): {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
