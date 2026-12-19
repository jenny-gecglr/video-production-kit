#!/usr/bin/env python3
"""Measure what a transcript sounds like: who it talks to, which markers it uses, where the calls to action sit.

  python measure_transcript.py <transcript.txt> [--lang en|tr|pt-BR|es] [--markers my-markers.json] [--json out.json]

No punctuation is needed, so raw subtitle text works. The word lists are rough: they are
for comparing channels in one language, not for verdicts. --lang names the language of the
transcript (default en). With the wrong language the lists give few or wrong matches, and a
report can say "no calls to action" when there are some. A markers file replaces a list by name:
{"markers": {"story_and_history": ["..."]}, "calls_to_action": {"subscribe": ["..."]}}.
A word ending in * matches that stem with any letters after it ("abone ol*").
"""
import argparse
import os
import datetime
import json
import re
import sys
from collections import Counter

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I does not add the script folder itself
import xray_lib as lib  # noqa: E402
import xray_lang  # noqa: E402

def phrase(text):
    """Whole words only, so 'exam' does not match inside 'example'. A word ending in * is a stem."""
    words = [re.escape(w.rstrip("*")) + (r"\w*" if w.endswith("*") else "") for w in text.lower().split()]
    return re.compile(r"(?<!\w)%s(?!\w)" % r"\s+".join(words))


def hits(text, phrases):
    """Start of every match. A match inside or across another counts once ('see you next time', 'next time')."""
    starts, end = [], 0
    for first, last in sorted((m.span() for p in phrases for m in phrase(p).finditer(text)),
                              key=lambda span: (span[0], -span[1])):
        if first >= end:
            starts.append(first)
        end = max(end, last)
    return starts


def measure(text, markers=None, calls=None, this_year=None, lang="en"):
    try:
        language = xray_lang.get(lang)
    except xray_lang.UnknownLanguage as error:
        raise lib.InputError(str(error))
    markers = dict(language["markers"], **(markers or {}))
    calls = dict(language["calls_to_action"], **(calls or {}))
    year = this_year or datetime.date.today().year
    markers["tied_to_now"] = markers["tied_to_now"] + [str(year - 1), str(year)]
    lowered = xray_lang.lower(text, language)
    words = re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)?", lowered)
    total = len(words)
    if total < 50:
        raise lib.InputError("the transcript has %d words; at least 50 are needed" % total)
    count = Counter(words)
    stop = set(language["stop"])

    def per_thousand(number):
        return round(number / total * 1000, 1)

    def position(offset):
        return round(len(lowered[:offset].split()) / len(lowered.split()) * 100)

    tokens = lowered.split()
    size = max(1, len(tokens) // 10)
    tenths = []
    for index in range(10):
        part = " ".join(tokens[index * size:(index + 1) * size if index < 9 else len(tokens)])
        tenths.append({"part": "%d-%d%%" % (index * 10, index * 10 + 10),
                       **{name: len(hits(part, markers[name]))
                          for name in ("question_words", "examples_and_analogies", "story_and_history")}})
    return {
        "language": xray_lang.code_of(language),
        "words": total,
        "different_words_percent": round(len(count) / total * 100, 1),
        "pronouns_per_1000": {
            name: per_thousand(sum(count[w] for w in words_of)) for name, words_of in language["pronouns"].items()
        },
        "markers_per_1000": {name: per_thousand(len(hits(lowered, found))) for name, found in markers.items()},
        "years_mentioned": len(re.findall(r"\b(1[6-9]\d\d|20\d\d)\b", lowered)),
        "calls_to_action_at_percent": {name: sorted({position(o) for o in hits(lowered, found)})
                                       for name, found in calls.items()},
        "first_150_words": " ".join(text.split()[:150]),
        "most_repeated_words": Counter(w for w in words if w not in stop and len(w) > 3).most_common(10),
        "by_tenths": tenths,
    }


def main(argv=None):
    lib.utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("transcript")
    parser.add_argument("--lang", default="en", help="language of the transcript: en, tr, pt-BR or es (default en)")
    parser.add_argument("--markers", help="JSON file that replaces marker lists")
    parser.add_argument("--json", help="also write the result to this file")
    args = parser.parse_args(argv)
    try:
        custom = lib.read_json(args.markers) if args.markers else {}
        result = measure(lib.read_text(args.transcript), custom.get("markers"), custom.get("calls_to_action"),
                         lang=args.lang)
    except lib.InputError as error:
        print(error)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=1))
    if args.json:
        lib.write_json(args.json, result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
