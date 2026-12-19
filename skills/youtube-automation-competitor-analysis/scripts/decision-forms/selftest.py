#!/usr/bin/env python3
"""Run the tools on fixtures built here, with one deliberately broken case per rule.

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

LIST = """# Review

## Sign-up page
| No | Change | Why | Suggestion |
|---|---|---|---|
| S1 | Shorter form | 9 fields today | Take |
| S2 | Show the price \\| plan | people ask | Skip |

## Emails
| No | Change | Why | Suggestion |
|---|---|---|---|
| E1 | One reminder, not three | fewer unsubscribes | Merge |
"""
ANSWERS = """| No | Topic | Answer | Note |
|---|---|---|---|
| S1 | Shorter form | Take | |
| S2 | Show the price | Skip | |
| E1 | One reminder | Merge | after day 3 |
"""
RULES = "Form has 4 fields. [D-S1]\nOne reminder after day 3. [D-E1]\n"
PASTED = """Sign-up page

S1) Shorter form => Take
S2) Show the price => Skip  | NOTE: maybe later => ask again
E1) One reminder => UNANSWERED  | NOTE: after day 3
"""


def run(script, *args):
    done = subprocess.run([sys.executable, "-B", os.path.join(HERE, script)] + list(args),
                          capture_output=True, text=True, encoding="utf-8")
    return done.returncode, done.stdout + done.stderr


def write(folder, name, text):
    path = os.path.join(folder, name)
    with io.open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    return path


def read(path):
    with io.open(path, encoding="utf-8") as handle:
        return handle.read()


def main():
    results = []

    def case(name, got, want_code, *needles):
        code, output = got
        ok = code == want_code and all(n in output for n in needles)
        results.append((name, ok, "exit %s: %s" % (code, output.strip())))

    def truth(name, value):
        results.append((name, bool(value), "condition was false"))

    with tempfile.TemporaryDirectory() as tmp:
        lst = write(tmp, "list.md", LIST)
        ans = write(tmp, "answers.md", ANSWERS)
        rules = write(tmp, "rules.txt", RULES)
        form = os.path.join(tmp, "form.html")

        # make_form.py
        case("lists sections", run("make_form.py", lst), 0, "Sign-up page: 2", "total questions: 3")
        case("builds one section", run("make_form.py", lst, "--section", "1", "-o", form), 0, "2 rows")
        page = read(form)
        truth("form holds the section rows only", "Shorter form" in page and "One reminder" not in page)
        truth("escaped pipe stays in one cell", "Show the price | plan" in page)
        truth("page loads nothing from the network", "http://" not in page and "https://" not in page)
        case("builds all rows", run("make_form.py", lst, "--all", "-o", form), 0, "3 rows")
        evil = write(tmp, "evil.json", json.dumps(
            {"title": "<b>T</b>", "items": [{"id": "X1", "title": "</script><i>__KEY__</i>"}]}))
        case("builds from JSON", run("make_form.py", evil, "-o", form), 0, "1 rows")
        page = read(form)
        truth("row text cannot close the script", page.count("</script>") == 1)
        truth("title is escaped", "<b>T</b>" not in page)
        truth("placeholder in a row is not replaced", "__KEY__" in page)
        case("unknown section", run("make_form.py", lst, "--section", "9", "-o", form), 2, "no section 9")
        case("missing output file", run("make_form.py", lst, "--all"), 2, "give -o")
        case("one option only", run("make_form.py", lst, "--all", "-o", form, "--options", "Yes"), 2, "two different")
        case("broken row stops the build",
             run("make_form.py", write(tmp, "b.md", LIST.replace("| fewer unsubscribes |", "|")), "--all", "-o", form),
             1, "broken table rows")
        case("row without leading pipe is not skipped",
             run("make_form.py", write(tmp, "c.md", LIST + "E2 | a | b\n"), "--all", "-o", form), 1, "broken table rows")
        case("row without a header is not skipped",
             run("make_form.py", write(tmp, "d.md", LIST + "\n| E2 | a | b | c |\n"), "--all", "-o", form),
             1, "broken table rows")
        case("duplicate id", run("make_form.py", write(tmp, "e.md", LIST.replace("| E1 |", "| S1 |")), "--all", "-o", form),
             1, "used twice")
        case("no question table", run("make_form.py", write(tmp, "f.md", "# nothing\n")), 1, "no rows found")
        case("other tables are ignored",
             run("make_form.py", write(tmp, "g.md", "| Name | Age |\n|---|---|\n| a | 1 |\n\n" + LIST)), 0,
             "total questions: 3")
        case("JSON item without id",
             run("make_form.py", write(tmp, "h.json", '{"items":[{"title":"x"}]}'), "-o", form), 2, "needs an")

        # record_answers.py
        pasted = write(tmp, "pasted.txt", PASTED)
        out = os.path.join(tmp, "decisions.md")
        case("records pasted answers", run("record_answers.py", pasted, out), 0, "recorded 3")
        text = read(out)
        truth("note without a button becomes Note", "| E1 | One reminder | Note | after day 3 |" in text)
        truth("arrow inside a note is kept", "maybe later => ask again" in text)
        case("recorded table passes the gate", run("check_coverage.py", lst, out, rules), 0, "RESULT: PASS")
        again = write(tmp, "again.txt", "S2) Show the price => Take\n")
        case("later answer replaces earlier", run("record_answers.py", again, out), 0, "replaced earlier answer(s): S2")
        truth("replaced row is not duplicated", read(out).count("| S2 |") == 1)
        case("unanswered rows are reported",
             run("record_answers.py", write(tmp, "u.txt", "S1) Shorter form => UNANSWERED\n"), out),
             1, "still unanswered: 1 S1")
        case("same id pasted twice",
             run("record_answers.py", write(tmp, "t.txt", "S1) a => Take\nS1) a => Skip\n"), out), 2, "twice")
        case("damaged pasted line",
             run("record_answers.py", write(tmp, "v.txt", "S1) Shorter form Take\n"), out), 2, "cannot read pasted")
        case("unknown word after a colon is not read as an answer",
             run("record_answers.py", write(tmp, "v2.txt", "S1) Shorter form: Maybe\n"), out), 2, "cannot read pasted")
        # the competitor analysis form copies "A4-1) A4-1. Question: Take  | NOTE: ..."
        quick = write(tmp, "quick.txt", "QUESTIONS 1: A4 TITLE\n\n"
                      "A4-1) A4-1. Ratio: words per title?: Take\n"
                      "A4-2) A4-2. Numbers => in titles?: Skip  | NOTE: no list videos: ever\n"
                      "A4-3) A4-3. Question titles: NOT ANSWERED  | NOTE: only when answered\n"
                      "A4-4) A4-4. First word: NOT ANSWERED\n")
        quick_out = os.path.join(tmp, "quick.md")
        case("records the competitor form's copied lines", run("record_answers.py", quick, quick_out), 1,
             "recorded 3", "still unanswered: 1 A4-4")
        quick_text = read(quick_out) if os.path.exists(quick_out) else ""
        truth("competitor line: a colon inside the question stays in the topic",
              "| A4-1 | Ratio: words per title? | Take |  |" in quick_text)
        truth("competitor line: arrow in the question and colon in the note are kept",
              "| A4-2 | Numbers => in titles? | Skip | no list videos: ever |" in quick_text)
        truth("competitor line: NOT ANSWERED with a note becomes Note",
              "| A4-3 | Question titles | Note | only when answered |" in quick_text)
        case("pasted file without answers",
             run("record_answers.py", write(tmp, "w.txt", "hello\n"), out), 2, "no answer lines")

        # check_coverage.py, one broken case per rule
        def gate(name, needle, list_text=LIST, answer_text=ANSWERS, rule_text=RULES):
            case(name, run("check_coverage.py", write(tmp, "l.md", list_text), write(tmp, "a.md", answer_text),
                           write(tmp, "r.txt", rule_text)), 1, needle, "RESULT: FAIL")

        case("clean gate", run("check_coverage.py", lst, ans, rules), 0, "RESULT: PASS")
        case("gate without result files", run("check_coverage.py", lst, ans), 0, "RESULT: PASS")
        gate("gate: broken row", "broken table rows", list_text=LIST.replace("| fewer unsubscribes |", "|"))
        gate("gate: empty section", "no rows: 1  Ads", list_text=LIST + "\n## Ads\n| No | Change |\n|---|---|\n")
        gate("gate: repeated id", "id listed twice", list_text=LIST.replace("| E1 |", "| S1 |"))
        gate("gate: two answers", "two answers", answer_text=ANSWERS + "| S1 | x | Skip | |\n")
        gate("gate: unknown answer id", "not listed: 1  Z9", answer_text=ANSWERS + "| Z9 | x | Take | |\n")
        gate("gate: unanswered row", "not answered: 1  S2", answer_text=ANSWERS.replace("| S2 | Show the price | Skip | |\n", ""))
        gate("gate: invalid answer", "allowed words", answer_text=ANSWERS.replace("| Take |", "| maybe |"))
        gate("gate: accepted row missing", "not in the result files: 1  S1", rule_text="x [D-E1]")
        gate("gate: rejected row present", "rejected but present", rule_text=RULES + "[D-S2]\n")
        gate("gate: stray tag", "tags for ids", rule_text=RULES + "[D-Q7]\n")
        case("measured-nothing section is allowed",
             run("check_coverage.py", write(tmp, "n.md", LIST + "\n## Ads\n| No | Change |\n|---|---|\n\nnot measured\n"),
                 ans), 0, "RESULT: PASS")
        case("empty list fails", run("check_coverage.py", write(tmp, "z.md", ""), ans), 1, "RESULT: FAIL")
        case("missing file", run("check_coverage.py", os.path.join(tmp, "nope.md"), ans), 2, "cannot read")

    failed = [(n, d) for n, ok, d in results if not ok]
    for name, detail in failed:
        print("FAILED %s -> %s" % (name, detail))
    passed = len(results) - len(failed)
    print("SELFTEST %s %d/%d" % ("OK" if not failed else "FAILED", passed, len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
