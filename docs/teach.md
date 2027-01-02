# Teaching the reader one scroll

Part of [PHerc. 1667, letter by letter](../README.md).

Papyrologists read some columns of a scroll before others. How much do the columns already read help a program to read others? Columns 5 to 22 of this scroll have a published reading, so it could be checked: columns 13 to 21 were the lesson, columns 5 to 12 the test. No new text was read.

**They help, in part.** [`place_text.py`](place-text.md) had put the published text on the ink maps. Every letter it placed is an example with its name, and nobody drew it. A [public letter reader](accuracy.md#an-outside-letter-reader-agrees), letterclass-v1, which knows letters from photographs, studied 974 such examples. Later a stronger reader, scroll-letters, studied them too. These are the main tests, each with a rule written first.

| Test | The rule asked for | Result |
|---|---|---|
| [Name the letters of columns 5 to 12, shown where each one is](#shown-where-each-letter-is) | 4 points more, interval above zero | **+11.1 points (+7.0 to +15.0)** |
| [Find the letters with no place given, after teaching the whole network of a stronger reader](#teaching-the-whole-network) | 4 points more of the letters read, interval above zero, no fewer right answers, more than with its own names | **+9.9 points (+6.4 to +13.6)** |
| [Find letters along the lines of columns 5 to 12](#finding-the-letters) | 70% of the answers right | 63% (76 of 120): **not reached** |
| [The stronger reader, one layer taught, shown where each letter is](#on-a-stronger-reader) | 4 points more, interval above zero | +0.2 points (-3.5 to +4.0): **not passed** |
| [The same, left to find the letters](#on-a-stronger-reader) | more letters, and no smaller share of right answers | from 43.5% to 38.5% of the answers right: **not passed** |
| [Name letters of nine other scrolls](#on-other-scrolls) | 3 points more on average, interval above zero, two scrolls in three up | **+4.3 points (+2.1 to +6.6)**, eight of nine up |
| [Teach more than letters of other scrolls do](#its-own-text-or-letters-of-other-scrolls) | 3 points more, interval above zero | **+4.5 points (+2.7 to +6.3)** |
| [Find phrases of another scroll](#five-phrases-of-pherc-139) | 3 of 5 on the right winding | **3 of 5**, at the third count |

## Shown where each letter is

| Letters with visible ink in columns 5 to 12 | 2.399 µm map | 1.129 µm map |
|---|---:|---:|
| The reader as it is | 141 of 406 (34.7%) | 128 of 406 (31.5%) |
| The same, corrected for its usual mistakes and for how common each letter is | 153 (37.7%) | 133 (32.8%) |
| A stronger correction, learned from its 24 answers alone | 159 (39.2%) | 149 (36.7%) |
| **After studying columns 13 to 21** | **186 (45.8%)** | **162 (39.9%)** |
| Gain over the reader as it is (95% interval) | **+11.1 points (+7.0 to +15.0)** | +8.4 (+5.2 to +11.5) |

*Named right at the first guess, in a square of 4.6 mm centred on the box of the letter. A letter on two segments counts twice: 380 different letters on 51 text lines. 102 of the 406 are clear, 304 damaged. The 1.129 µm map does not cover the whole sheet: for 65 of the 406 it shows nothing, and they count against it. Intervals: whole text lines drawn again 5,000 times.*

![Six lines of the scroll. Under each letter: what the papyrologists read, what the reader answered before the lesson, and what it answers after it](../figures/before-after.png)

*The two lines with most letters in each of columns 10, 11 and 12, chosen without looking at the answers: 29 of 83 letters right before, 41 after.*

The gain over the corrected reader had to be above zero too: it is +8.1 points (+4.1 to +12.0). Over the stronger correction, added after a review, it is +6.7 (+3.7 to +9.4), and +3.2 (0.0 to +6.6) on the 1.129 µm map.

- **The gain is in Α, Ε, Ι and Τ.** They go from 41 to 87 of 178. The reader as it is says them too rarely. The other twenty letters together stay where they were: 100 right before and 99 after, of 228. The reader now names them less often, 234 times instead of 333, so it is wrong less often: it says Ο 52 times and is right 23 times, against 90 and 27. Some it still misses: none of the 8 Θ, 2 of the 13 Η, and 3 of the 18 Ρ, where it had 7. We grouped the letters after seeing the result.
- **It is more than a correction of its usual mistakes.** That is the third row of the table: the same letters, but only its own 24 answers to learn from. The pictures add 6.7 points to it (3.7 to 9.4). In the other uses below they add less, or nothing that we can show.
- **It is the text that teaches.** The same examples with the names that the reader itself gives them bring 144 right (148 with the surest 60% of them), and with the names shuffled about 40. Measured afterwards.
- **Its sure answers are more often right.** Where it gives a letter at least 80%, it is right 94 times out of 110. The reader as it is: 85 out of 161.
- **What it is worth in use.** When the reader [checks a transcription](place-text.md#checking-a-reading), the lesson takes the wrong letters that it finds from 39% to 56%, with as many right ones blamed. Most of that, up to 52%, comes from correcting its usual mistakes.
- **How much text is needed.** With two columns (about 215 placed letters) it improved in all of 20 random pairs, by 5.9 points on average. With one column it can get worse. Measured afterwards, without a rule.
- **Both official maps.** With its answers on the two maps averaged it names 211 of the 406 (52.0%), and the reader as it is 165. Measured afterwards too. [Another test](reading.md#does-the-finer-scan-read-better), on other letters and against the finer map alone, did not show a gain from reading both.

## Finding the letters

`read_map.py` goes along the lines of a map and writes down a letter where it is sure enough. The text also says where there is no letter: between one and the next, and between two columns. That is taught as a 25th answer.

| The 120 surest answers in columns 5 to 12, 2.399 µm map | Right |
|---|---:|
| The reader as it is | 46 (38%) |
| After studying the letters | 73 (61%) |
| After studying also the places without a letter | 76 (63%, 95% interval 54 to 72%) |

![Column 11 with the letters that the taught reader found by itself](../figures/found-column-11-w031.png)

*Column 11 on segment w031, broken by a hole. Dark is ink. The reader had studied columns 13 to 21 and nobody told it where a letter is. Green: the letter of the edition (21 of 32). Orange: another one, written small below, or no drawn box there (–).*

The rule asked for 70% right, with the limit of sureness (0.585) chosen on columns 13 to 21 as the point where 80% are right. **It was not reached.** Above that limit there are 120 answers, and 76 are right: 73 different letters of the 459 that the papyrologists read in these columns. On the 1.129 µm map it is 71 of 118 (60%). Right means that the nearest drawn box, at most 1.85 mm away, holds the same letter. The outcome is fragile: the rule left open how far "between two columns" goes, and other ways of taking it give up to 72%. We keep the strictest.

- **Where there is no letter it seldom sees one:** on 2 of the 123 blank squares, and on 2 of 406 squares half a line below a letter. The reader as it is: on 31 and 110.
- **Only the lines we know are counted**, and we know them from the drawn boxes. Away from them the program gives 47 more answers on the same maps, which we cannot check. If all of those were wrong, 46% would be right.
- **This test is less clean than the first.** We had already looked at what the reader of the first test finds along these lines.

## On other scrolls

Does the lesson of one scroll help where the hand is another? [HercuLabels](https://github.com/dreamskid/herculabels) collects letters that people have boxed, or accepted one by one, on the ink maps of 17 other scrolls. Several ink models made those maps, most of them from 8 and 9 µm scans. The lesson was the one in `data/taught_reader.npz`: the text of PHerc. 1667 and nothing else. We took the letters marked as sure, with one candidate, on the nine scrolls with at least 30 of them in at least 5 groups of text lines. PHerc. 1218, with 14 letters, had been left out beforehand. The rule was written before we had a single letter.

![Share of the letters of nine scrolls named right, before and after the lesson of PHerc. 1667](../figures/other-scrolls.png)

| Scroll | Sure letters | The reader as it is | After the text of PHerc. 1667 | After letters of the other scrolls |
|---|---:|---:|---:|---:|
| PHerc. 172 | 409 | 80.2% | 81.9% | 87.8% |
| PHerc. 841 | 341 | 73.9% | 78.9% | 84.8% |
| PHerc. 343 | 176 | 72.7% | 78.4% | 88.1% |
| PHerc. 846B | 76 | 71.1% | 77.6% | 86.8% |
| PHerc. 257 | 67 | 62.7% | 73.1% | 80.6% |
| PHerc. 814 | 65 | 49.2% | 52.3% | 52.3% |
| PHerc. 139 | 39 | 76.9% | 79.5% | 82.1% |
| PHerc. 125 | 38 | 84.2% | 81.6% | 84.2% |
| PHerc. 842 | 31 | 83.9% | 90.3% | 96.8% |
| **Mean of the nine scrolls** | 1,242 | **72.8%** | **77.1%** | 82.6% |

*Named right at the first guess, shown where each letter is, in a square of 4.6 mm.*

```sh
python tools/other_scrolls.py --weights weights
```

This downloads the 1,242 letters (about 50 MB), reads them in a few minutes and prints the table without its last column, with the gain and its intervals. It needs numpy, Pillow, torch and timm, and in `weights` the [public letter reader](accuracy.md#an-outside-letter-reader-agrees) (750 MB). `--letters FOLDER` uses a copy of the letters that you already have.

**It helps: +4.3 points on average (+2.1 to +6.6), and eight scrolls of nine go up.** PHerc. 125 goes down, from 32 letters right to 31 of 38. The interval draws the text lines again. With the scrolls drawn again too it is +0.7 to +8.7.

- **Most of it is a correction of the reader's usual mistakes.** With the same letters and names, but looking only at its own 24 answers and not at the picture, the reader learns how common each letter is and which ones it mixes up, and already gains 3.1 points. What the picture adds is +1.2 (-1.1 to +3.6, counting scrolls), which is not shown. The gain is in Α, Ε, Ι and Τ, as on PHerc. 1667: 336 right instead of 283. On the other twenty letters there is none, 638 instead of 641.
- **It is not chance.** With the names of the lesson shuffled among its letters the reader loses from 53 to 62 points. With the names that it gives by itself it gains 1.4. With the lines of the lesson drawn again, five times, it gains from 2.6 to 4.3. Leaving out any one of the nine scrolls, the mean stays between 3.5 and 5.2. These controls came after the test (`data/other_scrolls_controls.json`).

These are the letters that somebody could see, so every figure is higher than on a whole column and cannot be set beside those above. A person had boxed 530 of them, and on the four scrolls with at least ten of those the mean gain is +5.0 (+1.8 to +8.3). Nearly all the others were proposed by AI models and then accepted by eye: +2.9 (-0.2 to +6.3), the mean of five scrolls. No papyrologist has checked them.

The last column is a lesson from HercuLabels itself: for each scroll, the sure letters of all the others, PHerc. 1667 included. It was only to be reported, and it does more: +9.8 points (+7.3 to +12.4), 5 of them beyond a correction of its usual mistakes learned from the same letters (`letters_of_others_mistakes_only` in the file). On the other eight scrolls, which have too few letters for the table (101 in all), the reader goes from 62 right to 68, and with the text of PHerc. 1667 to 67. [mh0pe](https://huggingface.co/mh0pe/vesuvius-b2-greek-letter-reader-finetuned) had already shown that with another reader and higher figures. `data/other_scrolls.csv` has every answer, right or wrong, under the name the letter has in HercuLabels. This second lesson is not in the package.

## Its own text, or letters of other scrolls?

There are now thousands of letters of other scrolls to learn from. Is the text of the scroll itself still worth the trouble? Same reader, same settings, the same 1,627 boxes of PHerc. 1667 with visible ink (1,517 different letters), and again a rule written first.

| What the reader has studied | Boxes named right, of 1,627 |
|---|---:|
| Nothing from scrolls | 781 (48.0%) |
| 1,343 sure letters of 17 other scrolls | 865 (53.2%) |
| **The text of the other columns of this scroll** | **938 (57.7%)** |

**On PHerc. 1667 it is: +4.5 points (+2.7 to +6.3) over the letters of 17 other scrolls.** On the other scrolls, where the text of PHerc. 1667 is someone else's, the letters of many scrolls teach more, as the table above shows. Their own text was not tried. So try the text of your own scroll where some of it has been read, and letters of many scrolls where nothing has. Both together we have not tried.

- **It is not because there are more of them.** The text gives about 1,000 in each lesson. An AI agent who had not written the test did it again with its own program and got the same counts. In its version, with one square per letter, 600 letters of the text are still worth more (920 to 942 right) than all 1,343 of the others (861).
- **It is in the pictures, not in the usual mistakes.** Correcting only those, the two lessons are worth the same: 845 right with the text and 840 with the letters of the others.
- **Where it is not shown:** on the clear letters alone (+1.9 points, 0.0 to +3.9) and in columns 5 to 12 alone (+2.5, -1.7 to +6.7).
- **The maps help the text.** It gives letters on the very maps to be read, while the others come mostly from coarser scans. Two settings of the lesson and the size of the square were also chosen on this scroll. And it is one scroll.

## Five phrases of PHerc. 139

The paper publishes five short phrases of PHerc. 139 and the winding each is on. As in the [test of the placing program](place-text.md#on-a-second-scroll), each phrase was looked for along the lines of all 37 windings.

| Phrase | Its winding | Place of that winding among the 37: reader as it is | after studying PHerc. 1667 |
|---|---:|---:|---:|
| ΚΑΙΠΑΝΤΑΧΩΡΙΣΠΟΝΩΝ | 47 | 1 | 1 |
| ΝΟΕΡΟΝ | 49 | 1 | 1 |
| ΚΑΙΤΟΚΑΤΑΦΥΣΙΝ | 34 | 20 | **1** |
| ΧΩΡΙΣΠΡΟΝΟΙΑΣ | 49 | 3 | 5 |
| ΑΟΡΑΤΑ | 25 | 10 | 27 |

**Three of five, what the rule asked for.** `place_text.py` gives each placement a score, where one point more means ten times more evidence, and accepts it from 0 up. The score of the first phrase goes from 0.1 to 3.7. Of the two phrases it misses, one goes from place 3 to place 5 and the other from 10 to 27. By chance a phrase lands on the right winding once in 37. Five phrases are few, and these had been counted twice before, with two of five each time. As a control, on 58 maps of three other scrolls the taught reader placed none of the columns of PHerc. 1667 in 1,044 tries.

Letter by letter, with the taught reader putting each phrase in its place, it names 33 of the 57 letters instead of 24. With the places that the untaught reader gives, it is 27 instead of 24. Measured afterwards, on few letters.

![The five phrases on the ink maps of PHerc. 139. Under each letter: what the papyrologists read, what the reader answered before studying PHerc. 1667, and after](../figures/before-after-139.png)

*Each phrase on its winding. The last two are the phrases that the reader did not find by itself, so their place along the winding may be wrong.*

## On every column

Each column read by a reader that has studied the placed letters of all the others, shown where each letter is:

![Share of the letters of each column named right, before and after studying the other columns](../figures/taught-by-column.png)

*Share of all the letters that the papyrologists read in each column, those without visible ink included.*

**901 of the 1,764 letters (51.1%) instead of 747 (42.3%).** Columns 17, 18 and 20 pass 70%, instead of column 20 alone. This does not say that they would pass the [Grand Prize](https://scrollprize.org/prizes), which asks for that share: the reader was shown where each letter is, it had studied the text of the other columns, and papyrologists judge the prize.

## On a stronger reader

[scroll-letters](https://github.com/GDSALex/scroll-letters), by GDSALex, came out on 31 December 2026. It learned from PHerc. Paris 4 and from photographs of the Iliad, and it reads PHerc. 1667 without having seen it. We rewrote its reading code and ran its weights on the official 2.399 µm maps, which are not the ones its author used. Left to search the maps by itself, it gives the right letter, in the box of that letter, for 308 of the 466 sure letters of columns 17 to 19 (66.1%) and for 239 of 589 in columns 11, 13, 15, 16 and 20 (40.6%). Its author, who lines up what it reads with the text, counts 70% and 49%, with 32% and 30% by chance. We did not repeat that count.

Then it got the lesson of the first test, columns 13 to 21, as one layer on top of the network. The rules were written before we had the weights.

| Columns 5 to 12 | As it is | After the lesson |
|---|---:|---:|
| Shown where each letter is: right, of 406 with visible ink | 198 (48.8%) | 199 (49.0%) |
| Left to find them: right, of the 459 that the papyrologists read | 118 (25.7%) | 147 (32.0%) |
| Left to find them: right, of the answers it gives | 118 of 271 (43.5%) | 147 of 382 (38.5%) |

- **Shown where the letters are, the lesson adds nothing that we can measure: not passed.** The gain is 0.2 points (-3.5 to +4.0), and the rule asked for 4. As it is, it names 198 of them and letterclass-v1 after the lesson 186, a difference that is not shown either (+3.0 points, -1.7 to +7.3).
- **Left alone it finds more letters and is wrong more often: not passed.** The rule asked that the share of right answers should not fall. A correction that sees only the reader's own 25 answers, and not the picture, gives almost the same gain: 141 right instead of 147.
- **In the check of a reading a lesson does help it**, here one from all the other columns. It points at 72% of the wrong letters instead of 64% (+8 points, 4 to 12, an interval worked out after the result), with as many right ones blamed ([the test](place-text.md#checking-a-reading)). A correction that sees only its own 25 answers does as well, 73%: here the text teaches it which letters it mixes up, not their shapes.

Each column read after a lesson from all the others, which had no rule and which we do not count as a gain: shown where the letters are, 968 of 1,764 (54.9%) instead of 912 (51.7%). Left to itself, 811 (46.0%) instead of 670 (38.0%), with 56% of its answers right instead of 58%. `data/stronger_reader.json` has the counts. The programs of these tests are not in the package yet, and the weights are on [its author's page](https://github.com/GDSALex/scroll-letters), CC BY-NC 4.0.

## Teaching the whole network

That lesson changes one layer on top of a network that stays as it is. Here the whole network of scroll-letters goes on learning, from the letters that `place_text.py` had put on the maps of columns 13 to 21. Then it searches columns 5 to 12 by itself: nobody tells it where a letter is.

![Column 11 read by scroll-letters by itself, as it is and after studying the text of columns 13 to 21](../figures/found-by-itself.png)

*Column 11, the one with most boxes among the columns of the test. Each point is a letter that the network found. Green: the one that the papyrologists read there. Orange: another one, or no letter of theirs.*

| What the network has studied | Right, of the 459 letters that the papyrologists read | Right, of the answers it gives |
|---|---:|---:|
| Nothing of this scroll | 119 (25.9%) | 119 of 272 (43.8%) |
| **The text of columns 13 to 21**, first run | **162 (35.3%)** | 162 of 333 (48.6%) |
| **The same**, second run | **167 (36.4%)** | 167 of 333 (50.2%) |
| The same letters, with the names that it gives them by itself | 124 (27.0%) | 124 of 324 (38.3%) |
| The same letters, with their names shuffled | 32 (7.0%) | 32 of 231 (13.9%) |

**It finds more letters, and a larger share of its answers is right: passed.** +9.9 points (+6.4 to +13.6), where the rule asked for 4, and +8.8 (+6.0 to +11.8) over the same exercise with its own names. The intervals draw the text lines again, not the training, which was done twice. Shown where the letters are, it names 229 and 228 of the 406 with visible ink instead of 194. (The network as it is was read again for this test, by another program on another computer, so its counts differ by a few letters from those above.) Two AI agents who had not written the test checked it: one counted everything again with its own program and got the same numbers, the other made the 3,600 training squares again and found that none teaches a letter of columns 5 to 12. What they asked us to say:

- **Part of the gain is that it answers more.** Keeping only the 272 answers of which each network is surest, the gain is 6 points (3 to 9). On the 100 surest it is not shown.
- **We count the answers on the known text lines.** Away from them it answers twice as often, 68 times instead of 34, and nobody can judge those. Counted all as wrong, the share of right answers goes from 39% to 41%.
- **Not every letter and not every column.** The gain is in the common letters and in the others taken together, but Γ, Θ, Λ, Ξ, Χ, Ψ and Ω stay almost at zero. Column 7 gains nothing. Most of it is in columns 10, 11 and 12.
- **Over the lesson on the last layer alone** it finds 3.8 points more (0.2 to 7.6).
- **The columns of the test were not new to us.** Other readers had been tried on them, and a quarter of the letters that set the placing program come from columns 5, 7, 9 and 11. On the even columns the gain is the same. The size of the writing was fitted on eight maps, some of these included, without the text and for every network alike. The author of scroll-letters also [says](https://github.com/GDSALex/scroll-letters) that two of its settings were decided while looking at this scroll; that holds for the network before the lesson too.

**Every column, read by a network that has studied others.** Three more runs, each leaving out a third of the columns: 865 of the 1,764 letters (49.0%) instead of 671 (38.0%), +11.0 points (+9.0 to +12.9), and 66% of the answers are right instead of 58%. Two columns pass 70% by themselves, 18 and 19, instead of 18 alone. This was to be reported, without a rule.

How it was done, and what is missing:

- **The recipe.** 1,200 steps, between three and four minutes on a graphics card with 8 GB. Three squares in four come from the two official maps of this scroll, turned and stretched a little. The fourth comes from another scroll, without answers, and there the network has to answer as it did before. The speed was chosen on columns 13 to 15, after studying 16 to 21. Columns 5 to 12 chose nothing.
- **We had said that we would not do it.** The rule of the test above called for this one only if that one passed, and it had not. We went on, and wrote it down before starting.
- **It is one scroll.** What the network does on others after this, its own columns of PHerc. Paris 4 included, is not measured. More than half of its answers in columns 5 to 12 are still wrong.
- **Not new in itself.** The author of scroll-letters taught it two thirds of the columns of PHerc. Paris 4 and read the rest, and ChaseHendrick tried true names on half of some columns of this scroll ([earlier work](#earlier-work)). What is measured here is how much the text of the same scroll adds, on a scroll that the reader had never seen, with nobody marking anything.

`data/tuned_reader.csv` has every answer. The programs are not in the package yet, and the networks are not published: they come from weights that are CC BY-NC 4.0.

## How it works

The three networks of letterclass-v1 stay as they are. One layer is learned on top, from the 2,560 numbers that they compute just before their last layer, and added to the old answer. It is kept small, because the examples are few. How small, and how much the old answer counts, were chosen on columns 13 to 21 alone, leaving out one of them at a time. On a laptop (Apple M4) the whole lesson took six minutes and reading ten maps four, with up to 2.3 GB of memory.

```sh
python tools/teach_reader.py --maps maps --weights weights --columns 13-21 --out taught.npz     # the lesson
python tools/score_map.py maps --weights weights --taught taught.npz                            # shown where each letter is
python tools/read_map.py maps/*w030* --weights weights --taught taught.npz --check              # finding the letters
```

`maps` and `weights` are the same as for [`place_text.py`](place-text.md). `score_map.py` and `read_map.py --check` say which columns were studied and give the others apart: only those are a test. `score_map.py` counts every letter of the edition once, those without visible ink included, so its numbers differ from the first table above. Run it also without `--taught` to see what the lesson changes.

**To teach it your own columns**, take `--columns 13-21` out of the first command and add `--letters place_text_out/letters.csv`: otherwise `teach_reader.py` studies `data/placed_letters.csv`, the letters of this scroll. `--maps` is then the folder with the maps that you gave to `place_text.py`, under the same file names. It needs at least 200 well placed letters in two columns. In the pictures that `read_map.py` writes, green means that the reader is sure, not that the letter is right.

`data/taught_reader.npz` holds the lesson of all the letters placed on the 2.399 µm maps, 13 columns, to read this scroll. `data/taught_reader.csv`, `found_letters.csv`, `other_scrolls.csv` and `phrases_139.csv` have the answers of the tests, row by row, and `phrases_139_letters.csv` those of the last figure. The scripts that chose 0.585 and looked for the phrases are not in the package. Answers close to the limit move with rounding: run from the command line, `read_map.py` gave 118 answers on columns 5 to 12 instead of 120, and the same 76 right.

## What it does not show

- **New text.** Papyrologists had read all of these columns. An answer of `read_map.py` is a guess to be checked.
- **The worst columns.** In columns 5 to 9 (132 letters) the gain over the corrected reader is not shown: +5.3 points (-1.7 to +12.4). In column 9 there is none.
- **A lesson from bad columns.** The lesson was clearer than the test: of its letters that also have a drawn box with visible ink, 46% are clear, against 25% in columns 5 to 12. The other way round, from the 113 placed letters of columns 5 to 12 to columns 13 to 21, the gain is 2.5 points.
- **Independence from the ink model.** The team adapted the model of these maps to this scroll, and we do not know on which columns.
- **Independence from the text.** Agents who knew it drew the boxes of the test, and no papyrologist has checked them. The letter widths and usual misreadings with which the lesson was placed, and the 4.6 mm square, come from the odd columns, 5 to 11 included. Placing the lesson without those columns moves its letters by 0.02 mm.
- **More columns placed.** With the taught reader `place_text.py` also finds column 12 on two more 2.399 µm maps and column 6 on one more 1.129 µm map, all in the right place. We had asked for three more on one set of maps, so we do not count this as a gain.

## Earlier work

- [scroll-letters](https://github.com/GDSALex/scroll-letters) (GDSALex, 31 December 2026) has a letter reader that learned from PHerc. Paris 4 and from photographs of the Iliad, with higher figures than the one used here. On PHerc. Paris 4, networks that studied two thirds of the columns read the other third: 82% of the sure letters on the 2.4 µm maps and 86% on the 1.1 µm ones, told only where the column is. How much of that comes from the other columns is not measured. The same reader had never seen PHerc. 1667, and it reads 70% of the sure letters in columns 17 to 19 and 49% in columns 11, 13, 15, 16 and 20, by its author's count, which lines up the reading with the transcription (32% and 30% by chance). The other ten columns are not counted. We found it on 2 January 2027, with this page already written, and then [gave it the lesson](#on-a-stronger-reader).
- ChaseHendrick's [`selflabel`](https://github.com/ChaseHendrick/Scrolls/blob/main/docs/tools/selflabel.md) (November 2026) retrains the same reader on this scroll, on 449 letters of columns 16 to 19. The lesson is its own answers, corrected by a Greek language model: accuracy goes from 65.3% to 69.7%. In a control it studies the true names of the letters it was surest of, on one half of the columns, and reads the other half: 68.8%. All three figures are decoded with the language model. Teaching this reader with letters of this scroll was his idea before ours. We found no test of it on other columns. Since October 2026 his [`letterlines`](https://github.com/ChaseHendrick/Scrolls/blob/main/docs/tools/letterlines.md) also cuts training lines for his line reader from a transcription of yours or a published edition, once you give the place and the height of each line.
- [mh0pe](https://huggingface.co/mh0pe/vesuvius-b2-greek-letter-reader-finetuned) (1 January 2027) taught another reader 2,575 letters from the ink maps of thirteen other scrolls. On six of them, each left out of its own lesson, it goes from about 81% to 89% of 1,076 letters (our sum of its table), and on 463 letters of this one from 59% to 62%, which its author calls within the error. It already has a "no letter" answer beside the 24 letters, learned from blank papyrus of other scrolls.
- Adapting a reader to one hand with the pages already transcribed is common practice in handwriting recognition.
