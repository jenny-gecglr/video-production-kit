# Case study: studying an invented competitor channel

This run uses `examples/demo-channel/`, an invented channel with invented titles and decisions. It shows that the chain works. It does not show that the patterns are true for a real channel. All commands run from the repository root.

## Problem

Studying a competitor channel by hand means copying titles into a sheet, writing the patterns down from memory and typing a master prompt that nobody has checked against those patterns.

## Previous workflow

1. Open each video and copy the title and views.
2. List the title and opening patterns in a note.
3. Write the master prompt by hand.

## Automated workflow

```
python -I -X utf8 scripts/measure_title_duration.py examples/demo-channel
python -I -X utf8 scripts/make_section_form.py examples/demo-channel/pattern_list.md 1 examples/demo-channel/output/section_form.html
python -I -B -X utf8 scripts/check_pattern_coverage.py examples/demo-channel/pattern_list.md examples/demo-channel/decisions.md examples/demo-channel/master.txt
```

The first command measures the titles. The second builds a choice form with one row per pattern. The third checks that every accepted row (Take, Merge, Note) appears in the master as its [PR-<No>] tag and that no Skip row does.

## Human intervention

The creator answers every row of the form with Take, Merge, Note or Skip. The answers are in `examples/demo-channel/decisions.md`. The coverage check does not pass for a row that is unanswered.

## Verified results

Copied from the output of the commands above:

- The first command printed `"title_count": 33` and `"video_meta_count": 18`.
- The second command printed `section 1 rows 10, in the form 10`.
- The third command printed `RESULT: PASSED`.

## Limitations

- The channel, the titles and the decisions are invented.
- The coverage check confirms that each accepted row has its tag in the master. It does not read the text around the tag.

## Template for your own case study

Keep every section to a few lines. Write only what a file, a command or a person's decision can show. Add no percentage or time saving unless a script printed it.

```
# Case study: <what you studied>

## Problem
<The problem, in the words of the person who had it.>

## Previous workflow
<Step 1, step 2, step 3.>

## Automated workflow
<command 1> then <command 2>, run from <folder>.

## Human intervention
<Decision point>: the tool stops until <what the person gives>.

## Verified results
<command> printed <exact output line>.

## Limitations
<What was not checked, and why.>
```
