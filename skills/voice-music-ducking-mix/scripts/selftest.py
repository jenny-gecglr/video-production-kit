#!/usr/bin/env python3
"""End to end checks on synthetic tones. Needs ffmpeg and ffprobe on PATH."""
import array
import contextlib
import hashlib
import io
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "examples"))
import make_sample
import mix

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print("%s %s %s" % ("ok  " if ok else "FAIL", name, detail))


def call(args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = mix.main(args)
    return code, out.getvalue() + err.getvalue()


def digest(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def decode(path):
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-af", "pan=mono|c0=c0", "-ar", "8000",
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    samples = array.array("f")
    samples.frombytes(out)
    return samples


def amp(samples, freq, start, end):
    """Amplitude of one frequency inside a time window."""
    part = samples[int(start * 8000):int(end * 8000)]
    re_sum = sum(v * math.cos(2 * math.pi * freq * i / 8000) for i, v in enumerate(part))
    im_sum = sum(v * math.sin(2 * math.pi * freq * i / 8000) for i, v in enumerate(part))
    return 2 * math.hypot(re_sum, im_sum) / max(1, len(part))


def db(a, b):
    return 20 * math.log10(max(a, 1e-9) / max(b, 1e-9))


def value(text, label):
    return float(text.split(label)[1].split()[0])


def main():
    with tempfile.TemporaryDirectory() as tmp:
        p = lambda n: os.path.join(tmp, n)
        make_sample.make(tmp)
        sources = [p(n) for n in os.listdir(tmp)]
        before = {s: digest(s) for s in sources}
        base = ["--narration", p("voice.wav"), "--words", p("words.json"), "--plan", p("plan.txt")]

        code, text = call(base + ["--effect-cues", p("effects.json"), "--output", p("mix.wav")])
        check("mix is written without warnings", code == 0 and os.path.isfile(p("mix.wav")), text if code else "")
        x, voice = decode(p("mix.wav")), decode(p("voice.wav"))
        off = 0.5
        gain = value(text, "constant gain of")

        check("length is the voice file plus the lead-in", abs(len(x) / 8000 - 12.4) < 0.05, "%.2f s" % (len(x) / 8000))
        check("music alone before the first word",
              amp(x, 220, 0.02, 0.14) > 0.02 and amp(x, 440, 0.02, 0.45) < 0.002)
        drop = db(amp(x, 220, 4.4, 5.4), amp(x, 220, 0.7, 2.0))
        check("music is lower under speech than in a pause", abs(drop - 12) < 0.5, "%.2f dB" % drop)
        short = db(amp(x, 220, 2.15, 2.65), amp(x, 220, 0.7, 2.0))
        check("a short gap keeps the music low", abs(short) < 0.5, "%.2f dB" % short)
        reported = value(text, "music:")
        check("reported difference matches the settings", abs(reported - 12) < 0.3, "%.1f dB" % reported)

        changes = [db(amp(x, 440, s + off + 0.05, e + off - 0.05), amp(voice, 440, s + 0.05, e - 0.05))
                   for s, e in make_sample.WORDS]
        check("voice only receives the one constant gain",
              max(abs(c - gain) for c in changes) < 0.15, "gain %+.2f dB" % gain)
        check("second track takes over at the section change",
              amp(x, 330, 9.3, 9.6) > 10 * amp(x, 220, 9.3, 9.6)
              and amp(x, 220, 7.0, 7.5) > 10 * amp(x, 330, 7.0, 7.5))
        check("effect is placed at its time",
              amp(x, 880, 4.75, 4.95) > 0.02 and amp(x, 880, 4.0, 4.5) < 0.002)

        level, peak = mix.loudness(p("mix.wav"))
        check("peak stays at or under -1 dB", peak <= -1.0, "%.1f dB" % peak)
        check("loudness reaches the target", abs(level + 14) < 0.3, "%.1f LUFS" % level)
        code, text = call(base + ["--output", p("loud.flac"), "--loudness", "0"])
        check("an unreachable target is limited and reported",
              code == 1 and "held back" in text and mix.loudness(p("loud.flac"))[1] <= -1.0)

        env = mix.envelope([(1.0, 2.0)], 4.0, -22, -10, 0.35)
        step = max(abs(env[i + 1] - env[i]) for i in range(len(env) - 1))
        check("gain curve has smooth ramps", step < 0.002, "largest step %.5f" % step)

        with open(p("flat.json"), "w", encoding="utf-8") as f:
            json.dump([{"word": "a", "start": s, "end": e} for s, e in make_sample.WORDS], f)
        check("a flat list and the words wrapper read the same",
              mix.load_words(p("flat.json")) == mix.load_words(p("words.json")))
        with open(p("old.json"), "w", encoding="utf-8") as f:
            json.dump([{"w": "a", "s": 0.0, "e": 0.4}], f)
        try:
            mix.load_words(p("old.json"))
            old_msg = ""
        except mix.MixError as exc:
            old_msg = str(exc)
        check("old w/s/e keys are refused naming word/start/end", all(k in old_msg for k in ("word", "start", "end")), old_msg)

        kept = digest(p("mix.wav"))
        code, _ = call(base + ["--output", p("mix.wav")])
        check("existing output is refused", code == 2 and digest(p("mix.wav")) == kept)
        code, _ = call(base + ["--output", p("voice.wav")])
        check("a source file is never used as output", code == 2)

        with open(p("bad.txt"), "w", encoding="utf-8") as f:
            f.write("0 | missing.wav\n")
        code, _ = call(base[:4] + ["--plan", p("bad.txt"), "--output", p("none.wav")])
        check("missing music is an input error", code == 2 and not os.path.exists(p("none.wav")))

        check("source files are unchanged", all(digest(s) == h for s, h in before.items()))

    good = sum(RESULTS)
    print("SELFTEST %s %d/%d" % ("OK" if good == len(RESULTS) else "FAILED", good, len(RESULTS)))
    return 0 if good == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
