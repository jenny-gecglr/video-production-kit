# gated-video-production-pipeline

**No final render until you say "final render". Each step of a video waits for your own words, written in a file you can read.**

*Python CLI and Claude Code skill*

![License: MIT](https://img.shields.io/badge/License-MIT-green) ![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-8A2BE2) ![Language: Python](https://img.shields.io/badge/language-Python-blue)

## See it in ten seconds

In a fresh clone, ask for the final render straight away:

```
python scripts/approvals.py can-start render --steps examples/steps.json
```

```
BLOCKED: render cannot start, no yes yet for: topic, research, script, voice, pictures, preview
```

Then try to get the first gate open with a shrug:

```
python scripts/approvals.py approve topic --said "ok looks good" --steps examples/steps.json
```

```
REFUSED: the words do not contain the phrase "topic okay". Nothing recorded.
```

## Why this exists

An assistant that makes videos can spend money on voices and pictures, hold your computer for a long render, or publish something you have not watched. "Looks good" about one thing is easy to read as "go ahead" with the next. Here every step has one sentence that opens it, a yes for a paid step works once, and the record is a short Markdown table instead of the assistant's memory.

## How it works

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#1F3026","primaryTextColor":"#C7B3A3","primaryBorderColor":"#8F8E66","lineColor":"#8F8E66","edgeLabelBackground":"#1F3026","tertiaryTextColor":"#C7B3A3"}}}%%
flowchart TD
    U["You say the step's phrase"]:::cBase --> A["approvals.py approve"]:::cTool
    A -->|"phrase present and earlier steps have a yes"| L["decisions.md"]:::cOut
    A -->|"anything else"| R["Refused, nothing recorded"]:::cOut
    L --> C{"approvals.py can-start"}:::cGate
    C -->|"exit 1"| B["The step does not start"]:::cOut
    C -->|"exit 0"| W["The step runs"]:::cBase
    W -->|"spends step"| S["approvals.py used"]:::cTool
    S --> L
    classDef cBase fill:#1F3026,stroke:#8F8E66,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#582377,stroke:#A3787B,color:#E6D9CC,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#8F8E66,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
```

There are two kinds of step.

| Kind | `can-start` needs | What your sentence means |
|---|---|---|
| Free step | A yes for every earlier step | "I accept the result", which opens the next step |
| Spends step (`"spends": true`) | The same, plus its own unused yes | "Run it", once |

The example narrated video:

| Step | Phrase | Spends |
|---|---|---|
| topic | topic okay | |
| research | research okay | |
| script | script okay | |
| voice | make the voice | yes |
| pictures | make the pictures | yes |
| preview | preview okay | |
| render | final render | yes |
| upload | upload it | yes |

The final render is marked as spending so that it cannot start before you have said its phrase.

The log looks like this:

```
| date | step | what the user said |
|---|---|---|
| 2026-12-16 | topic | topic okay, the lighthouse one |
| 2026-12-16 | research | research okay |
| 2026-12-16 | script | script okay |
| 2026-12-16 | voice | make the voice |
| 2026-12-16 | voice (used) | - |
```

## Quick start

```
git clone https://github.com/jenny-gecglr/video-production-kit
cd video-production-kit/skills/gated-video-production-pipeline
python scripts/selftest.py
cp examples/steps.json steps.json
python scripts/approvals.py status
python scripts/approvals.py approve topic --said "topic okay"
python scripts/approvals.py can-start research
```

## Options

| Command | What it does |
|---|---|
| `status` | Table of all steps and the next one |
| `approve STEP --said "..."` | Records a yes if the words hold the step's phrase and every earlier step has a yes |
| `can-start STEP` | Exit 0 only if the step may run |
| `used STEP` | Marks the yes of a spends step as spent |
| `withdraw STEP --said "..."` | Takes back the yes of this step and all later ones |

| Option | Default | Meaning |
|---|---|---|
| `--steps FILE` | `steps.json` | Ordered list of `id`, `title`, `phrase`, `spends` |
| `--log FILE` | `decisions.md` | The decision log |

Exit codes: 0 done or allowed, 1 refused or blocked, 2 input error. A log row the script cannot read is an input error, so a typo never opens a gate.

The phrase is matched as whole words, in any case. It is also refused when the only sentence holding it is a question or has a word such as "not", "wait", "stop" or "until".

## Use it as a Claude Code skill

```
# skip the clone if you already have it
git clone https://github.com/jenny-gecglr/video-production-kit
mkdir -p ~/.claude/skills
cp -r video-production-kit/skills/gated-video-production-pipeline ~/.claude/skills/
```

Then ask Claude Code to make a video with this pipeline. `SKILL.md` tells it to check the gate before each step, to pass your whole message to the log and never to write your yes for you.

## What makes it different

- The yes is your sentence, copied into a file, not a flag the assistant sets.
- A yes for a paid run is used up by that run.
- Taking a yes back closes that step and everything after it.
- The log is plain Markdown that you can read and edit.
- No database, no hashes, no service, standard library only.

## How it compares

| Alternative | Where it is stronger | What this adds |
|---|---|---|
| A rule in `CLAUDE.md` such as "ask before rendering" | Nothing to run | A record, and a command that answers yes or no |
| Claude Code permission prompts and hooks | Enforced by the program, not by the model's cooperation | Approvals that follow your production steps and keep your words |
| Required reviewers in a CI system | Real identity and access control | Works in a chat on your own computer, with no server |

It combines well with permission prompts or a hook that calls `can-start` before a paid command.

## Requirements

| Tool | Needed for | How to get it |
|---|---|---|
| Python 3 | The script and the selftest | python.org |
| Claude Code | Only the skill use | Anthropic |

The pipeline does not make video itself. Use whatever voice, picture, editing and upload tools you like.

## Test it yourself

```
python scripts/selftest.py
```

It runs the script on a temporary log, tries to get past each gate, and ends with `SELFTEST OK 27/27`.

## FAQ

**Can I change the phrases or use another language?**
Yes, edit `steps.json`. The check for words such as "not" and "wait" knows English only.

**How do I take back a yes?**
Say so. It is recorded with `withdraw`, and nothing reopens by itself. You then say the phrases again, in order.

**The script changed after I approved it. Does the yes drop?**
No. The script does not watch your files. Withdraw the step if the change matters.

## Limitations

- It is a gate the assistant is asked to use, not a lock. A program that skips `can-start` or writes the log itself is not stopped.
- It cannot know who typed the words passed to `--said`.
- The phrase check is simple text matching. It can refuse a real yes, and unusual wording can get through.
- It does not count money. `used` has to be run after each paid run.
- One log belongs to one video. Keep one folder per video.

## License

MIT. See [LICENSE](LICENSE).
