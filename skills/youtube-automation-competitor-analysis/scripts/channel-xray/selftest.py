#!/usr/bin/env python3
"""Run every tool on fixtures built here, with a broken case per rule. No network is used.

yt-dlp is replaced by a small stand-in program that answers with fixture JSON, so the
collector is tested without contacting any website.

Prints "SELFTEST OK n/n" and exits 0, or lists the failed cases and exits 1.
"""
import io
import json
import os
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import measure_transcript  # noqa: E402
import xray_lang  # noqa: E402

STAND_IN = r'''
import json, sys
args = sys.argv[1:]
url = args[-1]
if "--flat-playlist" in args:
    if "broken" in url:
        sys.stderr.write("ERROR: no such channel")
        sys.exit(1)
    assert url.endswith("/@fixture/videos"), url
    entries = [{"id": "vid%02d" % n, "title": "Why test %d?" % n, "view_count": v}
               for n, v in enumerate([500, 9000, 100, 7000, 3000, 8000, None], 1)]
    print(json.dumps({"entries": entries}))
elif "--write-subs" in args:
    out = args[args.index("-o") + 1]
    if not url.endswith("vid04"):
        with open(out + ".en.vtt", "w", encoding="utf-8") as handle:
            handle.write("WEBVTT\nKind: captions\nLanguage: en\n\n1\n00:00.000 --> 00:02.000\n<c>hello &amp; welcome</c>\n\n"
                         "2\n00:02.000 --> 00:04.000\nhello &amp; welcome\n1984\n")
else:
    number = int(url.rsplit("vid", 1)[1])
    if number == 6:
        sys.exit(1)
    print(json.dumps({"title": "Why test %d?" % number, "view_count": number * 100, "upload_date": "202601%02d" % number,
                      "duration": 600, "description": "d"}))
'''


def run(script, *args):
    done = subprocess.run([sys.executable, "-B", os.path.join(HERE, script)] + [str(a) for a in args],
                          capture_output=True, text=True, encoding="utf-8")
    return done.returncode, done.stdout + done.stderr


def write(folder, name, text):
    path = os.path.join(folder, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    return path


def read(*parts):
    with io.open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


def channel(root, rows, listed=None, fetched="2026-06-01"):
    """rows: (date, views) pairs."""
    for number, (date, views) in enumerate(rows):
        write(root, "videos/v%d/meta.json" % number,
              json.dumps({"id": "v%d" % number, "title": "T %d" % number, "date": date, "views": views, "duration_s": 60}))
    write(root, "channel.json", json.dumps({"fetched_on": fetched, "listed": listed or len(rows), "fetched": len(rows)}))
    return root


def main():
    results = []

    def case(name, got, code, *needles):
        ok = got[0] == code and all(n in got[1] for n in needles)
        results.append((name, ok, "exit %s: %s" % (got[0], got[1].strip()[-600:])))

    def truth(name, value):
        results.append((name, bool(value), "condition was false"))

    with tempfile.TemporaryDirectory() as tmp:
        fake = write(tmp, "fake_ytdlp.py", STAND_IN)
        data = os.path.join(tmp, "data")
        case("fetch with stand-in",
             run("fetch_channel.py", "https://www.youtube.com/@fixture/featured?x=1", data, "--ytdlp", fake,
                 "--top", "3", "--least", "1", "--newest", "1", "--pause", "0"),
             1, "listed 7, fetched 4")
        videos = sorted(os.listdir(os.path.join(data, "videos")))
        truth("picks top, least and newest", videos == ["vid01", "vid02", "vid03", "vid04"])
        groups = {v: json.loads(read(data, "videos", v, "meta.json"))["group"] for v in videos}
        truth("records why a video was picked",
              groups == {"vid01": "newest", "vid02": "most_viewed", "vid03": "least_viewed", "vid04": "most_viewed"})
        missing = read(data, "unavailable.txt")
        truth("failed metadata is listed, not invented", "vid06: metadata" in missing)
        truth("missing subtitles are listed", "vid04: transcript" in missing)
        truth("subtitle tags, numbering and repeats removed",
              read(data, "videos", "vid02", "transcript.txt").strip() == "hello & welcome 1984")
        truth("titles sorted by views", read(data, "titles.tsv").startswith("9000\t"))
        case("bad channel stops", run("fetch_channel.py", "https://www.youtube.com/@broken", data, "--ytdlp", fake),
             2, "could not list")
        case("negative count rejected", run("fetch_channel.py", "u", data, "--top", "-1"), 2, "cannot be negative")

        titles = write(tmp, "titles.txt", "Why YOU fail: 3 reasons\nHow to start?\n" + "x" * 80 + "\nWhat now\n")
        case("title patterns", run("measure_titles.py", titles), 0, '"contains a number": 25.0',
             '"has a question mark": 25.0', '"addresses you / your": 25.0', '"has an ALL CAPS word (3+ letters)": 25.0',
             '"uses a separator (dash, pipe, colon)": 25.0', "\"starts with 'how to'\": 25.0",
             '"starts with why / what / when / who": 50.0', '"over_70_characters": 1')
        case("empty titles fail", run("measure_titles.py", write(tmp, "empty.txt", "\n")), 2, "no titles")

        words = "for example the examination was fine " * 10
        text = write(tmp, "t.txt", words + "please subscribe we are done imagine that you know")
        case("transcript markers are counted", run("measure_transcript.py", text), 0, '"examples_and_analogies": 159.4')
        case("call to action position", run("measure_transcript.py", text), 0, '"subscribe": [\n   88')
        part = write(tmp, "p.json", json.dumps({"markers": {"hype": ["exam"]}}))
        case("markers match whole words only", run("measure_transcript.py", text, "--markers", part), 0, '"hype": 0.0')
        twice = write(tmp, "n.txt", "word " * 98 + "see you next time")
        case("overlapping phrases count once", run("measure_transcript.py", twice), 0, '"next_video": [\n   96\n  ]')
        case("short transcript fails", run("measure_transcript.py", write(tmp, "s.txt", "too short")), 2, "at least 50")
        custom = write(tmp, "m.json", json.dumps({"markers": {"hype": ["examination"]}}))
        case("custom markers replace a list", run("measure_transcript.py", text, "--markers", custom), 0, '"hype": 144.9')
        case("bad marker file", run("measure_transcript.py", text, "--markers", write(tmp, "bad.json", "{")), 2, "not valid JSON")

        # other languages: 80 filler words that match no list, then the words under test
        tr_caps = write(tmp, "tr1.txt", "kedi yavru sütü içer " * 20 + "HİÇ DÜŞÜNDÜNÜZ MÜ NASIL OLUYOR DA")
        case("turkish capitals: I is read as ı and İ as i", run("measure_transcript.py", tr_caps, "--lang", "tr"), 0,
             '"language": "tr"', '"question_words": 23.3')
        case("wrong language finds nothing", run("measure_transcript.py", tr_caps), 0,
             '"language": "en"', '"question_words": 0.0')
        tr_calls = write(tmp, "tr2.txt", "kedi yavru sütü içer " * 20 + "lütfen abone olun yorumlarda yazın")
        case("turkish endings: abone olun is a subscribe call", run("measure_transcript.py", tr_calls, "--lang", "tr"),
             0, '"subscribe": [\n   95\n  ]')
        case("turkish endings: yorumlarda is a comment call", run("measure_transcript.py", tr_calls, "--lang", "tr"),
             0, '"comment": [\n   98\n  ]')
        case("english lists miss the turkish call", run("measure_transcript.py", tr_calls), 0, '"subscribe": []')
        pt = write(tmp, "pt.txt", "gato mansinho dorme calmo " * 20 + "por favor inscreva-se e deixe seu like")
        case("portuguese: inscreva-se and a like call", run("measure_transcript.py", pt, "--lang", "pt-BR"), 0,
             '"language": "pt-BR"', '"subscribe": [\n   94\n  ]', '"like": [\n   97\n  ]')
        case("portuguese code in other spellings", run("measure_transcript.py", pt, "--lang", "pt"), 0, '"language": "pt-BR"')
        es = write(tmp, "es.txt", "gato tranquilo duerme quieto " * 20 + "por favor suscríbete y dale like")
        case("spanish: accented suscríbete and a like call", run("measure_transcript.py", es, "--lang", "es"), 0,
             '"language": "es"', '"subscribe": [\n   95\n  ]', '"like": [\n   98\n  ]')
        case("unknown language stops", run("measure_transcript.py", es, "--lang", "xx"), 2, "unknown language 'xx'",
             "en, tr, pt-BR, es")
        truth("every language has the same lists as English",
              all(sorted(lang["markers"]) == sorted(xray_lang.ENGLISH["markers"])
                  and sorted(lang["calls_to_action"]) == sorted(xray_lang.ENGLISH["calls_to_action"])
                  and sorted(lang["pronouns"]) == ["I", "we", "you"] and lang["stop"] and lang["name"]
                  for lang in xray_lang.LANGUAGES.values()))
        truth("no word list entry is empty, upper case or has a stem under 4 letters",
              all(w == w.lower() and w.strip() and not (w.endswith("*") and len(w.rstrip("*")) < 4 and " " not in w)
                  for lang in xray_lang.LANGUAGES.values()
                  for group in (list(lang["markers"].values()) + list(lang["calls_to_action"].values()))
                  for w in group))
        def found(code, group, name, spoken):
            language = xray_lang.get(code)
            return len(measure_transcript.hits(xray_lang.lower(spoken, language), language[group][name]))
        truth("common look-alike words are not counted as calls or markers",
              [found("tr", "calls_to_action", "comment", "rüya yorumu ve yorumlamak"),
               found("tr", "markers", "tied_to_now", "bugün size anlatacağım"),
               found("tr", "calls_to_action", "like", "like atmosfer"),
               found("pt-BR", "markers", "question_words", "e se tornou"),
               found("pt-BR", "calls_to_action", "next_video", "no próximo ano"),
               found("pt-BR", "calls_to_action", "comment", "comentou que"),
               found("es", "calls_to_action", "comment", "comentó que"),
               found("es", "markers", "story_and_history", "una vez que")] == [0] * 8)
        truth("the calls and markers they stand next to are counted",
              [found("tr", "calls_to_action", "comment", "yorumlarda yazın"),
               found("tr", "calls_to_action", "like", "like atmayı unutmayın"),
               found("pt-BR", "calls_to_action", "comment", "comente aqui"),
               found("es", "calls_to_action", "comment", "deja un comentario")] == [1] * 4)
        turkish = os.path.join(tmp, "turkish")
        write(turkish, "videos/t1/meta.json", json.dumps({"id": "t1", "title": "Neden?", "views": 10, "date": "20260101", "duration_s": 60}))
        write(turkish, "videos/t1/transcript.txt", "kedi yavru sütü içer " * 20 + "lütfen abone olun")
        case("report with the turkish lists", run("report.py", turkish, "--lang", "tr"), 0,
             "word lists: Turkish", "Calls to action: subscribe at 98%")
        case("report names the lists it used when none are found", run("report.py", turkish), 0,
             "none found by these English word lists")
        case("report with an unknown language", run("report.py", turkish, "--lang", "xx"), 2, "unknown language")

        # ages on 2026-06-01: 2, 31, 61, 92, 151 days
        grow = channel(os.path.join(tmp, "grow"), [("20260530", 100000), ("20260501", 6200), ("20260401", 12200),
                                                   ("20260301", 4600), ("20260101", 7550)])
        case("newer doing better", run("measure_age_curve.py", grow), 0, '"newer_to_older_ratio": 4.0',
             '"videos_in_curve": 4', "Newer videos get more", "more than half")
        fade = channel(os.path.join(tmp, "fade"), [("20260501", 100), ("20260401", 100), ("20260301", 9200),
                                                   ("20260101", 15100)], listed=20)
        case("older doing better, biased sample warned", run("measure_age_curve.py", fade), 0,
             "Older videos do far better", "Only 4 of 20")
        flat = channel(os.path.join(tmp, "flat"), [("20260501", 3100), ("20260401", 6100), ("20260301", 9200),
                                                   ("20260101", 15100)])
        case("flat curve", run("measure_age_curve.py", flat), 0, "no clear curve")
        case("ages use the fetch date", run("measure_age_curve.py", flat), 0, '"as_of": "2026-06-01"')
        case("too few videos", run("measure_age_curve.py", channel(os.path.join(tmp, "few"), [("20260101", 5)])), 2, "at least 4")
        case("bad date", run("measure_age_curve.py", flat, "--as-of", "soon"), 2, "not a date")

        out = os.path.join(tmp, "report.md")
        case("report from fetched data", run("report.py", data, "--out", out), 0, "wrote")
        text = read(out)
        truth("report says what was not measured", "not measured: " in text)
        truth("report has title table", "| addresses you / your |" in text)
        case("report on a missing folder", run("report.py", os.path.join(tmp, "nope")), 2, "not a folder")
        os.makedirs(os.path.join(tmp, "blank"))
        case("report on an empty folder", run("report.py", os.path.join(tmp, "blank")), 2, "nothing to measure")

        # the competitor analysis layout: videos/<rank>_<views>_<id>/, duration_sec, titles.txt
        comp = os.path.join(tmp, "competitor")
        spoken = "you see why we love clocks and why you keep them running " * 6
        write(comp, "videos/01_9000_ab_c1/meta.json", json.dumps(
            {"id": "ab_c1", "title": "Why A?", "views": 9000, "date": "20260101", "duration_sec": 600}))
        write(comp, "videos/01_9000_ab_c1/transcript.txt", spoken)
        write(comp, "videos/02_5000_xy-2/meta.json", json.dumps(
            {"title": "What B", "views": 5000, "date": "20260201", "duration_sec": 1200, "duration_s": 300}))
        write(comp, "videos/02_5000_xy-2/transcript.txt", spoken)
        write(comp, "titles.txt", "9000\tWhy A?\n5000\tWhat B\n100\tHow C\n")
        measured = os.path.join(tmp, "competitor.json")
        case("report on the competitor layout", run("report.py", comp, "--json", measured), 0, "## Transcripts")
        got = json.loads(read(measured)) if os.path.exists(measured) else {}
        top = (got.get("titles") or {}).get("top_videos") or [{}, {}]
        truth("competitor layout: titles.txt is read", (got.get("titles") or {}).get("titles") == 3)
        truth("competitor layout: duration_sec gives the minutes", top[0].get("minutes") == 10.0)
        truth("competitor layout: duration_s wins over duration_sec", top[-1].get("minutes") == 5.0)
        truth("competitor layout: transcripts in numbered folders are measured, id from the folder name",
              sorted(got.get("transcripts") or {}) == ["ab_c1", "xy-2"])

    failed = [(n, d) for n, ok, d in results if not ok]
    for name, detail in failed:
        print("FAILED %s -> %s" % (name, detail))
    print("SELFTEST %s %d/%d" % ("OK" if not failed else "FAILED", len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
