# PHerc. 1667, letter by letter

These files give the place on the papyrus of {{read_letters.placed_with_ink}} letters from the published reading of PHerc. 1667, a Herculaneum scroll that was scanned and unrolled on a computer. Use them to train or score a letter reader or an ink detector, or to carry the letters onto a new unrolling: each one has its x, y, z in the scan.

Since 26 December 2026, 494 of these letters (519 rows) are also in [HercuLabels](https://github.com/dreamskid/herculabels#letters-letters), a public library of ink labels. On 28 December, [scroll-columns](https://github.com/sohan-bhat/scroll-columns/blob/main/RESULTS.md) by sohan-bhat used them to test a tool that finds the text columns from the ink alone: 1,648 of 1,680 letters fell in the right column.

The reading is the work of nine papyrologists: Federica Nicolardi, Claudio Vergara, Alessia Lavorante, Rossella Villa, Maria Chiara Robustelli, Marzia D'Angelo, Gianluca Del Mastro, Michael McOsker and Kilian Fleischer (in [Angelotti et al. 2026](https://arxiv.org/abs/2606.29085)). The reading and the maps are CC BY-NC 4.0; what we added is MIT ([licence](#licence)).

<img src="figures/column-18-w018.png" width="720" alt="Column 18 of PHerc. 1667 with a box around each letter">

*Column 18 on segment w018 (a segment is one flattened piece of the scroll). Dark is ink, as the official ink model sees it (on the official map itself ink is bright: the figures are inverted). Each box is one row of the data, and the letter above it is what the papyrologists read there. A letter without a box is not in the data. This is the best preserved column. Another good one: [column 20](figures/column-20-w013.png). Two harder ones: [column 11](figures/column-11-w031.png), broken by a hole, and [column 15](figures/column-15-w023.png), where much of the ink is faint.*

| | |
|---|---:|
| Letters the papyrologists read in these columns (certain, uncertain or above the line) | {{read_letters.in_edition}} |
| Of those, placed here on visible ink | {{read_letters.placed_with_ink}} ({{read_letters.percent}}%) |
| Rows in the file, one per letter and segment | {{rows}} |
| Different letters among them; the rest are the same letter seen on a second segment | {{distinct_letters}} |
| Rows by ink: clear / damaged / not visible | {{ink.clear}} / {{ink.damaged}} / {{ink.none}} |
| Rows by edition: certain / uncertain / unread trace / other | {{state.certain}} / {{state.uncertain}} / {{state.trace}} / {{state_other}} |
| Segments / columns / lines | {{segments}} / {{columns}} / {{lines}} |
| Rows without x, y, z | {{without_xyz}} |

**Training and testing on these letters?** 113 of them have a box on two segments. It is the same ink, so keep both rows on the same side of the split: `column`, `line` and `index` together name a letter. Thanks to ChaseHendrick for pointing it out. The [selflabel guide](https://github.com/ChaseHendrick/Scrolls/blob/main/docs/tools/selflabel.md#public-boxes-for-pherc-1667) in that project now has the commands to use these boxes.

All 18 columns of the edition are here. Columns 16 and 18 were set aside before any letter was placed and used once, on 24 December 2026, for the final test below. One small crop of column 18 (lines 7 to 9) had been looked at before.

## How it was made

AI agents (Claude Code) did the work, directed by one person. **No papyrologist has checked the boxes.** A letter-reading model from outside has ([below](#an-outside-letter-reader-agrees)). The rules were written down before any letter was placed. One was added on the way: a line that disagrees between two segments is decided again.

1. The text is the reading by nine papyrologists in Angelotti et al. 2026, columns 5 to 22. It was turned into data twice, separately, and the two copies were compared.
2. The maps are the official ink maps made from the {{voxel_um}} µm scan (model `new_canon_autoresearch_recipe`, version `t2`). Each line of text was found on the map and cut out as a strip.
3. Two agents who knew the text drew a box around each letter, separately. A box was kept if the two centres were closer than a quarter of the distance between letters and the boxes overlapped by at least half (shared area over total area). A third agent decided the rest, and could throw a letter away. It decided {{third_decided_percent}}% of the rows.
4. The centre of each box was looked up on the official surface of its segment, which gives its x, y, z in the scan.

## How wrong it can be

Knowing the text helps an annotator and also fools one: it is easy to see the letter you expect in a few dots of noise, and two agents can agree on the same mistake. So the test that counts is physical. Neighbouring segments overlap. The same letter on two segments is the same ink, so it must have the same x, y, z.

Early on, this check caught **{{misnumbered_lines.lines}} lines with the wrong number** (column {{misnumbered_lines.column}}, segment {{misnumbered_lines.segment}}), {{misnumbered_lines.off_by_mm}} mm off. Both agents had accepted them. After those were fixed, it was run on everything:

| Same letter on two segments | Before repair | This version |
|---|---:|---:|
| Letters compared | {{before_repair.letter_pairs}} | {{two_segments.letter_pairs}} |
| Median distance | {{before_repair.median_mm}} mm | {{two_segments.median_mm}} mm |
| Within 0.5 mm | {{before_repair.within_half_mm}} ({{before_repair.within_half_mm_percent}}%) | {{two_segments.within_half_mm}} ({{two_segments.within_half_mm_percent}}%) |
| Worst letter | {{before_repair.worst_mm}} mm | {{two_segments.worst_mm}} mm |
| Lines that disagree (median above {{two_segments.line_limit_mm}} mm) | {{before_repair.line_pairs_disagree}} of {{before_repair.line_pairs}} | {{two_segments.line_pairs_disagree}} of {{two_segments.line_pairs}} |

For scale, one letter to the next is about {{letter_step_mm}} mm, one line to the next {{line_step_mm}} mm.

- **The repair used this same check**, so the last column is not an independent score. An agent looked at both segments together, decided {{placed_by.both_segments}} rows again (`placed_by` is `both_segments`) and removed some others. Other letters, often harder ones, were added after the repair, so the counts differ.
- **Most lines cannot be tested.** {{line_check_percent.not_tested}}% of the rows are on lines seen on one segment only. Of the tested lines, at least {{before_repair.lines_off_at_least_percent}}% were off somewhere before repair, some by whole letters, and at least {{two_segments.lines_off_at_least_percent}}% are in this version. Expect at least the higher of the two in the lines that cannot be tested.
- **The third agent's letters are a different case.** Within 0.5 mm: {{two_segments.by_placement.two_agree.within_half_mm_percent}}% of the {{two_segments.by_placement.two_agree.letter_pairs}} pairs where the two agents agreed on both boxes, {{two_segments.by_placement.third_decided.within_half_mm_percent}}% of the {{two_segments.by_placement.third_decided.letter_pairs}} pairs where the third agent decided at least one. These are the hard letters, and the agreed ones had already been through the repair. To leave the hard ones out, keep `placed_by` = `two_agree`.
- **What still disagrees is marked** `disagrees` in `line_check`. Letters still off by a whole letter or more: {{two_segments.over_a_letter_step}}. The others are off by part of a letter. Sometimes one box covers only part of a wide letter, and sometimes one of the two boxes is in the wrong place.
- Letters left out because their boxes were not in reading order: {{left_out.letters}}.
- Letters whose box is less than half the usual width or height for that letter: {{small_boxes}}. These often cover one surviving stroke, not the whole letter.

`python check.py` runs these checks again from the files in this folder: boxes inside their map, reading order, x, y, z against boxes, the same letter on two segments, one scan against the other. It needs only Python; with `pyarrow` it also checks the 3D strokes.

### An outside letter reader agrees

On 26 December 2026 we asked a reader that had never seen this scroll. [letterclass-v1](https://github.com/ChaseHendrick/Scrolls/blob/main/docs/tools/letterclass.md) by ChaseHendrick learned from letters cut out of photographs of 144 other papyri, and from no ink map. It got each box, cut from the official map and drawn dark on light like a photograph, and named the letter. The rule was written before the run.

| Ink on the map, version 1.3 | Rows | First guess right | 95% interval | Right letter among its first three | Letters shuffled | Boxes moved half a line down |
|---|---:|---:|---:|---:|---:|---:|
| Clear | 572 | 79.5% | 76.0 to 83.0% | 93.9% | 8.3% | 13.1% |
| Damaged | 1,056 | 29.0% | 26.1 to 32.0% | 50.7% | 6.2% | 9.8% |

On photographs of papyri it had not seen, its author measured 71%.

<img src="figures/reader-column-18.png" width="720" alt="Column 18 with a green box where the outside reader names the same letter and an orange box where it names another">

*Column 18 again. Green: the outside reader names our letter. Orange: it names the small letter below the box.*

**It also reaches the lines that no second segment covers.** For each of the 132 lines with at least six of these letters, what the reader saw was compared with every line of the edition, moved by up to three letters: about 670 possibilities a line. Our line at our place came first in 91 of 132 (69%), and ahead of its own moved versions in 127 (96%).

**It found a mistake.** On segment w032, column 10, line 10, two boxes that we called Ρ and Ο hold Κ and Ρ. Both of our agents had agreed on the wrong letters. Version 1.4 has them right (`placed_by` is `reader_check`). Apart from the labels just around them, nothing else changed. We looked at the 82 letters where the reader was surest of another letter, and at 30 lines where another place fitted what it saw better, for the whole line or for part of it. On clear letters the map had mostly lost a stroke: Α without its bar reads Λ, Ι with a thick head reads Ρ. One box may be too wide, the first letter of column 19, line 9.

This is a model, not a papyrologist. It says that the boxes hold the letters of the edition, not that the edition is right, and it cannot vouch for a damaged letter one by one. `data/reader.csv` has its answer for every letter of version 1.4.

To repeat the test, or to try a reader of your own on the same pictures:

```sh
python tools/read_letters.py maps --maps maps                             # the 14 maps, 26 MB
python tools/read_letters.py crops --maps maps --out crops                # 1,628 pictures, named column-line-index-letter
gh release download letterclass-v1 --repo ChaseHendrick/Scrolls --dir weights   # 750 MB, CC BY 4.0
python tools/read_letters.py read --maps maps --weights weights --out answers
```

The first two need numpy and Pillow, the last also torch and timm.

### What the letters look like

![72 letters drawn at random](figures/random-sample.png)

*36 rows with `clear` ink (blue) and 36 with `damaged` ink (orange), drawn at random by `tools/build.py`. The label gives the letter, then column and line. The clear ones can mostly be recognised alone. Many of the damaged ones cannot: they are a few strokes or dots, and only the text says which letter they belong to. {{ink_percent.clear}}% of the rows are clear and {{ink_percent.damaged}}% are damaged.*

## Does the finer scan read better?

The team publishes two ink maps of these segments: one from the 2.399 µm scan and one from the 1.129 µm scan, which covers the lower part of the scroll. The paper says that the finer one made some illegible parts readable and improved legibility, without a number. The letters can give one: the same letters, the same outside reader, two maps. The rule was written before the 1.129 µm maps were downloaded.

| 487 letters that the edition calls certain, on both maps | 2.399 µm map | 1.129 µm map | Difference (95% interval) |
|---|---:|---:|---:|
| **First guess right** | 262 (53.8%) | 272 (55.9%) | +2.1 points (-2.2 to +6.6) |
| Right letter among its first three | 71.3% | 76.0% | +4.7 (+1.3 to +8.4) |
| Average log-probability of the right letter | -1.99 | -1.81 | +0.18 (+0.02 to +0.35) |
| First guess right, a simple reader trained on the letters of each map | 53.0% | 54.6% | +1.6 (-1.7 to +5.0) |
| Lines recognised among all lines of the edition | 28 of 41 | 30 of 41 | |
| Letters shuffled | 6.8% | 7.0% | |
| Boxes moved half a line down | 9.9% | 12.9% | |

![40 of these letters, drawn at random, on both maps](figures/two-maps-letters.png)

*40 of the 487 letters, drawn at random: above on the 2.399 µm map, below on the 1.129 µm map. Green: the outside reader names the letter. Orange: it names another.*

**No difference is shown.** The first guess was to decide, and its interval includes zero. The finer map is ahead in every comparison, clearly only in two secondary ones: the first three guesses and the average log-probability. If it does help the first guess, the gain is small: at most about 7 points here.

- **Reading both maps together** names 57.9% of the letters, 2.1 points more than the finer map alone (-1.1 to +5.1): not shown either. 49 letters are named only on the coarser map, 59 only on the finer one.
- **What favours the coarser map.** The boxes were drawn on it, and letters that it does not show at all are mostly missing from the data.
- **Two maps, not two scanners.** Voxel size, X-ray energy (78 and 59 keV) and ink model all change together. The team adapted both models to this scroll, and we do not know on which columns.
- With all 772 certain letters whose box is on both maps (up to 2% of it may be missing), whatever the state of its surroundings, the difference is +3.6 points (-0.1 to +7.6).

`data/two_maps.csv` has the reader's answer for every letter on both maps, `data/two_maps_summary.json` every count.

## Can AI agents read these letters without the text?

Two different models (Claude Opus 5.6 and Claude Sonnet 5.6) read strips of this scroll without the text and without knowing the scroll, mixed with strips of blank papyrus. A letter counts when both models gave the same letter in the same place. Rules and limits were written down before each test.

| Right, of the letters the edition calls certain | First test, 71 strips | Final test, columns 16 and 18 | Together | 95% interval |
|---|---:|---:|---:|---:|
| both models at least fairly sure | 192 of 204 (94%) | 83 of 91 (91%) | 275 of 295 (93.2%) | 89.8 to 95.6% |
| both models fully sure | 76 of 78 (97%) | 35 of 36 (97%) | 111 of 114 (97.4%) | 92.5 to 99.1% |

They invented no letter on blank papyrus. In the first test they were as good on strips with the letters shuffled (55 of 59), so they read shapes and do not complete words. The limit set beforehand was 95% with a lower end of 92%. The first test missed it in both rows, for lack of letters in the second one. The final test, a second look announced as the last, clears it for the strict rule only. That rule keeps about one visible letter in six.

This package still holds only letters that papyrologists read. Lines 8 to 10 of column 18 are left out of the final test, because part of them had been seen before.

## Ink labels for training

To learn, an ink detector has to be told where ink is and where it is not. People draw the first by hand. The second is harder: on a faint sheet nobody can swear that a spot is empty. The published text can. Between two lines, between two columns and between two neighbouring letters nothing is written.

![Segment w018 with its labels](figures/labels-w018.png)

`labels/` has one image per segment, on the canvas of the official 1/8 ink map (19.192 µm per pixel). `tools/build_labels.py` makes them from the letters. Values: 0 unknown, 1 ink (the middle of the strokes), 2 to 5 no ink (between lines, between columns, between two clear letters, inside a clear letter), 6 edge of a stroke, to leave out of training.

| PHerc. 1667 | These labels | Official hand labels (set 20260918) |
|---|---:|---:|
| Ink | 28.2 cm² | 7.0 cm² |
| No ink | 131.5 cm² | 22.1 cm² |
| Segments | 14 | 6 |

- **Check against the official labels.** Where both say something (6.2 cm² on six segments), they agree with 99.6% of our "no ink" and 95% of our ink, 98% if 0.1 mm of slack is allowed. The edges have their own value because there the two agree only 68% of the time. Ours is only the ink the map shows inside a letter box. Theirs are whole letters, drawn also where the map shows nothing. One rule was added after the first comparison: around letters with long stems (Κ, Φ, Ρ and others) the space between lines stays unknown.
- **What they show about the official map.** On papyrus where nothing is written, the official 2.4 µm map marks 4.3% of the area as ink: 1.4% on the best preserved segment, more than 10% on five of the damaged ones.
- **Limit.** The ink comes from a model's map. The labels can remove what the map adds, not add what it misses.

### With the official trainer

`tools/label_images.py` writes the labels the way `vesuvius.ink_detection` in ScrollPrize/villa expects them: one folder per segment, an ink image and a supervision mask, on the canvas of the public surface volumes.

```bash
python tools/label_images.py labels_9um                                          # 9.596 µm per pixel; --um 2.399 for full resolution
python -m vesuvius.ink_detection.preprocessing.create_label_zarrs labels_9um     # villa's own converter
```

Checked on w034: the converter reads them and the labelled layer comes back pixel by pixel. The volume to train on is `surface-volumes/2.399um-0.22m-78keV-volume-20251217075048-t2.zarr` of each segment, level 2 for 9.596 µm.

### What training on them gives

A public 9 µm reader ([Argus V3](https://huggingface.co/ruiconte/argus-v3)) was fine-tuned on these labels and, separately, on the official hand labels of the same scroll: same recipe, 2,000 steps, two runs each. The rule was written before any run.

| | Argus V3 as released | + these labels | + official hand labels |
|---|---:|---:|---:|
| **This scroll**, segment w030, papyrus not used in these runs: empty papyrus marked as ink | 8.4% | 4.0%, 3.9% | 4.1%, 3.5% |
| **Other scrolls**, five sheets of PHerc. 841 and PHerc. 1447: mean AUC | 0.843 | 0.834, 0.837 | 0.834, 0.832 |

*First row: at the level that keeps 80% of the ink, judged by this package's own labels of w030, which no run saw. Papyrus of w030 that also shows on a training segment was left out. Argus V3 had already learned from other data of this scroll. Second row: judged by the official map for PHerc. 841 and by human labels for PHerc. 1447.*

- **On this scroll** they are worth as much as labels drawn by hand, and nobody had to draw them.
- **On other scrolls they do not help.** Both sets make the reader worse there. Do not use them to improve a reader in general.

## 3D strokes for volume models

The newest ink detectors look for ink directly in the scan volume, without a flattened surface. The Vesuvius Challenge team's trainer for them, [`stos`](https://github.com/ScrollPrize/villa/tree/main/vesuvius/src/vesuvius/ink_detection/stos), learns from strokes: short lines of points inside the scan, each marked as ink or no ink. `stos/` holds the labels above as such strokes, for two scans of this scroll. The trainer's own loader reads the files unchanged.

![The sheet in cross-section, in both scans](figures/section-w018.png)

*A cut across the sheet of segment w018, ten times taller than it really is. Bright is papyrus, dark is air. The official surface (dashed) wanders off the sheet. The strokes sit on its written face: orange where there is ink, blue where the text says there is none. The same places fit the scan of 2023, made with another X-ray energy and three times coarser.*

| PHerc. 1667 | This package, 2.399 µm scan | This package, 7.91 µm scan | The team's strokes, drawn by hand, 2.399 µm scan |
|---|---:|---:|---:|
| Ink | {{strokes.2_399um.ink_strokes}} strokes, {{strokes.2_399um.ink_metres}} m | {{strokes.7_91um.ink_strokes}} strokes, {{strokes.7_91um.ink_metres}} m | {{strokes.team_strokes.ink_strokes}} strokes, {{strokes.team_strokes.ink_metres}} m |
| No ink | {{strokes.2_399um.no_ink_strokes}} strokes, {{strokes.2_399um.no_ink_metres}} m | {{strokes.7_91um.no_ink_strokes}} strokes, {{strokes.7_91um.no_ink_metres}} m | {{strokes.team_strokes.negative_strokes}} strokes, {{strokes.team_strokes.negative_metres}} m ({{strokes.team_strokes.no_ink_strokes}} of them on the written face, the others in air or on the back) |
| Letters of the reading with ink strokes, of {{strokes.letters_with_ink}} | {{strokes.2_399um.letters_with_ink_strokes}} | {{strokes.7_91um.letters_with_ink_strokes}} | {{strokes.team_strokes.letters_with_ink_strokes}} |

- **What the text adds.** [HercuLabels](https://huggingface.co/datasets/Dreamskid/herculabels) already holds the whole official ink map of these 14 segments as 3D strokes in the 2.399 µm scan: 66,802 with ink and 409,775 without, with the distance to the written face measured at every point and the rows that hand labels confirm or contradict marked. Ours add the name of every letter, and empty spots chosen from the text, also where the map marks ink (4.3% of their area). In plain accuracy the gain is small. Judged by the team's flat hand labels, where there are any: *ink* at our cut of 230 is right on {{strokes.map_alone.our_ink.right_percent}}% of the area, against {{strokes.map_alone.map_ink_from_230.right_percent}}% for the map alone ({{strokes.map_alone.map_ink_from_128.right_percent}}% at its usual cut of 128). *No ink* is wrong on {{strokes.map_alone.our_no_ink.wrong_percent}}% of ours. The map's own blank (50 or less) is wrong on {{strokes.map_alone.map_blank_to_50_at_least_0_15mm_from_its_ink.wrong_percent}}% if it stays 0.15 mm away from its ink, and on {{strokes.map_alone.map_blank_to_50_at_least_1mm_from_its_ink.wrong_percent}}% at 1 mm. These labels cover chosen places only, {{strokes.map_alone.our_no_ink.cm2}} of our 131.5 cm² of "no ink".
- **Each ink stroke knows its letter.** Besides the columns the trainer reads, every row has `segment`, `column`, `line`, `index`, `letter`, `ink` and `where`, as in the table below.
- **Depth.** The official surface is too rough for a 3D label: the team's own ink strokes lie anywhere from 17 voxels above to 11 below it (the middle 90%). So every point was moved to the face of the sheet, which the scan shows as a jump from air to papyrus, and from there 2.2 voxels in, where the team's strokes sit on segment w018. The rule was set on w018 alone and tested once on six other segments, against {{strokes.depth_test.team_ink_points}} points the team drew on the ink. Half of them are within {{strokes.depth_test.median_error_voxels}} voxels (3 µm) and {{strokes.depth_test.within_6_voxels_percent}}% within 6. A fixed depth gives {{strokes.depth_test.constant_depth.within_6_voxels_percent}}%.
- **Against the team's strokes.** The flat labels were made from the letters, without them. Compared as they were in version 1.2, the team's strokes agree with our ink on {{strokes.against_team_strokes.our_ink.agree}} strokes of {{strokes.against_team_strokes.our_ink.team_strokes}} and with our "no ink" on {{strokes.against_team_strokes.our_no_ink.agree}} of {{strokes.against_team_strokes.our_no_ink.team_strokes}}. The nine places where they differ (`data/team_disagrees.json`) are now unknown.
- **Against each other.** Neighbouring segments overlap, and a letter can be placed on one and missing on the other. Up to version 1.2, "no ink" could cover such a letter. It is now unknown there. Where two segments show the same papyrus, {{strokes.overlap.ink_on_no_ink_percent}}% of the ink points still fall on the other segment's "no ink", and {{strokes.overlap.no_ink_on_ink_percent}}% the other way round.
- **The team's 3D model agrees, also on letters it was never taught.** [`scrollprize/stos`](https://huggingface.co/scrollprize/stos) learned from the team's strokes and from areas a program grew around them. Together they touch {{strokes.team_model.letters_touched_by_the_team}} of the {{strokes.letters_with_ink}} letters. On {{strokes.team_model.fine_scan.letters_without_team_strokes.ink_strokes}} random strokes of the others, in the 2.399 µm scan, it tells our ink from our empty papyrus with an AUC of {{strokes.team_model.fine_scan.letters_without_team_strokes.auc}} (1 means that every ink stroke scores above every empty one, 0.5 is chance). On letters it knew: {{strokes.team_model.fine_scan.letters_with_team_strokes.auc}}. Its score is highest at our depth and collapses 12 voxels above or below.
- **In the coarser scan it misses most of that ink.** At 7.91 µm the same model calls {{strokes.team_model.coarse_scan.all_letters.called_ink_percent}}% of our ink strokes ink ({{strokes.team_model.coarse_scan.all_letters.ink_strokes}} strokes, all letters), against {{strokes.team_model.fine_scan.letters_without_team_strokes.called_ink_percent}} to {{strokes.team_model.fine_scan.letters_with_team_strokes.called_ink_percent}}% at 2.399 µm, and the AUC falls to {{strokes.team_model.coarse_scan.all_letters.auc}}.
- **The 7.91 µm scan.** Its voxels are close in size to those of the 8 to 9 µm scans on which the [3D ink prize](https://scrollprize.org/prizes#3d-ink-detection-prize) is judged, but its X-ray energy is lower (53 keV against about 115). PHerc. 1667 is not one of the judged scrolls. Another public set covers part of this scan: [vesuvius-open-3d-ink-9um](https://github.com/Kaymue-commits/vesuvius-open-3d-ink-9um) carries the team's flat hand labels of six segments into it. Ours come from the letters of the reading and cover 14.
- **The same letter in both scans.** Of {{strokes.hundred_letters_791um.letters}} clear letters drawn at random, {{strokes.hundred_letters_791um.within_100um}} lie on the same spot of papyrus within 0.1 mm, just enough to pass the limit set beforehand (90). The other {{strokes.hundred_letters_791um.not_measurable}} could not be compared: nine fall where the published 7.91 µm scan is blank, one at the edge of the surface. That scan holds no data from z 4224 to 4604, 3 mm of the scroll ([villa issue 3146](https://github.com/ScrollPrize/villa/issues/3146)); {{strokes.blank_band_791um.letter_rows}} rows of `letters.csv` have their centre there. We keep only the strokes that stay clear of it and where the step from air to papyrus is visible.
- **Limits.** The ink comes from the official 2.4 µm map and holds what that map shows. In the 2.399 µm scan {{strokes.under_papyrus_threshold.our_ink_percent}}% of our ink points fall on voxels darker than the trainer's papyrus threshold ({{strokes.under_papyrus_threshold.team_ink_percent}}% of the team's), more in the other scan and in "no ink"; the trainer drops them by default.

```bash
python -m vesuvius.ink_detection.stos.train --run runs/letters --manifest stos/manifest_7.91um.json
```

Without `--preload-ram` every crop is read over the network. With it, the parts of the scan around these strokes are kept in memory: they are spread over the whole scroll, so expect tens of gigabytes for the 7.91 µm manifest and far more for the 2.399 µm one.

To train on the team's strokes too, add a second entry to `stos/manifest_2.399um.json`: same volume and scroll, with `labels` pointing to their [`stos_ink_labels.parquet`](https://huggingface.co/buckets/scrollprize/datasets/tree/stos). Their strokes are in the 2.399 µm scan only, so never add them to the 7.91 µm manifest.

### What training a 3D model on them gives

The team's 3D model was fine-tuned on these strokes in the 7.91 µm scan and, separately, on the team's own hand-drawn strokes of this scroll, carried into the same scan. Same recipe for both: 1,000 steps, two runs each, half of every batch made of the team's strokes of five scrolls in their fine scans, shrunk to about 9 µm. The rules were written before any run.

| AUC | As released | + these strokes | + the team's strokes | + neither: fine scans only |
|---|---:|---:|---:|---:|
| **This scroll** at 7.91 µm, columns 16 and 18, kept out of training | {{strokes.training_3d.base.this_scroll}} | {{strokes.training_3d.RL1.this_scroll}}, {{strokes.training_3d.RL2.this_scroll}} | {{strokes.training_3d.RT1.this_scroll}}, {{strokes.training_3d.RT2.this_scroll}} | {{strokes.training_3d.R1.this_scroll}}, {{strokes.training_3d.R2.this_scroll}} |
| **PHerc. 841** at 9.366 µm | {{strokes.training_3d.base.pherc841}} | {{strokes.training_3d.RL1.pherc841}}, {{strokes.training_3d.RL2.pherc841}} | {{strokes.training_3d.RT1.pherc841}}, {{strokes.training_3d.RT2.pherc841}} | {{strokes.training_3d.R1.pherc841}}, {{strokes.training_3d.R2.pherc841}} |
| **PHerc. 1447** at 8.64 µm | {{strokes.training_3d.base.pherc1447}} | {{strokes.training_3d.RL1.pherc1447}}, {{strokes.training_3d.RL2.pherc1447}} | {{strokes.training_3d.RT1.pherc1447}}, {{strokes.training_3d.RT2.pherc1447}} | {{strokes.training_3d.R1.pherc1447}}, {{strokes.training_3d.R2.pherc1447}} |

*First row: judged point by point by the team's hand-drawn strokes, not by ours. The others: judged by the team's labels (PHerc. 841) and by YoussefMoNader's (PHerc. 1447), taking the best score within 4 voxels of the surface, mean over sheets. Points near the edge of a block were left out, so these are not the numbers of the public benchmarks: only the columns compare.*

- **These strokes taught the model about as much as hand-drawn ones, not more.** On this scroll they came out {{strokes.training_3d.ours_minus_team.this_scroll.mean}} higher on average (95% interval {{strokes.training_3d.ours_minus_team.this_scroll.low}} to {{strokes.training_3d.ours_minus_team.this_scroll.high}}), on the two other scrolls {{strokes.training_3d.ours_minus_team.other_scrolls.mean}} ({{strokes.training_3d.ours_minus_team.other_scrolls.low}} to {{strokes.training_3d.ours_minus_team.other_scrolls.high}}). Nobody had to draw them.
- **They help in their own scan, not beyond it.** Without either set the model got worse on this scroll. Against those runs these strokes are worth {{strokes.training_3d.against_neither.ours.this_scroll}} there, the team's {{strokes.training_3d.against_neither.team.this_scroll}}. On the two other scrolls the runs without them did just as well (difference {{strokes.training_3d.against_neither.ours.other_scrolls}} and {{strokes.training_3d.against_neither.team.other_scrolls}}): what the model gained there comes from the half that all runs share.
- **The limits set beforehand were not met.** For this scroll the rule asked for 0.10 more than the released model and 0.02 more than the team's strokes; for the others, 0.015 more than the team's strokes without a loss on either.
- **It is not enough to read by.** The gains over the released model are small. Methods that flatten the sheets inside the crop and then use a flat reader do far better on the same two scrolls: [incrop-3d-ink](https://github.com/Grudgeboy/incrop-3d-ink) reports 0.86 on PHerc. 841 and 0.81 on PHerc. 1447, on its own points.

## Load it

```python
import csv
rows = list(csv.DictReader(open("data/letters.csv", encoding="utf-8")))
good = [r for r in rows if r["state"] == "certain" and r["ink"] == "clear" and r["line_check"] != "disagrees"]
r = good[0]
box = [int(r[k]) for k in ("box_x0", "box_y0", "box_x1", "box_y1")]  # pixels of the full ink map
print(len(good), r["letter"], r["segment"], box, r["x"], r["y"], r["z"])
```

This strict choice keeps {{usable_letters}} rows. To move a letter onto a new unrolling, find the point of the new surface nearest to its `x`, `y`, `z`. If you split the data for training, split by `column` and `line`: {{on_two_segments}} letters appear twice, once per segment.

To go from the map to the surface files (`x.tif`, `y.tif`, `z.tif`) yourself: `tif_pixel = map_pixel * tif_size / map_size`, with map pixels counted from the edge of the map. Version 1.0 subtracted half a cell here, so its `x`, `y`, `z` were 0.11 mm off. With this formula the scan sampled on the surface files gives back the official surface volume (correlation 1.0000 on three patches of w030).

| Field | Meaning |
|---|---|
| `segment` | Official segment id. `letters.json` gives the path of its ink map and of its surface in the public bucket |
| `column`, `line`, `index` | Place in the edition. `index` counts from 0 in the `letters` of `edition_lines.json` |
| `letter` | Greek capital. `·` is a trace of ink that the papyrologists could not read |
| `state` | From the edition: `certain`, `uncertain`, `trace`, `restored` (lost, supplied by the editors), `above_line`, `deleted` (written, but removed by the editors) |
| `ink` | What the agents saw on the map: `clear`, `damaged` (or merged with a neighbour), `none` (place guessed from the letters around it) |
| `line_check` | Same line on another segment: `agrees`, `disagrees`, `not_tested` |
| `box_x0` to `box_y1` | Box in pixels of the full ink map. Divide by 8 for the small `ds8` map |
| `x`, `y`, `z` | Centre of the box, in voxels of scan {{scan}} |
| `placed_by` | `two_agree`, `third_decided`, `both_segments` (decided by looking at two segments together), or `reader_check` (corrected after the outside reader disagreed) |
| `annotator_overlap` | Overlap of the two agents' boxes, shared area over total area: 0 is none, 1 is identical |
| `ink_share` | Share of the box that is ink on the map (bright on the official map, dark in these figures) |
| `other_segment_mm` | Distance to the same letter on another segment |
| `x_791um`, `y_791um`, `z_791um` | The same point in voxels of the older scan, 20231117161658 (7.91 µm) |
| `where` (only in `stos/`) | `stroke`, or what the empty spot lies between: `between_lines`, `between_columns`, `between_letters`, `inside_letter` |

`letters.json` has the same rows grouped by map, with boxes as x, y, width, height, as in COCO. `summary.json`, `labels_summary.json` and `strokes_summary.json` have the numbers of the tables. `tools/build.py` made the letter files, `tools/build_labels.py` the labels and `tools/build_3d.py` the strokes. `python tools/read_letters.py crops --maps MAPS --out CROPS` cuts every letter out of the official maps as a small picture, ready for a letter reader. `data/boxes_38um.json` has the same boxes on the 38.4 µm grid, in the format of ChaseHendrick's `selflabel`. Not included: the input files of `build.py`, and the programs that compared the strokes with the team's work.

## Limits

- To train a letter reader, start from the `clear` rows. A `damaged` row can teach a model to guess from noise.
- The boxes follow the ink map, which a model made. Where the map is wrong, the box is wrong. The map's own pixels inside a box are not new evidence of ink.
- Papyrus without a box is not empty papyrus. Letters are missing where the agents disagreed or could not tell.
- It adds no new text. The reading is the published one, and its authors call it preliminary.
- It is one scroll, so a reader trained only on this will learn its handwriting.

## Credits

- **Reading:** Angelotti et al. 2026, *Complete virtual unwrapping and reading of a rolled Herculaneum papyrus*, [arXiv 2606.29085](https://arxiv.org/abs/2606.29085), CC BY-NC 4.0.
- **Scan, segments, surfaces, ink maps:** [Vesuvius Challenge](https://scrollprize.org/data_browser), CC BY-NC 4.0.
- **Earlier work on the same idea:** [ChaseHendrick/Scrolls](https://github.com/ChaseHendrick/Scrolls) placed {{prior_work.scrolls_boxes}} boxes on this scroll (columns 16 to 19, segments w018 and w023) from the same edition and published a test that reads them. On 25 December 2026 the boxes themselves were not public. The outside reader of the check above, letterclass-v1 (CC BY 4.0), comes from the same project. It was trained on [Hell-Char](https://github.com/ipavlopoulos/diachronic-greek-letterforms) (CC BY 4.0). [lucaswiman/stichos](https://github.com/lucaswiman/stichos) placed {{prior_work.stichos_letters}} letters of PHerc. Paris 4 from its edition, with AI agents.
- **Letter boxes on other scrolls:** [herculaneum-strips](https://huggingface.co/datasets/GreenTomato5/herculaneum-strips) by GreenTomato5, drawn by hand.
- **The team's 3D labels, trainer and model:** [`stos_ink_labels.parquet`](https://huggingface.co/buckets/scrollprize/datasets/tree/stos), [`stos`](https://github.com/ScrollPrize/villa/tree/main/vesuvius/src/vesuvius/ink_detection/stos) and [`scrollprize/stos`](https://huggingface.co/scrollprize/stos), MIT. We used them to set the depth of our strokes and to check them.
- **Other flat ink labels of this scroll:** [herculaneum-ink-labels](https://huggingface.co/datasets/vincentl065/herculaneum-ink-labels) by vincentl065 gathers hand tracings and model maps of many scrolls on one 9.362 µm grid. For PHerc. 1667 it has 15.9 cm² of ink and 88.1 of blank papyrus, without letters. Ours come from the text of the reading and name every letter.
- **Other public 3D ink labels:** [vesuvius-open-3d-ink-9um](https://github.com/Kaymue-commits/vesuvius-open-3d-ink-9um) by Kaymue-commits (five scrolls, this one included), [vesuvius-3d-ink-labels](https://github.com/Jonathan8520/vesuvius-3d-ink-labels) by Jonathan8520 (PHerc. 846A), [herculaneum-ink-labels](https://huggingface.co/datasets/vincentl065/herculaneum-ink-labels) by vincentl065 (PHerc. 846B), and [herculabels](https://github.com/Dreamskid/herculabels) by Dreamskid, which collects published labels, flat and 3D, and 453 letters on other scrolls.
- [Villa issue 1692](https://github.com/ScrollPrize/villa/issues/1692) asked for published column and line coordinates on w018.

## How to cite

The reading and the maps: Angelotti et al. 2026, arXiv 2606.29085, and the Vesuvius Challenge open data. These boxes: "PHerc. 1667, letter by letter", nerln, December 2026.

## Licence

What we made is MIT: the code, the boxes, the positions, the checks and the label rules ([LICENSE](LICENSE)). The reading and the ink maps keep the licence of their authors, CC BY-NC 4.0, so the files that contain them must be used under those terms ([LICENSE-DATA.md](LICENSE-DATA.md)).
