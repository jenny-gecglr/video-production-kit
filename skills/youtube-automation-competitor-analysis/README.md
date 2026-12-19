# YouTube Research Kit

<img src="assets/banner-research-kit.jpg" alt="YouTube Research Kit: YouTube automation competitor analysis" width="770">

**Build a faceless YouTube automation channel from the ground up.**

*Claude Code skill, with Python helper scripts*

YouTube Research Kit is everything in this repository: the YouTube automation competitor analysis workflow below (that is the repository name) and standalone tools you can use without it, for counting a channel (`scripts/channel-xray`), recording your decisions (`scripts/decision-forms`) and reading images (`scripts/read_images.py`).

One end-to-end workflow takes you from a competitor's link to a channel setup, an audited master prompt and the script of your first video. A script collects the data, cheap tools do the heavy reading, and every cheap-tool job is checked by code or by an independent strong-model pass, with unchecked claims labeled as such.

**Needs:** Python 3 for the demo below (standard library only). The full skill adds Claude Code, `yt-dlp`, Pillow and the services listed in [Requirements](#requirements).

**Tested with:** Python 3.12 on Ubuntu (GitHub Actions runs the three self-tests on every push) and on Windows 11.

![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-blueviolet)
![Checks: code + independent checker](https://img.shields.io/badge/checks-code%20%2B%20independent%20checker-informational)
![Self-test](https://github.com/jenny-gecglr/youtube-automation-competitor-analysis/actions/workflows/selftest.yml/badge.svg)

**Contents:** [See it in a minute](#see-it-in-a-minute) · [Three analyses](#step-0-choose-the-mode) · [Why](#why-this-exists) · [What makes it different](#what-makes-it-different) · [Architecture](#architecture) · [How it works](#how-it-works) · [What you get](#what-you-get) · [Helper scripts](#helper-scripts) · [Watching a local video](#watching-a-local-video) · [Channel report, decision forms and image reading](#channel-report-decision-forms-and-image-reading) · [Reference](#reference) · [Requirements](#requirements) · [Install](#install) · [Example prompts](#example-prompts) · [Example conversation](#example-conversation) · [FAQ](#faq) · [Limitations](#limitations) · [Credits](#credits) · [License](#license)

## See it in a minute

No API key, no account, no network. The folder `examples/demo-channel/` holds an invented competitor channel ("Marrowgate Clockworks": every name and number is invented) in exactly the format the collection script writes. Run the repo's real scripts on it from the repo root:

```
python -I -X utf8 scripts/measure_title_duration.py examples/demo-channel
python -I -X utf8 scripts/measure_genre_curve.py examples/demo-channel
python -I -X utf8 scripts/measure_channel_identity.py examples/demo-channel/videos/01_412800_DEMO0000001/transcript.txt
python -I -X utf8 scripts/make_section_form.py examples/demo-channel/pattern_list.md 1 examples/demo-channel/output/section_form.html
```

This run is written up as a short case study, with a template for your own, in [examples/demo-channel/case-study.md](examples/demo-channel/case-study.md).

The first command prints (first lines shown):

```text
{
 "title_count": 33,
 "video_meta_count": 18,
 "words_mean": 6.7,
 "words_median": 7,
 "characters_mean": 35.2,
 "characters_over_70": 0,
 "ratio_percent": {
  "contains_digit": 9.1,
  "question_mark": 15.2,
  "you_your_address": 15.2,
  "ALL_CAPS_word": 0.0,
  "separator_dash_pipe_colon": 9.1,
  "starts_with_how_to": 3.0,
  "starts_with_why_what_when_who": 21.2
 },
```

The last command prints:

```text
written: examples/demo-channel/output/section_form.html 8702 bytes, 10 items
section 1 rows 10, in the form 10
```

![The pattern-question form built by code from the demo list](assets/demo-form.png)

*The choose-and-fill form that `make_section_form.py` builds from the demo list; saved outputs of all the scripts are in `examples/demo-channel/output/`.*

The same folder carries the whole chain for this invented channel, down to a script piece (the decisions are the invented answers of an invented creator):

| Step | File | Command |
|---|---|---|
| Raw observation | `titles.txt`, `videos/*/` | written by `scripts/fetch_competitor_data.py` |
| Measured result | `output/*.json`, `pattern_list.md` | the `measure_*.py` commands above |
| Human decision (overrules 3 of the 10 suggestions) | `decisions.md` | the form from `make_section_form.py` |
| Master with `[PR-<No>]` tags | `master.txt` | `python -I -B -X utf8 scripts/check_pattern_coverage.py examples/demo-channel/pattern_list.md examples/demo-channel/decisions.md examples/demo-channel/master.txt` prints `RESULT: PASSED` |
| Original script piece | `script-excerpt.md` | written from `master.txt`; shares no run of 4 words with the transcripts |

## What's new in v2.9.0

- **Transcript measurement in four languages.** The channel report and the transcript measurement take `--lang` with `en`, `tr`, `pt-BR` or `es` (default `en`), and the word lists for those four languages live in `scripts/channel-xray/xray_lang.py`. Turkish capital letters (I, İ) are lowercased the Turkish way, and a trailing `*` in a list entry matches that stem with any letters after it, so word endings are caught. The report names the lists it used, and the channel-xray self-test went from 34 to 50 checks.

### v2.8.0

- **Channel report in one command, a generic decision form with answer recording, generic image reading.** `scripts/channel-xray/report.py` prints one Markdown report of a channel's titles, lengths, views against age and transcripts; `scripts/decision-forms/` builds a form from any Markdown table, records the pasted answers into a decisions table and checks coverage; `scripts/read_images.py` has a model CLI describe any images with your own prompt. The channel report and the decision forms each come with their own self-test and example. See [Channel report, decision forms and image reading](#channel-report-decision-forms-and-image-reading).

### v2.7.0

- **A demo data pack you can run in a minute.** `examples/demo-channel/` is an invented channel in the exact format the fetch script writes, with the real outputs of the measuring scripts and a real pattern-question form. No API key, account or network needed.

- **Safer resume in `watch_video.py`.** The work folder now records a fingerprint (SHA-1) of the video, so two different videos with the same name and the same size can no longer share one folder. A work folder started by an older version is refused with a message; start a new one.

Earlier versions: see the GitHub Releases page.

## Why this exists

Studying a competitor channel by hand means opening dozens of videos, copying titles into a sheet, guessing at thumbnails and writing a prompt from memory. Worse, if you scan before you understand the channel, you collect the wrong competitors (in a trial on a physics explainer channel, school and exam channels were counted as rivals because the channel was mistaken for a lesson channel). This skill fixes that order: in deep mode it identifies the channel first; in every mode it collects the data itself, measures what can be counted, and only then derives the questions for your master prompt.

| By hand | With this skill |
|---|---|
| Open videos one by one, copy titles and numbers | One script collects the 15 most viewed and 3 least viewed videos: titles, exact views, descriptions, chapters, thumbnails, verbatim transcripts (yt-dlp subtitles as a fallback; gaps are listed, never filled in) |
| Guess the channel's type from a few videos | In deep mode, a channel identity card with a genre guess (Evergreen, Cashcow, Trend, Hype), evidence, a confidence level and counter-evidence, approved by you before the scans and the data pack |
| Trust a summary | Everything countable is counted by code; every cheap-tool job is checked by the strong model with a minimum sample and a written "Verification" section |
| Write a master prompt from memory | The master's questions are pulled out of the competitor's measured values, then the master is written and audited once by an independent zero-context checker (a second check only for a critical finding, then it asks you) |

## What makes it different

These are the author's own rules, found by running this analysis on real channels:

- **Know the channel first (deep mode).** No language scan, competitor search or full data pack starts before the identity card and your approval.
- **Adapt the mechanism, never copy the wording.** The competitor's text, sentences and visuals are never copied one to one; its method and style are understood and applied. Style and palette direction can be followed, but no one-to-one image or text is produced, and the skill states the risk of resembling one competitor too closely.
- **No pattern gets lost.** Every finding, including weakly supported ones and the ones suggested to be left out, goes into one question list and is asked. Nothing is dropped silently.
- **Forms built by code, one section at a time.** Python turns a section of the list into a choose-and-fill HTML form, so no model has to write it.
- **A gate in code.** Every accepted row must carry its `[PR-<No>]` tag in the master and no skipped row may, or `check_pattern_coverage.py` fails.
- **Search before order.** No video order is presented before each video's keyword has been checked on the vidIQ web screen.
- **Outlier and VPH, not views.** Topics and competitor videos are ranked by Outlier score and views per hour; raw views never decide.
- **Two-tier checking saves tokens.** A different cheap tool (Gemini or ChatGPT) or code does the first check from raw data without seeing the claim; the strong model compares a short report instead of reading raw output.
- **The producer is never the checker.** A pass mark comes only from code output or an independent checker. One wrong sample makes the whole job unreliable.
- **Transcripts come from NotebookLM, not from paid credits.** A persistent notebook per competitor gives the verbatim text with no model in between.
- **The master is audited like a script.** The skill tells Claude to build a Python checker calibrated on the competitor's own videos, with a mandatory self-test (the checker is generated per channel, not shipped as a file), and the master is audited once, with a new zero-context checker only for a critical finding that is still open (at most 2 checks, then it asks you).
- **Two methods for the video, never one.** The minute-by-minute watch is checked against real frames and a sound measurement by code. In the first run, one tool's "music and sound effects" claim was disproved by the measurement.
- **You keep the creative links.** Titles, thumbnails and hooks stay yours; the agent never rewrites them, and nothing enters the master without approval.

## Architecture

One Claude Code session follows the step order written in SKILL.md; Python scripts collect and measure the data, cheap model tools do the reading, and every model job is checked by a different tool or by code before the strong model accepts it. Hexagons are human decisions or code gates; the sections below show each mode step by step.

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#4D1C2C","primaryTextColor":"#C7B3A3","primaryBorderColor":"#A3787B","lineColor":"#A3787B","tertiaryTextColor":"#C7B3A3","edgeLabelBackground":"#4D1C2C","secondaryColor":"#4D1C2C","tertiaryColor":"#1D0C15","clusterBkg":"#1D0C15","clusterBorder":"#A3787B","titleColor":"#C7B3A3"},"flowchart":{"nodeSpacing":25,"rankSpacing":25,"padding":8,"wrappingWidth":300}}}%%
flowchart TD
    IN["Input: competitor channel link and target language"] --> MODE{{"You choose: understand, quick master draft or deep"}}
    MODE --> ORCH["Orchestration: the main Claude Code session follows the step order in SKILL.md"]
    ORCH -- "deep mode" --> CARD{{"You approve the channel identity card and genre"}}
    CARD --> FETCH
    ORCH -- "quick modes" --> FETCH["fetch_competitor_data.py: yt-dlp metadata, descriptions, thumbnails, Pillow measurements"]
    FETCH --> NLM["NotebookLM through nlm: verbatim transcripts, persistent notebook per competitor"]
    NLM -- "transcript missing" --> FB["Fallback: yt-dlp subtitles, then NotebookLM extension or Whisper (asked first), else listed as UNAVAILABLE in _summary.md, nothing filled in"]
    NLM --> MEAS["Python measurement: measure_title_duration, measure_genre_curve, measure_channel_identity, measure_reading_level, verify_punctuation_repair"]
    FB --> MEAS
    MEAS --> READ["Cheap reader: Gemini agy or ChatGPT codex, else a small Claude model: reading, listing, scanning"]
    READ --> JOBS["read_images.py and watch_video.py run batches through model_jobs.py; read_thumbnails.py has its own batching; both have a parallel limit"]
    JOBS -.-> ERR["Error handling: retries, incomplete answers kept apart, stop when the first jobs all fail; model_jobs.py skips finished jobs on a rerun; watch_video.py refuses a work folder whose SHA-1 belongs to another video"]
    READ --> CHK1["First check: a different tool or code, given the raw data, not the claim"]
    CHK1 --> CHK2["Final check: the strong model compares the short report and writes a Verification section, one wrong sample makes the job unreliable"]
    CHK2 -- "understand mode" --> OUTU["understanding.md, no questions and no master"]
    CHK2 --> FORM["Pattern list, then make_section_form.py builds one HTML form per section"]
    FORM --> DEC{{"You answer every row: Take, Merge or Skip, with an optional note"}}
    DEC --> WRITE["decisions.md filled (record_answers.py is optional), the strong model writes only accepted rows into the master with PR tags"]
    WRITE --> GATE{{"check_pattern_coverage.py: exit 0 complete, 1 something missing, 2 input error or failed self-test"}}
    GATE -- "exit 1" --> WRITE
    WRITE --> AUDIT["Master check: Python scans plus one independent check, a new round only for an open critical finding, stop and ask after 2"]
    GATE -- "exit 0" --> OK{{"You decide the items in the final list, later.md included"}}
    AUDIT --> OK
    OK --> OUT["Outputs: data pack, analysis files with Verification sections, decisions.md, master prompt, later.md"]
    classDef cBase fill:#4D1C2C,stroke:#A3787B,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#A3787B,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#8F8E66,stroke:#C7B3A3,color:#1D0C15,stroke-width:1.5px
    class IN,ORCH,FETCH,FB,MEAS,JOBS,ERR,FORM,WRITE,AUDIT cBase
    class MODE,CARD,DEC,OK cGate
    class GATE cBase
    class NLM,READ,CHK1,CHK2 cTool
    class OUTU,OUT cOut
```

## How it works

The skill always starts by asking you one question and waits for your answer: **understand fast, quick master draft or deep?** Olive diamonds are your decisions and approval gates: nothing moves on without your answer. A dark plum diamond is an automatic check.

### Step 0: choose the mode

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#4D1C2C","primaryTextColor":"#C7B3A3","primaryBorderColor":"#A3787B","lineColor":"#A3787B","tertiaryTextColor":"#C7B3A3","edgeLabelBackground":"#4D1C2C","secondaryColor":"#4D1C2C","tertiaryColor":"#1D0C15","clusterBkg":"#1D0C15","clusterBorder":"#A3787B","titleColor":"#C7B3A3"}}}%%
flowchart TD
    S0["Start: you give a competitor link and the channel language"] --> Q{"Understand fast, quick master draft or deep?"}
    Q -- "understand fast" --> UM["Steps 1 to 3 and 3b: data, code measurements, ONE reading, ONE video look, one-page summary"]
    Q -- "quick master draft" --> QM["Quick mode: 6 steps, ends with a master written from your answers"]
    Q -- "deep" --> DM["Deep mode: part A, then part B"]
    UM -- "you say: I want a master draft" --> QM
    QM -- "you say: go deep" --> DM
    UM --> OUTU["understanding.md, no questions and no master"]
    QM --> OUTQ["Master with only the rules you accepted"]
    DM --> OUTD["Audited master prompt and channel setup"]
    classDef cBase fill:#4D1C2C,stroke:#A3787B,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#A3787B,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#8F8E66,stroke:#C7B3A3,color:#1D0C15,stroke-width:1.5px
    class S0,UM,QM,DM cBase
    class Q cGate
    class OUTU,OUTQ,OUTD cOut
```

### Quick mode: about 30-40 minutes

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#4D1C2C","primaryTextColor":"#C7B3A3","primaryBorderColor":"#A3787B","lineColor":"#A3787B","tertiaryTextColor":"#C7B3A3","edgeLabelBackground":"#4D1C2C","secondaryColor":"#4D1C2C","tertiaryColor":"#1D0C15","clusterBkg":"#1D0C15","clusterBorder":"#A3787B","titleColor":"#C7B3A3"}}}%%
flowchart TD
    Q1["1 Fetch data by script: the 15 most viewed videos, transcripts, thumbnails"] --> Q2["2 Measure with code: identity, genre curve, title patterns, durations"]
    Q2 --> Q3["3 ONE agent reads: common and different features, why it worked, all rule candidates"]
    Q3 --> Q3B["3b ONE video look at the most viewed video"]
    Q3B --> Q4["4 Section forms built by code: Take, Merge, Skip or a note"]
    Q4 --> G{"You decide and paste the result"}
    G --> Q5["5 The strong model writes only your accepted rows into the master"]
    Q5 --> Q6["6 Pattern gate, ONE independent check by a different tool, then a final check by code"]
    Q6 --> OUT["Master with accepted rules, plus a Later list"]
    CHECK["Code and a different tool check every agent job"] -.-> Q3
    CHECK -.-> Q6
    classDef cBase fill:#4D1C2C,stroke:#A3787B,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#A3787B,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#8F8E66,stroke:#C7B3A3,color:#1D0C15,stroke-width:1.5px
    class Q1,Q2,Q3,Q3B,Q4,Q5,Q6 cBase
    class G cGate
    class OUT cOut
    class CHECK cTool
```

### Deep mode: part A and part B
The deep mode has two parts. **Part A** analyzes the competitor, **part B** turns the analysis into an audited master prompt.

### Part A: analyze the competitor

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#4D1C2C","primaryTextColor":"#C7B3A3","primaryBorderColor":"#A3787B","lineColor":"#A3787B","tertiaryTextColor":"#C7B3A3","edgeLabelBackground":"#4D1C2C","secondaryColor":"#4D1C2C","tertiaryColor":"#1D0C15","clusterBkg":"#1D0C15","clusterBorder":"#A3787B","titleColor":"#C7B3A3"}}}%%
flowchart TD
    A1["A1 Channel link, target language, scope"] --> A2["A2 Know the channel first: most viewed transcript, reading, code measurement"]
    A2 --> CARD["Channel identity card + genre guess + competitor definition"]
    CARD --> G1{"You approve the card?"}
    G1 -- "no, corrected" --> CARD
    G1 -- "yes" --> A2B["A2b Data pack by script: 15 most + 3 least viewed, transcripts via NotebookLM, thumbnails"]
    A2B --> CURVE["Genre confirmed by the views-versus-age curve"]
    CURVE --> A3["A3 Three layers: own analysis, then NexLev, then vidIQ"]
    A3 --> LANG["A3b Language and niche: scan, keyword measurement, translated-title test"]
    LANG --> G2{"You choose the language"}
    G2 --> DEEP["A4 to A9 Titles, thumbnails, scripts, in-video look, reading level, CTAs, comparison"]
    DEEP --> RULES["A11 and A14: rules and pattern list, each pattern asked in section forms"]
    RULES --> G3{"You approve the rules list?"}
    G3 -- "yes" --> PART_B["Part B"]
    CHECK["Every cheap-tool job: first check by a different tool or code, final check by the strong model"] -.-> A2B
    CHECK -.-> LANG
    CHECK -.-> DEEP
    classDef cBase fill:#4D1C2C,stroke:#A3787B,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#A3787B,color:#1D0C15,stroke-width:1.5px
    classDef cOut fill:#8F8E66,stroke:#C7B3A3,color:#1D0C15,stroke-width:1.5px
    class A1,A2,A2B,CURVE,A3,LANG,DEEP,RULES cBase
    class G1,G2,G3 cGate
    class CARD,PART_B cOut
    class CHECK cTool
```

### Part B: from analysis to an audited master prompt

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#4D1C2C","primaryTextColor":"#C7B3A3","primaryBorderColor":"#A3787B","lineColor":"#A3787B","tertiaryTextColor":"#C7B3A3","edgeLabelBackground":"#4D1C2C","secondaryColor":"#4D1C2C","tertiaryColor":"#1D0C15","clusterBkg":"#1D0C15","clusterBorder":"#A3787B","titleColor":"#C7B3A3"}}}%%
flowchart TD
    B1["B1 Rules list and genre approved, language decided"] --> B1B["B1b Topics and competitor videos ranked by Outlier and VPH"]
    B1B --> B1C["B1c Main-concept keyword measurement"]
    B1C --> B1D["B1d Keyword check on the vidIQ web screen before any video order"]
    B1D --> G4{"You approve the titles and the order?"}
    G4 --> B2["B2 Question form filled from the competitor: measured value, suggestion, your decision"]
    B2 --> G5{"You fill in the form"}
    G5 --> B2B["B2b Optional: your own identity decisions, asked with an explained form"]
    B2B --> B3["B3 Master prompt written by the strong model from your answers"]
    B3 --> B5["B5 Rules written into checker tools generated per channel + rule matrix + self-test"]
    B5 --> R["B6 Audit: Python master check + ONE independent zero-context checker"]
    R --> FIX["Fix findings"]
    FIX --> R2{"CRITICAL finding still open?"}
    R2 -- "yes, one more check, then ask you" --> R
    R2 -- "no" --> PG["Pattern gate: check_pattern_coverage.py exits with 0"]
    PG --> G6{"You approve the open points"}
    G6 --> M["Master prompt ready"]
    classDef cBase fill:#4D1C2C,stroke:#A3787B,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
    classDef cOut fill:#8F8E66,stroke:#C7B3A3,color:#1D0C15,stroke-width:1.5px
    class B1,B1B,B1C,B1D,B2,B2B,B3,B5,R,R2,FIX,PG cBase
    class G4,G5,G6 cGate
    class M cOut
```

### Inside the master: the script quality loop

Every script written under the master goes through this loop (B3):

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#4D1C2C","primaryTextColor":"#C7B3A3","primaryBorderColor":"#A3787B","lineColor":"#A3787B","tertiaryTextColor":"#C7B3A3","edgeLabelBackground":"#4D1C2C","secondaryColor":"#4D1C2C","tertiaryColor":"#1D0C15","clusterBkg":"#1D0C15","clusterBorder":"#A3787B","titleColor":"#C7B3A3"}}}%%
flowchart LR
    H["Hook"] --> HK{"You say hook ok"}
    HK --> W["1 Script written by the strong model"]
    W --> C1["2 Python check"]
    C1 --> C2["3 Zero-context compliance check"]
    C2 --> F["4 Surgical fix"]
    F --> C3["5 Re-check only for a critical finding, stop and ask after 2 checks"]
    C3 --> O["6 Originality: overlap with earlier scripts and competitor"]
    O --> J["7 Final judge runs the code itself: OK or RED"]
    J --> U{"You approve the script with the check report"}
    classDef cBase fill:#4D1C2C,stroke:#A3787B,color:#C7B3A3,stroke-width:1.5px
    classDef cGate fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
    class H,W,C1,C2,F,C3,O,J cBase
    class HK,U cGate
```

## What you get

| Step | Output |
|---|---|
| A2 Channel identity | `channel-identity.md`: one-sentence result, evidence, genre guess, competitor definition |
| A2b Data pack | titles, exact views, descriptions, chapters, thumbnails, verbatim transcripts, an UNAVAILABLE list |
| Mandatory flow | one pattern question list, one choose-and-fill form per section, a decision table, `[PR-<No>]` tags and the coverage gate |
| A3 to A9 Analysis | title formula and ratios, a 20-item thumbnail analysis and a step for producing your own thumbnails, script structure, reading level (CEFR plus measured ratios), CTA table, comparison with your channel |
| A3b Language and niche | a language-gap scan, keyword measurements (Monthly searches, competition color, Keyword Score) and a translated-title test |
| A10 Channel setup | 10 channel names checked for overlap, a keyword-based description, logo and banner prompts, a video timeline |
| B1b Topic scoring | topics and competitor videos ranked by Outlier and VPH |
| B1d Keyword check | monthly searches, competition and Overall score for every video's keyword, before the order |
| B2 to B8 Master prompt | a question form with measured competitor values, an optional explained form for your own identity decisions (B2b), the master's structure, a CTA matrix, a rule-matrix template and a ready prompt for generating a per-channel Python checker with a self-test, an SEO section |

## Helper scripts

The skill ships twenty-eight scripts: fifteen in `scripts/`, eight in `scripts/channel-xray/` and five in `scripts/decision-forms/`. Run them with `python -I -X utf8`.

| Script | What it does |
|---|---|
| `fetch_competitor_data.py` | Lists a channel's most viewed videos with yt-dlp, saves metadata, descriptions, chapters and thumbnails, measures thumbnails with Pillow, and gets verbatim transcripts from a persistent NotebookLM notebook (falls back to yt-dlp subtitles) |
| `measure_channel_identity.py` | Measures a transcript for the identity card: unique-word ratio, pronoun density, marker densities (lesson, story, analogy, curiosity, caveat), CTA positions in percent, a hook sample and a 10-slice rhythm |
| `measure_genre_curve.py` | Measures upload frequency, views per day by age, the newer-to-older ratio and the single-video share that hint at the channel's genre |
| `verify_punctuation_repair.py` | Proves by code that a punctuation repair of a NotebookLM transcript changed no word (the word sequences must be identical) |
| `measure_title_duration.py` | Quick mode: measures title patterns (digits, "you" address, questions, word and character counts, separators, "how to"), the most common first words and word pairs, and the duration and views distribution |
| `make_section_form.py` | Builds the HTML form of one section of the pattern question list (without a section number it lists the sections and question counts) and compares the row count; has a `--selftest` |
| `make_quick_form.py` | The form builder: option buttons (default Take / Merge / Skip, set with `options`), a note field per row, an answered counter, "Copy result" with the row ids, choices kept in the browser |
| `check_pattern_coverage.py` | The gate: every listed row answered (Take, Merge, Note, Skip), every accepted row tagged `[PR-<No>]` in the master, no skipped row tagged; has a `--selftest` |
| `read_thumbnails.py` | Gemini reads all competitor thumbnails in detail, in batches of 6 with at most 2 parallel jobs and retries; `--dry-run` shows the batch plan |
| `measure_reading_level.py` | On the punctuated transcript: sentence-length ratios, average and longest sentence, unique-word ratio, repeated words and an approximate readability formula (Flesch for English, Wiener Sachtextformel for German) |
| `watch_video.py` | Cuts a local video into pieces, has Gemini watch each one and merges the answers into `timeline.md` with real times; keeps finished pieces and resumes |
| `check_frames.py` | Pulls frames at timeline times into a table with an empty "Correct?" column |
| `model_jobs.py` | The job runner behind `watch_video.py`: parallel limit, staggered starts, retries, log (imported by it, no command of its own) |
| `selftest_watch_video.py` | Self-test of the watcher and the frame check on a generated test video with a stand-in model; nothing is uploaded |
| `read_images.py` | Has a model CLI (default `agy`) describe any images with a prompt file you give (`--prompt`), in batches of 6, through `model_jobs.py`; merges the answers into `images.json` and lists the images left without a description |
| `channel-xray/fetch_channel.py` | Collects a channel's most and least viewed videos with yt-dlp: titles, views, dates, lengths, descriptions and subtitle text, in the folder layout `report.py` reads |
| `channel-xray/measure_titles.py` | Title patterns, first words, video lengths and the most viewed titles of a data folder or a plain list of titles |
| `channel-xray/measure_age_curve.py` | Views per day against age, the newer-to-older ratio, a rank correlation and the share of the top video |
| `channel-xray/measure_transcript.py` | Pronoun rates, marker rates per 1000 words, call-to-action positions and the opening words of a transcript; `--lang` picks the word lists (`en`, `tr`, `pt-BR` or `es`, default `en`), `--markers` takes your own |
| `channel-xray/report.py` | Runs the three measurements on one data folder and prints one Markdown report (`--lang`, `--out`, `--json`) |
| `channel-xray/xray_lang.py` | The word lists per language (pronouns, stop words, markers, calls to action) for `measure_transcript.py` and `report.py` (imported, no command of its own) |
| `channel-xray/xray_lib.py` | Shared helpers of the channel scripts (imported, no command of its own) |
| `channel-xray/selftest.py` | Self-test of the channel scripts with a stand-in for yt-dlp; no network |
| `decision-forms/make_form.py` | Builds a choose-and-fill HTML form from any Markdown table whose first column is `No` or `ID`, or from JSON; `--section N`, `--all`, `--options` |
| `decision-forms/record_answers.py` | Writes the result text copied from a `make_form.py`, `make_section_form.py` or `make_quick_form.py` form into a `\| No \| Topic \| Answer \| Note \|` decisions table; replaces a row that was answered again |
| `decision-forms/check_coverage.py` | A general coverage gate: every row answered, accepted rows tagged in the result files, rejected rows not (`--tag`, default `D`) |
| `decision-forms/decision_lib.py` | Shared helpers of the form scripts (imported, no command of its own) |
| `decision-forms/selftest.py` | Self-test of the form scripts on files it builds in a temporary folder |

Example:

```bash
python -I -X utf8 scripts/fetch_competitor_data.py https://www.youtube.com/@channel data/channel --count 15 --least 3 --lang en --name "Channel"
python -I -X utf8 scripts/make_section_form.py pattern-list.md 1 form-section-1.html
python -I -X utf8 scripts/check_pattern_coverage.py pattern-list.md decisions.md master.txt
```

## Watching a local video

A transcript does not show how often the picture changes, what is on screen or when the music comes in. Steps A6b, A6c and the quick modes' video look (3b) use these two scripts:

```bash
python -I -X utf8 scripts/watch_video.py video.mp4 work --subject "an English science explainer"
python -I -X utf8 scripts/check_frames.py video.mp4 work
```

The first command needs `ffmpeg` and a signed-in `agy`, and uploads the pieces to Google under your account. It writes `work/timeline.md`; the second writes `work/check/CHECK.md` with the frames. Treat a row as unchecked until you have compared it with the video. Without Gemini the workflow goes on as described in the FAQ.

## Channel report, decision forms and image reading

The workflow above runs without these three tool sets; they are extra routes. They need only the Python standard library, except `fetch_channel.py`, which needs `yt-dlp`, and `read_images.py`, which needs a model CLI.

**Channel report in one command (quick mode, steps 1 and 2).** `report.py` runs the title, views-against-age and transcript measurements on one data folder and prints a single report. `examples/channel-xray/` is an invented baking channel in the layout it reads:

```
python -I -X utf8 scripts/channel-xray/report.py examples/channel-xray
```

prints (first lines shown):

```text
# Channel X-ray

Data fetched on 2026-12-01: 9 videos listed, 9 with details.

## Titles and lengths

9 titles, 7.1 words and 36.1 characters on average, 0 over 70 characters.
```

For a real channel, `python -I -X utf8 scripts/channel-xray/fetch_channel.py https://www.youtube.com/@channel data/channel` writes that layout and `report.py data/channel --out data/channel/report.md` saves the report. `report.py` also reads a folder written by `fetch_competitor_data.py`: video folders named `<rank>_<views>_<id>`, the length in `duration_sec` and the titles in `titles.txt`. On the demo channel, `python -I -X utf8 scripts/channel-xray/report.py examples/demo-channel` counts 33 titles, gives `Video length in minutes: shortest 5.3, median 11.9, longest 16.2.` and measures the transcripts of the 3 most viewed videos. The transcript word lists exist in English, Turkish, Brazilian Portuguese and Spanish: for a Turkish channel run `python -I -X utf8 scripts/channel-xray/report.py data/channel --lang tr` (`en`, `tr`, `pt-BR` or `es`, default `en`), and the report names the lists it used. The language must match the transcripts, because lists of another language give few or wrong matches and the report can show no calls to action when there are some. Turkish, Portuguese and Spanish are often spoken without a pronoun, so there the pronoun counts cover only the pronouns actually said; the lists are short and rough, for comparing channels in one language. In quick mode the main route stays `fetch_competitor_data.py` with the `measure_*.py` scripts (thumbnails and NotebookLM transcripts come only from there); `report.py` is the one-command count next to it.

**Recording the decisions (mandatory flow, item 5).** `make_form.py` reads the repo's pattern list as it is, because its first column is `No`:

```
python -I -X utf8 scripts/decision-forms/make_form.py examples/demo-channel/pattern_list.md --section 1 -o form-section-1.html
```

```text
wrote form-section-1.html: 10 rows, options Take/Merge/Skip
```

The result text this form copies has one line per row, such as `A4-1) How long are the titles? => Take`. `record_answers.py` writes those lines into the `| No | Topic | Answer | Note |` table of `decisions.md` without a model retyping them, and `check_pattern_coverage.py` reads that table. A row with only a note is recorded as `Note`. With the example answers in `examples/decision-forms/`:

```
python -I -X utf8 scripts/decision-forms/record_answers.py examples/decision-forms/pasted.txt decisions.md
python -I -X utf8 scripts/decision-forms/check_coverage.py examples/decision-forms/questions.md decisions.md examples/decision-forms/style-rules.txt
```

```text
recorded 3 answer(s) in decisions.md
rows listed: 5, result files: 1
not asked or not answered: 2  B1, B2
accepted but not in the result files: 1  S3
RESULT: FAIL
```

The FAIL is expected: only the first section of the example was answered. `record_answers.py` also reads the result that the forms of `make_section_form.py` and `make_quick_form.py` copy, such as `A4-1) A4-1. How long are the titles?: Take`. Only `Take`, `Merge`, `Skip`, `Note` or `NOT ANSWERED` after the last colon count as the answer, so a colon inside the question stays in the topic. A row left as `NOT ANSWERED` with a note is recorded as `Note`. Built from the section form of `examples/demo-channel/pattern_list.md` and answered like `examples/demo-channel/decisions.md`, the 10 copied lines go through `record_answers.py` and then `check_pattern_coverage.py` with `examples/demo-channel/master.txt` ends with `RESULT: PASSED`.

**Reading any images.** `read_thumbnails.py` keeps its thumbnail prompt for A5d. `read_images.py` takes any images and a prompt file of your own, and each answer must be a JSON array with one object per file:

```
python -I -X utf8 scripts/read_images.py work images/ --prompt my-prompt.txt
```

It uses `agy` by default (`--cli` for another program), sends the images to that service under your account, and runs again from where it stopped.

**Self-tests.** `python -I -B -X utf8 scripts/channel-xray/selftest.py` ends with `SELFTEST OK 50/50` and `python -I -B -X utf8 scripts/decision-forms/selftest.py` with `SELFTEST OK 50/50`.

## Reference

Three long-form files in `reference/` hold the working method behind the skill:

- [reference/thumbnail-deep-analysis.md](reference/thumbnail-deep-analysis.md): the deep thumbnail analysis (step A5d).
- [reference/method-and-rules.md](reference/method-and-rules.md): the philosophy, the standard questions, what to collect, the thumbnail detail list (the skill extends it to 20 items), the CTA rules, how to validate a master's rules against the competitor, the common mistakes and the reasons behind each rule.
- [reference/ready-made-prompts.md](reference/ready-made-prompts.md): the prompts the author really used, for running the steps by hand or in another assistant.

## Requirements

Everything below is checked on the first run; the skill asks before installing anything.

| Needed | For | How it is set up |
|---|---|---|
| Python 3, `yt-dlp`, Pillow | The data pack and measurements | `pip install yt-dlp pillow` |
| Node.js | yt-dlp's JavaScript runtime | Install from nodejs.org |
| NotebookLM CLI (`nlm`) | Verbatim transcripts in a persistent notebook per competitor | `uv tool install notebooklm-mcp-cli` (or `pipx install notebooklm-mcp-cli`), then `nlm login` |
| vidIQ MCP | Outlier, VPH, keyword research, channel search, video watching | Add the vidIQ MCP server to Claude Code and sign in. Without it, those steps ask you for vidIQ screenshots |
| NexLev MCP (optional) | A second source for outliers | Add the NexLev MCP server and sign in |
| Claude in Chrome | Required for B1d, the keyword check on the vidIQ web screen before any video order; also how ChatGPT is used for thumbnails (A5b) | Install the Claude in Chrome extension from the Chrome Web Store, sign in with your Claude account and start Claude Code with `claude --chrome` (or run `/chrome`). You sign in to vidIQ in that Chrome yourself. Without it, B1d stays open and no video order is presented |
| ChatGPT in Chrome | Producing your own thumbnails (A5b), all concepts in one conversation | Sign in to ChatGPT in that Chrome yourself; image limits depend on your plan. Without it, A5b stays open |
| NotebookLM Chrome extension (optional) | Fallback when the script cannot get a transcript | A third-party extension from the Chrome Web Store that adds a YouTube video to a notebook; pick one you trust and install it only if needed |
| Gemini CLI or Codex CLI (optional) | Cheap first checks and drafts; Gemini CLI also watches a local video file for the minute-by-minute analysis | Install and sign in. Without them, a small Claude model does the drafts and checks. A small Claude model does not replace the local video watch: that step then needs vidIQ video watching (credits) or NexLev (paid plan), after asking |
| ffmpeg (when needed) | Splitting a local video and measuring sound for the minute-by-minute analysis; also fallback transcripts (with Whisper) | Installed only if needed, after asking |

## Install

```bash
git clone https://github.com/jenny-gecglr/youtube-automation-competitor-analysis.git ~/.claude/skills/youtube-automation-competitor-analysis
```

Or download the folder and place it at `~/.claude/skills/youtube-automation-competitor-analysis`.

## Example prompts

- "Analyze this competitor: https://www.youtube.com/@channel" (the skill asks: understand fast, quick master draft or deep?)
- "Understand this competitor fast." or "Quick master draft of this competitor."
- "New channel analysis, then prepare a master prompt from it."
- "Which language has a gap for this channel's format?"
- "Score my topic list by Outlier and VPH against this competitor."

## Example conversation

```text
You:    Analyze this competitor: https://www.youtube.com/@channel
Claude: Understand fast (about 15 minutes), quick master draft (30-40
        minutes) or deep? Not sure? Start with understand fast; you can move
        up later without fetching again.
You:    Deep.
Claude: First the identity card, before any scan. I fetched the most viewed
        video's transcript with NotebookLM, read it, and measured it with code:
        the channel looks like a popular-science narrator, not a lesson
        channel, with a guess of mostly Cashcow. Confidence is medium, and the
        counter-evidence is that the channel is young. School and exam
        channels are excluded from the competitor definition. Is the channel
        this?
You:    Yes.
Claude: Collecting the 15 most viewed and 3 least viewed videos now. When the
        data pack is done I will measure the curve to confirm the genre, then
        move on to titles, thumbnails and scripts.
```

## FAQ

**Do I have to download anything by hand?** No. The skill builds the data pack itself; you provide the channel link and the decisions.

**Why does it check so much?** A cheap tool can be fast and wrong. Every cheap-tool job is sampled by the strong model, and one wrong sample marks the whole job unreliable.

**Does it copy the competitor?** No. The competitor's text, sentences and visuals are never copied one to one; its method and style are understood and applied in your own work. Style and palette direction can be followed, but no one-to-one image or text is produced, and the skill tells you about the risk of resembling one competitor too closely.

**Which analysis?** The skill asks first. "Understand fast" takes about 15 minutes and ends with a summary; "quick master draft" takes about 30-40 minutes and ends with a master written from your answers; deep is the full workflow. You can move up later and the collected data is reused.

**Do I need Gemini or ChatGPT?** No. They are optional helpers that save Claude tokens. Without them a small Claude model does the reading and the strong model checks it; in the quick modes there is one video look at the competitor's most viewed video (deep mode keeps its minute-by-minute watching with Gemini); if there is no Gemini the skill says on screen what will be missing (motion and transition type, sound effects and music type, whether the voice is synthetic) and asks whether Claude should look at the one most viewed video through at most 3 contact sheets (108 frames, each read once, a 4th only with your explicit yes, cut counts and loudness measured by code) or whether you would rather install Gemini first; the result file starts with the same warning. One exception: the deep thumbnail step (A5d) needs Gemini; without it that step is marked "not measured".

**Does it work with only Gemini or ChatGPT?** No. It is a skill for Claude Code. The Python scripts and the prompts in `reference/ready-made-prompts.md` can be used by hand in any assistant, but the workflow itself needs Claude Code.

**Can I skip the master prompt?** Yes. Part A (the analysis) stands on its own; part B (the master prompt) starts when you approve the rules list.

**Do I have to answer every pattern?** Yes, if you want the master to count as complete. The questions come one section at a time, and Skip is always an answer.

## Limitations

- The language scan is a rough first elimination, not decision evidence; the translated-title test decides.
- NotebookLM's verbatim transcripts have no punctuation. The skill repairs the punctuation automatically (a cheap tool adds only punctuation, `verify_punctuation_repair.py` proves no word changed) before it measures sentence lengths, and the readability formulas use estimated syllables, so they are approximate.
- CTR, average view duration and first-30-second retention cannot be seen on a competitor channel, only on your own.
- Outlier, VPH, keyword and language-scan steps need a vidIQ account; some video-watching features need a paid plan.
- The marker and call-to-action lists in `measure_channel_identity.py` and the "you" and "how to" title patterns in `measure_title_duration.py` are written for English; edit them for other languages. `measure_reading_level.py` supports English and German.
- The minute-by-minute analysis is approximate: at 1 frame per second a hard cut cannot be told from a fade, and cut counts and dB figures are rough, and transitions on a piece boundary are counted twice. It covers one video.
- Quick mode rests on one agent reading and a short check, so it gives first signs, not conclusions; the deep mode exists for decisions that need more evidence.
- The pattern gate checks whether the tags are there; it does not read the text around a tag, so the independent checker of the master still has to.
- Form choices are stored in the browser that opened the file; paste the copied result into the chat to keep it.
- Genre counts are rough markers, not verdicts.
- It is a method for Claude Code, not a hosted service, and tool names such as vidIQ and NexLev may change.

## Credits

The visual identity of this repository (its color palette and art direction) is the author's own. The banner illustration was generated with Google Flow (Nano Banana) from original prompts, and the lettering was added afterwards. The title is set in Cinzel Decorative, the script line in Pinyon Script and the subtitle in Cormorant Garamond, all under the SIL Open Font License.

## License

MIT. See [LICENSE](LICENSE).
