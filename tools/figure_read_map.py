"""The picture of the letters that read_map.py found in one column, for docs/teach.md.

    python tools/figure_read_map.py MAP --column 11 [--font FONT.ttf] [--out PICTURE.png]

Draws the rows of data/found_letters.csv (reader taught on columns 13 to 21, 2.399 um maps) for that segment and column. Dark is ink.
Green: the nearest drawn box holds the same letter. Orange: another letter, in small below the box, or no box there."""
import argparse
import csv
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import place_text as P  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("map", type=Path)
p.add_argument("--column", type=int, required=True)
p.add_argument("--width", type=int, default=1500)
p.add_argument("--font", default="/System/Library/Fonts/Supplemental/Arial Unicode.ttf")
p.add_argument("--out", type=Path, default=Path("found-letters.png"))
a = p.parse_args()
segment, mm = a.map.name.split("__")[0], P.pixel_size(a.map.name) / 1000
rows = [r for r in csv.DictReader(open(P.ROOT / "data/found_letters.csv", encoding="utf-8")) if r["reader"] == "taught_with_no_letter" and r["column"] and r["map_um"] == "2.399" and r["segment"] == segment and int(r["column"]) == a.column]
image = P.open_map(a.map)
fine = np.asarray(image.resize((round(image.size[0] * mm / P.PX), round(image.size[1] * mm / P.PX)), Image.BOX), np.float32)
boxes = [np.array(P.box_of(fine, float(r["x_mm"]), float(r["y_mm"]), 3.7)[0]) / mm for r in rows]
b = np.array(boxes)
x0, y0, x1, y1 = int(b[:, 0].min()) - 90, int(b[:, 1].min()) - 130, int(b[:, 2].max()) + 90, int(b[:, 3].max()) + 90
part, k, foot = np.asarray(image.crop((x0, y0, x1, y1)), np.float32), a.width / (x1 - x0), 58
im = Image.new("RGB", (a.width, round((y1 - y0) * k) + foot), "white")
im.paste(Image.fromarray(np.where(part < 4, 255, 250 - part * .72).clip(0, 255).astype(np.uint8)).resize((a.width, im.height - foot), Image.LANCZOS), (0, 0))
d = ImageDraw.Draw(im)
big, little, small = ImageFont.truetype(a.font, round(74 * k)), ImageFont.truetype(a.font, round(50 * k)), ImageFont.truetype(a.font, 24)
green, orange = (0, 122, 61), (213, 94, 0)
for r, q in zip(rows, b):
    u0, v0, u1, v1 = (q - (x0, y0, x0, y0)) * k
    colour = green if r["letter"] == r["drawn"] else orange
    d.rectangle((u0, v0, u1, v1), outline=colour, width=2)
    d.text(((u0 + u1) / 2, v0 - 2), r["letter"], fill=colour, font=big, anchor="mb", stroke_width=3, stroke_fill="white")
    if colour == orange:
        d.text(((u0 + u1) / 2, v1 + 3), r["drawn"] or "–", fill=colour, font=little, anchor="mt", stroke_width=3, stroke_fill="white")
n = sum(r["letter"] == r["drawn"] for r in rows)
for x, colour, text in ((.01, green, f"the letter of the edition ({n} of {len(rows)})"), (.42, orange, f"another letter is drawn there, or none (–) ({len(rows) - n})")):
    x = round(x * a.width)
    d.rectangle((x, im.height - 40, x + 22, im.height - 18), fill=colour)
    d.text((x + 32, im.height - 29), text, fill="black", font=small, anchor="lm")
im.save(a.out, optimize=True)
print(a.out, im.size, len(rows), "letters,", n, "right")
