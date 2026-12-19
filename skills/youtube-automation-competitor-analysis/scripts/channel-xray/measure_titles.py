#!/usr/bin/env python3
"""Title patterns, lengths and views. Counts only, no opinions.

  python measure_titles.py <data-folder or titles file> [--json out.json]

A titles file has one title per line, or views<TAB>title. In a data folder titles.tsv is
read, or titles.txt when there is no titles.tsv (the competitor analysis fetcher writes
titles.txt). The pronoun and opening-word patterns are written for English titles.
"""
import argparse
import json
import os
import re
import statistics
import sys
from collections import Counter

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I does not add the script folder itself
import xray_lib as lib  # noqa: E402

PATTERNS = (
    ("contains a number", r"\d", 0),
    ("has a question mark", r"\?", 0),
    ("addresses you / your", r"\byou(r|rs|rself|'re|'ve|'ll)?\b", re.I),
    ("has an ALL CAPS word (3+ letters)", r"\b[A-Z]{3,}\b", 0),
    ("uses a separator (dash, pipe, colon)", r"\s[-|\u2013\u2014]\s|:\s|\s\|", 0),
    ("starts with 'how to'", r"^how to\b", re.I),
    ("starts with why / what / when / who", r"^(why|what|when|who)\b", re.I),
)


def read_titles(path):
    if os.path.isdir(path):
        found = [os.path.join(path, name) for name in ("titles.tsv", "titles.txt")
                 if os.path.exists(os.path.join(path, name))]
        if not found:
            return None
        path = found[0]
    titles = []
    for line in lib.read_text(path).splitlines():
        parts = line.split("\t", 1)
        title = (parts[1] if len(parts) == 2 else parts[0]).strip()
        if title:
            titles.append(title)
    return titles


def measure(path):
    titles = read_titles(path)
    videos = lib.load_videos(path) if os.path.isdir(path) else []
    if titles is None:
        titles = [v["title"] for v in videos if v.get("title")]
    if not titles and not videos:
        raise lib.InputError("no titles and no videos found in %s" % path)
    result = {"titles": len(titles)}
    if titles:
        words = [len(t.split()) for t in titles]
        characters = [len(t) for t in titles]
        result["words_mean"] = round(statistics.mean(words), 1)
        result["words_median"] = statistics.median(words)
        result["characters_mean"] = round(statistics.mean(characters), 1)
        result["over_70_characters"] = sum(c > 70 for c in characters)
        result["patterns_percent"] = {
            name: round(100 * sum(bool(re.search(rx, t, flags)) for t in titles) / len(titles), 1)
            for name, rx, flags in PATTERNS}
        result["first_words"] = Counter(t.split()[0].lower() for t in titles).most_common(8)
        pairs = Counter()
        for title in titles:
            found = re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)?", title.lower())
            pairs.update("%s %s" % pair for pair in zip(found, found[1:]))
        result["word_pairs_seen_twice_or_more"] = [p for p in pairs.most_common(10) if p[1] > 1]
    seen = [v for v in videos if v.get("views") is not None]
    if seen:
        result["videos_with_views"] = len(seen)
        result["views_median"] = statistics.median(v["views"] for v in seen)
        result["views_max"] = max(v["views"] for v in seen)
    lengths = [v["duration_s"] for v in videos if v.get("duration_s")]
    if lengths:
        result["length_minutes"] = {"min": round(min(lengths) / 60, 1),
                                    "median": round(statistics.median(lengths) / 60, 1),
                                    "max": round(max(lengths) / 60, 1)}
    result["top_videos"] = [
        {"views": v["views"], "minutes": round((v.get("duration_s") or 0) / 60, 1), "title": v.get("title")}
        for v in sorted(seen, key=lambda v: -v["views"])[:5]]
    return result


def main(argv=None):
    lib.utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path")
    parser.add_argument("--json", help="also write the result to this file")
    args = parser.parse_args(argv)
    try:
        result = measure(args.path)
    except lib.InputError as error:
        print(error)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=1))
    if args.json:
        lib.write_json(args.json, result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
