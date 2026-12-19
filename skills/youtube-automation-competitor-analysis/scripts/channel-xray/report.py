#!/usr/bin/env python3
"""One readable report from a data folder: titles, lengths, age curve and transcript identity.

  python report.py <data-folder> [--lang en|tr|pt-BR|es] [--out report.md] [--json report.json]

--lang is the language of the transcripts (default en); it picks the word lists for the
transcript part. A part that cannot be measured is written as "not measured" with the reason.
The folder can come from fetch_channel.py (videos/<id>/, duration_s) or from the
competitor analysis fetcher (videos/<rank>_<views>_<id>/, duration_sec).
"""
import argparse
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I does not add the script folder itself
import measure_age_curve  # noqa: E402
import measure_titles  # noqa: E402
import measure_transcript  # noqa: E402
import xray_lang  # noqa: E402
import xray_lib as lib  # noqa: E402


def attempt(function, *args):
    try:
        return function(*args), None
    except lib.InputError as error:
        return None, str(error)


def title_section(data):
    lines = ["%d titles, %s words and %s characters on average, %d over 70 characters."
             % (data["titles"], data["words_mean"], data["characters_mean"], data["over_70_characters"]),
             "", "| Pattern | Share of titles |", "|---|---|"]
    lines += ["| %s | %s%% |" % (name, value) for name, value in data["patterns_percent"].items()]
    lines += ["", "First words: " + ", ".join("%s (%d)" % tuple(p) for p in data["first_words"][:5])]
    if data.get("length_minutes"):
        length = data["length_minutes"]
        lines.append("Video length in minutes: shortest %s, median %s, longest %s."
                     % (length["min"], length["median"], length["max"]))
    if data.get("top_videos"):
        lines += ["", "| Views | Minutes | Title |", "|---|---|---|"]
        lines += ["| %s | %s | %s |" % (format(v["views"], ","), v["minutes"],
                                       str(v["title"]).replace("|", "\\|")) for v in data["top_videos"]]
    return lines


def curve_section(data):
    lines = ["| Measure | Value |", "|---|---|",
             "| Videos in the curve (7 days old or more) | %d |" % data["videos_in_curve"],
             "| Median views per day, newer half | %s |" % format(data["newer_half_median_views_per_day"], ","),
             "| Median views per day, older half | %s |" % format(data["older_half_median_views_per_day"], ","),
             "| Newer to older ratio | %s |" % data["newer_to_older_ratio"],
             "| Rank correlation, age with views per day | %s |" % data["age_to_views_per_day_rank_correlation"],
             "| Share of the top video in all measured views | %s%% |" % data["top_video_share_percent"], ""]
    lines += ["Hint: " + hint for hint in data["hints"]]
    lines += ["Caution: " + caution for caution in data["cautions"]]
    return lines


def transcript_section(name, data):
    pronouns = data["pronouns_per_1000"]
    lines = ["### %s" % name, "",
             "%d words, word lists: %s. Per 1000 words: you %s, we %s, I %s."
             % (data["words"], xray_lang.get(data["language"])["name"], pronouns["you"], pronouns["we"], pronouns["I"]),
             "", "| Marker | Per 1000 words |", "|---|---|"]
    lines += ["| %s | %s |" % (k.replace("_", " "), v) for k, v in data["markers_per_1000"].items()]
    calls = ["%s at %s" % (k.replace("_", " "), ", ".join("%d%%" % p for p in v))
             for k, v in data["calls_to_action_at_percent"].items() if v]
    none = "none found by these %s word lists" % xray_lang.get(data["language"])["name"]
    lines += ["", "Calls to action: " + ("; ".join(calls) if calls else none)]
    lines += ["", "Opening: " + " ".join(data["first_150_words"].split()[:40]) + " ..."]
    return lines


def build(folder, lang="en"):
    xray_lang.get(lang)  # fail early on an unknown language
    folder = Path(folder)
    if not folder.is_dir():
        raise lib.InputError("not a folder: %s" % folder)
    result, lines = {}, ["# Channel X-ray", ""]
    channel = lib.load_channel(folder)
    if channel:
        lines += ["Data fetched on %s: %s videos listed, %s with details."
                  % (channel.get("fetched_on"), channel.get("listed"), channel.get("fetched")), ""]
    for key, heading, function, render in (
            ("titles", "Titles and lengths", measure_titles.measure, title_section),
            ("age_curve", "Views against age", measure_age_curve.measure, curve_section)):
        data, reason = attempt(function, str(folder))
        result[key] = data
        lines += ["## " + heading, ""] + (render(data) if data else ["not measured: %s" % reason]) + [""]
    lines += ["## Transcripts, most viewed first", ""]
    videos = sorted(lib.video_entries(folder), key=lambda entry: -(entry[1].get("views") or 0))
    result["transcripts"] = {}
    for video_folder, meta in videos:
        path = video_folder / "transcript.txt"
        if len(result["transcripts"]) == 3 or not os.path.exists(path):
            continue
        data, reason = attempt(lambda p: measure_transcript.measure(lib.read_text(p), lang=lang), path)
        if data:
            result["transcripts"][meta["id"]] = data
            lines += transcript_section(str(meta.get("title")), data) + [""]
    if not result["transcripts"]:
        lines += ["not measured: no usable transcript.txt under videos/", ""]
    if not result["titles"] and not result["age_curve"] and not result["transcripts"]:
        raise lib.InputError("nothing to measure in %s" % folder)
    lines += ["These are counts from public data. They do not show click rate, watch time or why a video was watched."]
    return "\n".join(lines) + "\n", result


def main(argv=None):
    lib.utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder")
    parser.add_argument("--lang", default="en", help="language of the transcripts: en, tr, pt-BR or es (default en)")
    parser.add_argument("--out", help="write the Markdown report here (default: print it)")
    parser.add_argument("--json", help="also write every measurement to this file")
    args = parser.parse_args(argv)
    try:
        text, data = build(args.folder, args.lang)
    except (lib.InputError, xray_lang.UnknownLanguage) as error:
        print(error)
        return 2
    if args.json:
        lib.write_json(args.json, data)
    if args.out:
        lib.write_text(args.out, text)
        print("wrote %s" % args.out)
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
