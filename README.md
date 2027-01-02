# PHerc. 1667, letter by letter

PHerc. 1667 is a Herculaneum scroll that is still rolled up. It was scanned, unrolled on a computer and read by nine papyrologists. Here every letter of their reading that could be found has its place on the papyrus.

- **Train with it.** 1,517 letters with their box on the ink map and their x, y, z in the scan, [flat ink labels](docs/ink-labels.md) and [3D strokes](docs/3d-strokes.md).
- **Teach a reader with a text.** [A program](docs/place-text.md) puts a text that papyrologists have read on the ink maps, letter by letter, with nobody marking anything. A [letter reader](docs/teach.md) learns from those letters and reads other columns better.
- **Look at it.** [The text next to the papyrus](https://nerln.github.io/pherc1667-letters/): choose a letter and see where it is, on two scans. A papyrologist can make the same page for [a reading of a new column](docs/place-text.md#checking-a-reading), with the letters to look at again underlined.

<a href="https://nerln.github.io/pherc1667-letters/"><img src="figures/viewer.png" width="760" alt="The page: the ink map of column 16 on the left, the published text on the right, and one letter chosen in both"></a>

An ink map is the picture that a computer model makes of the ink on a flattened piece of the scroll, called a segment. A letter reader is a program that names the letter in a small picture. The reading is the work of Federica Nicolardi, Claudio Vergara, Alessia Lavorante, Rossella Villa, Maria Chiara Robustelli, Marzia D'Angelo, Gianluca Del Mastro, Michael McOsker and Kilian Fleischer (in [Angelotti et al. 2026](https://arxiv.org/abs/2606.29085)). The reading and the maps are CC BY-NC 4.0; what we added is MIT ([licence](#licence)).

**No papyrologist has checked the boxes.** If you read papyri, you can do it [on the page](https://nerln.github.io/pherc1667-letters/), a letter at a time, and send your marks. AI agents (Claude Code) did the work, directed by one person. Two agents who knew the text drew a box around each letter, separately, and a third decided where they disagreed. [How it was made, and how wrong it can be](docs/accuracy.md).

## What it has shown

| Question | Answer |
|---|---|
| [Can a program put a text on the map by itself?](docs/place-text.md) | Yes, where the ink is good enough. On maps of a scan that it had never seen it placed a column 12 times, each time in the right place. The version here, changed afterwards, does it 17 times, 16 of them in the right place (12 different columns of 18, some on two segments). Half of the letters are within 0.7 mm of the drawn boxes |
| [Do the columns already read help a program to read others?](docs/teach.md) | In part. A public letter reader studied columns 13 to 21. Shown where each letter of columns 5 to 12 is, it then names 46% of those with visible ink instead of 35% (+11 points, 95% interval 7 to 15). Left to find the letters by itself, it did not pass the test, and a [stronger reader](docs/teach.md#on-a-stronger-reader), shown where each letter is, gains nothing from a lesson so small |
| [Can a network study the text, and then read by itself?](docs/teach.md#teaching-the-whole-network) | On this scroll, better than before. [scroll-letters](https://github.com/GDSALex/scroll-letters), a public reader stronger than the one above, went on learning from the text of columns 13 to 21. With no place given, it then finds and names right 36% of the letters of columns 5 to 12 instead of 26% (+10 points, 95% interval 6 to 14; +6 with as many answers as before). Over every column, each left out of its lesson, 865 letters of 1,764 instead of 671 |
| [Does the lesson of one scroll help on others?](docs/teach.md#on-other-scrolls) | A little. On 1,242 letters of nine other scrolls the reader goes from 73% to 77%, as a mean of the nine (+4.3 points, 95% interval 1 to 9 with the scrolls drawn again too), and eight of them go up. Most of it, 3.1 points, is a correction of the reader's usual mistakes |
| [Is the text of the scroll worth more than letters of others?](docs/teach.md#its-own-text-or-letters-of-other-scrolls) | On this one, yes. 1,343 letters of 17 other scrolls take the reader from 48% to 53% of the boxes with visible ink. The text of the other columns takes it to 58% (+4.5 points, 3 to 6) |
| [Can it help to check a reading?](docs/place-text.md#checking-a-reading) | In part. With one letter in twenty of the published text changed on purpose, it points at 56% of the wrong ones and at 6.5% of the right ones, so two flags in three are false alarms. Before studying the other columns it was 39% and 7%. The stronger reader finds 72% after the lesson and 64% before, with 7% and 8% of the right ones. Most of what the lesson adds here is a correction of the reader's usual mistakes. On real mistakes it is not shown to work |
| [Does a finer scan read better?](docs/reading.md#does-the-finer-scan-read-better) | Yes. Two AI models that did not have the text named about 5 more letters in every 100 on the map of the 1.129 µm scan than on that of the 2.399 µm one (95% interval 1 to 9). X-ray energy and ink model differ too |
| [How many letters can be read one by one?](docs/reading.md#how-many-letters-can-be-read-one-by-one) | A program names 42% of them on the official 2.399 µm map. In one column of 18 it reaches 70%, the share that the 2027 Grand Prize asks for. After studying the other columns, and shown where each letter is, it names 51% and passes 70% in three. Papyrologists judge the prize |
| [Are the letters in the right place?](docs/accuracy.md) | Mostly. The same letter on two segments falls on the same papyrus, 0.32 mm apart in the median. At least 6% of the lines that can be tested are still off somewhere |
| [Can the text replace labels drawn by hand?](docs/ink-labels.md#what-training-on-them-gives) | On this scroll, yes: the labels made from it taught a model about as much as the team's hand-drawn ones, flat and [in 3D](docs/3d-strokes.md#what-training-a-3d-model-on-them-gives). On other scrolls neither set helps |

<img src="figures/found-by-itself.png" width="860" alt="Column 11 twice: the letters that a network finds by itself, as it is and after studying the text of columns 13 to 21">

*Column 11, read by a public network by itself. Left: as it is. Right: after studying the text of columns 13 to 21. Green is the letter that the papyrologists read there, orange another one or none of theirs. It is the column with most boxes among those of the test. More before and after: [six lines letter by letter](docs/teach.md#shown-where-each-letter-is), [another scroll](docs/teach.md#five-phrases-of-pherc-139), [nine others](docs/teach.md#on-other-scrolls).*

**Version 2, January 2027.** New: the program that puts a text on an ink map, the letter reader that learns from it, the page, the check of a reading, the 193 letters that had no box (158 now have a [predicted place and its error](docs/reading.md#letters-with-no-box-and-blank-papyrus)), 123 squares of blank papyrus, and a [program that scores any ink map in letters](docs/reading.md#score-your-own-ink-map). In December this page could not show a difference between the two scans: [what changed](docs/reading.md#does-the-finer-scan-read-better). `letters.csv` has not changed.

## What is in it

<img src="figures/column-18-w018.png" width="720" alt="Column 18 of PHerc. 1667 with a box around each letter">

*Column 18 on segment w018, the best preserved. Dark is ink, as the official ink model sees it (on the official map itself ink is bright: the figures are inverted). Each box is one row of the data, and the letter above it is what the papyrologists read there. A letter without a box is not in the data. Others: [column 20](figures/column-20-w013.png), good; [column 11](figures/column-11-w031.png), broken by a hole; [column 15](figures/column-15-w023.png), faint.*

| | |
|---|---:|
| Letters the papyrologists read in these columns (certain, uncertain or above the line) | 1,765 |
| Of those, placed here on visible ink | 1,517 (86%) |
| Rows in the file, one per letter and segment | 1,807 |
| Different letters among them; the rest are the same letter seen on a second segment | 1,694 |
| Rows by ink: clear / damaged / not visible | 572 / 1,169 / 66 |
| Rows by edition: certain / uncertain / unread trace / other | 1,546 / 136 / 120 / 5 |
| Segments / columns / lines | 14 / 18 / 145 |
| Rows without x, y, z | 0 |

*One of the letters in the first row is a mark above the line that nobody can name (column 12, line 10). Without it they are 1,764, the number used in the counts by letter: 1,517 with a box on visible ink, 54 with a box where no ink shows, 193 without a box.*

| File | What it holds |
|---|---|
| `data/letters.csv`, `letters.json` | Every letter: box on the official ink map, x, y, z in two scans, state in the edition, how clear its ink is |
| `data/missing_letters.csv`, `blanks.csv` | [The 193 letters with no box](docs/reading.md#letters-with-no-box-and-blank-papyrus), and 123 squares where the text says that nothing is written |
| `data/edition_lines.json` | The text, line by line, with the state of every letter |
| `data/doubtful_lines.csv` | [Four lines](docs/accuracy.md#how-wrong-it-can-be) of `letters.csv` where some boxes look off by a letter |
| `data/legibility.csv`, `reader.csv`, `two_maps_blind.csv`, `two_maps.csv`, `agents_blind.csv` | What each judge named, letter by letter |
| `data/placed_letters.csv` | Where [`place_text.py`](docs/place-text.md) put the letters, on 18 of the 28 maps, and how far from the drawn boxes |
| `data/taught_reader.npz`, `taught_reader.csv`, `found_letters.csv`, `other_scrolls.csv`, `other_scrolls_controls.json`, `phrases_139.csv`, `phrases_139_letters.csv` | The [taught reader](docs/teach.md), and its answers in the tests |
| `data/stronger_reader.json`, `tuned_reader.csv` | What the [lesson does to a stronger reader](docs/teach.md#on-a-stronger-reader), scroll-letters, and every letter that its [whole network](docs/teach.md#teaching-the-whole-network) finds by itself before and after studying the text |
| `data/planted_errors.csv`, `planted_errors_controls.json`, `planted_errors_139.csv`, `revised_letters.csv` | The letters changed on purpose, here and on PHerc. 139, and those that the papyrologists revised: [which ones the program noticed](docs/place-text.md#checking-a-reading) |
| `labels/` | [Flat ink labels](docs/ink-labels.md): 28.2 cm² of ink and 131.5 cm² of blank papyrus, against 7.0 and 22.1 drawn by hand |
| `stos/` | [3D strokes](docs/3d-strokes.md) in the 2.399 and the 7.91 µm scan, in the format of the team's trainer |
| `viewer/` | The [page with the text next to the papyrus](https://nerln.github.io/pherc1667-letters/). It also works from a copy of this folder, without a network: open `viewer/index.html`. `tools/build_viewer.py` makes it, and makes the same page for [a text and a map of yours](docs/place-text.md#checking-a-reading) |
| `tools/` | The programs. [`place_text.py`](docs/place-text.md) puts a published text on an ink map. [`teach_reader.py`](docs/teach.md) teaches a letter reader with it, and [`read_map.py`](docs/teach.md#finding-the-letters) reads a map with the taught one. [`other_scrolls.py`](docs/teach.md#on-other-scrolls) tries a lesson on the letters of nine other scrolls. [`plant_errors.py`](docs/place-text.md#checking-a-reading) measures how many wrong letters the check of a reading finds. [`score_map.py`](docs/reading.md#score-your-own-ink-map) says how many of these letters can be read on any ink map |

## Who uses it

Since 26 December 2026, 494 of these letters (519 rows) are also in [HercuLabels](https://github.com/dreamskid/herculabels#letters-letters), a public library of ink labels. On 28 December, [scroll-columns](https://github.com/sohan-bhat/scroll-columns/blob/main/RESULTS.md) by sohan-bhat used them to test a tool that finds the text columns from the ink alone: 1,648 of 1,680 letters fell in the right column. Since 30 December, [ink9um-training](https://github.com/mohamedfreeg/ink9um-training/blob/main/docs/REPORT.md#8-what-did-not-work) by mohamedfreeg uses them as a second judge: they say whether a mark that a model calls ink falls on a letter of the text or where nothing is written. [blindread](https://github.com/ashestoink/blindread) by ashestoink (1 January 2027) uses them to measure how often AI models that read an ink map blind are right. ChaseHendrick's [selflabel guide](https://github.com/ChaseHendrick/Scrolls/blob/main/docs/tools/selflabel.md#public-boxes-for-pherc-1667) has the commands to use the boxes.

## Load it

```python
import csv
rows = list(csv.DictReader(open("data/letters.csv", encoding="utf-8")))
good = [r for r in rows if r["state"] == "certain" and r["ink"] == "clear" and r["line_check"] != "disagrees"]
r = good[0]
box = [int(r[k]) for k in ("box_x0", "box_y0", "box_x1", "box_y1")]  # pixels of the full ink map
print(len(good), r["letter"], r["segment"], box, r["x"], r["y"], r["z"])
```

This strict choice keeps 519 rows. To move a letter onto a new unrolling, find the point of the new surface nearest to its `x`, `y`, `z`.

To go from the map to the surface files (`x.tif`, `y.tif`, `z.tif`) yourself: `tif_pixel = map_pixel * tif_size / map_size`, with map pixels counted from the edge of the map. Version 1.0 subtracted half a cell here, so its `x`, `y`, `z` were 0.11 mm off. With this formula the scan sampled on the surface files gives back the official surface volume (correlation 1.0000 on three patches of w030).

**Training and testing on these letters?** 113 of them have a box on two segments. It is the same ink, so split by `column` and `line` and keep both rows on the same side: `column`, `line` and `index` together name a letter. Thanks to ChaseHendrick for pointing it out.

| Field | Meaning |
|---|---|
| `segment` | Official segment id. `letters.json` gives the path of its ink map and of its surface in the public bucket |
| `column`, `line`, `index` | Place in the edition. `index` counts from 0 in the `letters` of `edition_lines.json` |
| `letter` | Greek capital. `·` is a trace of ink that the papyrologists could not read |
| `state` | From the edition: `certain`, `uncertain`, `trace`, `restored` (lost, supplied by the editors), `above_line`, `deleted` (written, but removed by the editors) |
| `ink` | What the agents saw on the map: `clear`, `damaged` (or merged with a neighbour), `none` (place guessed from the letters around it) |
| `line_check` | Same line on another segment: `agrees`, `disagrees`, `not_tested` |
| `box_x0` to `box_y1` | Box in pixels of the full ink map. Divide by 8 for the small `ds8` map |
| `x`, `y`, `z` | Centre of the box, in voxels of scan 20251217075048 |
| `placed_by` | `two_agree`, `third_decided`, `both_segments` (decided by looking at two segments together), or `reader_check` (corrected after the outside reader disagreed) |
| `annotator_overlap` | Overlap of the two agents' boxes, shared area over total area: 0 is none, 1 is identical |
| `ink_share` | Share of the box that is ink on the map (bright on the official map, dark in these figures) |
| `other_segment_mm` | Distance to the same letter on another segment |
| `x_791um`, `y_791um`, `z_791um` | The same point in voxels of the older scan, 20231117161658 (7.91 µm) |
| `where`, `segments` (only in `legibility.csv`) | `drawn`, `predicted` or `none`, and the segments that show the letter |
| `from`, `nearest_drawn_mm`, `error_mm`, `on_map` (only in `missing_letters.csv`) | What the predicted place comes from, distance to the nearest drawn letter, error that nine in ten stay within, and 1 if the box falls on the map |
| `map_um`, `spread_mm`, `reader`, `drawn_mm` (in `placed_letters.csv`) | Scan of the map (2.399 or 1.129), how sure the place is, probability that the reader alone gives this letter there, distance from the drawn box |
| `plain`, `corrected`, `recalibrated`, `taught`, `other_scrolls`, `left_out` (in `taught_reader.csv`) | Answer of the reader as it is, with the [two corrections](docs/teach.md#shown-where-each-letter-is), after studying columns 13 to 21, after studying [letters of 17 other scrolls](docs/teach.md#its-own-text-or-letters-of-other-scrolls), and after studying all the columns but this one |
| `reader`, `sure`, `drawn`, `drawn_index`, `drawn_mm` (in `found_letters.csv`) | Which reader gave the answer and how sure it was; letter and index of the nearest drawn box, if it is at most 1.85 mm away, and its distance. Without `column`: away from the known lines |
| `where` (only in `stos/`) | `stroke`, or what the empty spot lies between: `between_lines`, `between_columns`, `between_letters`, `inside_letter` |

In `two_maps_blind.csv`, `judge_a` is GPT-6 Astra and `judge_b` Claude Sonnet 5.6. In `legibility.csv`, `judge2` is GPT-6 Astra.

`letters.json` has the same rows grouped by map, with boxes as x, y, width, height, as in COCO. `summary.json`, `labels_summary.json` and `strokes_summary.json` have the numbers of the tables. `tools/build.py` made the letter files, `tools/build_labels.py` the labels and `tools/build_3d.py` the strokes. `python tools/read_letters.py crops --maps MAPS --out CROPS` cuts every letter out of the official maps as a small picture, ready for a letter reader. `data/boxes_38um.json` has the same boxes on the 38.4 µm grid, in the format of ChaseHendrick's `selflabel`. Not included: the input files of `build.py`, and the programs that compared the strokes with the team's work.

## Limits

- To train a letter reader, start from the `clear` rows. A `damaged` row can teach a model to guess from noise.
- The boxes follow the ink map, which a model made. Where the map is wrong, the box is wrong. The map's own pixels inside a box are not new evidence of ink.
- Papyrus without a box is not empty papyrus. Letters are missing where the agents disagreed or could not tell. The ones that the papyrologists read are in `missing_letters.csv`.
- It adds no new text. The reading is the published one, and its authors call it preliminary.
- It is one scroll, so a reader trained only on this will learn its handwriting.

## Credits

- **Reading:** Angelotti et al. 2026, *Complete virtual unwrapping and reading of a rolled Herculaneum papyrus*, [arXiv 2606.29085](https://arxiv.org/abs/2606.29085), CC BY-NC 4.0.
- **Scan, segments, surfaces, ink maps:** [Vesuvius Challenge](https://scrollprize.org/data_browser), CC BY-NC 4.0.
- **Earlier work on the same idea:** [ChaseHendrick/Scrolls](https://github.com/ChaseHendrick/Scrolls) placed 449 boxes on this scroll (columns 16 to 19, segments w018 and w023) from the same edition and published a test that reads them. On 25 December 2026 the boxes themselves were not public. Its [`p1667_align.py`](https://github.com/ChaseHendrick/Scrolls/blob/main/scripts/letters/p1667_align.py) (14 October 2026) is the first program we found that places the published lines of this scroll on its maps with no person. The letter reader that this package uses, letterclass-v1 (CC BY 4.0), comes from the same project. It was trained on [Hell-Char](https://github.com/ipavlopoulos/diachronic-greek-letterforms) (CC BY 4.0). On PHerc. Paris 4, [lucaswiman/stichos](https://github.com/lucaswiman/stichos) placed 161 letters from the edition with AI agents, and [GDSALex/scroll-letters](https://github.com/GDSALex/scroll-letters) (31 December 2026) 1,684 letters with a program. It also trains a [letter reader](docs/teach.md#earlier-work) on them, with higher figures than the one used here, by its author's count.
- **Letter boxes on other scrolls:** [herculaneum-strips](https://huggingface.co/datasets/GreenTomato5/herculaneum-strips) by GreenTomato5, drawn by hand, and [alpha-to-omega-paris4](https://github.com/StewartSethA/alpha-to-omega-paris4) by StewartSethA, drawn or approved by one person on PHerc. Paris 4, PHerc. 172 and three fragments.
- **The team's 3D labels, trainer and model:** [`stos_ink_labels.parquet`](https://huggingface.co/buckets/scrollprize/datasets/tree/stos), [`stos`](https://github.com/ScrollPrize/villa/tree/main/vesuvius/src/vesuvius/ink_detection/stos) and [`scrollprize/stos`](https://huggingface.co/scrollprize/stos), MIT. We used them to set the depth of our strokes and to check them.
- **Other flat ink labels of this scroll:** [herculaneum-ink-labels](https://huggingface.co/datasets/vincentl065/herculaneum-ink-labels) by vincentl065 gathers hand tracings and model maps of many scrolls on one 9.362 µm grid. For PHerc. 1667 it has 15.9 cm² of ink and 88.1 of blank papyrus, without letters. Ours come from the text of the reading and name every letter.
- **Other public 3D ink labels:** [vesuvius-open-3d-ink-9um](https://github.com/Kaymue-commits/vesuvius-open-3d-ink-9um) by Kaymue-commits (five scrolls, this one included), [vesuvius-3d-ink-labels](https://github.com/Jonathan8520/vesuvius-3d-ink-labels) by Jonathan8520 (PHerc. 846A), [herculaneum-ink-labels](https://huggingface.co/datasets/vincentl065/herculaneum-ink-labels) by vincentl065 (PHerc. 846B), and [herculabels](https://github.com/Dreamskid/herculabels) by Dreamskid, which collects published labels, flat and 3D, and letters on other scrolls. The [test on nine other scrolls](docs/teach.md#on-other-scrolls) uses its letters (version 2027.01.01.1, CC BY-NC 4.0), boxed or accepted by the people whom its catalogue names for each zone.
- [Villa issue 1692](https://github.com/ScrollPrize/villa/issues/1692) asked for published column and line coordinates on w018.

## How to cite

The reading and the maps: Angelotti et al. 2026, arXiv 2606.29085, and the Vesuvius Challenge open data. These boxes: "PHerc. 1667, letter by letter", version 2, nerln, January 2027.

## Licence

What we made is MIT: the code, the boxes, the positions, the checks and the label rules ([LICENSE](LICENSE)). The reading and the ink maps keep the licence of their authors, CC BY-NC 4.0, so the files that contain them must be used under those terms ([LICENSE-DATA.md](LICENSE-DATA.md)).
