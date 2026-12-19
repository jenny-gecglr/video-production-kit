# Deep thumbnail analysis (step A5d)

Runs in the deep mode, after A5. The result enters the skill in a plain form (the 7 art-style clusters of A5c); the detail stays in a report file and is shown only if the user asks. **The user always gets the easy summary list below.**

## Scope and requirement

- Use the thumbnails of the competitor(s) being analyzed. With one competitor, 15-18 thumbnails are enough and the cross-channel steps (common / different) are skipped. With several, use all of them.
- The data pack (A2b) must exist: in each video folder `thumbnail.jpg`, `meta.json` (views, date), `title.txt`, plus `thumbnail_measurements.json`. Nothing is invented.
- Without Gemini (`agy`), say so to the user and mark the step "not measured".

## Order (mandatory): code reads, a small agent lists, a mid agent interprets, the main session checks

1. **Gemini reading, by code:** `python -I -X utf8 scripts/read_thumbnails.py <data folder> <work folder> channel1 channel2 --figure "..."`. 6 thumbnails per batch, at most 2 parallel jobs started 30 s apart, a separate folder and output file per job, `--print-timeout 300s`, 3 attempts on an empty or incomplete answer (missing files are logged: rerun or note them), stop if the first 3 batches fail. Starting many jobs at once gives empty output (an authentication race). 123 thumbnails took about 35 minutes. Merge the JSON files and add channel and rank.
2. **Fields per thumbnail:** art style (with brush, texture, light, painter reference); subject, person (none / silhouette / hand / face / full body), pose, gaze, expression, the niche's recurring figure; objects, symbols, animals; text (exact words, count, position, share of the image, lines, typeface class, case, colors, accent word, outline / shadow / glow); 4 main colors with approximate %, warm / cold, dark / bright, lighting; composition, emotion, readability at small size, extra graphics.
3. **Verification (mandatory):** an independent small Claude model compares **at least 42 deliberately chosen thumbnails, or all of them when there are fewer** (about 6 per channel, including portraits of the recurring figure, oil-painting looks and skull or mask images) with the real images and reports the accuracy per field. First run: text 95%, style 95%, recurring-figure flag 98%, no invented object (but an important element missed in 6 of 42), color 95%, person type 88%. Known Gemini errors: letter mistakes in the text, false "maybe this person" alarms, color percentages not adding up to 100, different labels for the same style.
4. **A small agent lists, with code:** a profile per channel (style distribution, person type, recurring figure count, most frequent objects, colors, text), common (most channels; 5 of 7 in the first run), different, done by only 1-2 channels, a comparison of at most 5 and at least 3, contradictions. With one competitor, only its profile, thumbnail language and measures.
5. **A mid-level agent checks and interprets:** recounts every number by code, opens at least 8 thumbnails itself, groups Gemini's free-text style labels into the **7 clusters** (and writes how), writes the channel styles, the measures (as observations), gaps and questions for the user.
6. **Final check by the main session:** recompute the numbers by code, check the files are valid UTF-8, then give the easy summary list.

## The 7 art-style clusters

Painted digital · flat 2D drawing · classic oil painting · print / engraving / halftone · surreal / cosmic digital · comic / ink · photograph. Give the thumbnail count per cluster. Borderline images can fall in two groups, so counts can move by a few. First run (123 thumbnails): painted digital 32, flat 2D 29, classic oil 23, print / engraving 18, surreal / cosmic 12, comic 8, photograph 1.

## Easy summary list (mandatory form)

1. The 7 clusters with counts; if the relation to views was computed, ordered from best to worst (1.00 = the channel's normal video; plain labels "slightly good / middle / slightly bad"). If the difference is small, say "cannot be told apart".
2. A 5-7 item shared template (band or not, number of words, accent color, portrait, symbol).
3. Gaps: what no competitor does, with a risk note.
4. 3-5 decisions for the user, each with options, one sentence each.

## Relation to views (optional, when the user asks "which style does better")

- Never average raw views. Use **in-channel relative views** (video views / the median of its own channel's sample) together with the in-channel rank, and take the **median** per group. An outlier score is not the main measure.
- Consistency of direction is not significance (a "well supported" label can mislead).
- A small model computes by code; a second model recomputes independently and adds an in-channel permutation test (10,000), Benjamini-Hochberg correction (q < 0.10), leave-one-channel-out, a channel-signature check and an age check (365 days).
- A sample of "15 most viewed + 3 least viewed" is biased by selection: winner vs loser comparisons are not proof.
- First run (123 thumbnails, 47 groups): **no group passed q < 0.10** (smallest q 0.31): no reliable relation between thumbnail style and views in that sample. Slight median tendencies only: classic oil 1.15 and surreal / cosmic 1.12 above, flat 2D 0.88 and comic 0.90 below; not separable from chance. Do not copy the decision from competitors; test it on your own channel with YouTube's thumbnail test.

## Rules

- Never copy a competitor thumbnail; take the mechanism and the measures. Titles and thumbnail texts belong to the user.
- No causal claims. Label findings: `[MEASURED]` code, `[GEMINI]` Gemini description, `[OBSERVATION]` seen by the agent, `[AGENT OPINION]` the agent's own comment, `[UNVERIFIED]`.
- All patterns also go into the single pattern question list.
