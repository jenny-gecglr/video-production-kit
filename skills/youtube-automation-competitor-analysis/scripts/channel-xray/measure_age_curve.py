#!/usr/bin/env python3
"""Views against age: do newer videos pull more or fewer views per day than older ones?

  python measure_age_curve.py <data-folder> [--as-of YYYY-MM-DD] [--json out.json]

Age is counted up to the day the data was fetched (channel.json), so running this again
later gives the same numbers. Videos younger than 7 days are left out of the curve,
because first-week traffic inflates views per day. The output is a hint, not a verdict.
"""
import argparse
import os
import datetime
import json
import statistics
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I does not add the script folder itself
import xray_lib as lib  # noqa: E402

MIN_AGE_DAYS = 7
MIN_VIDEOS = 4


def ranks(values):
    """Ranks with ties sharing their average rank."""
    order = sorted(values)
    return [order.index(v) + (order.count(v) - 1) / 2 for v in values]


def rank_correlation(x, y):
    rx, ry = ranks(x), ranks(y)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    top = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    bottom = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return round(top / bottom, 2) if bottom else None


def measure(folder, as_of=None):
    channel = lib.load_channel(folder)
    day_text = as_of or channel.get("fetched_on")
    try:
        day = datetime.date.fromisoformat(day_text) if day_text else datetime.date.today()
    except ValueError:
        raise lib.InputError("not a date (YYYY-MM-DD): %s" % day_text)
    videos = []
    for meta in lib.load_videos(folder):
        if not meta.get("date") or not meta.get("views"):
            continue
        try:
            uploaded = datetime.datetime.strptime(meta["date"], "%Y%m%d").date()
        except ValueError:
            raise lib.InputError("bad upload date in meta.json of %s" % meta.get("id"))
        age = max(1, (day - uploaded).days)
        videos.append({"id": meta.get("id"), "age_days": age, "views": meta["views"],
                       "views_per_day": round(meta["views"] / age), "group": meta.get("group")})
    videos.sort(key=lambda v: v["age_days"])
    old_enough = [v for v in videos if v["age_days"] >= MIN_AGE_DAYS]
    if len(old_enough) < MIN_VIDEOS:
        raise lib.InputError("need at least %d videos that are %d days old or more; found %d"
                             % (MIN_VIDEOS, MIN_AGE_DAYS, len(old_enough)))
    half = len(old_enough) // 2
    newer = statistics.median(v["views_per_day"] for v in old_enough[:half])
    older = statistics.median(v["views_per_day"] for v in old_enough[-half:])
    biggest = max(videos, key=lambda v: v["views"])
    share = round(biggest["views"] / sum(v["views"] for v in videos) * 100, 1)
    ratio = round(newer / older, 2) if older else None
    hints = []
    if ratio is not None:
        if ratio >= 1.2:
            hints.append("Newer videos get more views per day than older ones: no sign of fading. Part of "
                         "this is normal, because most videos collect views early.")
        elif ratio <= 0.5:
            hints.append("Older videos do far better than newer ones: interest may be fading, "
                         "as with a trend or hype topic.")
        else:
            hints.append("Newer and older videos get similar views per day: no clear curve.")
    if share > 50:
        hints.append("One video carries more than half of all measured views: a single hit, "
                     "not proof that the channel's format works.")
    cautions = []
    listed, measured = channel.get("listed"), len(videos)
    if listed and measured < listed:
        cautions.append("Only %d of %d listed videos are measured, and they were picked partly by views. "
                        "That bends this curve. For a fair curve fetch every video (--top %d)."
                        % (measured, listed, listed))
    span = videos[-1]["age_days"]
    return {"as_of": day.isoformat(), "videos": measured, "videos_in_curve": len(old_enough),
            "oldest_measured_video_days": span, "days_per_measured_video": round(span / measured, 1),
            "newer_half_median_views_per_day": newer, "older_half_median_views_per_day": older,
            "newer_to_older_ratio": ratio,
            "age_to_views_per_day_rank_correlation": rank_correlation(
                [v["age_days"] for v in old_enough], [v["views_per_day"] for v in old_enough]),
            "top_video_share_percent": share, "top_video_age_days": biggest["age_days"],
            "hints": hints, "cautions": cautions}


def main(argv=None):
    lib.utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder")
    parser.add_argument("--as-of", help="count ages up to this day")
    parser.add_argument("--json", help="also write the result to this file")
    args = parser.parse_args(argv)
    try:
        result = measure(args.folder, args.as_of)
    except lib.InputError as error:
        print(error)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=1))
    if args.json:
        lib.write_json(args.json, result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
