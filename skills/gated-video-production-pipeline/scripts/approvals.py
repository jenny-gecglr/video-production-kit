#!/usr/bin/env python3
"""Step gates for a production pipeline, backed by a plain Markdown decision log."""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path

HEADER = "# Decision log\n\n| date | step | what the user said |\n|---|---|---|\n"
STEP_CELL = re.compile(r"^(\S+?)(?: \((used|withdrawn)\))?$")
NEGATION = re.compile(r"\b(not|no|never|dont|cannot|until|before|wait|stop|hold)\b|n't\b")


class InputError(Exception):
    pass


def load_steps(path):
    try:
        steps = json.loads(Path(path).read_text(encoding="utf-8-sig"))["steps"]
        ids = [s["id"] for s in steps]
        for s in steps:
            if not re.fullmatch(r"[A-Za-z0-9_-]+", s["id"]) or not s["phrase"].strip():
                raise ValueError("bad id or empty phrase")
            s["title"]
        if not ids or len(ids) != len(set(ids)):
            raise ValueError("step list is empty or has duplicate ids")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise InputError(f"cannot read steps file {path}: {exc}")
    return steps


def read_log(path, steps):
    """Return {id: {"yes": bool, "unused": bool, "said": str}} by replaying the rows."""
    ids = [s["id"] for s in steps]
    state = {i: {"yes": False, "unused": False, "said": ""} for i in ids}
    if not Path(path).exists():
        return state
    for number, line in enumerate(Path(path).read_text(encoding="utf-8-sig").splitlines(), 1):
        line = line.strip()
        if not line.startswith("|"):
            if "|" in line:          # a row that lost its leading pipe must not be skipped
                raise InputError(f"{path} line {number} is not a row I understand: {line}")
            continue
        cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip("|"))]
        if cells[0] == "date" or all(set(c) <= set("-: ") for c in cells):
            continue
        match = STEP_CELL.match(cells[1]) if len(cells) >= 3 else None
        if not match or match.group(1) not in state:
            raise InputError(f"{path} line {number} is not a row I understand: {line}")
        step_id, kind = match.group(1), match.group(2)
        if kind == "withdrawn":
            for later in ids[ids.index(step_id):]:
                state[later] = {"yes": False, "unused": False, "said": ""}
        elif kind == "used":
            state[step_id]["unused"] = False
        else:
            state[step_id] = {"yes": True, "unused": True, "said": cells[2]}
    return state


def add_row(path, step_cell, said):
    path = Path(path)
    text = path.read_text(encoding="utf-8-sig") if path.exists() else HEADER
    if not text.endswith("\n"):
        text += "\n"
    said = " ".join(said.split()).replace("|", "\\|")
    text += f"| {datetime.date.today().isoformat()} | {step_cell} | {said} |\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def phrase_problem(said, phrase):
    """None if the words are a clear yes for this phrase, else the reason."""
    def clean(text):
        return " ".join(text.replace("’", "'").casefold().split())

    wanted = re.compile(r"(?<!\w)" + re.escape(clean(phrase)) + r"(?!\w)")
    hits = [s for s in re.findall(r"[^.!?;]+[.!?;]*", clean(said)) if wanted.search(s)]
    if not hits:
        return f'the words do not contain the phrase "{phrase}"'
    for sentence in hits:
        rest = wanted.sub(" ", sentence)
        if "?" not in rest and not NEGATION.search(rest):
            return None
    return f'"{phrase}" appears only in a question or next to a "not" or "wait" word'


def missing_before(steps, state, index):
    return [s["id"] for s in steps[:index] if not state[s["id"]]["yes"]]


def status_of(step, entry):
    if not entry["yes"]:
        return "waiting"
    if step.get("spends"):
        return "approved" if entry["unused"] else "used"
    return "approved"


def show_status(steps, state):
    print(f"{'step':<10} {'spends':<7} {'phrase':<18} status")
    for s in steps:
        print(f"{s['id']:<10} {'yes' if s.get('spends') else '-':<7} {s['phrase']:<18} "
              f"{status_of(s, state[s['id']])}")
    for s in steps:
        if not state[s["id"]]["yes"]:
            print(f'next: {s["id"]} ({s["title"]}), waiting for "{s["phrase"]}"')
            return
    print("next: none, every step has a yes")


def run(args):
    steps = load_steps(args.steps)
    state = read_log(args.log, steps)
    if args.command == "status":
        show_status(steps, state)
        return 0
    ids = [s["id"] for s in steps]
    if args.step not in ids:
        raise InputError(f"unknown step {args.step}; known: {', '.join(ids)}")
    index = ids.index(args.step)
    step, entry = steps[index], state[args.step]

    if args.command == "approve":
        missing = missing_before(steps, state, index)
        if missing:
            print(f"REFUSED: {args.step} cannot be approved, no yes yet for: {', '.join(missing)}")
            return 1
        problem = phrase_problem(args.said, step["phrase"])
        if problem:
            print(f"REFUSED: {problem}. Nothing recorded.")
            return 1
        add_row(args.log, args.step, args.said)
        print(f"RECORDED: yes for {args.step}")
        return 0

    if args.command == "withdraw":
        if not args.said.strip():
            raise InputError("--said is empty")
        hit = [i for i in ids[index:] if state[i]["yes"]]
        if not hit:
            print(f"REFUSED: there is no yes to withdraw at {args.step} or later")
            return 1
        add_row(args.log, f"{args.step} (withdrawn)", args.said)
        print(f"RECORDED: withdrawn: {', '.join(hit)}")
        return 0

    if args.command == "can-start":
        missing = missing_before(steps, state, index)
        if missing:
            print(f"BLOCKED: {args.step} cannot start, no yes yet for: {', '.join(missing)}")
            return 1
        if step.get("spends") and not (entry["yes"] and entry["unused"]):
            why = "the last yes was already used" if entry["yes"] else "no yes yet"
            print(f'BLOCKED: {args.step} cannot start, {why}. The user has to say "{step["phrase"]}".')
            return 1
        print(f"GO: {args.step} may start")
        return 0

    # used
    if not step.get("spends"):
        print(f"REFUSED: {args.step} is not a spends step, there is nothing to use up")
        return 1
    if not (entry["yes"] and entry["unused"]):
        print(f"REFUSED: {args.step} has no unused yes")
        return 1
    add_row(args.log, f"{args.step} (used)", "-")
    print(f"RECORDED: the yes for {args.step} is spent")
    return 0


def main(argv=None):
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--steps", default="steps.json", help="step list (default: steps.json)")
    common.add_argument("--log", default="decisions.md", help="decision log (default: decisions.md)")
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", parents=[common], help="table of steps and the next one")
    for name, text in (("approve", "record the user's yes"), ("withdraw", "take back a yes"),
                       ("can-start", "exit 0 only if the step may run"),
                       ("used", "mark a spends yes as spent")):
        p = sub.add_parser(name, parents=[common], help=text)
        p.add_argument("step")
        if name in ("approve", "withdraw"):
            p.add_argument("--said", required=True, help="the user's own words, verbatim")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    try:
        return run(args)
    except (InputError, OSError, UnicodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
