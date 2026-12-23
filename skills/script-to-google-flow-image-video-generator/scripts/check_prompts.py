#!/usr/bin/env python3
"""Check a prompt file, and its script if there is one, before any credit is spent.

usage:
  python check_prompts.py --prompts prompts.txt [--audio-seconds 62.4]
  python check_prompts.py --script script.txt --prompts prompts.txt --map map.tsv
                          [--srt subtitles.srt] [--audio-seconds 62.4]
  python check_prompts.py --selftest

prompts.txt : blocks "NNN | IMAGE|VIDEO | mm:ss.s-mm:ss.s | 6.0 s" followed by one paragraph
map.tsv     : NNN <TAB> the exact script words spoken during that scene
Without --script and --map only the labels and times are checked.
Exit code 0 = clean, 1 = problems found, 2 = wrong options or a file could not be read.
"""
import argparse
import re
import sys

LABEL = re.compile(
    r"^(\d{3,}) \| (IMAGE|VIDEO) \| (\d+:\d\d(?:\.\d+)?)\s*[-\u2013]\s*(\d+:\d\d(?:\.\d+)?)"
    r" \| (\d+(?:\.\d+)?) ?s\s*$"
)
# anything that looks like a label, so a badly written one is reported and not skipped
LABEL_LIKE = re.compile(
    r"^\W*\d{3,}\s*\||^\W*\d+\W*\|.*\|.*\||\|\s*(?:IMAGE|VIDEO)\s*\|"
    r"|\d[:]\d\d\S*\s*[-\u2013]\s*\d+[:]\d\d\S*\s*\|", re.I)
CUE = re.compile(r"(\d+):(\d\d):(\d\d)[,.](\d+)\s*-->\s*(\d+):(\d\d):(\d\d)[,.](\d+)")
TOL = 0.15          # seconds, for label arithmetic
SYNC_TOL = 1.5      # seconds, scene start against the subtitle time of its first word


def words(text):
    return re.findall(r"\w+", text.lower().replace("\u2019", "").replace("'", ""))


def seconds(stamp):
    m, s = stamp.split(":")
    return int(m) * 60 + float(s)


def parse_prompts(text):
    scenes, problems = [], []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not LABEL_LIKE.search(line):
            continue
        m = LABEL.match(line.strip())
        if not m:
            problems.append("bad label: " + line.strip())
            continue
        body = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if not body or LABEL_LIKE.search(body):
            problems.append(m[1] + ": no prompt paragraph under the label")
        scenes.append(dict(n=m[1], kind=m[2], start=seconds(m[3]), end=seconds(m[4]), dur=float(m[5])))
    return scenes, problems


def srt_word_times(text):
    out = []
    for block in re.split(r"\n\s*\n", text.replace("\r", "")):
        m = CUE.search(block)
        if not m:
            continue
        g = m.groups()
        a = int(g[0]) * 3600 + int(g[1]) * 60 + float(g[2] + "." + g[3])
        b = int(g[4]) * 3600 + int(g[5]) * 60 + float(g[6] + "." + g[7])
        w = words(re.sub(r"<[^>]+>|\{\\[^}]*\}", "", block[m.end():]))
        out += [(x, a + (b - a) * k / len(w)) for k, x in enumerate(w)]
    return out


def check(script, prompts, mapping, srt=None, audio=None):
    """script and mapping are both None when there is no script to compare with."""
    scenes, problems = parse_prompts(prompts)
    if not scenes:
        return problems + ["no prompts found"]
    rows = {}
    for line in (mapping or "").splitlines():
        if line.strip():
            n, _, sentence = line.partition("\t")
            if n.strip() in rows:
                problems.append(n.strip() + ": listed twice in the map")
            rows[n.strip()] = words(sentence)

    clock = 0.0
    for k, s in enumerate(scenes, 1):
        if s["n"] != "%03d" % k:
            problems.append("%s: expected number %03d" % (s["n"], k))
        if abs(s["end"] - s["start"] - s["dur"]) > TOL:
            problems.append("%s: duration %.1f s does not match its time range" % (s["n"], s["dur"]))
        if abs(s["start"] - clock) > TOL:
            problems.append("%s: gap or overlap, starts at %.1f but the previous scene ends at %.1f"
                            % (s["n"], s["start"], clock))
        clock = s["end"]
        if s["kind"] == "VIDEO" and not (3 - TOL <= s["dur"] <= 15 + TOL):
            problems.append("%s: a video must be 3 to 15 s" % s["n"])
        if script is not None and not rows.get(s["n"]):
            problems.append(s["n"] + ": no script words in the map")
    for n in sorted(set(rows) - {s["n"] for s in scenes}):
        problems.append(n + ": in the map but not in the prompt file")
    if audio is not None and abs(clock - audio) > 1.0:
        problems.append("scenes end at %.1f s but the audio is %.1f s" % (clock, audio))

    if script is None:
        return problems
    want = words(script)
    got = [w for s in scenes for w in rows.get(s["n"], [])]
    if want != got:
        i = next((i for i, (a, b) in enumerate(zip(want, got)) if a != b), min(len(want), len(got)))
        problems.append("script and map differ at word %d: script has '%s', map has '%s'"
                        % (i + 1, " ".join(want[i:i + 6]), " ".join(got[i:i + 6])))
    elif srt is not None:
        timed = srt_word_times(srt)
        if not timed:
            problems.append("no subtitles found in the SRT, timing not checked")
        elif [w for w, _ in timed] != want:
            problems.append("subtitle words differ from the script, timing not checked")
        else:
            pos = 0
            for s in scenes:
                if not rows.get(s["n"]):
                    continue
                t = timed[pos][1]
                # the first scene always starts at 0, so music or silence before the voice is fine
                if s is not scenes[0] and abs(t - s["start"]) > SYNC_TOL:
                    problems.append("%s: starts at %.1f s, its words are spoken at %.1f s" % (s["n"], s["start"], t))
                pos += len(rows[s["n"]])
    return problems


def selftest():
    script = "The clock stops. Nobody moves."
    prompts = ("001 | IMAGE | 00:00.0-00:03.0 | 3.0 s\nA clock.\n\n"
               "002 | VIDEO | 00:03.0-00:07.0 | 4.0 s\nA still room.\n\nCHECK note\n")
    mapping = "001\tThe clock stops.\n002\tNobody moves.\n"
    srt = "1\n00:00:00,000 --> 00:00:03,000\nThe clock stops.\n\n2\n00:00:03,000 --> 00:00:05,000\nNobody moves.\n"
    cases = [
        ("clean", check(script, prompts, mapping, srt, 7.0), None),
        ("skipped sentence", check(script + " Then rain.", prompts, mapping), "differ at word"),
        ("gap", check(script, prompts.replace("00:03.0-00:07.0", "00:04.0-00:08.0"), mapping), "gap or overlap"),
        ("wrong duration", check(script, prompts.replace("| 4.0 s", "| 6.0 s"), mapping), "does not match"),
        ("short video", check(script, prompts.replace("00:03.0-00:07.0 | 4.0", "00:03.0-00:05.0 | 2.0"), mapping), "3 to 15"),
        ("out of sync", check(script, prompts, mapping, srt.replace("00:00:03", "00:00:09")), "spoken at"),
        ("missing row", check(script, prompts, "001\tThe clock stops. Nobody moves.\n"), "no script words"),
        ("tagged subtitles", check(script, prompts, mapping, srt.replace("Nobody moves.", "<i>Nobody moves.</i>")), None),
        ("late narration", check(script, prompts, mapping, srt.replace("00:00:00,000", "00:00:02,000")), None),
        ("empty subtitles", check(script, prompts, mapping, ""), "no subtitles found"),
        ("silent end scene", check(script, prompts + "\n003 | IMAGE | 00:07.0-00:09.0 | 2.0 s\nDark.\n", mapping, srt), "no script words"),
        ("audio length", check(script, prompts, mapping, audio=30.0), "audio is"),
        ("no script", check(None, prompts, None, audio=7.0), None),
        ("no script, short number", check(None, prompts + "\n03 | IMAGE | 00:07.0-00:09.0 | 2.0 s\nDark.\n", None), "bad label"),
        ("no script, missing type", check(None, prompts + "\n003 | 00:07.0-00:09.0 | 2.0 s\nDark.\n", None), "bad label"),
        ("no script, list mark", check(None, prompts + "\n- 003 | IMAGE | 00:07.0-00:09.0 | 2.0 s\nDark.\n", None), "bad label"),
        ("no script, gap", check(None, prompts.replace("00:03.0-00:07.0", "00:04.0-00:08.0"), None), "gap or overlap"),
        ("no script, audio length", check(None, prompts, None, audio=30.0), "audio is"),
        ("no script, no paragraph", check(None, prompts.replace("A clock.\n", ""), None), "no prompt paragraph"),
    ]
    bad = [name for name, out, want in cases
           if (out != [] if want is None else not any(want in p for p in out))]
    print("selftest %d/%d%s" % (len(cases) - len(bad), len(cases), "" if not bad else " FAILED: " + ", ".join(bad)))
    return 1 if bad else 0


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Check a prompt file, and its script if there is one.")
    ap.add_argument("--script")
    ap.add_argument("--prompts")
    ap.add_argument("--map")
    ap.add_argument("--srt")
    ap.add_argument("--audio-seconds", type=float)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.prompts:
        ap.error("--prompts is required")
    if bool(a.script) != bool(a.map):
        ap.error("--script and --map go together: give both, or neither if there is no script")
    if a.srt and not a.script:
        ap.error("--srt needs --script and --map")
    try:
        read = lambda p: open(p, encoding="utf-8-sig").read() if p else None
        out = check(read(a.script), read(a.prompts), read(a.map), read(a.srt), a.audio_seconds)
    except (OSError, UnicodeDecodeError) as e:
        print("cannot read: %s" % e)
        return 2
    if out:
        print("\n".join(out))
    elif a.script:
        print("clean")
    else:
        print("clean (%d scenes, labels and times only, no script to compare)" % len(parse_prompts(read(a.prompts))[0]))
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main())
