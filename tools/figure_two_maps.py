"""The picture of 40 letters on the two official maps, for docs/reading.md.

    python tools/figure_two_maps.py MAPS MAPS2 --weights WEIGHTS [--font FONT.ttf]

MAPS are the 2.399 um maps, MAPS2 the 1.129 um ones, as for score_map.py. It takes the 455 letters of data/two_maps_blind.csv, draws
40 of them (seed 0), cuts the same 4.6 mm square from both maps and colours the frame: green if letterclass-v1 names the letter."""
import argparse
import csv
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_map as S  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("maps")
p.add_argument("maps2")
p.add_argument("--weights", required=True)
p.add_argument("--font", default="/System/Library/Fonts/Supplemental/Arial Unicode.ttf")
p.add_argument("--out", type=Path, default=S.ROOT / "figures" / "two-maps-letters.png")
a = p.parse_args()

want = {tuple(r[k] for k in ("segment", "column", "line", "index")) for r in csv.DictReader(open(S.ROOT / "data" / "two_maps_blind.csv", encoding="utf-8"))}
rows = [r for r in S.boxes(S.ROOT / "data" / "letters.csv", S.READ_STATES) if (r["segment"], r["column"], r["line"], r["index"]) in want]
segments = {r["segment"] for r in rows}
A, B = S.open_folder(a.maps, segments), S.open_folder(a.maps2, segments)
for s in A:
    dy, dx = S.align(A[s], B[s], S.no_data(A[s]), S.no_data(B[s]))
    B[s] = S.move(B[s], dy, dx, 0.) if dy or dx else B[s]
pick = [rows[i] for i in np.random.default_rng(0).choice(len(rows), 40, replace=False)]
pick.sort(key=lambda r: (S.ALPHABET.index(r["letter"]), int(r["column"]), int(r["line"])))
guess = [S.RL.ask([S.cut(m[r["segment"]], S.window(r["box"], S.WINDOW_MM)) for r in pick], a.weights).argmax(1) for m in (A, B)]
C, G, X, font, small = 88, 7, 74, ImageFont.truetype(a.font, 26), ImageFont.truetype(a.font, 15)
im = Image.new("RGB", (X + 20 * (C + G), 2 * (34 + 2 * (C + G)) + 12), "white")
d = ImageDraw.Draw(im)
for k, r in enumerate(pick):
    x, y = X + k % 20 * (C + G), k // 20 * (40 + 2 * (C + G))
    d.text((x + C / 2, y + 30), r["letter"], fill="black", font=font, anchor="mb")
    for j, m in enumerate((A, B)):
        if k % 20 == 0:
            d.text((2, y + 34 + j * (C + G) + C / 2), ("2.4 µm", "1.1 µm")[j], fill="black", font=small, anchor="lm")
        t = Image.fromarray(S.cut(m[r["segment"]], S.window(r["box"], S.WINDOW_MM)).astype(np.uint8))
        lo, hi = S.RL.INK, S.RL.PAPYRUS
        t = Image.fromarray(np.clip((np.asarray(t.resize((C - 6, C - 6), Image.LANCZOS), np.float32) - lo) / (hi - lo) * 225 + 25, 0, 250).astype(np.uint8))
        colour = (0, 122, 61) if guess[j][k] == S.ALPHABET.index(r["letter"]) else (221, 112, 0)
        y0 = y + 34 + j * (C + G)
        d.rectangle((x, y0, x + C - 1, y0 + C - 1), fill=colour)
        im.paste(t.convert("RGB"), (x + 3, y0 + 3))
im.save(a.out, optimize=True)
print(a.out, im.size, "named on the first map", int(sum(guess[0] == [S.ALPHABET.index(r["letter"]) for r in pick])), "on the second", int(sum(guess[1] == [S.ALPHABET.index(r["letter"]) for r in pick])))
