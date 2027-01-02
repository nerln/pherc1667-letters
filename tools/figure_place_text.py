"""The picture of one column with the letters that place_text.py put on it, for docs/place-text.md.

    python tools/figure_place_text.py MAP LETTERS.csv --column 13 [--lines 1-8] [--font FONT.ttf] [--out PICTURE.png]

LETTERS.csv is what place_text.py wrote for that map. Dark is ink. Green: read alone, the outside reader gives that letter at least
even odds there. Orange: it does not, and the text around it carries the placement. Grey: the map has no papyrus there."""
import argparse
import csv
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None
p = argparse.ArgumentParser()
p.add_argument("map", type=Path)
p.add_argument("letters", type=Path)
p.add_argument("--column", type=int, required=True)
p.add_argument("--lines", default="1-99")
p.add_argument("--width", type=int, default=1500)
p.add_argument("--font", default="/System/Library/Fonts/Supplemental/Arial Unicode.ttf")
p.add_argument("--out", type=Path, default=Path("placed-column.png"))
a = p.parse_args()
first, last = map(int, a.lines.split("-"))
rows = [r for r in csv.DictReader(open(a.letters, encoding="utf-8")) if r["map"] == a.map.name and int(r["column"]) == a.column and first <= int(r["line"]) <= last]
b = np.array([[float(r[k]) for k in ("box_x0", "box_y0", "box_x1", "box_y1")] for r in rows])
x0, y0, x1, y1 = int(b[:, 0].min()) - 90, int(b[:, 1].min()) - 130, int(b[:, 2].max()) + 70, int(b[:, 3].max()) + 60
full = Image.open(a.map).convert("L")
part, k, foot = np.asarray(full.crop((x0, y0, x1, y1)), np.float32), a.width / (x1 - x0), 58
im = Image.new("RGB", (a.width, round((y1 - y0) * k) + foot), "white")
im.paste(Image.fromarray(np.where(part < 4, 255, 250 - part * .72).clip(0, 255).astype(np.uint8)).resize((a.width, im.height - foot), Image.LANCZOS), (0, 0))
d = ImageDraw.Draw(im)
big, small = ImageFont.truetype(a.font, round(74 * k)), ImageFont.truetype(a.font, 24)
green, orange, grey = (0, 122, 61), (213, 94, 0), (150, 150, 150)
for r, q in zip(rows, b):
    u0, v0, u1, v1 = (q - (x0, y0, x0, y0)) * k
    colour = grey if r["on_map"] == "0" else green if float(r["reader"]) >= .5 else orange
    d.rectangle((u0, v0, u1, v1), outline=colour, width=1)
    d.text(((u0 + u1) / 2, v0 - 2), r["letter"], fill=colour, font=big, anchor="mb", stroke_width=3, stroke_fill="white")
here = [r for r in rows if r["on_map"] != "0"]
n = sum(float(r["reader"]) >= .5 for r in here)
for x, colour, text in ((.01, green, f"read alone: at least even odds for this letter ({n} of {len(rows)})"), (.48, orange, f"the text around it carries the placement ({len(here) - n})"), (.84, grey, f"no papyrus ({len(rows) - len(here)})")):
    x = round(x * a.width)
    d.rectangle((x, im.height - 40, x + 22, im.height - 18), fill=colour)
    d.text((x + 32, im.height - 29), text, fill="black", font=small, anchor="lm")
im.save(a.out, optimize=True)
print(a.out, im.size, len(rows), "letters")
