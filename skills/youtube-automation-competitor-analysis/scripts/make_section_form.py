#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Builds the choose-and-fill HTML form of ONE section of the pattern question list. Costs no model tokens.

Usage:  python -I -X utf8 scripts/make_section_form.py LIST.md                          (lists the sections)
        python -I -X utf8 scripts/make_section_form.py LIST.md <section no> OUTPUT.html
        python -I -X utf8 scripts/make_section_form.py --selftest
LIST is the same 7-column list that check_pattern_coverage.py reads. The form is built by make_quick_form.py
(same folder) and its row count is compared with the section.
EXIT: 0 fine; 1 row mismatch, broken row or empty list; 2 input error or failed self-test."""
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import check_pattern_coverage as gate  # noqa: E402


def sections(text):
    out = []
    for part in re.split(r"(?m)^## ", text)[1:]:
        title = part.split("\n", 1)[0].strip()
        data, bad = gate.rows(part, 7)
        if data or bad:
            out.append((title, data, bad))
    return out


def form_input(number, title, data):
    items = [{"id": gate.ident(c[0]), "title": "%s. %s" % (gate.ident(c[0]), c[1]),
              "description": "Competitor: %s || Ours: %s || Difference: %s || Support: %s" % (c[2], c[3], c[4], c[6]),
              "suggestion": c[5].replace("*", "")} for c in data]
    return {"title": "Questions %d: %s" % (number, title), "options": ["Take", "Merge", "Skip"],
            "summary": ["Pick one on every row: Take, Merge or Skip. Add a note if you like.",
                        "What was measured in the competitor sits next to what we have. The data does not prove what brings the views.",
                        "When you are done, press 'Copy result' and paste it into the chat."],
            "items": items}


def build(list_path, number=None, output=None):
    try:
        secs = sections(io.open(list_path, encoding="utf-8-sig").read())
    except (OSError, UnicodeError) as e:
        print("cannot read input: %s" % e)
        return 2
    if number is None:
        for n, (t, d, b) in enumerate(secs, 1):
            print("%d) %s: %d questions%s" % (n, t, len(d), ", BROKEN ROWS %d" % len(b) if b else ""))
        print("total questions: %d" % sum(len(d) for _, d, _ in secs))
        return 0 if secs else 1
    if not 1 <= number <= len(secs):
        print("no such section: %d" % number)
        return 2
    title, data, bad = secs[number - 1]
    if bad or not data:
        print("broken row or empty section: %s" % title)
        return 1
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "form.json"
        source.write_text(json.dumps(form_input(number, title, data), ensure_ascii=False), encoding="utf-8")
        code = subprocess.call([sys.executable, "-I", "-X", "utf8", str(HERE / "make_quick_form.py"), str(source), str(output)])
    if code:
        return 2
    page = io.open(output, encoding="utf-8").read()
    embedded = page.split("const G=", 1)[1].split(";const KEY=", 1)[0].replace("<" + chr(92) + "/", "</")
    got = len(json.loads(embedded))
    print("section %d rows %d, in the form %d" % (number, len(data), got))
    return 0 if got == len(data) else 1


def selftest():
    head = "| No | Q | M | O | D | S | P |\n|---|---|---|---|---|---|---|\n"
    text = ("## A4 Title\n" + head + "| A1 | one </script> | b | c | d | Take: why | good |\n| A2 | two | b | c | d | Skip | weak |\n"
            "## A5 Thumbnail\nnot measured\n## A8 CTA\n" + head + "| C1 | three | b | c | d | Merge | good |\n")
    results = []
    with tempfile.TemporaryDirectory() as folder:
        src, out, broken = Path(folder) / "list.md", Path(folder) / "form.html", Path(folder) / "broken.md"
        src.write_text(text, encoding="utf-8")
        broken.write_text("## A4 Title\n" + head + "| A1 | a | b |\n", encoding="utf-8")
        results.append([len(d) for _, d, _ in sections(text)] == [2, 1])
        results.append(build(src, 1, out) == 0)
        results.append(out.read_text(encoding="utf-8").count("</script>") == 1)
        results.append(build(src, 2, out) == 0)
        results.append(build(src, 3, out) == 2)
        results.append(build(broken, 1, out) == 1)
        results.append(build(Path(folder) / "absent.md", 1, out) == 2)
    ok = sum(results)
    print("SELFTEST %s %d/%d" % ("PASSED" if ok == len(results) else "FAILED", ok, len(results)))
    return 0 if ok == len(results) else 2


def main(argv):
    if argv == ["--selftest"]:
        return selftest()
    if len(argv) == 1:
        return build(argv[0])
    if len(argv) == 3 and argv[1].isdigit():
        return build(argv[0], int(argv[1]), argv[2])
    print(__doc__)
    return 2


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main(sys.argv[1:]))
