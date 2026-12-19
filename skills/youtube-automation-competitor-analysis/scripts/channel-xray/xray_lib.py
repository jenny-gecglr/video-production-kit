"""Shared helpers. Standard library only."""
import io
import json
import os
import re
import sys
from pathlib import Path


class InputError(Exception):
    """A file or folder is missing or does not have the expected shape."""


def utf8_stdio():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def read_text(path):
    try:
        with io.open(path, encoding="utf-8-sig") as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError) as error:
        raise InputError("cannot read %s: %s" % (path, error))


def read_json(path):
    try:
        return json.loads(read_text(path))
    except ValueError as error:
        raise InputError("%s is not valid JSON: %s" % (path, error))


def write_text(path, text):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def write_json(path, data):
    write_text(path, json.dumps(data, ensure_ascii=False, indent=1) + "\n")


NUMBERED_FOLDER = re.compile(r"^\d+_\d+_(.+)$")


def video_entries(folder):
    """(video folder, meta) for every videos/*/meta.json of a data folder.

    Two layouts are read: videos/<id>/ with duration_s (fetch_channel.py) and
    videos/<rank>_<views>_<id>/ with duration_sec (fetch_competitor_data.py of the
    competitor analysis). duration_s wins when both are present. A meta.json without
    an id takes it from the folder name.
    """
    entries = []
    for path in sorted(Path(folder).glob("videos/*/meta.json")):
        meta = read_json(path)
        if not isinstance(meta, dict):
            raise InputError("%s is not a JSON object" % path)
        if not meta.get("id"):
            numbered = NUMBERED_FOLDER.match(path.parent.name)
            meta["id"] = numbered.group(1) if numbered else path.parent.name
        if meta.get("duration_s") is None and meta.get("duration_sec") is not None:
            meta["duration_s"] = meta["duration_sec"]
        entries.append((path.parent, meta))
    return entries


def load_videos(folder):
    """Every videos/*/meta.json of a data folder, read as video_entries describes."""
    return [meta for _, meta in video_entries(folder)]


def load_channel(folder):
    path = os.path.join(str(folder), "channel.json")
    return read_json(path) if os.path.exists(path) else {}
