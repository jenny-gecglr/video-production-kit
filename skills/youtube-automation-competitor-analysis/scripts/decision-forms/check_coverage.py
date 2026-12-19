#!/usr/bin/env python3
"""Coverage gate: was every row asked and answered, and did only the accepted rows land?

  python check_coverage.py list.md decisions.md                    every row has an answer
  python check_coverage.py list.md decisions.md rules.txt [more]   and the result files match

With result files, an accepted row must appear as the tag [D-<id>] in at least one of
them, and a rejected row's tag must appear in none. The gate looks for the tag only; it
does not read the text next to it.

Exit codes: 0 pass, 1 fail, 2 input error.
"""
import argparse
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I does not add the script folder itself
import decision_lib as lib  # noqa: E402

LABELS = (
    ("broken", "broken table rows (line numbers)"),
    ("empty", "sections with a table but no rows"),
    ("repeated", "id listed twice"),
    ("conflict", "two answers for one id"),
    ("unknown", "answers for ids that are not listed"),
    ("unasked", "not asked or not answered"),
    ("invalid", "answer is not one of the allowed words"),
    ("missing", "accepted but not in the result files"),
    ("leaked", "rejected but present in the result files"),
    ("stray", "tags for ids that are not listed"),
)


def check(list_text, decision_text, results, accept, reject, tag="D"):
    sections, broken = lib.parse_list(list_text)
    listed = [i["id"] for s in sections for i in s["items"]]
    answered = []
    for line in decision_text.split("\n"):
        if not line.strip().startswith("|") or lib.is_separator(line):
            continue
        row = lib.cells(line)
        if len(row) >= 3 and lib.plain(row[0]).lower() not in lib.ID_HEADERS:
            answered.append((lib.plain(row[0]), lib.plain(row[2]).lower()))
    answers = dict(answered)
    report = {key: [] for key, _ in LABELS}
    report["broken"] = [str(n) for n in broken]
    report["empty"] = [s["title"] for s in sections
                       if not s["items"] and "not measured" not in "\n".join(s["body"]).lower()]
    report["repeated"] = lib.duplicates(listed)
    report["conflict"] = lib.duplicates([i for i, _ in answered])
    report["unknown"] = [i for i, _ in answered if i not in listed]
    joined = "\n".join(results)
    accept = {word.lower() for word in accept}
    reject = {word.lower() for word in reject}
    for ident in listed:
        answer = answers.get(ident)
        tagged = "[%s-%s]" % (tag, ident) in joined
        if not answer:
            report["unasked"].append(ident)
        elif answer in accept:
            if results and not tagged:
                report["missing"].append(ident)
        elif answer in reject:
            if tagged:
                report["leaked"].append(ident)
        else:
            report["invalid"].append(ident)
    found = re.findall(r"\[%s-([A-Za-z0-9_.-]+)\]" % re.escape(tag), joined)
    report["stray"] = sorted({i for i in found if i not in listed})
    ok = bool(listed) and not any(report[key] for key, _ in LABELS)
    return len(listed), report, ok


def words(text):
    return [w.strip() for w in text.split(",") if w.strip()]


def main(argv=None):
    lib.utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("list", help="Markdown file with the questions")
    parser.add_argument("decisions", help="Markdown decisions table")
    parser.add_argument("results", nargs="*", help="files the accepted rows were written into")
    parser.add_argument("--accept", default="Take,Merge,Note", help="answers that mean yes")
    parser.add_argument("--reject", default="Skip", help="answers that mean no")
    parser.add_argument("--tag", default="D", help="tag prefix, [D-<id>] by default")
    args = parser.parse_args(argv)
    try:
        count, report, ok = check(lib.read_text(args.list), lib.read_text(args.decisions),
                                  [lib.read_text(p) for p in args.results],
                                  words(args.accept), words(args.reject), args.tag)
    except lib.InputError as error:
        print(error)
        return 2
    print("rows listed: %d, result files: %d" % (count, len(args.results)))
    for key, label in LABELS:
        if report[key]:
            shown = ", ".join(report[key][:15])
            more = " (and %d more)" % (len(report[key]) - 15) if len(report[key]) > 15 else ""
            print("%s: %d  %s%s" % (label, len(report[key]), shown, more))
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
