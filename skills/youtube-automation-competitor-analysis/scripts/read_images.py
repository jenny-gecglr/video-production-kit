#!/usr/bin/env python3
"""Have a multimodal model CLI describe many thumbnails (or any images) field by field.

  python read_images.py <work folder> <image or folder> [more ...] --prompt <prompt file>

Images go in batches of 6. Each batch must return a JSON array with one object per file.
All good batches are merged into <work folder>/images.json; files without a description
are listed. Run it again to continue.

Exit codes: 0 every image described, 1 some missing, 2 input error.
"""
import argparse
import json
import os
import shutil
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I does not add the script folder itself
import model_jobs as jobs  # noqa: E402

EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")


def collect(paths):
    found = []
    for path in paths:
        if os.path.isdir(path):
            for folder, names, files in os.walk(path):
                names.sort()
                found += [os.path.join(folder, f) for f in sorted(files) if f.lower().endswith(EXTENSIONS)]
        elif os.path.isfile(path) and path.lower().endswith(EXTENSIONS):
            found.append(path)
        else:
            raise jobs.InputError("not an image or folder: %s" % path)
    if not found:
        raise jobs.InputError("no images found")
    return found


def parse_objects(answer):
    """The JSON array of an answer, with or without a code fence around it."""
    start, end = answer.find("["), answer.rfind("]")
    if start < 0 or end <= start:
        return []
    try:
        data = json.loads(answer[start:end + 1])
    except ValueError:
        return []
    return [o for o in data if isinstance(o, dict) and isinstance(o.get("file"), str)]


def check_for(names):
    def problem(answer):
        got = {o["file"] for o in parse_objects(answer)}
        lacking = [n for n in names if n not in got]
        return "" if not lacking else "no object for %d of %d files" % (len(lacking), len(names))
    return problem


def main(argv=None):
    jobs.utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("work")
    parser.add_argument("images", nargs="+")
    parser.add_argument("--batch", type=int, default=6, help="images per job (default 6)")
    parser.add_argument("--prompt", required=True, help="prompt file: what to write for every image, as a JSON array with a \"file\" key per object")
    jobs.add_runner_options(parser, timeout=300)
    args = parser.parse_args(argv)
    try:
        if args.batch < 1:
            raise jobs.InputError("--batch must be at least 1")
        images = [os.path.abspath(p) for p in collect(args.images)]
        try:
            prompt = jobs.read(args.prompt)
        except (OSError, UnicodeDecodeError) as error:
            raise jobs.InputError("cannot read the prompt file: %s" % error)
        os.makedirs(args.work, exist_ok=True)
        log = jobs.Log(args.work)
        index_path = os.path.join(args.work, "images-index.json")
        # Numbered copies keep names unique when every source is called thumbnail.jpg.
        index = {"img%04d%s" % (n, os.path.splitext(p)[1].lower()): p for n, p in enumerate(images, 1)}
        settings = {"batch": args.batch, "images": index}
        if os.path.exists(index_path) and json.loads(jobs.read(index_path)) != settings:
            raise jobs.InputError("%s holds another image list or batch size; use a new work folder" % args.work)
        jobs.write(index_path, json.dumps(settings, indent=1, ensure_ascii=False))
        names, todo = list(index), []
        for number, first in enumerate(range(0, len(names), args.batch), 1):
            part = names[first:first + args.batch]
            batch = "batch%03d" % number
            folder = os.path.join(args.work, "in", batch)
            os.makedirs(folder, exist_ok=True)
            for name in part:
                shutil.copy(index[name], os.path.join(folder, name))
            todo.append({"name": batch, "folder": os.path.abspath(folder),
                         "prompt": prompt + "\nImages in this folder: " + ", ".join(part),
                         "out": os.path.join(args.work, "out", batch + ".txt"), "problem": check_for(part)})
        jobs.run_jobs(todo, args, log)
    except jobs.InputError as error:
        print(error)
        return 2
    described = {}
    for job in todo:
        # An incomplete last answer is still used for the files it does describe.
        for path in (job["out"], job["out"] + ".incomplete"):
            if os.path.exists(path):
                for entry in parse_objects(jobs.read(path)):
                    if entry["file"] in index and entry["file"] not in described:
                        described[entry["file"]] = dict(entry, source=index[entry["file"]])
                break
    jobs.write(os.path.join(args.work, "images.json"),
               json.dumps([described[n] for n in names if n in described], indent=1, ensure_ascii=False) + "\n")
    lacking = [index[n] for n in names if n not in described]
    log("described %d of %d images -> %s" % (len(described), len(names), os.path.join(args.work, "images.json")))
    for path in lacking:
        log("not described: %s" % path)
    return 1 if lacking else 0


if __name__ == "__main__":
    sys.exit(main())
