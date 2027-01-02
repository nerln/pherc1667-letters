# How many of these letters can be read

Part of [PHerc. 1667, letter by letter](../README.md).

## Does the finer scan read better?

The team publishes two ink maps of these segments: one from the 2.399 µm scan and one from the 1.129 µm scan, which covers the lower part of the scroll. The paper says that the finer one made some illegible parts readable and improved legibility, and the team's [open problems page](https://scrollprize.org/2026_open_problems) shows a line where it gives more words. Neither has a number. The letters can give one: the same letters in the same 4.6 mm square, on two maps.

**Yes, by about 5 letters in every 100.**

| 455 letters that the edition calls certain, on both maps | 2.399 µm map | 1.129 µm map | Difference (95% interval) |
|---|---:|---:|---:|
| GPT-6 Astra, blind | 162 (35.6%) | 179 (39.3%) | +3.7 points (-0.9 to +8.4) |
| Claude Sonnet 5.6, blind | 154 (33.8%) | 184 (40.4%) | +6.6 (+1.8 to +11.4) |
| **Mean of the two, the result that decides** | 34.7% | 39.9% | **+5.2 (+1.1 to +9.4)** |
| letterclass-v1, known before the rule was written | 259 (56.9%) | 288 (63.3%) | +6.4 (+2.1 to +11.0) |

*Each letter was shown twice, once from each map, in two halves of the sheets, so that no session saw both versions: 48 squares a sheet, in random order, with 41 squares of blank papyrus from each map mixed in. Neither judge named a letter on a blank. They named a wrong letter 126 and 136 times (GPT-6 Astra, coarser and finer map) and 66 and 59 times (Claude Sonnet 5.6). The rule was written before the sheets were drawn.*

*What the judges knew: their instructions did not name the scroll or the text, or say that there were two maps. GPT-6 Astra started a new session for every sheet. Claude Sonnet 5.6 ran as two helpers inside our project, one for each half. These helpers also receive the notes of our project, which name the scroll and do not hold its text. They opened nothing but the sheets.*

![40 of these letters, drawn at random, on both maps](../figures/two-maps-letters.png)

*40 of the 455 letters, drawn at random: above on the 2.399 µm map, below on the 1.129 µm map. Green: letterclass-v1 names the letter. Orange: it names another.*

- **What changed since December.** This page said that no difference was shown: +2.1 points (-2.2 to +6.6) on 487 letters. letterclass-v1 had read them inside the drawn boxes, and those were drawn on the coarser map, so they may cut off a stroke that only the finer map shows. With one square for every letter, letterclass-v1 puts the finer map ahead at all five sizes we tried, from 3.4 to 5.0 mm, by 4.1 to 9.2 points. We had seen that before writing the rule, so it does not decide.
- **One judge alone is not enough.** The interval of GPT-6 Astra includes zero.
- **What is compared is two maps.** Voxel size, X-ray energy (78 and 59 keV) and ink model all change together. The team adapted both models to this scroll, and we do not know on which columns.
- **Reading both maps together is not shown to help.** On the 422 of these letters that show ink and fit all five sizes, letterclass-v1 names 66.1% on the finer map and 66.6% when its answers on the two maps are averaged (+0.5, -3.4 to +4.1). 73.5% are named on at least one of the two: they do not fail on the same letters.
- **What still favours the coarser map.** The places were found on it.

`data/two_maps_blind.csv` has the answers of the two judges, `data/two_maps.csv` and `data/two_maps_summary.json` the December test inside the drawn boxes.

## How many letters can be read one by one?

The 2027 Grand Prize asks that at least 70% of the preserved characters of every counted column be legible, "identified on a letter-by-letter basis without papyrological interpolation" ([rules](https://scrollprize.org/prizes)). PHerc. 1667 has a published reading of columns 5 to 22, still preliminary, so here the letters can be counted. Two programs named them one at a time, on the official 2.399 µm map, without the text.

| Named right, of the letters the papyrologists read | [letterclass-v1](https://github.com/ChaseHendrick/Scrolls/blob/main/docs/tools/letterclass.md) | GPT-6 Astra | At least one of the two |
|---|---:|---:|---:|
| **All 1,764** | **747 (42.3%)** | **416 (23.6%)** | **837 (47.4%)** |
| 95% interval | 38.5 to 46.4% | 20.3 to 26.9% | 43.4 to 51.5% |
| Only the 1,580 that the edition calls certain | 45.9% | 25.6% | 51.3% |
| Columns at 70% or more, of 18 | 1 | 0 | 2 |

![Share of the letters of each column named right by the two programs](../figures/legibility-by-column.png)

*Share of the letters of each column that each program names right. The dashed line is 70%.*

- **Taken one program at a time, only column 20 reaches 70%** (letterclass-v1: 73%, 95% interval 65 to 81%). Column 18 is next with 68%. If a letter counts when either program names it, columns 18 and 20 pass. With letterclass-v1, 14 of the 18 columns are at 40% or less.
- **A reader that has studied this scroll does better.** After [studying the other columns](teach.md) letterclass-v1 names 901 (51.1%), and three columns pass 70%, when it is shown where each letter is.
- **These are programs.** Papyrologists judge the prize and may read more. Use these numbers to compare maps, not to say which column would pass.
- **What counts as not read.** The 193 letters with no box, and the 54 whose box shows no ink.
- **How the letters were shown.** letterclass-v1 read each one in the same 4.6 mm square, so the shape of a box drawn by someone who knew the letter gives nothing away. The size was chosen among five on the odd columns; on the even ones it does as well as the drawn boxes (49.8% against 49.4%). Inside the drawn boxes it names 730 of the 1,764 (41.4%), a number we knew first. GPT-6 Astra saw each drawn box with a margin of 12%, so for it the shape of the box may help. It saw them one at a time in random order, mixed with 240 pieces of blank papyrus (not those of `data/blanks.csv`), and could answer "none". It named a letter on 4 of the 240. When it named one on a letter, it was right 54% of the time. Its rule was written before it saw anything.

`data/legibility.csv` has both answers for each of the 1,764 letters, `data/legibility_summary.json` the counts by column.

## Can AI agents read these letters without the text?

This asks something else: how often the models are right when they are sure, not how many letters they can name. Two different models (Claude Opus 5.6 and Claude Sonnet 5.6), again as helpers inside our project, read strips of this scroll without the text, mixed with strips of blank papyrus. Their instructions did not name the scroll. A letter counts when both models gave the same letter in the same place. Rules and limits were written down before each test.

| Right answers, of those both models gave | First test, 71 strips | Final test, columns 16 and 18 | Together | 95% interval |
|---|---:|---:|---:|---:|
| both models at least fairly sure | 192 of 204 (94%) | 83 of 91 (91%) | 275 of 295 (93.2%) | 89.8 to 95.6% |
| both models fully sure | 76 of 78 (97%) | 35 of 36 (97%) | 111 of 114 (97.4%) | 92.5 to 99.1% |

*Counted on the letters that the edition calls certain.*

They invented no letter on blank papyrus. In the first test they were as good on strips with the letters shuffled (55 of 59), so they read shapes and do not complete words. The limit set beforehand was 95% with a lower end of 92%. The first test missed it in both rows: the first on the share of right answers, the second for lack of letters. The final test, a second look announced as the last, was added to the first. Together they clear the limit for the strict rule only. The first rule keeps about one visible letter in three, the strict one about one in six.

This package still holds only letters that papyrologists read. Lines 8 to 10 of column 18 are left out of the final test, because part of them had been seen before.

`data/agents_blind.csv` has the 421 letters on which both models agreed: strip, line, what they read, how sure they were and what the edition has there. `counted` is "no" for those three lines, and for shuffled strips whose real line the same reader had seen. The pictures of the strips are not in this package.

## Letters with no box, and blank papyrus

A set that holds only the letters one can see makes every reader look better than it is. `data/missing_letters.csv` has the 193 letters that the papyrologists read and that could not be drawn here.

- **158 have a predicted box**, worked out from the letters around them on the line and from the lines above and below. To measure the error we hid letters whose place is known and predicted them in the same way. Nine in ten fall within 1.0 to 1.6 mm between two neighbours, depending on how many letters are missing there, within 1.3 mm for the first letter past the end of a line, and within 5.4 mm for the tenth or later. `error_mm` has it for each row.
- **35 have none.** They are on five lines where no letter could be drawn, and there nine predictions in ten would only fall within 5 mm.
- **A predicted box is not a label.** It says where to look. Often the map shows no ink there.

`data/blanks.csv` has 123 squares of 4.6 mm where the text says that nothing is written. They show how often a reader sees letters that are not there. letterclass-v1 cannot answer "none": it gives some letter a probability of 0.5 or more on 34% of them, against 75% of the real letters. All the squares lie between columns, on segments w013, w018 and w023, because between two lines a square of this size does not fit.

![Clear letters, damaged letters, predicted places and blank papyrus](../figures/seen-predicted-blank.png)

*Twelve of each, drawn at random: clear letters, damaged letters, places predicted for letters that could not be drawn (among those that fall on the map), blank papyrus. Every square is 4.6 mm wide. The dark spots on the blank ones are ink that the map shows and the text excludes.*

`python check_v2.py` checks these files against the older ones.

## Score your own ink map

```sh
python tools/score_map.py MAPS --weights weights                         # how many of the 1,764 letters, column by column
python tools/score_map.py MAPS --against OTHER_MAPS --weights weights    # the same letters on two maps
```

`MAPS` is a folder with one image per segment, of any size, covering the same canvas as the official map. `python tools/read_letters.py maps --maps maps` downloads the official 2.399 µm maps, and `python tools/read_letters.py maps --maps maps-1129 --scan 1.129` the finer ones. Keep the two in two folders. `weights` is the folder of the [outside reader](accuracy.md#an-outside-letter-reader-agrees), downloaded there. It needs numpy, Pillow, torch and timm, and writes to `score_map_out`. For each column it writes how many letters are named right, with a 95% interval and the same with the letters shuffled, and then how many columns reach 70%. `--floor` adds what the reader names on papyrus where the letter is not: 5.5% half a line down, 6.5% on the blank squares.
