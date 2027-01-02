# Ink labels from the text

Part of [PHerc. 1667, letter by letter](../README.md).

## Ink labels for training

To learn, an ink detector has to be told where ink is and where it is not. People draw the first by hand. The second is harder: on a faint sheet nobody can swear that a spot is empty. The published text can. Between two lines, between two columns and between two neighbouring letters nothing is written.

In the [pseudo-labelling loop](https://scrollprize.org/2026_open_problems) of the Vesuvius Challenge a person picks the plausible ink traces that a model shows and draws careful labels, then the model is trained again. Where a column has been read, its text can take the place of that person: it says which marks are letters and where nothing is written. The ink model still sees no words, only where there is ink and where there is none.

![Segment w018 with its labels](../figures/labels-w018.png)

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
- **On other scrolls they do not help.** Both sets make the reader worse there, so do not use them to improve an ink model for other scrolls. In another work more scrolls did help: trained on 66 surfaces of six scrolls instead of the 29 of the public set, with the official maps as labels, a 9 µm reader went from 0.512 to 0.689 (mean AP) on four papyri left out of its training. It is the work of mohamedfreeg, by its author's count ([ink9um-training](https://github.com/mohamedfreeg/ink9um-training)).
- **Another use: a judge.** The same work uses these labels to ask whether a mark that a model calls ink falls on a letter or where the text has nothing ([its report](https://github.com/mohamedfreeg/ink9um-training/blob/main/docs/REPORT.md#8-what-did-not-work)).
