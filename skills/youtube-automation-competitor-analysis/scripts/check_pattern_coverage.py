#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pattern coverage gate: was every row of the pattern list asked, and is every accepted row in the master?

Usage:  python -I -X utf8 scripts/check_pattern_coverage.py LIST.md DECISIONS.md MASTER.txt [VISUAL_MASTER.txt]
        python -I -X utf8 scripts/check_pattern_coverage.py --selftest
LIST: tables with 7 columns, the first column is No. DECISIONS: tables | No | Topic | Answer | Note |.
An accepted row (Take, Merge, Note) must appear in one of the masters as the tag [PR-<No>]; a Skip row must not.
Limit: the TEXT around a tag is not measured; the independent checker of the master reads the tagged lines.
EXIT: 0 complete; 1 something missing or broken; 2 input error or failed self-test."""
import io
import re
import sys

ACCEPT = ("take", "merge", "note")
REJECT = ("skip",)
PROBLEMS = (
    ("broken", "broken table row (line number)"),
    ("empty", "step without rows and without a 'not measured' note"),
    ("double", "two answers for the same No"),
    ("extra", "answer for a No that is not listed"),
    ("repeated", "repeated No in the list"),
    ("unanswered", "not asked or unanswered"),
    ("invalid", "invalid answer"),
    ("missing", "accepted but not in the master"),
    ("leaked", "answered Skip but in the master"),
)


def cells(line):
    line = line.strip().replace(chr(92) + "|", "/")
    line = re.sub(r"\[\[([^\]|]*)\|([^\]]*)\]\]", r"[[\1/\2]]", line)
    return [x.strip() for x in line.strip("|").split("|")]


def ident(text):
    return text.replace("*", "").split("(")[0].strip()


def rows(text, ncol):
    """Return (data rows, line numbers of broken rows)."""
    out, bad = [], []
    for no, line in enumerate(text.split("\n"), 1):
        s = line.strip()
        if not s.startswith("|") and s.count("|") < ncol - 2:
            continue
        c = cells(s)
        head = c[0].replace("*", "")
        if head == "No" or all(set(x) <= set("-: ") for x in c):
            continue
        if len(c) != ncol or not head:
            bad.append(no)
            continue
        out.append(c)
    return out, bad


def empty_sections(text):
    out = []
    for part in re.split(r"(?m)^## ", text)[1:]:
        title = part.split("\n", 1)[0].strip()
        if re.match(r"(?:A\d|B\d)", title) and not rows(part, 7)[0] and "not measured" not in part.lower():
            out.append(title)
    return out


def check(pattern_list, decisions, masters):
    data, bad = rows(pattern_list, 7)
    listed = [ident(c[0]) for c in data]
    answer_rows = rows(decisions, 4)[0]
    ids = [ident(c[0]) for c in answer_rows]
    answers = {ident(c[0]): c[2].replace("*", "").strip().lower() for c in answer_rows}
    joined = "\n".join(masters)
    r = {"listed": len(listed), "broken": [str(n) for n in bad], "empty": empty_sections(pattern_list),
         "repeated": sorted({i for i in listed if listed.count(i) > 1}),
         "double": sorted({i for i in ids if ids.count(i) > 1}),
         "extra": sorted({i for i in ids if i not in listed}),
         "unanswered": [], "invalid": [], "missing": [], "leaked": []}
    for i in listed:
        a = answers.get(i)
        tagged = "[PR-%s]" % i in joined
        if a is None:
            r["unanswered"].append(i)
        elif a in ACCEPT:
            if not tagged:
                r["missing"].append(i)
        elif a in REJECT:
            if tagged:
                r["leaked"].append(i)
        else:
            r["invalid"].append(i)
    r["ok"] = bool(listed) and not any(r[k] for k, _ in PROBLEMS)
    return r


def selftest():
    lst = "| No | Q | M | O | D | S | P |\n|---|---|---|---|---|---|---|\n| A1 | a | b | c | d | e | f |\n| B2 (left out) | a | b | c | d | e | f |"
    ans = "| No | Topic | Answer | Note |\n|---|---|---|---|\n| A1 | x | Take | |\n| B2 | y | Skip | |"
    cases = [("complete", lst, ans, ["rule [PR-A1]"], True),
             ("unanswered", lst, ans.replace("| B2 | y | Skip | |", ""), ["[PR-A1]"], False),
             ("missing in master", lst, ans, ["no tag"], False),
             ("skip leaked", lst, ans, ["[PR-A1] [PR-B2]"], False),
             ("invalid answer", lst, ans.replace("| Take |", "| maybe |"), ["[PR-A1]"], False),
             ("empty list", "", ans, [""], False),
             ("repeated no", lst + "\n| A1 | a | b | c | d | e | f |", ans, ["[PR-A1]"], False),
             ("merge missing", lst, ans.replace("| Take |", "| Merge |"), [""], False),
             ("note missing", lst, ans.replace("| Take |", "| Note |"), [""], False),
             ("note in second master", lst, ans.replace("| Take |", "| Note |"), ["", "[PR-A1]"], True),
             ("row with 6 columns", lst + "\n| C3 | a | b | c | d | e |", ans, ["[PR-A1]"], False),
             ("row without leading pipe", lst + "\nC3 | a | b | c | d | e | f |  |", ans, ["[PR-A1]"], False),
             ("blank no", lst + "\n|  | a | b | c | d | e | f |", ans, ["[PR-A1]"], False),
             ("empty step", lst + "\n## A5 Thumbnail\nnothing", ans, ["[PR-A1]"], False),
             ("step noted as not measured", lst + "\n## A5 Thumbnail\nnot measured", ans, ["[PR-A1]"], True),
             ("two answers", lst, ans + "\n| A1 | x | Skip | |", ["[PR-A1]"], False),
             ("answer not listed", lst, ans + "\n| Z9 | x | Take | |", ["[PR-A1]"], False),
             ("escaped pipe", lst.replace("| a | b |", "| a" + chr(92) + "|x | b |", 1), ans, ["[PR-A1]"], True)]
    ok = 0
    for name, a, b, m, want in cases:
        if check(a, b, m)["ok"] == want:
            ok += 1
        else:
            print("failed case: " + name)
    print("SELFTEST %s %d/%d" % ("PASSED" if ok == len(cases) else "FAILED", ok, len(cases)))
    return 0 if ok == len(cases) else 2


def main(argv):
    if argv == ["--selftest"]:
        return selftest()
    if len(argv) < 3:
        print(__doc__)
        return 2
    try:
        texts = [io.open(p, encoding="utf-8-sig").read() for p in argv]
    except (OSError, UnicodeError) as e:
        print("cannot read input: %s" % e)
        return 2
    r = check(texts[0], texts[1], texts[2:])
    print("rows in the list: %d" % r["listed"])
    for k, label in PROBLEMS:
        print("%s: %d %s" % (label, len(r[k]), ", ".join(r[k][:15])))
    print("RESULT: %s" % ("PASSED" if r["ok"] else "FAILED"))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main(sys.argv[1:]))
