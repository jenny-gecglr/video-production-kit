#!/usr/bin/env python3
"""Approval-gate state for one video episode, kept in a JSON file. Standard library only.

    python gate_state.py init    ep01.json --episode ep01
    python gate_state.py start   ep01.json A1
    python gate_state.py submit  ep01.json A1 --output card.md
    python gate_state.py approve ep01.json A1 --note "card ok"
    python gate_state.py reject  ep01.json A1 --note "change the angle"
    python gate_state.py check   ep01.json A2
    python gate_state.py status  ep01.json

A step can start only when every earlier step is approved and the approved files are unchanged.
Exit codes: 0 ok, 2 usage or file error, 3 refused by a gate.
"""

import argparse
import datetime
import hashlib
import json
import os
import sys

STEPS = [
    ("A1", "Episode card"),
    ("A2", "Sources"),
    ("A3", "Script and check report"),
    ("B1", "Voice sample and cost estimate"),
    ("B2", "Voiceover and timed transcript"),
    ("C1", "Scene table and prompts"),
    ("C2", "Images and clips"),
    ("C3", "Section previews"),
    ("C4", "Final render"),
    ("D1", "Title, description and tags"),
    ("D2", "Thumbnail"),
    ("D3", "Upload record"),
    ("D4", "Post-publish review"),
]
IDS = [step_id for step_id, _ in STEPS]
NAMES = dict(STEPS)
STATUSES = ("pending", "started", "submitted", "approved")


class GateError(Exception):
    """A gate refused the request."""


class StateError(Exception):
    """The request or the state file is unusable."""


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_state(episode):
    return {
        "episode": episode,
        "steps": {i: {"status": "pending", "output": None, "sha256": None, "note": None} for i in IDS},
        "history": [],
    }


def load(path):
    try:
        with open(path, encoding="utf-8") as handle:
            state = json.load(handle)
        for step_id in IDS:
            if state["steps"][step_id]["status"] not in STATUSES:
                raise ValueError("unknown status")
        state["history"].append
    except FileNotFoundError:
        raise StateError("no state file at {} (run init first)".format(path))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise StateError("cannot read {}: {}".format(path, error))
    return state


def save(path, state):
    partial = path + ".part"
    with open(partial, "w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=2)
        handle.write("\n")
    os.replace(partial, path)


def digest(path):
    sha = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            sha.update(block)
    return sha.hexdigest()


def resolve(state_path, output):
    return os.path.join(os.path.dirname(os.path.abspath(state_path)), output)


def changed(state_path, record):
    target = resolve(state_path, record["output"])
    return not os.path.isfile(target) or digest(target) != record["sha256"]


def require_open(state_path, state, step_id):
    """Refuse unless every earlier step is approved and its approved file is unchanged."""
    for earlier in IDS[:IDS.index(step_id)]:
        record = state["steps"][earlier]
        if record["status"] != "approved":
            raise GateError("{} is blocked: {} ({}) is not approved".format(step_id, earlier, NAMES[earlier]))
        if changed(state_path, record):
            raise GateError("{} is blocked: the approved file of {} changed or is missing; "
                            "submit and approve {} again".format(step_id, earlier, earlier))


def reset_after(state, step_id):
    """Reopening a step makes every later approval stale."""
    reset = []
    for later in IDS[IDS.index(step_id) + 1:]:
        if state["steps"][later]["status"] != "pending":
            state["steps"][later] = {"status": "pending", "output": None, "sha256": None, "note": None}
            reset.append(later)
    return reset


def run(command, state_path, step_id=None, output=None, note=None, episode=None):
    if command == "init":
        if os.path.exists(state_path):
            raise StateError("{} already exists; it is not overwritten".format(state_path))
        save(state_path, new_state(episode or os.path.splitext(os.path.basename(state_path))[0]))
        return "created " + state_path

    state = load(state_path)
    if command == "status":
        lines = ["episode: " + str(state.get("episode"))]
        for current in IDS:
            record = state["steps"][current]
            label = record["status"]
            if label == "approved" and changed(state_path, record):
                label = "approved, FILE CHANGED"
            lines.append("{}  {:<32} {}".format(current, NAMES[current], label))
        return "\n".join(lines)

    step_id = (step_id or "").upper()
    if step_id not in IDS:
        raise StateError("unknown step {!r}; steps are {}".format(step_id, ", ".join(IDS)))
    require_open(state_path, state, step_id)
    record = state["steps"][step_id]
    reset = []

    if command == "check":
        return "{} may be worked on".format(step_id)
    if command == "start":
        if record["status"] == "approved":
            raise GateError("{} is already approved; use reject to reopen it".format(step_id))
        record["status"] = "started"
    elif command == "submit":
        if record["status"] == "pending":
            raise GateError("{} was not started".format(step_id))
        if not output:
            raise StateError("submit needs --output FILE")
        if not os.path.isfile(output):
            raise StateError("output file not found: " + output)
        reset = reset_after(state, step_id)
        base = os.path.dirname(os.path.abspath(state_path))
        try:
            stored = os.path.relpath(os.path.abspath(output), base)
        except ValueError:  # different drive on Windows
            stored = os.path.abspath(output)
        record.update(status="submitted", output=stored, sha256=digest(output), note=None)
    elif command == "approve":
        if record["status"] != "submitted":
            raise GateError("{} has nothing submitted to approve".format(step_id))
        if not (note or "").strip():
            raise StateError("approve needs --note with the owner's own words")
        if changed(state_path, record):
            raise GateError("{} changed after submit; submit it again".format(step_id))
        record.update(status="approved", note=note.strip())
    elif command == "reject":
        if record["status"] not in ("submitted", "approved"):
            raise GateError("{} has nothing to reject".format(step_id))
        if not (note or "").strip():
            raise StateError("reject needs --note with the reason")
        reset = reset_after(state, step_id)
        record.update(status="started", note=note.strip())
    else:
        raise StateError("unknown command " + command)

    state["history"].append({"at": now(), "command": command, "step": step_id, "note": note, "reset": reset})
    save(state_path, state)
    message = "{} {}".format(step_id, record["status"])
    if reset:
        message += "; reset to pending: " + ", ".join(reset)
    return message


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init")
    init.add_argument("state")
    init.add_argument("--episode")
    commands.add_parser("status").add_argument("state")
    for name in ("start", "check", "submit", "approve", "reject"):
        sub = commands.add_parser(name)
        sub.add_argument("state")
        sub.add_argument("step")
        if name == "submit":
            sub.add_argument("--output")
        if name in ("approve", "reject"):
            sub.add_argument("--note")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        print(run(args.command, args.state, getattr(args, "step", None), getattr(args, "output", None),
                  getattr(args, "note", None), getattr(args, "episode", None)))
    except GateError as error:
        print("REFUSED: {}".format(error), file=sys.stderr)
        return 3
    except (StateError, OSError) as error:
        print("ERROR: {}".format(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
