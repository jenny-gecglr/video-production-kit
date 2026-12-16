#!/usr/bin/env python3
"""List the images in a library that were never used before. Reads only, unless --copy-to is given.

    python pick_images.py LIBRARY --used jobs --need 6
    python pick_images.py LIBRARY --used jobs --need 6 --copy-to jobs/2030-01-05/images

"Used" means a copy of the image exists somewhere under a --used folder. A copy is
recognised by the same bytes, the same file name, or (with --id-regex) the same id
inside the name, so a renamed download is still found.

Exit codes: 0 ok, 2 bad input, 3 fewer unused images than --need (nothing is copied).
"""
import argparse
import hashlib
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitlib  # noqa: E402
from kitlib import KitError  # noqa: E402


def images_under(folder):
    for root, _, names in os.walk(folder):
        for name in names:
            if os.path.splitext(name)[1].lower() in kitlib.IMAGE_EXTENSIONS and not name.startswith("."):
                yield os.path.join(root, name)


def inside(path, folder):
    path, folder = os.path.normcase(os.path.realpath(path)), os.path.normcase(os.path.realpath(folder))
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def digest(path):
    sha = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            sha.update(block)
    return sha.hexdigest()


def keys(path, id_regex):
    """Every way two files can count as the same image."""
    name = os.path.basename(path)
    found = {("name", name.lower()), ("bytes", digest(path))}
    if id_regex:
        match = id_regex.search(name)
        if match:
            found.add(("id", match.group(1 if match.re.groups else 0)))
    return found


def unused_images(library, used_folders, id_regex=None, name_regex=None):
    """Return (all candidates, unused ones), both sorted by path.

    Two identical files inside the library count as one image.
    """
    for folder in [library] + list(used_folders):
        if not os.path.isdir(folder):
            raise KitError("folder not found: " + folder)
    for folder in used_folders:
        if inside(library, folder):
            raise KitError("a --used folder contains the library itself: " + folder)
    taken = set()
    for folder in used_folders:
        for path in images_under(folder):
            if not inside(path, library):
                taken |= keys(path, id_regex)
    candidates, unused = [], []
    for path in sorted(images_under(library)):
        if any(inside(path, folder) for folder in used_folders):
            continue
        if name_regex and not name_regex.search(os.path.basename(path)):
            continue
        candidates.append(path)
        own = keys(path, id_regex)
        if not own & taken:
            unused.append(path)
            taken |= {key for key in own if key[0] != "name"}
    return candidates, unused


def compile_regex(text, option):
    if text is None:
        return None
    try:
        return re.compile(text)
    except re.error as error:
        raise KitError("{} is not a valid regular expression: {}".format(option, error))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("library", help="folder with all your images")
    parser.add_argument("--used", action="append", required=True,
                        help="folder that holds copies of used images; repeatable")
    parser.add_argument("--need", type=int, default=0, help="exit 3 if fewer than N are unused")
    parser.add_argument("--list", action="store_true", help="print every unused image, not the first 15")
    parser.add_argument("--copy-to", help="copy the first N (--need) unused images here, keeping their names")
    parser.add_argument("--id-regex", help=r"id inside file names, for example _(\d{12,14})\.")
    parser.add_argument("--name-regex", help="only consider library files whose name matches")
    args = parser.parse_args(argv)
    try:
        if args.copy_to and args.need < 1:
            raise KitError("--copy-to needs --need N")
        if args.copy_to and not any(inside(args.copy_to, folder) for folder in args.used):
            raise KitError("--copy-to must be inside a --used folder, or the copies will not count as used")
        candidates, unused = unused_images(args.library, args.used,
                                           compile_regex(args.id_regex, "--id-regex"),
                                           compile_regex(args.name_regex, "--name-regex"))
        print("library: {} | used: {} | UNUSED: {}".format(
            len(candidates), len(candidates) - len(unused), len(unused)))
        if len(unused) < args.need:
            print("NOT ENOUGH: {} needed, {} unused. Stop and add new images; do not reuse one.".format(
                args.need, len(unused)))
            return 3
        if args.copy_to:
            for path in unused[:args.need]:
                with open(path, "rb") as handle:
                    written = kitlib.write_new(os.path.join(args.copy_to, os.path.basename(path)), handle.read())
                print("copied " + written.replace(os.sep, "/"))
        else:
            for path in unused if args.list else unused[:15]:
                print(os.path.relpath(path, args.library).replace(os.sep, "/"))
    except (KitError, OSError) as error:
        print("ERROR: {}".format(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
