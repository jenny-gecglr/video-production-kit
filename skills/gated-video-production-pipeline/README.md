# gated-video-production-pipeline

**Your AI assistant cannot build step five on a script you never approved.**

![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-blueviolet)
![Python: standard library only](https://img.shields.io/badge/python-standard%20library%20only-informational)

## See it in ten seconds

A real run. The episode card was approved, then edited afterwards:

```text
$ python gate_state.py start ep01.json A2
REFUSED: A2 is blocked: A1 (Episode card) is not approved
$ python gate_state.py start ep01.json A1
A1 started
$ python gate_state.py submit ep01.json A1 --output card.md
A1 submitted
$ python gate_state.py approve ep01.json A1 --note "card ok"
A1 approved
$ python gate_state.py start ep01.json A2
A2 started
$ echo changed >> card.md
$ python gate_state.py check ep01.json A2
REFUSED: A2 is blocked: the approved file of A1 changed or is missing; submit and approve A1 again
```

## Why this exists

An AI assistant can draft a script, generate images and edit a video quickly, and it can just as quickly build three later steps on top of a draft you never accepted. That wastes money and editing time. This project gives the work a fixed order, a named output for each step and a gate you open yourself, plus a small tool that records the approvals and refuses to move past a closed gate.

## How it works

Four stages, thirteen steps:

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart LR
    A["A: Writing<br/>card, sources, script"]:::cBase --> B["B: Voice<br/>sample, voiceover"]:::cBase
    B --> C["C: Picture<br/>scenes, assets, previews, render"]:::cBase
    C --> D["D: Publishing<br/>title, thumbnail, upload, review"]:::cOut
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

Every step runs the same loop:

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart LR
    S["gate_state.py start"]:::cTool --> P["Produce the file"]:::cBase
    P --> U["gate_state.py submit<br/>stores SHA-256"]:::cTool --> Y{"You approve?"}:::cGate
    Y -->|yes| A["gate_state.py approve"]:::cTool --> N["Next step opens"]:::cOut
    Y -->|no| R["gate_state.py reject<br/>later steps reset"]:::cTool --> P
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#582377,stroke:#A3787B,color:#E6D9CC,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#8F8E66,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

The full table of inputs, outputs, roles and gates is in [SKILL.md](SKILL.md).

## Quick start

```bash
git clone https://github.com/jenny-gecglr/video-production-tools
cd video-production-tools/skills/gated-video-production-pipeline
python scripts/gate_state.py init ep01.json --episode ep01
python scripts/gate_state.py start ep01.json A1
python scripts/gate_state.py status ep01.json
```

Write your episode card to any file, then:

```bash
python scripts/gate_state.py submit ep01.json A1 --output card.md
python scripts/gate_state.py approve ep01.json A1 --note "card ok"
```

## Options

| Command | What it does |
|---|---|
| `init STATE [--episode NAME]` | New state file; an existing one is not overwritten |
| `start STATE STEP` | Open a step, if every earlier one is approved and unchanged |
| `check STATE STEP` | Ask whether a step may be worked on, without changing anything |
| `submit STATE STEP --output FILE` | Record the file and its SHA-256; resets later steps |
| `approve STATE STEP --note TEXT` | Record the owner's words |
| `reject STATE STEP --note TEXT` | Reopen the step and reset every later one |
| `status STATE` | All thirteen steps, with `FILE CHANGED` where it applies |

Exit codes: 0 ok, 2 usage or file error, 3 refused by a gate.

## Use it as a Claude Code skill

```bash
# skip the clone if you already have it
git clone https://github.com/jenny-gecglr/video-production-tools
mkdir -p ~/.claude/skills
cp -r video-production-tools/skills/gated-video-production-pipeline ~/.claude/skills/
```

Then ask, for example, "start episode 1" or "where are we with episode 1?". [SKILL.md](SKILL.md) holds the order, the gates and the rules for spending, rendering and publishing.

## What makes it different

- An approval is tied to the file you saw. The tool stores its SHA-256; if the file changes, later steps are blocked.
- Reopening a step resets every later approval, so an old script approval cannot carry over to a new angle.
- Spending has its own gate: the voice step shows a sample and a cost estimate before the full generation.
- Editing is done in sections with small previews, and the final render waits for an explicit command.
- The tool is one standard-library Python file with a self-test.

## How it compares

| | This pipeline | A single "make me a video" prompt | A written checklist | A project or CI tool with approvals |
|---|---|---|---|---|
| Order of steps | Fixed, with input and output per step | Chosen by the model | Fixed | Fixed, configurable |
| Approval between steps | Required and recorded | Usually none | Depends on discipline | Yes, with real user accounts: stronger |
| Editing an approved file | Detected, later steps blocked | Not noticed | Easy to miss | Depends on the setup |
| Setup and effort | One file; you answer at each gate | Lowest | None | A server or service to configure |

## Requirements

| Tool | Needed for | How to get it |
|---|---|---|
| Python 3.8+ | Gate tool and self-test | [python.org](https://www.python.org/downloads/) |
| An agent that reads skill files and runs commands | Using it as a skill | For example Claude Code; or follow `SKILL.md` by hand |
| A style guide of your own | Audience, language, length, tone, visual style | You write it |
| Voice, image and editing tools | Producing the video | Your choice; none are included, and their costs are yours |

## Test it yourself

```bash
python scripts/selftest.py
```

A clean run ends with `SELFTEST OK 10/10`.

## FAQ

**Can I change the steps?**
Yes. Edit the `STEPS` list in `scripts/gate_state.py` and the table in `SKILL.md` together. State files made with other step IDs may need to be created again.

**Do I have to use an AI agent?**
No. The table and the tool work for a person too.

**Can I skip a step that does not apply?**
Not silently. Submit a short note explaining why it does not apply and approve that note.

**Where is the state kept?**
In one JSON file per episode, next to your episode files. It includes the history of starts, submissions, approvals and rejections.

## Limitations

- The tool is a bookkeeping guard, not a security control. It cannot tell who typed `approve`; an agent with shell access could run it, or edit the JSON. The rule that only your own approval counts is in `SKILL.md`.
- It only helps if it is run. It does not intercept renders, uploads or paid calls.
- It records one approval per step, so the separate "final render" go-ahead inside the render step is kept by the skill, not by the tool.
- It watches one file per step. Use a manifest for steps with many assets.
- No locking: do not write to the same state file from two processes at once.
- It does not judge quality, check facts or guarantee compliance with platform rules.
- No media tools are included, and no time or cost savings have been measured.
- The tool was run on Windows with Python 3.12 only.

## License

MIT. See [LICENSE](LICENSE).
