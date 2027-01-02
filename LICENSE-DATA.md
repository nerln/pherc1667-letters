# Licence of the data and the figures

**What we made is MIT**, like the code (see `LICENSE`): the boxes, the `x`, `y`, `z`, what the agents saw (`ink`), who placed each letter, the checks between segments, and the rules and choices behind `labels/`.

**What comes from others keeps its own licence**, Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0, https://creativecommons.org/licenses/by-nc/4.0/):

- the reading: the letters, how sure the editors were, columns and lines, from Angelotti et al. 2026 (arXiv 2606.29085);
- the ink maps, surfaces and scan of the Vesuvius Challenge. `labels/`, `stos/` and `figures/` are made from those maps;
- the letters of other scrolls in [HercuLabels](https://huggingface.co/datasets/Dreamskid/herculabels) (version 2027.01.01.1, by Yohann Tschudi and the people whom its catalogue names for each zone). `data/other_scrolls.csv` uses their names and says which ones a reader names right; the column `other_scrolls` of `data/taught_reader.csv` has the answers of a reader that studied them. The pictures and the letters themselves are not here: `tools/other_scrolls.py` downloads them;
- the reader scroll-letters, by GDSALex. `data/stronger_reader.json` has counts made with its weights, and the weights are not here.

`data/team_disagrees.json` holds a few points of the team's 3D ink labels, which are MIT.

So the files as they are contain CC BY-NC 4.0 material: use them under those terms.

Changes made to the edition: accents and spaces removed in `letters` (the published line is kept in `text`), one state per letter.

Attribution: "nerln, 2027. Text: Angelotti et al. 2026. Scan, segments and ink maps: Vesuvius Challenge."
