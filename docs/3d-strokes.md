# 3D strokes from the text

Part of [PHerc. 1667, letter by letter](../README.md).

## 3D strokes for volume models

The newest ink detectors look for ink directly in the scan volume, without a flattened surface. The Vesuvius Challenge team's trainer for them, [`stos`](https://github.com/ScrollPrize/villa/tree/main/vesuvius/src/vesuvius/ink_detection/stos), learns from strokes: short lines of points inside the scan, each marked as ink or no ink. `stos/` holds the labels above as such strokes, for two scans of this scroll. The trainer's own loader reads the files unchanged.

![The sheet in cross-section, in both scans](../figures/section-w018.png)

*A cut across the sheet of segment w018, ten times taller than it really is. Bright is papyrus, dark is air. The official surface (dashed) wanders off the sheet. The strokes sit on its written face: orange where there is ink, blue where the text says there is none. The same places fit the scan of 2023, made with another X-ray energy and three times coarser.*

| PHerc. 1667 | This package, 2.399 µm scan | This package, 7.91 µm scan | The team's strokes, drawn by hand, 2.399 µm scan |
|---|---:|---:|---:|
| Ink | 13,830 strokes, 5.27 m | 12,020 strokes, 4.76 m | 1,349 strokes, 0.83 m |
| No ink | 25,614 strokes, 12.06 m | 22,038 strokes, 11.00 m | 2,680 strokes, 1.26 m (1,524 of them on the written face, the others in air or on the back) |
| Letters of the reading with ink strokes, of 1,517 | 1,511 | 1,439 | 419 |

- **What the text adds.** [HercuLabels](https://huggingface.co/datasets/Dreamskid/herculabels) already holds the whole official ink map of these 14 segments as 3D strokes in the 2.399 µm scan: 66,802 with ink and 409,775 without, with the distance to the written face measured at every point and the rows that hand labels confirm or contradict marked. Ours add the name of every letter, and empty spots chosen from the text, also where the map marks ink (4.3% of their area). In plain accuracy the gain is small. Judged by the team's flat hand labels, where there are any: *ink* at our cut of 230 is right on 95.2% of the area, against 94.1% for the map alone (79.7% at its usual cut of 128). *No ink* is wrong on 0.4% of ours. The map's own blank (50 or less) is wrong on 4.7% if it stays 0.15 mm away from its ink, and on 0.8% at 1 mm. These labels cover chosen places only, 2.89 of our 131.5 cm² of "no ink".
- **Each ink stroke knows its letter.** Besides the columns the trainer reads, every row has `segment`, `column`, `line`, `index`, `letter`, `ink` and `where`, as in the table below.
- **Depth.** The official surface is too rough for a 3D label: the team's own ink strokes lie anywhere from 17 voxels above to 11 below it (the middle 90%). So every point was moved to the face of the sheet, which the scan shows as a jump from air to papyrus, and from there 2.2 voxels in, where the team's strokes sit on segment w018. The rule was set on w018 alone and tested once on six other segments, against 241,440 points the team drew on the ink. Half of them are within 1.2 voxels (3 µm) and 96% within 6. A fixed depth gives 58%.
- **Against the team's strokes.** The flat labels were made from the letters, without them. Compared as they were in version 1.2, the team's strokes agree with our ink on 1,152 strokes of 1,157 and with our "no ink" on 398 of 402. The nine places where they differ (`data/team_disagrees.json`) are now unknown.
- **Against each other.** Neighbouring segments overlap, and a letter can be placed on one and missing on the other. Up to version 1.2, "no ink" could cover such a letter. It is now unknown there. Where two segments show the same papyrus, 1.2% of the ink points still fall on the other segment's "no ink", and 1.2% the other way round.
- **The team's 3D model agrees, also on letters it was never taught.** [`scrollprize/stos`](https://huggingface.co/scrollprize/stos) learned from the team's strokes and from areas a program grew around them. Together they touch 457 of the 1,517 letters. On 124 random strokes of the others, in the 2.399 µm scan, it tells our ink from our empty papyrus with an AUC of 0.93 (1 means that every ink stroke scores above every empty one, 0.5 is chance). On letters it knew: 0.96. Its score is highest at our depth and collapses 12 voxels above or below.
- **In the coarser scan it misses most of that ink.** At 7.91 µm the same model calls 16% of our ink strokes ink (154 strokes, all letters), against 84 to 90% at 2.399 µm, and the AUC falls to 0.70.
- **The 7.91 µm scan.** Its voxels are close in size to those of the 8 to 9 µm scans on which the [3D ink prize](https://scrollprize.org/prizes#3d-ink-detection-prize) is judged, but its X-ray energy is lower (53 keV against about 115). PHerc. 1667 is not one of the judged scrolls. Another public set covers part of this scan: [vesuvius-open-3d-ink-9um](https://github.com/Kaymue-commits/vesuvius-open-3d-ink-9um) carries the team's flat hand labels of six segments into it. Ours come from the letters of the reading and cover 14.
- **The same letter in both scans.** Of 100 clear letters drawn at random, 90 lie on the same spot of papyrus within 0.1 mm, just enough to pass the limit set beforehand (90). The other 10 could not be compared: nine fall where the published 7.91 µm scan is blank, one at the edge of the surface. That scan holds no data from z 4224 to 4604, 3 mm of the scroll ([villa issue 3146](https://github.com/ScrollPrize/villa/issues/3146)); 130 rows of `letters.csv` have their centre there. We keep only the strokes that stay clear of it and where the step from air to papyrus is visible.
- **Limits.** The ink comes from the official 2.4 µm map and holds what that map shows. In the 2.399 µm scan 8% of our ink points fall on voxels darker than the trainer's papyrus threshold (1% of the team's), more in the other scan and in "no ink"; the trainer drops them by default.

```bash
python -m vesuvius.ink_detection.stos.train --run runs/letters --manifest stos/manifest_7.91um.json
```

Without `--preload-ram` every crop is read over the network. With it, the parts of the scan around these strokes are kept in memory: they are spread over the whole scroll, so expect tens of gigabytes for the 7.91 µm manifest and far more for the 2.399 µm one.

To train on the team's strokes too, add a second entry to `stos/manifest_2.399um.json`: same volume and scroll, with `labels` pointing to their [`stos_ink_labels.parquet`](https://huggingface.co/buckets/scrollprize/datasets/tree/stos). Their strokes are in the 2.399 µm scan only, so never add them to the 7.91 µm manifest.

### What training a 3D model on them gives

The team's 3D model was fine-tuned on these strokes in the 7.91 µm scan and, separately, on the team's own hand-drawn strokes of this scroll, carried into the same scan. Same recipe for both: 1,000 steps, two runs each, half of every batch made of the team's strokes of five scrolls in their fine scans, shrunk to about 9 µm. The rules were written before any run.

| AUC | As released | + these strokes | + the team's strokes | + neither: fine scans only |
|---|---:|---:|---:|---:|
| **This scroll** at 7.91 µm, columns 16 and 18, kept out of training | 0.760 | 0.788, 0.816 | 0.785, 0.799 | 0.730, 0.705 |
| **PHerc. 841** at 9.366 µm | 0.522 | 0.611, 0.591 | 0.578, 0.583 | 0.561, 0.595 |
| **PHerc. 1447** at 8.64 µm | 0.526 | 0.535, 0.534 | 0.543, 0.539 | 0.545, 0.557 |

*First row: judged point by point by the team's hand-drawn strokes, not by ours. The others: judged by the team's labels (PHerc. 841) and by YoussefMoNader's (PHerc. 1447), taking the best score within 4 voxels of the surface, mean over sheets. Points near the edge of a block were left out, so these are not the numbers of the public benchmarks: only the columns compare.*

- **These strokes taught the model about as much as hand-drawn ones, not more.** On this scroll they came out 0.010 higher on average (95% interval -0.024 to 0.048), on the two other scrolls 0.007 (-0.008 to 0.021). Nobody had to draw them.
- **They help in their own scan, not beyond it.** Without either set the model got worse on this scroll. Against those runs these strokes are worth 0.084 there, the team's 0.075. On the two other scrolls the runs without them did just as well (difference 0.003 and -0.004): what the model gained there comes from the half that all runs share.
- **The limits set beforehand were not met.** For this scroll the rule asked for 0.10 more than the released model and 0.02 more than the team's strokes; for the others, 0.015 more than the team's strokes without a loss on either.
- **It is not enough to read by.** The gains over the released model are small. Methods that flatten the sheets inside the crop and then use a flat reader do far better on the same two scrolls: [incrop-3d-ink](https://github.com/Grudgeboy/incrop-3d-ink) reports 0.86 on PHerc. 841 and 0.81 on PHerc. 1447, on its own points.
