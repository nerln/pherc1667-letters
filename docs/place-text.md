# Putting a published text on an ink map, letter by letter

Part of [PHerc. 1667, letter by letter](../README.md).

`tools/place_text.py` takes the picture of an ink map and the published text. It finds the lines, works out which columns of the text are on the map and where, and puts their letters in place. Nobody tells it where a line, a column or a letter is.

It is not the first program to do this for this scroll. Since October 2026 [`p1667_align.py`](https://github.com/ChaseHendrick/Scrolls/blob/main/scripts/letters/p1667_align.py) by ChaseHendrick places the published lines on the maps of this scroll with no person, to cut out lines for training a letter reader. On 31 December 2026 [scroll-letters](https://github.com/GDSALex/scroll-letters) by GDSALex came out, which does it letter by letter for PHerc. Paris 4, once a person has marked the columns. What is added here: no person marks anything, the program can also answer that the text is not on the map, every letter comes with an estimate of how far off its place may be, and ink labels are written from them.

![Seven lines of a damaged column with the letters that the program put on it](../figures/placed-column-16-w023.png)

*Column 16 on segment w023, lines 2 to 8. It is a damaged column, and an even one, so nothing was learned from it. Dark is ink. Green: read alone, the [outside reader](accuracy.md#an-outside-letter-reader-agrees) gives that letter at least even odds there. Orange: it does not, and the text around it carries the placement. Grey: the map has no papyrus there.*

```sh
python tools/read_letters.py maps --maps maps                            # the official maps, once
python tools/place_text.py maps/*w029* --weights weights --check         # letters.csv, and a picture with the letters on it
python tools/place_text.py maps/*w029* --weights weights --labels        # and ink labels for training
python tools/build_viewer.py --placed place_text_out --maps maps --out page   # a page to check every letter by eye
```

`weights` is the folder of the [outside reader](accuracy.md#an-outside-letter-reader-agrees). On a laptop (Apple M4) one map takes one to three minutes and about 2 GB of memory. It needs numpy, Pillow, torch and timm; `--labels` also needs scipy.

It writes `letters.csv`, one row per letter: `map`, `column`, `line`, `index`, `letter`, `x_mm` and `y_mm` from the top left corner of the map, `spread_mm` (how sure the place is), `box_x0` to `box_y1` in pixels of the map, `ink_share`, `on_map` (0 where the map has no papyrus), `reader` (the probability that the reader alone gives this letter there), and `prefers` and `times` ([another letter that it likes better](#checking-a-reading), and how many times more). `text.json` is the text as the program understood it. `columns.json` lists the columns found on each map. What it wrote for the 28 maps of the table below is in `data/placed_letters.csv`.

## What it is for

- **Training labels that nobody draws.** Once papyrologists have read a column, their text says where there must be ink and where there can be none. What is missing is the place of each letter. In this package agents had found it, one box at a time; elsewhere people draw the strokes by hand. With `--labels` the program goes on to write [ink labels](ink-labels.md) from its own letters: 26.4 cm² of ink and 89.3 cm² of blank papyrus on nine segments. The team drew 7.0 and 22.1 by hand, and the program never uses them. Where both say something (5.9 cm² of the 115.7), the ink is right on 95.2% of the area and the blank on 99.1%. For the December labels of this package, made from the boxes of the agents, it is 95.2% and 99.6%. One rule of the labels was added in December after a first comparison of this kind. `--labels` also skips one step of the December labels: it does not remove "no ink" where a neighbouring segment has a letter. We have not yet trained a detector on the new ones.
- **Examples for a letter reader.** Each placed letter is an example with its name. [A reader that studied them](teach.md) in some columns reads the others better.
- **[Checking a reading](#checking-a-reading)**: which letters of a transcription does the ink speak against?
- **Other maps of this scroll.** A map need not lie on the official canvas. One map was also tried shrunk to a third, turned by 3 degrees and cut short: the letters stayed where they were, 0.1 mm off in the median. It must be upright, not mirrored, with the ink bright (or `--invert`), and `--um` must be right.
- **Other scrolls**, when their text is published: give it with `--text`. [One attempt](#on-a-second-scroll) fell short.

## Checking a reading

Give the program your own reading of a column. It puts your letters on the map and says, for each one, which other letter the reader likes best there and how many times more likely it finds it. The page made from it shows your text next to the papyrus, as [this one](https://nerln.github.io/pherc1667-letters/) does for the published text, and underlines the letters to look at again.

```sh
python tools/read_letters.py maps --maps maps                      # the official maps, once
python tools/read_letters.py maps --maps maps-1129 --scan 1.129    # and those of the finer scan
python tools/place_text.py maps/*w030* maps-1129/*w030* --weights weights --text mine.json --columns 12 --taught data/taught_reader.npz --out mine
python tools/build_viewer.py --placed mine --maps maps maps-1129 --title "My reading" --out mine_page
```

`mine.json` is your reading, one entry for each line of the column. Here are two lines of column 12:

```json
[{"column": 12, "line": 3, "letters": "[κοι]ν̣ότατα δ᾿ ἀνθρώ̣-"},
 {"column": 12, "line": 5, "letters": "[...... τ]έ̣κνα ....."}]
```

- **Letters** as you write them: small or capital, with accents, brackets and dots below. A dot, `.` or `·`, stands for each letter that you cannot read or that is lost in a gap, so leave out full stops. Count the letters: one left out or added is not noticed, and the letters next to it can slip by a place.
- **`line`** is the place of the line in the column. If you cannot read a line, skip its number. **`column`** is any number; give it to `--columns` too, which says that the column is on the map.
- **`--taught`** is the reader [after studying this scroll](teach.md). The one in `data/` has studied columns 6, 9 to 11 and 13 to 21 of the published text, so it is no independent check of those: [teach it again](teach.md#how-it-works) without yours. `weights` is the folder of the [outside reader](accuracy.md#an-outside-letter-reader-agrees).
- **Two maps** of the same piece, one for each scan as here, are judged together. One is enough.

Open `mine_page/index.html`. **Next** goes to the next underlined letter, **Copy them** gives the list; `mine/letters.csv` has the same in the columns `prefers` and `times`, for every letter. The score of the column says how well the whole text fits the map: from 0 up it fits better than chance. A column named with `--columns` is placed even below 0. The score does not notice a few wrong letters.

![A page made from six lines of column 18 with four letters changed on purpose](../figures/my-reading.png)

*Six lines of column 18 in which we changed four letters. Nine are underlined: the four, and five right ones. Chosen here: a Λ that we had written in place of an Υ. The reader had not studied this scroll.*

**How many wrong letters does it find?** We took the published text of the even columns, changed one certain letter in twenty into a similar one (an Ε for a Σ, an Α for a Λ), put it on the maps again and counted, in twenty rounds. The signal and the limits had been chosen on the odd columns.

| | Wrong letters found | Right letters blamed |
|---|---:|---:|
| The reader as it is | 39% (34 to 45) | 7.2% (5.6 to 9.0) |
| **After studying the other columns** | **56% (51 to 60)** | **6.5% (4.7 to 8.5)** |
| The same, where the ink is clear | 64% | 4.1% |
| The same, where it is damaged | 52% | 7.2% |
| A stronger reader, scroll-letters, as it is | 64% (59 to 69) | 7.6% (5.6 to 9.8) |
| **scroll-letters after studying the other columns** | **72% (67 to 77)** | **7.0% (5.0 to 9.2)** |

*From 659 to 670 wrong letters, as some fall where a reader does not place the column, in 440 different places of seven columns, on the maps where the program puts the column in the right place. A letter seen on more than one map is judged on all of them together. The rule, written first, asked for at least half of the wrong letters and at most 10% of the right ones, and the reader that has studied the other columns decided. 95% intervals, whole text lines drawn again.*

- **It says where to look again; it does not proofread.** In a hundred letters with five wrong ones it points at about nine, and three of them are wrong. With one wrong letter in a hundred, one flag in thirteen is a real error. When it is right to blame a letter, it proposes the true one 59% of the time.
- **With a stronger reader it finds more.** [scroll-letters](https://github.com/GDSALex/scroll-letters) came out on 31 December 2026. On the same changed letters it finds 72% after the same lesson, 17 points more (12 to 21) than the first reader, which finds 55% in this run. Its rule, written before we had its weights, asked for 10. Even untaught it finds 9 points more than the first reader after its lesson, and its own lesson adds 8 (4 to 12). `place_text.py` does not use it yet ([what the lesson does to it](teach.md#on-a-stronger-reader)).
- **Most of what the lesson adds is a correction of usual mistakes.** Taught from the same letters, but seeing only its own 24 answers and not the picture, the first reader finds 52% and blames 6.5%. The whole lesson finds 4 points more (-0.4 to +7.9), which is not shown. The stronger reader finds 73% and blames 6.9%, no fewer than with the whole lesson. We worked this out after the tests (`data/planted_errors_controls.json`).
- **Two good columns count for a lot.** Without columns 18 and 20, the best preserved, it finds 51% and blames 9.5%, just inside the rule. An AI agent who had not written the test did it again from scratch and got the same (55.6% and 6.4%); with all the wrong letters on damaged ink it found 47% (43 to 52).
- **It doubts where the papyrologists doubt.** Of the 62 letters that the edition marks as uncertain in these columns it blames 30%, against 6.5% of the certain ones. Their ink is worse, too.
- **On real mistakes it is not shown to work.** We changed the letters, and we chose which ones look alike (changed into any other letter, 58% are found). The papyrologists did revise their own transcription, between June and November 2026: 8 letters became other letters and 34 were withdrawn. Given the June text, the program can judge 19 of these 42, and it blames 3 of them (16%), against 9% of the letters that stayed. They are too few to tell, and most are where the ink is worst.
- **On another scroll, a first look only.** PHerc. 139 has five short published phrases, 57 letters in another hand. With every letter changed in turn into two similar ones, the reader that has studied PHerc. 1667 finds 46% of the 114 wrong letters and blames 11% of the right ones; the reader as it is, 24% and 7%. No rule had been written, and five phrases are few.
- **A letter left out or added it does not notice**, and the letters next to it can slip by a place. We tried to tell from the spacing whether a line has one letter too few or too many: it found 34% and 33% of them, with 12% of the right lines blamed, and we had asked for half with at most 10%. So the program does not do it, and the test is not in the package.
- One changed letter in eleven falls where no map shows it, and is not counted. Counted as missed, the 56% is 51%. Two settings of the lesson had been chosen on columns 13 to 21, even ones included: with other values it finds from 51 to 59%.

`data/planted_errors.csv` has every changed letter, and every right one with how often it was blamed; `tools/plant_errors.py` does the test again from the maps, in half an hour on a laptop, and can be turned to another reader (`RL.ask`): run that way it found 55.2% and blamed 6.4%. Not in the package: the runs with other settings and the second run by an AI agent. `data/revised_letters.csv` has the 42 that the papyrologists revised; `data/planted_errors_139.csv` the phrases of PHerc. 139.

## How well it does

The comparison is with the boxes of `letters.csv`, which agents who knew the text had drawn on the 2.399 µm maps, and no papyrologist has checked. So it says how well two ways of doing the same work agree. While it places letters the program does not see the boxes. Beforehand, [`learn_place_text.py`](../tools/learn_place_text.py) learned from the odd columns alone the width of each letter and the usual misreadings of the reader (from the boxes there), and how often each letter comes (from the text). So the even columns have a row of their own. Other settings, such as the 72 mm from one column to the next, were fixed by us while writing it on the 2.399 µm maps.

| | 2.399 µm maps, used to write it | 1.129 µm maps |
|---|---:|---:|
| Times a column with drawn letters is on the 14 maps | 28 | 28 |
| Times it placed a column | 16 | 17 |
| Of these, in the right place | 16 | 16 |
| Letters that can be compared | 1,350 | 1,022 |
| Median distance from the drawn box | 0.50 mm | 0.69 mm |
| Within 1 mm, within 2 mm | 77%, 90% | 64%, 81% |
| Even columns only: median, within 1 mm | 0.48 mm, 80% | 0.69 mm, 67% |
| For comparison, letters evenly spaced on each line, with the start and the distance that fit the places of the program best: median, within 1 mm | 0.86 mm, 57% | 0.99 mm, 51% |

*In the right place: the median distance of its letters from the drawn boxes is under 2 mm. The one that is not, column 9 on w033, has 2.08 mm, and one of its lines is among [four](accuracy.md#how-wrong-it-can-be) where the drawn boxes themselves look wrong. Some columns are on two segments and count twice. The 1.129 µm maps cover less of the sheet: the first lines of each column are missing there. Of the 1,653 and 1,286 letters it placed, 54 and 161 fall where the map has no papyrus. One letter to the next is 3.7 mm. The drawn boxes themselves are 0.32 mm apart, in the median, when the same letter is on two segments.*

- **The test.** The 1.129 µm maps come from another scan and another ink model. Program and limits were fixed before it placed anything on them: at most one column in the wrong place, at least 500 letters, a median of at most 0.7 mm. It placed a column 12 times, each time in the right place, and 814 letters with a median of 0.68 mm. The table shows the version in this package, which was changed after those maps had been seen. It now knows the usual misreadings of the reader, the letter frequencies come from the odd columns only, and an error of up to 0.3 mm in the places is corrected. With it the program places a column 17 times, one of them in the wrong place, with a median of 0.69 mm.
- **In the controls, it placed nothing where the text is not.** On 58 maps of three other scrolls (PHerc. 139, 9B and 841) it placed none of the 18 columns in 1,044 tries. With texts that are nowhere on the map, the lines spelled backwards and invented Greek with the same letter frequencies, it placed none in 7,182 tries.
- **Faint columns are missed.** Most of those left out are columns 5 to 12. If you tell it which columns are on a map (`--columns`), it places one 17 times out of 28 on the coarser maps, each in the right place.
- **It depends little on the widths it learned.** With the same width for every letter it places a column 15 times on the coarser maps, all in the right place, with a median of 0.62 mm.

### On a second scroll

The paper also publishes five short phrases of PHerc. 139, which has another hand and closer lines, and says on which winding each one is. We gave the program one phrase at a time and all 37 windings, with everything as learned on PHerc. 1667. The limit, set beforehand, was three out of five on the right winding. **It found two**, so this is not shown to work: ΚΑΙΠΑΝΤΑΧΩΡΙΣΠΟΝΩΝ on winding 47 and ΝΟΕΡΟΝ on winding 49. Allowing the other three to break over two lines did not find them either. In the test neither of the two scored high enough for the program to accept it by itself. The last version finds the same two and would accept the first. By chance a phrase lands on the right winding once in 37. With a [reader that has studied PHerc. 1667](teach.md#five-phrases-of-pherc-139) the count is three.

## How it works

1. **Lines.** In upright slices of the map it looks for the slope and the distance of the lines that repeat best, then for a height that changes little from slice to slice. 96% of the drawn letters lie within 1.5 mm of a line it finds.
2. **Reading.** letterclass-v1 looks at a square of 4.6 mm every 0.7 mm along every line. It never sees the text, and it was never trained on an ink map.
3. **Columns.** For each letter of the text at each place, the evidence is how much likelier the answer of the reader is for that letter than for the ones that usually come there. It counts the usual misreadings: a theta is read as omicron in 17% of cases. On letters drawn with the usual frequencies this ratio is 1 on average at any given place, however well or badly the reader reads. That is why a high product over a column seldom comes by chance. How seldom was measured, as above, not proved. The program adds up all ways of spacing the letters, tries every place on the map, and accepts a column when the evidence beats the number of places tried. Then it looks for the columns before and after it 72 mm away, and accepts them if nine tenths of the probability sit on one spot. This second rule, and `--columns`, ask for no score: a column can be placed on evidence below the threshold.
4. **Letters.** Each letter goes to its mean place given the whole line, then onto the ink around it.

## Limits

- One scroll, and one reading, which its authors call preliminary. The distance between columns, 72 mm, is the one of this scroll.
- On damaged lines a letter can be off by one. `spread_mm` says how sure the place is: on the 1.129 µm maps, 86% of the letters under 0.8 mm are within 1 mm of the drawn box, and 33% of those above 1.3 mm.
- It needs the text line by line, as the papyrologists publish it, and lines that run roughly parallel.
- A placed letter is not a letter that can be read. It says where the letter of the edition must be.

## Earlier work

- [vesuvius-hunt-skill](https://github.com/mh0pe/vesuvius-hunt-skill) (mh0pe, 31 December 2026) tests proposed letters and words on the maps of two ink models at five depths, against mirrored and shifted controls. It starts from the place of each letter.
- [scroll-letters](https://github.com/GDSALex/scroll-letters) (GDSALex, 31 December 2026), on PHerc. Paris 4: 1,684 letters of twelve columns of the edition, each with its place on the official maps. A person marked the edges of each column, the height of its lines and which line of the edition is the first. A small network trained only on that scroll learns the letters while it puts them in place, and every third of the columns is placed by a network that has not studied it. Another program of the same author searches a reading in 174 million letters of Greek, and a third is a letter reader with higher figures than the one used here, by its author's count ([more](teach.md#earlier-work)). We found it on 2 January 2027, with this version almost finished. We read its placing program and did not run it. We did run the weights of its letter reader ([what the lesson does to it](teach.md#on-a-stronger-reader)).
- [`p1667_align.py`](https://github.com/ChaseHendrick/Scrolls/blob/main/scripts/letters/p1667_align.py) (ChaseHendrick, 14 October 2026), on the same scroll, on its official 2.4 µm maps. It splits the map at the gutters between columns, reads each column with a line reader, chooses the column of the edition against texts shifted on purpose, and fits straight lines with a constant distance between letters, from which it cuts pictures of whole lines. We found no published count of the columns it accepts, and no error in millimetres. We read the code and did not run it.
- The card of [mh0pe's letter reader](https://huggingface.co/mh0pe/vesuvius-b2-greek-letter-reader-finetuned) has a test on 463 letters of this scroll whose names come from the edition and, says [its table](https://huggingface.co/mh0pe/vesuvius-b2-greek-letter-reader-finetuned/blob/main/calibration.json), "whose places a program set". We found no more about that program.
- [scroll-columns](https://github.com/sohan-bhat/scroll-columns) (sohan-bhat) finds columns and lines from the ink alone, without the text, and tests them on the letters of this package.
- [stichos](https://github.com/lucaswiman/stichos) (lucaswiman) has boxes for 161 letters of PHerc. Paris 4, placed with AI agents.
- Finding wrong letters in a transcription of old Greek is a known task when only the text is used ([Brooks et al. 2024](https://arxiv.org/abs/2410.11071)). Here the ink map is the judge. [blindread](https://github.com/ashestoink/blindread) (ashestoink, 1 January 2027) goes the other way: AI models read a map of this scroll without the text, and of the letters to which it gives a chance of 80% or more 94% are right (343 of 365), by its author's count.
- Lining up a known transcription with the picture of a manuscript is an old technique in handwriting research, for example [Kornfield, Manmatha and Allan 2004](https://maroo.cs.umass.edu/pub/web/getpdf.php?id=463).
- The reader, letterclass-v1, is ChaseHendrick's too.
