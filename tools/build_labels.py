"""Turn the placed letters into ink labels for training.

Ink is written only where the papyrologists read a letter; "no ink" only where the edition has nothing written. Everything
else stays unknown. One 8-bit image per segment, on the canvas of the official 1/8 ink map (19.192 um per pixel):

    0 unknown
    1 ink: the middle of the strokes, map >= 230 inside the box of a letter whose ink is visible
    2 no ink: between two lines
    3 no ink: between two columns
    4 no ink: between two neighbouring letters, both clear
    5 no ink: inside the box of a clear letter, far from its strokes (almost never: the map rarely goes that low)
    6 edge of a stroke, map 128 to 229: leave it out. The official labels, drawn by hand, have ink on 68% of it, on 95% of 1

    python tools/build_labels.py --maps folder_with_the_ds8_jpegs

Where a stroke of the team's own 3D labels, drawn by hand, says the opposite (nine places, data/team_disagrees.json), the
label is set to unknown.

Neighbouring segments overlap, and a letter can be placed on one and missing on the other. So "no ink" also becomes unknown
where a letter of another segment lies on the same papyrus, within 25 voxels (60 um) of this segment's surface.

Needs numpy, scipy, Pillow and tifffile (the surfaces, read once from the public bucket). Reads data/letters.csv, data/edition_lines.json and data/lines.json (the centre line of every
line of writing, in pixels of the 1/8 map). Writes labels/<segment>.png and data/labels_summary.json.
"""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, distance_transform_edt

from build_3d import Surface

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parent.parent
INK = 128                      # the map's own cut
SURE = 230                     # from here on 95% is ink in the official hand labels too (84% from INK on)
ABOVE, BELOW = 105, 140        # a line of writing: 2.0 mm above its centre, 2.7 mm below (descenders)
LONG_BOTH = "ΚΦΨΒ"             # letters with a stem above and below the line
LONG = LONG_BOTH + "ΡΥΤΞΖ"     # letters with a stem below
CM2 = (19.192e-4) ** 2         # one pixel, in cm2
AROUND = 12                    # pixels (0.23 mm) around a hand-drawn stroke that says the opposite
KINDS = {1: "ink", 2: "between_lines", 3: "between_columns", 4: "between_letters", 5: "inside_clear_letters", 6: "stroke_edge"}


def load():
    letters, lines = defaultdict(lambda: defaultdict(list)), defaultdict(dict)
    for r in csv.DictReader(open(ROOT / "data/letters.csv", encoding="utf-8")):
        r["box"] = [int(r[k]) / 8 for k in ("box_x0", "box_y0", "box_x1", "box_y1")]
        letters[r["segment"]][int(r["column"]), int(r["line"])].append(r)
    for r in json.load(open(ROOT / "data/lines.json")):
        lines[r["segment"]][r["column"], r["line"]] = r["points"]
    edition = {(r["column"], r["line"]): r for r in json.load(open(ROOT / "data/edition_lines.json", encoding="utf-8"))}
    return letters, lines, edition


def label(ink_map, letters, lines, edition):
    height, width = ink_map.shape
    out, rows, xs = np.zeros((height, width), np.uint8), np.arange(height)[:, None], np.arange(width)
    centre = {k: (np.interp(xs, *zip(*p)), p[0][0], p[-1][0]) for k, p in lines.items()}
    placed = {k: sorted(v, key=lambda r: int(r["index"])) for k, v in letters.items()}
    extent = {}
    for c in {k[0] for k in placed}:
        mine = [v for k, v in placed.items() if k[0] == c]
        extent[c] = (np.percentile([min(r["box"][0] for r in v) for v in mine], 10),
                     np.percentile([max(r["box"][2] for r in v) for v in mine], 95))

    written = np.zeros((height, width), bool)
    for (c, _), (y, first, last) in centre.items():
        a = max(int(min(first, extent.get(c, (first,))[0]) - 90), 0)
        b = min(int(max(last, extent.get(c, (0, last))[1]) + 90), width)
        written[:, a:b] |= (rows >= y[a:b] - ABOVE) & (rows <= y[a:b] + BELOW)

    for (c, n), (y, first, last) in centre.items():                         # 2: between lines n and n + 1
        if (c, n + 1) not in centre or (c, n) not in edition or (c, n + 1) not in edition:
            continue
        y2, first2, last2 = centre[c, n + 1]
        a, b = int(max(first, first2)), int(min(last, last2))
        if b > a and 270 < np.median(y2[a:b] - y[a:b]) < 430:
            out[:, a:b][(rows > y[a:b] + BELOW) & (rows < y2[a:b] - ABOVE) & ~written[:, a:b]] = 2

    for c in extent:                                                        # 3: between columns c and c + 1
        if c + 1 not in extent:
            continue
        a, b = int(extent[c][1] + 90), int(extent[c + 1][0] - 90)
        mine = [centre[k][0][a:b] for k in centre if k[0] == c]
        if b - a >= 60 and mine:
            top, bottom = min(m.min() for m in mine) - 40, max(m.max() for m in mine) + 60
            out[int(max(top, 0)):int(min(bottom, height)), a:b] = 3

    ink, clear, boxes = (np.zeros((height, width), bool) for _ in range(3))
    for key, line in placed.items():
        for r in line:
            x0, y0, x1, y1 = (int(round(v)) for v in r["box"])
            z = np.s_[max(y0 - 6, 0):y1 + 6, max(x0 - 6, 0):x1 + 6]
            boxes[z] = True
            if r["ink"] != "none" and r["state"] in ("certain", "uncertain"):
                ink[z] |= ink_map[z] >= INK
                clear[z] |= r["ink"] == "clear"
        for p, q in zip(line, line[1:]):                                    # 4: between two clear neighbours
            a, b = int(p["box"][2]) + 8, int(q["box"][0]) - 8
            i, j = int(p["index"]), int(q["index"])
            gap = any(i < g <= j for g in edition[key].get("gap_before") or [])
            if j == i + 1 and p["ink"] == q["ink"] == "clear" and 12 <= b - a < 260 and not gap:
                y0, y1 = int(max(p["box"][1], q["box"][1])), int(min(p["box"][3], q["box"][3]))
                out[y0:y1, a:b] = np.where(boxes[y0:y1, a:b], out[y0:y1, a:b], 4)

    # Long stems reach into the space between lines even where the map does not show them. The text says where they are;
    # when such a letter was not placed, the whole stretch between its neighbours is left unknown.
    for key, (y, first, last) in centre.items():
        if key not in edition:
            continue
        have = {int(r["index"]): r["box"] for r in placed.get(key, [])}
        for i, letter in enumerate(edition[key]["letters"]):
            if letter not in LONG:
                continue
            if i in have:
                a, b = have[i][0] - 30, have[i][2] + 30
            else:
                before, after = [have[k][2] for k in have if k < i], [have[k][0] for k in have if k > i]
                a, b = max(before) - 10 if before else first - 160, min(after) + 10 if after else last + 160
            a, b = max(int(a), 0), min(int(b), width)
            if b > a:
                middle = float(np.mean(y[a:b]))
                z = out[max(int(middle - (260 if letter in LONG_BOTH else 0)), 0):int(middle + 270), a:b]
                z[z == 2] = 0

    far = distance_transform_edt(~ink)
    out[boxes & ~ink] = 0
    out[clear & ~ink & (ink_map < 30) & (far > 8)] = 5
    out[(out > 1) & (far < 8)] = 0
    out[ink] = np.where(ink_map[ink] >= SURE, 1, 6)
    out[ink_map <= 3] = 0                                                   # no papyrus
    return out


def drop_disagreed(out, places):
    """Unknown, where the team drew the opposite by hand"""
    y, x = np.nonzero(np.hypot(*np.mgrid[-AROUND:AROUND + 1, -AROUND:AROUND + 1]) <= AROUND)
    for place in places:
        points = np.array(place["points_yx"])
        near = (points[:, None] + np.stack([y, x], -1) - AROUND).reshape(-1, 2)
        near = near[((near >= 0) & (near < out.shape)).all(-1)]
        here = tuple(near.T)
        wrong = out[here] == 1 if place["team_says"] == "no_ink" else (out[here] >= 2) & (out[here] <= 5)
        out[tuple(near[wrong].T)] = 0


def drop_other_letters(labels, letters, canvases):
    """No ink becomes unknown under the letters of the segments that overlap this one"""
    surfaces, places = {s: Surface(s, "2.399um") for s in labels}, {}
    for s in labels:                                                        # points every 77 um inside every box, in the scan
        spots = []
        for r in (r for line in letters[s].values() for r in line):
            x0, y0, x1, y1 = r["box"]
            spots.append(np.stack(np.meshgrid(np.arange(y0 - 4, y1 + 5, 4), np.arange(x0 - 4, x1 + 5, 4), indexing="ij"), -1).reshape(-1, 2))
        position = np.concatenate(spots) * 8 * np.array(surfaces[s].known.shape) / np.array(canvases[s])
        point, good = surfaces[s].at(position, np.zeros(len(position)))
        places[s] = point[good]
    dropped = 0
    for s, out in labels.items():
        low, high = (f(surfaces[s].grid[surfaces[s].known], 0) for f in (np.min, np.max))
        under = np.zeros(out.shape, bool)
        for t in labels:
            near = places[t][((places[t] > low - 25) & (places[t] < high + 25)).all(-1)] if t != s else []
            if len(near):
                position, depth, found = surfaces[s].find(near)
                y, x = np.floor(position[found & (np.abs(depth) <= 25)] * np.array(canvases[s]) / 8 / np.array(surfaces[s].known.shape)).astype(int).T
                under[np.clip(y, 0, out.shape[0] - 1), np.clip(x, 0, out.shape[1] - 1)] = True
        wrong = binary_dilation(under, np.ones((7, 7))) & (out >= 2) & (out <= 5)
        out[wrong] = 0
        dropped += int(wrong.sum())
    print(f"no ink set to unknown under letters of an overlapping segment: {dropped * CM2:.2f} cm2")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--maps", type=Path, required=True)
    a = p.parse_args()
    letters, lines, edition = load()
    disagreed = json.load(open(ROOT / "data/team_disagrees.json"))
    (ROOT / "labels").mkdir(exist_ok=True)
    old = ROOT / "data/labels_summary.json"                                 # canvas of the official surface volume, level 0
    done = {}
    summary = {"pixel_um": 19.192, "canvas_2399nm": json.load(open(old))["canvas_2399nm"], "segments": {}}
    for segment in sorted(letters):
        ink_map = np.asarray(Image.open(next(a.maps.glob(f"{segment}__*ds8.jpg"))).convert("L"))
        out = label(ink_map, letters[segment], lines[segment], edition)
        drop_disagreed(out, [d for d in disagreed if d["segment"] == segment])
        done[segment] = out
    drop_other_letters(done, letters, summary["canvas_2399nm"])
    for segment, out in done.items():
        Image.fromarray(out).save(ROOT / "labels" / f"{segment}.png", optimize=True)
        summary["segments"][segment] = {n: round(float((out == k).sum() * CM2), 2) for k, n in KINDS.items()}
        print(segment, summary["segments"][segment], flush=True)
    total = {n: sum(float((out == k).sum() * CM2) for out in done.values()) for k, n in KINDS.items()}
    summary["total_cm2"] = {n: round(v, 1) for n, v in total.items()}
    summary["no_ink_cm2"] = round(sum(v for n, v in total.items() if n not in ("ink", "stroke_edge")), 1)
    json.dump(summary, open(ROOT / "data/labels_summary.json", "w"), indent=1)
    print(summary["total_cm2"])


if __name__ == "__main__":
    main()
