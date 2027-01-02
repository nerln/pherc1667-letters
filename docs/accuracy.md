# Where the letters are, and how wrong that can be

Part of [PHerc. 1667, letter by letter](../README.md).

## How it was made

AI agents (Claude Code) did the work, directed by one person. **No papyrologist has checked the boxes.** A letter-reading model from outside has ([below](#an-outside-letter-reader-agrees)). The rules were written down before any letter was placed. One was added on the way: a line that disagrees between two segments is decided again.

1. The text is the reading by nine papyrologists in Angelotti et al. 2026, columns 5 to 22. It was turned into data twice, separately, and the two copies were compared.
2. The maps are the official ink maps made from the 2.399 µm scan (model `new_canon_autoresearch_recipe`, version `t2`). Each line of text was found on the map and cut out as a strip.
3. Two agents who knew the text drew a box around each letter, separately. A box was kept if the two centres were closer than a quarter of the distance between letters and the boxes overlapped by at least half (shared area over total area). A third agent decided the rest, and could throw a letter away. It decided 18% of the rows.
4. The centre of each box was looked up on the official surface of its segment, which gives its x, y, z in the scan.

## How wrong it can be

Knowing the text helps an annotator and also fools one: it is easy to see the letter you expect in a few dots of noise, and two agents can agree on the same mistake. So the test that counts is physical. Neighbouring segments overlap. The same letter on two segments is the same ink, so it must have the same x, y, z.

Early on, this check caught **3 lines with the wrong number** (column 6, segment w036), 10 to 12 mm off. Both agents had accepted them. After those were fixed, it was run on everything:

| Same letter on two segments | Before repair | This version |
|---|---:|---:|
| Letters compared | 82 | 110 |
| Median distance | 0.36 mm | 0.32 mm |
| Within 0.5 mm | 49 (60%) | 76 (69%) |
| Worst letter | 11.35 mm | 2.6 mm |
| Lines that disagree (median above 0.8 mm) | 8 of 34 | 5 of 44 |

For scale, one letter to the next is about 3.7 mm, one line to the next 6.6 mm.

- **The repair used this same check**, so the last column is not an independent score. An agent looked at both segments together, decided 19 rows again (`placed_by` is `both_segments`) and removed some others. Other letters, often harder ones, were added after the repair, so the counts differ.
- **Most lines cannot be tested.** 62% of the rows are on lines seen on one segment only. Of the tested lines, at least 12% were off somewhere before repair, some by whole letters, and at least 6% are in this version. Expect at least the higher of the two in the lines that cannot be tested.
- **The third agent's letters are a different case.** Within 0.5 mm: 77% of the 60 pairs where the two agents agreed on both boxes, 56% of the 39 pairs where the third agent decided at least one. These are the hard letters, and the agreed ones had already been through the repair. To leave the hard ones out, keep `placed_by` = `two_agree`.
- **What still disagrees is marked** `disagrees` in `line_check`. Among the letters compared, none is still off by a whole letter or more. The others are off by part of a letter. Sometimes one box covers only part of a wide letter, and sometimes one of the two boxes is in the wrong place.
- Letters left out because their boxes were not in reading order: 0.
- Letters whose box is less than half the usual width or height for that letter: 99. These often cover one surviving stroke, not the whole letter.

**Four lines that look wrong.** For this version the [reader that has studied this scroll](teach.md) compared, line by line, the drawn boxes with the places where `place_text.py` puts the same letters. On five of the lines where three or more letters are over 1.5 mm apart it finds at least 100 times more evidence at the places of the program. GPT-6 Astra then saw these five and five others, each drawn both ways in random order, without knowing which was which: it agreed on four of the five. On these four, some boxes are off by about one letter, 13 letters in all. `data/doubtful_lines.csv` lists them. They are not corrected in this version. The pictures and the answers of this comparison are not in the package.

`python check.py` runs these checks again from the files in this folder: boxes inside their map, reading order, x, y, z against boxes, the same letter on two segments, one scan against the other. It needs only Python; with `pyarrow` it also checks the 3D strokes.

### An outside letter reader agrees

On 26 December 2026 we asked a reader that had never seen this scroll. [letterclass-v1](https://github.com/ChaseHendrick/Scrolls/blob/main/docs/tools/letterclass.md) by ChaseHendrick learned from letters cut out of photographs of 144 other papyri, and from no ink map. It got each box, cut from the official map and drawn dark on light like a photograph, and named the letter. The rule was written before the run.

| Ink on the map, version 1.3 | Rows | First guess right | 95% interval | Right letter among its first three | Letters shuffled | Boxes moved half a line down |
|---|---:|---:|---:|---:|---:|---:|
| Clear | 572 | 79.5% | 76.0 to 83.0% | 93.9% | 8.3% | 13.1% |
| Damaged | 1,056 | 29.0% | 26.1 to 32.0% | 50.7% | 6.2% | 9.8% |

On photographs of papyri it had not seen, its author measured 71%. The table was made on version 1.3. Version 1.4 corrects two boxes, and `check.py` now counts 307 damaged letters right instead of 306.

<img src="../figures/reader-column-18.png" width="720" alt="Column 18 with a green box where the outside reader names the same letter and an orange box where it names another">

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

![72 letters drawn at random](../figures/random-sample.png)

*36 rows with `clear` ink (blue) and 36 with `damaged` ink (orange), drawn at random by `tools/build.py`. The label gives the letter, then column and line. The clear ones can mostly be recognised alone. Many of the damaged ones cannot: they are a few strokes or dots, and only the text says which letter they belong to. 32% of the rows are clear and 65% are damaged.*
