#!/usr/bin/env python3
"""Runs approvals.py on throwaway logs and checks every gate."""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "scripts" / "approvals.py"
STEPS = ROOT / "examples" / "steps.json"
results = []


def check(name, ok):
    results.append(bool(ok))
    print(f"{'ok  ' if ok else 'FAIL'} {name}")


with tempfile.TemporaryDirectory() as folder:
    log = Path(folder) / "decisions.md"

    def run(*args):
        done = subprocess.run([sys.executable, "-B", str(TOOL), *args, "--steps", str(STEPS),
                               "--log", str(log)], capture_output=True, text=True)
        return done.returncode

    def yes(step, said):
        return run("approve", step, "--said", said)

    check("status works without a log", run("status") == 0 and not log.exists())
    check("first step may start", run("can-start", "topic") == 0)
    check("later step is blocked", run("can-start", "script") == 1)
    check("out of order yes is refused", yes("script", "script okay") == 1)
    check("vague ok is refused", yes("topic", "ok") == 1 and not log.exists())
    check("negated phrase is refused", yes("topic", "not topic okay yet") == 1)
    check("question is refused", yes("topic", "is the topic okay?") == 1)
    check("phrase matches any case", yes("topic", "TOPIC OKAY, the second one") == 0)
    check("pipe and newline are kept in one row", yes("research", "research okay | go\non") == 0
          and run("status") == 0 and "research okay \\| go on" in log.read_text(encoding="utf-8"))
    check("script yes recorded", yes("script", "Script okay.") == 0)
    check("spends step needs its own yes", run("can-start", "voice") == 1)
    check("another step's phrase is refused", yes("voice", "script okay") == 1)
    check("spends step starts after its yes",
          yes("voice", "make the voice") == 0 and run("can-start", "voice") == 0)
    check("used spends the yes", run("used", "voice") == 0 and run("can-start", "voice") == 1)
    check("a spent yes cannot be used twice", run("used", "voice") == 1)
    check("a spent step still opens the next one", run("can-start", "pictures") == 1
          and yes("pictures", "make the pictures") == 0)
    check("a new sentence reopens the spent step",
          yes("voice", "make the voice again") == 0 and run("can-start", "voice") == 0)
    check("used is refused on a free step", run("used", "script") == 1)
    check("preview yes recorded", yes("preview", "preview okay") == 0)
    check("no render without the words", run("can-start", "render") == 1)
    check("render after the words",
          yes("render", "Final render.") == 0 and run("can-start", "render") == 0)
    check("withdraw recorded", run("withdraw", "script", "--said", "take back the script") == 0
          and "script (withdrawn)" in log.read_text(encoding="utf-8"))
    check("withdraw closes later steps",
          run("can-start", "render") == 1 and run("can-start", "voice") == 1)
    check("withdraw keeps earlier steps", run("can-start", "script") == 0)
    check("nothing left to withdraw", run("withdraw", "script", "--said", "again") == 1)
    check("unknown step is an input error", run("can-start", "music") == 2)
    with log.open("a", encoding="utf-8") as handle:
        handle.write("| 2026-01-01 | scirpt (withdrawn) | typo |\n")
    check("a row that cannot be read stops everything", run("can-start", "topic") == 2)

print(f"SELFTEST {'OK' if all(results) else 'FAILED'} {sum(results)}/{len(results)}")
sys.exit(0 if all(results) else 1)
