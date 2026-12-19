# Demo channel data pack

Every name and number in this folder is invented. "Marrowgate Clockworks" is not a real channel, the videos do not exist, and the transcripts are a few paragraphs written for this demo.

The pack has exactly the layout that `scripts/fetch_competitor_data.py` writes: `titles.txt` (views, tab, title), and one `videos/<rank>_<views>_<id>/` folder per video with `meta.json`, `title.txt`, `description.txt` and, for the 15 most viewed videos, `transcript.txt`. The 3 least viewed videos have no transcript. There are no thumbnails.

`pattern_list.md` is a small invented pattern list in the 7-column format that `scripts/check_pattern_coverage.py` reads. `output/` holds what the repo's own scripts printed on this pack (the genre curve counts video ages from the day it is run, so its numbers shift a little every day).

Run from the repo root:

```
python -I -X utf8 scripts/measure_title_duration.py examples/demo-channel
python -I -X utf8 scripts/measure_genre_curve.py examples/demo-channel
python -I -X utf8 scripts/measure_channel_identity.py examples/demo-channel/videos/01_412800_DEMO0000001/transcript.txt
python -I -X utf8 scripts/make_section_form.py examples/demo-channel/pattern_list.md 1 examples/demo-channel/output/section_form.html
```

## The whole chain in one folder

This folder carries one finished example from start to end. The decisions, the master and the script piece are invented too: they are the answers of an invented creator, not of a real person.

| Step | What it is | File | Command |
|---|---|---|---|
| 1. Raw observation | Titles, descriptions and transcripts of the competitor, as the fetch script writes them | `titles.txt`, `videos/*/` | `scripts/fetch_competitor_data.py` (on a real channel) |
| 2. Measured result | What code counted, turned into one question per pattern with a suggestion | `output/*.json`, `pattern_list.md` | the `measure_*.py` commands above |
| 3. Human decision | The creator's answer to every row: Take, Merge, Note or Skip. On A4-2, A4-3 and A4-8 the creator overrules the suggestion | `output/section_form.html`, `decisions.md` | `scripts/make_section_form.py` (above) builds the form |
| 4. Master | Only the accepted rows, each with its `[PR-<No>]` tag and its measured value; the Skip rows A4-2 and A4-6 are left out | `master.txt` | `python -I -B -X utf8 scripts/check_pattern_coverage.py examples/demo-channel/pattern_list.md examples/demo-channel/decisions.md examples/demo-channel/master.txt` |
| 5. Script piece | An original opening written from the master, with the rules it follows; no run of 4 words is shared with the transcripts | `script-excerpt.md` | written from `master.txt` |

The gate in step 4 prints:

```text
rows in the list: 10
broken table row (line number): 0
step without rows and without a 'not measured' note: 0
two answers for the same No: 0
answer for a No that is not listed: 0
repeated No in the list: 0
not asked or unanswered: 0
invalid answer: 0
accepted but not in the master: 0
answered Skip but in the master: 0
RESULT: PASSED
```
