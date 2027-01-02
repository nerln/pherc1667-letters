"""The figures of version 2.

    python tools/figures_v2.py MAPS [--maps-139 FOLDER] [--font FONT.ttf]

MAPS        the official ink maps at 1/8 size, as downloaded by `read_letters.py maps`
--maps-139  the same for PHerc. 139, for before-after-139.png

figures/legibility-by-column.png     share of the letters of each column that each judge recognises (data/legibility.csv)
figures/taught-by-column.png         the same for letterclass-v1 before and after studying the other columns (data/taught_reader_summary.json)
figures/other-scrolls.png            the same for nine other scrolls, before and after the lesson of PHerc. 1667 (data/other_scrolls.csv)
figures/seen-predicted-blank.png     four rows of 12 windows drawn at random (seed 2027): clear letters, damaged letters, predicted
                                     places that fall on the map, blank windows; the letter of the edition above each. Dark is ink.
figures/before-after.png             the two longest lines of each of columns 10, 11 and 12: what the papyrologists read, what letterclass-v1
                                     answers, and what it answers after studying columns 13 to 21 (data/taught_reader.csv)
figures/found-by-itself.png          column 11, the test column with most boxes: the letters that scroll-letters finds with no place given, before and after
                                     its network has studied the text of columns 13 to 21 (data/tuned_reader.csv)
figures/before-after-139.png         the same for the five published phrases of PHerc. 139 (data/phrases_139_letters.csv)

Needs numpy and Pillow.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score_map import WINDOW_MM, window  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parent.parent
BLUE, ORANGE, GREEN, GREY, BLACK = (47, 95, 208), (224, 122, 31), (15, 157, 118), (150, 150, 150), (30, 30, 30)
ALPHABET, SEED = "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ", 2027


def rows(name):
    return list(csv.DictReader(open(ROOT / "data" / name, encoding="utf-8")))


def by_column(judges, font, target, label_from=None, order=None, below="column", line=.7):
    """A pair of bars per column (or per scroll, with their order and no line), drawn at twice the size and scaled to 720 x 380. judges: two of (name, {column: share}, colour).
    label_from: the second bar gets its number from this share on"""
    w, h, left, right, top, bottom = 1440, 760, 100, 24, 80, 100
    im = Image.new("RGB", (w, h), "white")
    d, f = ImageDraw.Draw(im), ImageFont.truetype(font, 26)
    y = lambda v: h - bottom - v * (h - bottom - top)
    for v in (0, .25, .5, .75, 1):
        d.line((left, y(v), w - right, y(v)), fill=(225, 225, 225), width=2)
        d.text((left - 12, y(v)), f"{v:.0%}", fill=BLACK, font=f, anchor="rm")
    columns = order or sorted(judges[0][1], key=int)
    step = (w - left - right) / len(columns)
    for i, c in enumerate(columns):
        x = left + i * step
        for j, (_, per, colour) in enumerate(judges):
            x0 = x + step * (.12 + .38 * j)
            d.rectangle((x0, y(per[c]), x0 + step * .36, y(0)), fill=colour)
            if j and label_from and per[c] >= label_from:
                d.text((x0 + step * .18, y(per[c]) - 6), f"{per[c]:.0%}", fill=BLACK, font=f, anchor="mb")
        d.text((x + step / 2, h - bottom + 22), c, fill=BLACK, font=f, anchor="mm")
    for x in range(left, w - right, 22) if line else ():
        d.line((x, y(line), min(x + 13, w - right), y(line)), fill=BLACK, width=3)
    if line:
        d.text((left + 8, y(line) - 8), f"{line:.0%}", fill=BLACK, font=f, anchor="lb")
    d.text(((left + w) / 2, h - 30), below, fill=BLACK, font=f, anchor="mm")
    x = left
    for name, _, colour in judges:
        d.rectangle((x, 24, x + 26, 50), fill=colour)
        d.text((x + 38, 37), name, fill=BLACK, font=f, anchor="lm")
        x += 70 + d.textlength(name, font=f)
    im.resize((w // 2, h // 2), Image.LANCZOS).save(target, optimize=True)


def windows(maps, font, target):
    """Four rows of 12 windows, cut from the map and drawn dark on light with the contrast of their surroundings"""
    rng = np.random.default_rng(SEED)
    drawn = [r for r in rows("letters.csv") if r["letter"] in ALPHABET and r["state"] in ("certain", "uncertain", "above_line")]
    sets = (("clear", [r for r in drawn if r["ink"] == "clear"]), ("damaged", [r for r in drawn if r["ink"] == "damaged"]),
            ("predicted", [r for r in rows("missing_letters.csv") if r["box_x0"] and r["on_map"] == "1"]), ("blank", rows("blanks.csv")))
    cell, gap, left, head = 108, 8, 12, 58
    im = Image.new("RGB", (2 * left + 12 * cell + 11 * gap, 4 * (cell + head) + 8), "white")
    d, big, small = ImageDraw.Draw(im), ImageFont.truetype(font, 26), ImageFont.truetype(font, 20)
    open_maps = {}
    for row, (name, pool) in enumerate(sets):
        top = row * (cell + head)
        d.text((left, top + 14), {"clear": "clear letters", "damaged": "damaged letters", "predicted": "predicted places",
                                  "blank": "blank papyrus"}[name], fill=BLUE if row < 2 else ORANGE if row == 2 else BLACK, font=small, anchor="lm")
        for i, k in enumerate(rng.choice(len(pool), 12, replace=False)):
            r = pool[k]
            s = r["segment"]
            if s not in open_maps:
                open_maps[s] = np.asarray(Image.open(next(Path(maps).glob(f"{s}__*-ds8.jpg"))).convert("L"), np.float32)
            m = open_maps[s]
            box = [float(r[c]) for c in ("box_x0", "box_y0", "box_x1", "box_y1")]
            x0, y0, x1, y1 = (int(round(v / 8)) for v in (box if name == "blank" else window(box, WINDOW_MM)))
            side = x1 - x0
            around = m[max(0, y0 - side // 2):y1 + side // 2, max(0, x0 - side // 2):x1 + side // 2]
            lo, hi = np.percentile(around, [2, 98])
            crop = np.zeros((side, side), np.float32)
            part = m[max(0, y0):y0 + side, max(0, x0):x0 + side]
            crop[max(0, -y0):max(0, -y0) + part.shape[0], max(0, -x0):max(0, -x0) + part.shape[1]] = part
            v = np.clip((crop - lo) / max(hi - lo, 1), 0, 1)
            picture = Image.fromarray(np.round(245 - 215 * v).astype(np.uint8)).resize((cell, cell), Image.LANCZOS)
            x = left + i * (cell + gap)
            im.paste(picture, (x, top + head))
            d.rectangle((x - 1, top + head - 1, x + cell, top + head + cell), outline=GREY)
            if name != "blank":
                d.text((x + cell / 2, top + head - 4), r["letter"], fill=BLACK, font=big, anchor="mb")
    im.save(target, optimize=True)


def before_after(strips, font, target, zoom=.36, tall=8.4):
    """One strip of map per line and, under each letter, what was read, the answer before and the answer after the lesson. strips: (two words
    for the margin, map, [(x, y in pixels of the map, letter, before, after)]). An answer that is right is white on green, a wrong one orange."""
    wide, row, left, gap = lambda mm: round(mm / .019192 * zoom), 36, 236, 26
    spans = [(min(p[0] for p in q) - 130, max(p[0] for p in q) + 130) for _, _, q in strips]
    w, h = left + round(max(b - a for a, b in spans) * zoom) + 12, wide(tall)
    im = Image.new("RGB", (w, 46 + len(strips) * (h + 3 * row + gap)), "white")
    d, big, small = ImageDraw.Draw(im), ImageFont.truetype(font, 29), ImageFont.truetype(font, 22)
    x = left
    for text, colour in (("the right letter", GREEN), ("another letter", ORANGE)):
        if colour == GREEN:
            d.rounded_rectangle((x, 8, x + 28, 36), 5, fill=colour)
        d.text((x + 14, 22), "Α", fill="white" if colour == GREEN else colour, font=small, anchor="mm")
        d.text((x + 38, 22), text, fill=BLACK, font=small, anchor="lm")
        x += 70 + d.textlength(text, font=small)
    for i, ((name, path, q), (x0, x1)) in enumerate(zip(strips, spans)):
        top, m = 46 + i * (h + 3 * row + gap), np.asarray(Image.open(path).convert("L"), np.float32)
        middle, half = np.median([p[1] for p in q]), round(h / zoom / 2)
        ys, xs = np.arange(round(middle) - half, round(middle) + half), np.arange(round(x0), round(x1))
        inside = (ys >= 0) & (ys < m.shape[0])
        crop = np.zeros((len(ys), len(xs)), np.float32)
        ok = (xs >= 0) & (xs < m.shape[1])
        crop[np.ix_(inside, ok)] = m[np.ix_(ys[inside], xs[ok])]
        lo, hi = np.percentile(crop, [2, 98])
        v = np.clip((crop - lo) / max(hi - lo, 1), 0, 1)
        im.paste(Image.fromarray(np.round(245 - 215 * v).astype(np.uint8)).resize((round(len(xs) * zoom), h), Image.LANCZOS), (left, top))
        for j, line in enumerate(name):
            d.text((8, top + h / 2 + 30 * (j - (len(name) - 1) / 2)), line, fill=BLACK, font=small, anchor="lm")
        for j, line in enumerate(("papyrologists", "reader before", "reader after")):
            d.text((left - 14, top + h + row * (j + .5) + 4), line, fill=BLACK if j == 0 else (100, 100, 100) if j == 1 else BLUE, font=small, anchor="rm")
        for px, _, letter, *answers in q:
            cx = left + (px - x0) * zoom
            d.text((cx, top + h + row * .5 + 4), letter, fill=BLACK, font=big, anchor="mm")
            for j, a in enumerate(answers, 1):
                cy = top + h + row * (j + .5) + 4
                if a == letter:
                    d.rounded_rectangle((cx - 16, cy - 16, cx + 16, cy + 16), 5, fill=GREEN)
                d.text((cx, cy), a, fill="white" if a == letter else ORANGE, font=big if a != letter else small, anchor="mm")
    im.save(target, optimize=True)
    return sum(len(q) for _, _, q in strips), *(sum(p[k] == p[2] for _, _, q in strips for p in q) for k in (3, 4))


def found_alone(maps, font, target, column="11", wide=960):
    """What a network finds by itself in one column, before and after studying the text of others (data/tuned_reader.csv), side by side.
    A right letter is green on white, a wrong one orange, above the point where the network puts it"""
    answers = [r for r in rows("tuned_reader.csv") if r["column"] == column]
    x, y = ([float(r[k]) / .019192 for r in answers] for k in ("x_mm", "y_mm"))
    m = Image.open(next(Path(maps).glob(f"{answers[0]['segment']}__*-ds8.jpg"))).convert("L")
    x0, y0, x1, y1 = round(min(x)) - 70, round(min(y)) - 190, round(max(x)) + 70, round(max(y)) + 90
    a, k = np.asarray(m.crop((x0, y0, x1, y1)), np.float32), wide / (x1 - x0)
    tall, head, gap = round((y1 - y0) * k), 64, 24
    im = Image.new("RGB", (2 * wide + gap, tall + head), "white")
    d, big, title = ImageDraw.Draw(im), ImageFont.truetype(font, 37), ImageFont.truetype(font, 31)
    picture = Image.fromarray(np.where(a < 4, 255, 236 - a * .55).astype(np.uint8)).resize((wide, tall), Image.LANCZOS)
    for i, (studied, name) in enumerate((("as_it_is", "as it is"), ("text_of_13_21", "after the text of columns 13 to 21"))):
        left, q = i * (wide + gap), [r for r in answers if r["studied"] == studied]
        im.paste(picture, (left, head))
        d.text((left + 6, head / 2), f"{name}: {sum(r['right'] == '1' for r in q)} right of {len(q)}", fill=BLACK, font=title, anchor="lm")
        for r in sorted(q, key=lambda r: r["right"]):
            u, v, colour = left + (float(r["x_mm"]) / .019192 - x0) * k, head + (float(r["y_mm"]) / .019192 - y0) * k, (0, 110, 78) if r["right"] == "1" else (206, 92, 0)
            d.ellipse((u - 4, v - 4, u + 4, v + 4), fill=colour)
            d.text((u, v - 27), r["answer"], fill=colour, font=big, anchor="mb", stroke_width=5, stroke_fill="white")
    im.save(target, optimize=True)
    return [sum(r["right"] == "1" for r in answers if r["studied"] == t) for t in ("as_it_is", "text_of_13_21")]


def lines_1667(maps):
    """The two lines with most letters of each of columns 10, 11 and 12, whatever the reader answers there"""
    box = {tuple(r[k] for k in ("segment", "column", "line", "index")): [float(r[k]) / 8 for k in ("box_x0", "box_y0", "box_x1", "box_y1")] for r in rows("letters.csv")}
    lines = {}
    for r in rows("taught_reader.csv"):
        if r["taught"] and r["column"] in ("10", "11", "12"):
            b = box[tuple(r[k] for k in ("segment", "column", "line", "index"))]
            lines.setdefault((int(r["column"]), int(r["line"]), r["segment"]), []).append(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, r["letter"], r["plain"], r["taught"]))
    for c in (10, 11, 12):
        for k in sorted(sorted((k for k in lines if k[0] == c), key=lambda k: (-len(lines[k]), k))[:2]):
            yield (f"column {c}", f"line {k[1]}"), next(Path(maps).glob(f"{k[2]}__*-ds8.jpg")), lines[k]


def phrases_139(maps):
    lines = {}
    for r in rows("phrases_139_letters.csv"):
        lines.setdefault((r["phrase"], r["winding"]), []).append((float(r["x_mm"]) / .019192, float(r["y_mm"]) / .019192, r["letter"], r["plain"], r["taught"]))
    for (_, winding), q in lines.items():
        yield ("PHerc. 139", f"winding {winding[1:].lstrip('0')}"), next(p for p in Path(maps).glob(f"*-{winding}_*-ds8.jpg") if "title" not in p.name), q


def main():
    a = argparse.ArgumentParser(description="The figures of version 2.")
    a.add_argument("maps")
    a.add_argument("--maps-139", metavar="FOLDER", help="the official ink maps of PHerc. 139 at 1/8 size")
    a.add_argument("--font", default="/System/Library/Fonts/Supplemental/Arial Unicode.ttf", help="any font with Greek")
    a = a.parse_args()
    load = lambda name: json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))
    s, t = load("legibility_summary.json"), load("taught_reader_summary.json")["one_column_left_out_all_letters_of_the_edition"]
    by_column((("letterclass-v1", s["letterclass"]["all"]["per_column"], BLUE), (s["judge2_name"], s["judge2"]["all"]["per_column"], ORANGE)), a.font, ROOT / "figures/legibility-by-column.png")
    by_column((("letterclass-v1", t["plain"]["columns"], BLUE), ("after studying the other columns", t["left_out"]["columns"], GREEN)), a.font, ROOT / "figures/taught-by-column.png", .7)
    scrolls = {}
    for r in rows("other_scrolls.csv"):
        if r["sure"] == "1":
            scrolls.setdefault(r["scroll"].removeprefix("PHerc").lstrip("0"), []).append(r)
    scrolls = {c: v for c, v in scrolls.items() if len(v) >= 30}
    share = lambda k: {c: sum(int(r[k]) for r in v) / len(v) for c, v in scrolls.items()}
    by_column((("letterclass-v1", share("plain"), BLUE), ("after the text of PHerc. 1667", share("text_of_1667"), GREEN)), a.font, ROOT / "figures/other-scrolls.png", 0,
              sorted(scrolls, key=lambda c: -len(scrolls[c])), "PHerc.", None)
    windows(a.maps, a.font, ROOT / "figures/seen-predicted-blank.png")
    print("letters, right before, right after:", *before_after(list(lines_1667(a.maps)), a.font, ROOT / "figures/before-after.png"))
    print("found by itself in column 11, right before and after:", *found_alone(a.maps, a.font, ROOT / "figures/found-by-itself.png"))
    if a.maps_139:
        print("on PHerc. 139:", *before_after(list(phrases_139(a.maps_139)), a.font, ROOT / "figures/before-after-139.png"))
    print("written in figures/")


if __name__ == "__main__":
    main()
