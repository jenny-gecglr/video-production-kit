#!/usr/bin/env python3
"""Self test for mix.py and check_mix.py. All audio is generated at run time.

Each rule is checked on a good case and on a deliberately broken one that must
be caught. Needs ffmpeg and ffprobe.
"""
import argparse
import array
import contextlib
import io
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "examples"))
import check_mix  # noqa: E402
import make_sample  # noqa: E402
import mix as M  # noqa: E402

RESULTS = []


def rule(name, good, broken_caught, detail=""):
    ok = bool(good) and bool(broken_caught)
    RESULTS.append(ok)
    print("  [%s] %s%s" % ("OK" if ok else "FAIL", name,
                           "" if ok else "  <- good: %s, broken caught: %s %s" % (bool(good), bool(broken_caught), detail)))


def quiet(fn, args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = fn(args)
        except SystemExit as e:
            code = e.code
    return code, out.getvalue() + err.getvalue()


def pcm(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                       capture_output=True, check=True)
    return array.array("h", r.stdout)


def level(x, a, b):
    part = x[int(a * 16000):int(b * 16000)]
    return 10 * math.log10(sum(v * v for v in part) / len(part) + 1e-9)


def statuses(args):
    code, text = quiet(check_mix.main, args + ["--json"])
    return {r["rule"]: r["status"] for r in json.loads(text)}, code


def main():
    argparse.ArgumentParser(description="Self test for voice-music-ducking-mix").parse_args()
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        print("SELFTEST FAILED: ffmpeg and ffprobe are required")
        return 1
    tmp = tempfile.mkdtemp(prefix="mix_selftest_")
    try:
        p = lambda name: os.path.join(tmp, name)
        make_sample.make(tmp, speech=((2.0, 8.0), (12.0, 18.0)), voice_length=20.0)
        voice, cue = p("voice.wav"), p("cue.json")
        music = [p("music_a.wav"), p("music_b.wav")]
        with open(cue, "w", encoding="utf-8") as f:
            json.dump([{"t": 10.0, "file": "bell.wav"}], f)
        base = ["--voice", voice, "--music"] + music + ["--tail", "4", "--fade", "1", "--end-fade", "1"]

        code, text = quiet(M.main, base + ["--out", p("good.wav"), "--stems"])
        if code != 0:
            print(text)
            print("SELFTEST FAILED: the sample mix did not pass")
            return 1
        with open(p("good.report.json"), encoding="utf-8") as f:
            report = json.load(f)
        flat, ducked, speech = pcm(p("good.music_flat.wav")), pcm(p("good.music_ducked.wav")), pcm(voice)

        def change(a, b, x=ducked):
            return level(x, a, b) - level(flat, a, b)

        rule("music is cut by 8 dB while someone speaks",
             abs(change(3, 7) + 8) < 0.5 and abs(change(13, 17) + 8) < 0.5, abs(change(3, 7, flat) + 8) >= 0.5)
        rule("music is untouched between and after speech",
             abs(change(9.0, 11.6)) < 0.3 and abs(change(19.0, 23.0)) < 0.3, abs(change(3, 7)) >= 0.3)
        def ramps(x):
            early, late = change(1.86, 1.94, x), change(8.36, 8.44, x)     # halfway down, halfway back
            return -6.5 < early < -0.8 and -6.5 < late < -0.8 and abs(change(1.6, 1.75, x)) < 0.3

        # broken case: the same bed with an instant gate instead of ramps
        gate = M.duck_expression([(2.0, 8.0), (12.0, 18.0)], 8.0, 0.001, 0.001)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p("good.music_flat.wav"), "-af",
                        "asetnsamples=n=1024,volume='%s':eval=frame" % gate, p("gate.wav")], check=True)
        rule("the cut starts before speech and comes back slowly after it", ramps(ducked), not ramps(pcm(p("gate.wav"))))
        under = level(flat, 13, 17) - level(speech, 13, 17)
        code, _ = quiet(M.main, base + ["--out", p("loud.wav"), "--stems", "--music-db", "-6"])
        louder = level(pcm(p("loud.music_flat.wav")), 13, 17) - level(speech, 13, 17)
        rule("the music bed sits about 18 dB under the voice", -21 < under < -15, not -21 < louder < -15,
             "%.1f %.1f" % (under, louder))

        only = ["--voice", voice, "--tail", "4"]
        quiet(M.main, only + ["--out", p("fx.wav"), "--effects", cue])
        quiet(M.main, only + ["--out", p("nofx.wav")])
        rule("an effect is heard at its cue time",
             level(pcm(p("fx.wav")), 10.0, 10.3) > level(pcm(p("fx.wav")), 9.0, 9.3) + 20,
             level(pcm(p("nofx.wav")), 10.0, 10.3) < level(pcm(p("nofx.wav")), 13.0, 13.3) - 20)

        plan = M.music_plan([12.0, 9.0], 50.0, 5.0, 3.0)

        def joined(pieces):
            return all(abs(a["start"] + a["length"] - b["start"]) < 0.06 for a, b in zip(pieces, pieces[1:]))

        rule("music repeats follow each other and each ends in a fade",
             joined(plan) and all(x["fade"] > 0 for x in plan) and plan[-1]["fade"] == 3.0,
             not joined(plan[:2] + plan[3:]))

        st, code = statuses(["--mix", p("good.wav"), "--voice", voice, "--tail", "4", "--cue", cue])
        st_quiet, _ = statuses(["--mix", p("music_a.wav")])
        rule("M1 loudness is -16 LUFS", st["M1"] == "PASS" and code == 0, st_quiet["M1"] == "FAIL")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "aevalsrc='sin(2*PI*997*t)':d=3:s=48000",
                        p("hot.wav")], check=True)
        st_hot, _ = statuses(["--mix", p("hot.wav")])
        rule("M2 true peak is checked", st["M2"] == "PASS", st_hot["M2"] == "FAIL")
        st_len, _ = statuses(["--mix", p("good.wav"), "--voice", voice, "--tail", "9"])
        rule("M3 length is voice plus tail", st["M3"] == "PASS", st_len["M3"] == "FAIL")
        for name, times in (("close.json", (1.0, 6.0)), ("busy.json", tuple(range(0, 56, 8)))):
            with open(p(name), "w", encoding="utf-8") as f:
                json.dump([{"t": t, "file": "bell.wav", "name": "bell" if name == "close.json" else "fx%d" % t}
                           for t in times], f)
        st_close, _ = statuses(["--mix", p("good.wav"), "--cue", p("close.json")])
        rule("M4 the same effect is not repeated too soon", st["M4"] == "PASS", st_close["M4"] == "FAIL")
        st_busy, _ = statuses(["--mix", p("good.wav"), "--cue", p("busy.json")])
        rule("M5 effects are not crowded", st["M5"] == "PASS", st_busy["M5"] == "FAIL")
        rule("a rule without its input says SKIP", st_quiet["M3"] == "SKIP", st_quiet["M3"] != "PASS")

        many = [(i * 4.0 + 1, i * 4.0 + 3) for i in range(300)]

        def accepted(expression):
            return subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=d=0.2", "-af",
                                   "volume='%s':eval=frame" % expression, "-f", "null", "-"],
                                  capture_output=True).returncode == 0

        flat_sum = "+".join("between(t,%d,%d)" % (a, b) for a, b in many)
        rule("300 speech stretches still give a filter ffmpeg accepts",
             accepted(M.duck_expression(many, 8.0)), not accepted("1-0.5*(%s)" % flat_sum))

        silent = p("silent.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=d=3", silent], check=True)
        cases = [["--voice", p("nothing.wav"), "--out", p("x.wav")],
                 ["--voice", silent, "--out", p("x.wav")],
                 ["--voice", voice, "--out", p("x.mp3")],
                 ["--voice", voice, "--out", p("x.wav"), "--effects", p("voice.wav")],
                 ["--voice", voice, "--out", p("good.wav")]]
        codes = [quiet(M.main, c)[0] for c in cases]
        rule("bad input and an existing output end with exit code 2",
             os.path.exists(p("good.wav")) and codes == [2] * len(cases), not os.path.exists(p("x.wav")), str(codes))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    passed, total = sum(RESULTS), len(RESULTS)
    print("SELFTEST %s %d/%d" % ("OK" if passed == total else "FAILED", passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
