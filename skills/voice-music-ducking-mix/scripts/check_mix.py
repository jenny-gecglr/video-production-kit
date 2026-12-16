#!/usr/bin/env python3
"""Check any finished audio or video file against the delivery rules.

  python check_mix.py --mix final.mp4 [--voice voice.wav --tail 0] [--cue cue.json]

M1 integrated loudness, target +-tolerance (default -16 +-1 LUFS)
M2 true peak (default at most -1 dBTP)
M3 length equals voice plus tail, +-0.1 s           (needs --voice)
M4 the same effect at least 15 s apart              (needs --cue)
M5 at most 6 effects in any 60 s                    (needs --cue)

A rule that cannot run is printed as SKIP, never passed silently.
Exit codes: 0 all rules that ran passed, 1 a rule failed, 2 bad input.
"""
import argparse
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mix as M  # noqa: E402


def check(a):
    rows = []

    def row(code, name, value, ok):
        rows.append({"rule": code, "name": name, "value": value,
                     "status": "SKIP" if ok is None else ("PASS" if ok else "FAIL")})

    lufs, peak = M.loudness(a.mix)
    row("M1", "loudness %g +-%g LUFS" % (a.target, a.tolerance), "%.1f LUFS" % lufs,
        abs(lufs - a.target) <= a.tolerance)
    row("M2", "true peak at most %g dBTP" % a.max_peak, "%.1f dBTP" % peak, peak <= a.max_peak)
    if a.voice:
        want, got = M.duration(a.voice) + a.tail, M.duration(a.mix)
        row("M3", "length is voice + %g s" % a.tail, "%.2f s, expected %.2f s" % (got, want), abs(got - want) <= 0.1)
    else:
        row("M3", "length is voice + tail", "no --voice", None)
    if a.cue:
        soon, busiest = M.crowded(M.read_cue(a.cue), a.min_gap, a.per_minute)
        row("M4", "same effect at least %g s apart" % a.min_gap,
            ", ".join("%s at %.1f s" % x for x in soon) or "no early repeat", not soon)
        row("M5", "at most %d effects in 60 s" % a.per_minute, "%d in the busiest minute" % busiest,
            busiest <= a.per_minute)
    else:
        row("M4", "effect spacing", "no --cue", None)
        row("M5", "effect density", "no --cue", None)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check loudness, peak, length and effect spacing.")
    ap.add_argument("--mix", required=True)
    ap.add_argument("--voice")
    ap.add_argument("--tail", type=float, default=0.0)
    ap.add_argument("--cue")
    ap.add_argument("--target", type=float, default=-16.0)
    ap.add_argument("--tolerance", type=float, default=1.0)
    ap.add_argument("--max-peak", type=float, default=M.PEAK_MAX)
    ap.add_argument("--min-gap", type=float, default=M.MIN_GAP)
    ap.add_argument("--per-minute", type=int, default=M.PER_MINUTE)
    ap.add_argument("--json", action="store_true")
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = ap.parse_args(argv)
    try:
        if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
            raise M.MixError("ffmpeg and ffprobe must be on PATH")
        for p in (a.mix, a.voice, a.cue):
            if p and not os.path.isfile(p):
                raise M.MixError("file not found: %s" % p)
        rows = check(a)
    except M.MixError as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(rows, indent=1))
    else:
        for r in rows:
            print("%s %-4s %-34s %s" % (r["rule"], r["status"], r["name"], r["value"]))
        ran = [r for r in rows if r["status"] != "SKIP"]
        print("SCORE %d/%d (%d skipped)" % (sum(r["status"] == "PASS" for r in ran), len(ran), len(rows) - len(ran)))
    return 1 if any(r["status"] == "FAIL" for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
