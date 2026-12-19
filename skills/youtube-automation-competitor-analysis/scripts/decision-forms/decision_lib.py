"""Shared parsing for the decision-form tools. Standard library only."""
import io
import json
import re
import sys

ID_HEADERS = ("no", "id")
SUGGEST_HEADERS = ("suggestion", "suggested", "recommendation")
ID_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


class InputError(Exception):
    """A file cannot be read or does not have the expected shape."""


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


def cells(line):
    """Split one Markdown table line. An escaped pipe (\\|) stays inside its cell."""
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    return [part.strip().replace("\\|", "|") for part in re.split(r"(?<!\\)\|", body)]


def is_separator(line):
    stripped = line.strip()
    return "-" in stripped and "|" in stripped and set(stripped) <= set("|-: ")


def plain(text):
    return text.replace("*", "").strip()


def parse_list(text):
    """Read every table whose first header is No or ID.

    Returns (sections, broken). A section is a dict with title, items, has_table.
    broken holds the line numbers of rows that could not be read. A row is never
    skipped silently: it is either an item or it is listed in broken.
    """
    lines = text.split("\n")
    sections = [{"title": "Items", "items": [], "has_table": False, "body": []}]
    broken = []
    header = None  # header cells of the question table being read
    other = False  # inside a table that is not a question table
    for index, line in enumerate(lines):
        stripped = line.strip()
        sections[-1]["body"].append(stripped)
        if stripped.startswith("## "):
            sections.append({"title": stripped[3:].strip(), "items": [], "has_table": False, "body": []})
            header, other = None, False
            continue
        if not stripped or stripped.startswith("#"):
            header, other = None, False
            continue
        if is_separator(stripped):
            continue
        starts = stripped.startswith("|")
        following = lines[index + 1] if index + 1 < len(lines) else ""
        if starts and is_separator(following):
            first = plain(cells(stripped)[0]).lower()
            header = cells(stripped) if first in ID_HEADERS else None
            other = header is None
            if header:
                sections[-1]["has_table"] = True
            continue
        if other and starts:
            continue
        if header is None:
            if starts:
                broken.append(index + 1)  # a row with no table header above it
            other = False
            continue
        pipes = len(re.findall(r"(?<!\\)\|", stripped))
        if not starts and pipes < max(1, len(header) - 2):
            header = None  # ordinary prose ends the table
            continue
        row = cells(stripped)
        ident = plain(row[0])
        if len(row) != len(header) or len(header) < 2 or not ID_RE.match(ident):
            broken.append(index + 1)
            continue
        sections[-1]["items"].append(to_item(header, row, ident))
    kept = [s for s in sections if s["items"] or s["has_table"]]
    return kept, broken


def to_item(header, row, ident):
    details, suggestion = [], ""
    for name, value in zip(header[2:], row[2:]):
        if plain(name).lower() in SUGGEST_HEADERS:
            suggestion = plain(value)
        elif value:
            details.append("%s: %s" % (plain(name), value))
    return {"id": ident, "title": row[1], "details": details, "suggestion": suggestion}


def load_json_items(path):
    """JSON input: {"title": ..., "intro": [...], "options": [...], "items": [...]}."""
    try:
        data = json.loads(read_text(path))
    except ValueError as error:
        raise InputError("%s is not valid JSON: %s" % (path, error))
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise InputError('%s needs an object with an "items" list' % path)
    items = []
    for number, entry in enumerate(data["items"], 1):
        if not isinstance(entry, dict) or not ID_RE.match(str(entry.get("id", ""))) or not entry.get("title"):
            raise InputError('item %d needs an "id" (letters, digits, . _ -) and a "title"' % number)
        details = entry.get("details", [])
        if isinstance(details, str):
            details = [details]
        items.append({"id": str(entry["id"]), "title": str(entry["title"]),
                      "details": [str(d) for d in details], "suggestion": str(entry.get("suggestion", ""))})
    data["items"] = items
    return data


def duplicates(values):
    seen, twice = set(), []
    for value in values:
        if value in seen and value not in twice:
            twice.append(value)
        seen.add(value)
    return twice
