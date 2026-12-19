#!/usr/bin/env python3
"""Turn the text copied from a form into a decisions table, without the model retyping it.

  python record_answers.py pasted.txt decisions.md

The pasted text can come from make_form.py ("S1) Question => Take") or from the
competitor analysis form ("A4-1) A4-1. Question: Take", answers Take, Merge, Skip).

New rows are added, a row with an id that is already recorded is replaced (and reported).
A row with a note but no button is recorded as "Note". Rows without any answer are not
recorded; they are listed and the exit code is 1.

Exit codes: 0 all rows recorded, 1 some rows unanswered, 2 input error.
"""
import argparse
import io
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I does not add the script folder itself
import decision_lib as lib  # noqa: E402

LINE = re.compile(r"^([A-Za-z0-9_.-]+)\) (.*)$")
# The competitor analysis form (make_quick_form.py) copies "A4-1) A4-1. Question: Take".
# Only these words may follow its last ": ", so a colon inside the question stays in the question.
COLON_ANSWER = re.compile(r"^(.*): (Take|Merge|Skip|Note|NOT ANSWERED|UNANSWERED)$")
UNANSWERED = ("UNANSWERED", "NOT ANSWERED")
HEADER = "| No | Topic | Answer | Note |\n|---|---|---|---|\n"


def parse_pasted(text):
    """Return (answered rows, unanswered ids, lines that look like answers but cannot be read).

    Two line shapes are read: "S1) Question => Take" (make_form.py) and
    "A4-1) A4-1. Question: Take" (make_quick_form.py of the competitor analysis).
    """
    rows, open_ids, unreadable = [], [], []
    for number, raw in enumerate(text.split("\n"), 1):
        line = raw.strip()
        match = LINE.match(line)
        if not match:
            continue
        ident, rest = match.groups()
        note = ""
        if "  | NOTE: " in rest:
            rest, note = rest.split("  | NOTE: ", 1)
        colon = COLON_ANSWER.match(rest.rstrip())
        if colon:
            title, answer = colon.groups()
            if title.startswith(ident + ". "):
                title = title[len(ident) + 2:]
        elif " => " in rest:
            title, answer = rest.rsplit(" => ", 1)
        else:
            unreadable.append(number)
            continue
        answer = answer.strip()
        if answer in UNANSWERED:
            if not note:
                open_ids.append(ident)
                continue
            answer = "Note"
        rows.append((ident, title.strip(), answer, note.strip()))
    return rows, open_ids, unreadable


def escape(text):
    return text.replace("|", "\\|")


def main(argv=None):
    lib.utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pasted", help="file holding the copied result text")
    parser.add_argument("decisions", help="Markdown decisions file (created if missing)")
    args = parser.parse_args(argv)
    try:
        rows, open_ids, unreadable = parse_pasted(lib.read_text(args.pasted))
        if unreadable:
            print("cannot read pasted line(s): %s" % ", ".join(map(str, unreadable)))
            return 2
        if not rows and not open_ids:
            print("no answer lines found in %s" % args.pasted)
            return 2
        twice = lib.duplicates([r[0] for r in rows] + open_ids)
        if twice:
            print("the pasted text answers these ids twice: %s" % ", ".join(twice))
            return 2
        old = lib.read_text(args.decisions) if os.path.exists(args.decisions) else "# Decisions\n"
        new = {r[0]: "| %s | %s | %s | %s |" % tuple(map(escape, r)) for r in rows}
        replaced, lines = [], []
        for line in old.rstrip("\n").split("\n"):
            ident = lib.plain(lib.cells(line)[0]) if line.strip().startswith("|") else None
            if ident in new:
                lines.append(new.pop(ident))
                replaced.append(ident)
            else:
                lines.append(line)
        text = "\n".join(lines) + "\n"
        if new:
            table = "\n".join(new.values()) + "\n"
            has_table = re.search(r"(?m)^\| No \| Topic \| Answer \| Note \|$", text)
            if has_table and text.rstrip("\n").split("\n")[-1].startswith("|"):
                text += table
            else:
                text += "\n" + HEADER + table
        with io.open(args.decisions, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    except lib.InputError as error:
        print(error)
        return 2
    except OSError as error:
        print("cannot write: %s" % error)
        return 2
    print("recorded %d answer(s) in %s" % (len(rows), args.decisions))
    if replaced:
        print("replaced earlier answer(s): %s" % ", ".join(replaced))
    if open_ids:
        print("still unanswered: %d %s" % (len(open_ids), ", ".join(open_ids)))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
