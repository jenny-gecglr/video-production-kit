#!/usr/bin/env python3
"""Collect a channel's public video data with yt-dlp. No video files are downloaded.

  python fetch_channel.py <channel-url> <data-folder> [--top 15] [--least 3] [--newest 0] [--lang en]

Read the README section "Terms" before you run this against YouTube.

Writes:
  <data-folder>/channel.json                how many videos were listed and fetched, and the date
  <data-folder>/titles.tsv                  views<TAB>title for every listed video
  <data-folder>/videos/<id>/meta.json       views, date, length, title, link, why it was picked
  <data-folder>/videos/<id>/description.txt
  <data-folder>/videos/<id>/transcript.txt  from subtitles, only if the video has them
  <data-folder>/unavailable.txt             what could not be fetched (nothing is filled in)

Exit codes: 0 done, 1 done but something is unavailable, 2 nothing could be fetched.
"""
import argparse
import os
import datetime
import html
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I does not add the script folder itself
import xray_lib as lib  # noqa: E402


def ytdlp_command(override=None):
    if override:
        return [sys.executable, override] if override.endswith(".py") else [override]
    command = [sys.executable, "-m", "yt_dlp"]
    if shutil.which("node"):
        command += ["--js-runtimes", "node"]
    return command


def run(command, args):
    try:
        done = subprocess.run(command + args, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=900)
    except (OSError, subprocess.TimeoutExpired) as error:
        return None, str(error)
    return done.stdout, done.stderr


def as_json(text):
    try:
        return json.loads(text) if text and text.strip() else None
    except ValueError:
        return None


def channel_videos_url(url):
    url = url.split("?")[0].rstrip("/").replace("http://", "https://")
    return re.sub(r"/(videos|shorts|streams|featured)$", "", url) + "/videos"


def pick(entries, top, least, newest):
    """Return {video id: reason}. The listing is newest first, as on the channel page."""
    chosen = {}
    by_views = sorted(entries, key=lambda e: e.get("view_count") or 0, reverse=True)
    for entry in by_views[:top]:
        chosen[entry["id"]] = "most_viewed"
    with_views = [e for e in by_views if e.get("view_count")]
    for entry in with_views[-least:] if least else []:
        chosen.setdefault(entry["id"], "least_viewed")
    for entry in entries[:newest]:
        chosen.setdefault(entry["id"], "newest")
    return chosen


def clean_vtt(text):
    """Subtitle file to plain text. Auto subtitles repeat lines, so repeats are dropped."""
    lines = text.splitlines()
    kept, previous = [], ""
    for index, line in enumerate(lines):
        following = lines[index + 1] if index + 1 < len(lines) else ""
        if "-->" in line or "-->" in following and line.strip().isdigit():
            continue
        if line.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")):
            continue
        cleaned = html.unescape(re.sub(r"<[^>]+>", "", line)).replace("\xa0", " ").strip()
        if cleaned and cleaned != previous:
            kept.append(cleaned)
            previous = cleaned
    return " ".join(kept)


def fetch_transcript(command, url, folder, language):
    run(command, ["--skip-download", "--write-subs", "--write-auto-subs", "--sub-langs",
                  "%s.*,%s" % (language, language), "--sub-format", "vtt",
                  "-o", str(folder / "_sub"), url])
    found = sorted(folder.glob("_sub*.vtt"))
    if not found:
        return False
    text = clean_vtt(found[0].read_text(encoding="utf-8", errors="replace"))
    for path in found:
        path.unlink()
    if text:
        lib.write_text(folder / "transcript.txt", text + "\n")
    return bool(text)


def main(argv=None):
    lib.utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("channel", help="channel URL, for example https://www.youtube.com/@handle")
    parser.add_argument("folder", help="data folder to write")
    parser.add_argument("--top", type=int, default=15, help="most viewed videos to fetch (default 15)")
    parser.add_argument("--least", type=int, default=3, help="least viewed videos to fetch (default 3)")
    parser.add_argument("--newest", type=int, default=0, help="also fetch this many newest videos")
    parser.add_argument("--lang", default="en", help="subtitle language (default en)")
    parser.add_argument("--no-transcripts", action="store_true", help="metadata only")
    parser.add_argument("--pause", type=float, default=1.5, help="seconds between videos (default 1.5)")
    parser.add_argument("--ytdlp", help="path to a yt-dlp program or .py file (default: python -m yt_dlp)")
    args = parser.parse_args(argv)
    if min(args.top, args.least, args.newest) < 0 or args.top + args.newest < 1:
        print("--top, --least and --newest cannot be negative, and at least one video is needed")
        return 2

    command = ytdlp_command(args.ytdlp)
    out, err = run(command, ["--flat-playlist", "--ignore-errors", "-J", channel_videos_url(args.channel)])
    listing = as_json(out)
    entries = [e for e in (listing or {}).get("entries") or [] if e and e.get("id")]
    if not entries:
        print("could not list the channel: %s" % (err or "empty answer").strip()[-400:])
        return 2
    folder = Path(args.folder)
    ranked = sorted(entries, key=lambda e: e.get("view_count") or 0, reverse=True)
    lib.write_text(folder / "titles.tsv", "".join(
        "%d\t%s\n" % (e.get("view_count") or 0, " ".join(str(e.get("title") or "").split())) for e in ranked))
    if not any(e.get("view_count") for e in entries):
        print("warning: the listing has no view counts, so 'most viewed' is just the list order")

    missing, fetched = [], 0
    for number, (video_id, reason) in enumerate(pick(entries, args.top, args.least, args.newest).items()):
        url = "https://www.youtube.com/watch?v=%s" % video_id
        if not re.match(r"^[A-Za-z0-9_-]+$", video_id):
            missing.append("%s: unexpected video id" % ascii(video_id))
            continue
        if number:
            time.sleep(args.pause)
        out, err = run(command, ["--skip-download", "--ignore-errors", "-J", url])
        data = as_json(out)
        if not data:
            missing.append("%s: metadata" % video_id)
            continue
        target = folder / "videos" / video_id
        lib.write_json(target / "meta.json", {
            "id": video_id, "title": data.get("title"), "views": data.get("view_count"),
            "date": data.get("upload_date"), "duration_s": data.get("duration"),
            "likes": data.get("like_count"), "comments": data.get("comment_count"),
            "url": url, "group": reason})
        lib.write_text(target / "description.txt", (data.get("description") or "") + "\n")
        fetched += 1
        if not args.no_transcripts and not fetch_transcript(command, url, target, args.lang):
            missing.append("%s: transcript (no '%s' subtitles)" % (video_id, args.lang))

    lib.write_json(folder / "channel.json", {
        "source": args.channel, "fetched_on": datetime.date.today().isoformat(),
        "listed": len(entries), "fetched": len(lib.load_videos(folder))})
    lib.write_text(folder / "unavailable.txt", "".join(line + "\n" for line in missing) or "nothing\n")
    print("listed %d, fetched %d, unavailable %d -> %s" % (len(entries), fetched, len(missing), folder))
    if not fetched:
        return 2
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
