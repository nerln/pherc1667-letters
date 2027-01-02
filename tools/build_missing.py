"""The letters that were read but not placed, and places where nothing is written. Version 2 of the package.

    python tools/build_missing.py validate                                      the error test alone, prints the table
    python tools/build_missing.py build --maps MAPS --surfaces SURF [--surfaces-791 SURF791]

MAPS       the official ink maps at 1/8 size, as for build.py
SURF       the official surfaces in the 2.399 um scan, one folder per segment (w018/x.tif, y.tif, z.tif), as for build.py
SURF791    the same in the 7.91 um scan (optional: without it x_791um, y_791um and z_791um stay empty)

data/letters.csv holds 1,571 of the 1,764 letters that the papyrologists read (certain, uncertain or above the line; one
of the 24 letters). This script writes the other 193 to data/missing_letters.csv, each with a predicted place, and up to 2,000
windows of blank papyrus to data/blanks.csv. Nothing that exists is changed. data/missing_summary.json has the counts and the error test.

Where a missing letter lies. A line is a row of letters. Centre to centre, two neighbours are one half advance of each apart
(one number per letter of the alphabet, one for an unreadable trace), plus one unit for every dot that the edition puts in a
lacuna between them. Each column on each segment has its own scale, because the sheets were flattened differently. The
numbers are fitted on the placed letters. Then, on every segment that shows the line:
  between_neighbours  between two placed letters of the line: spread over the distance between them in proportion to advances
  line_end            before the first or after the last placed letter: counted from the nearest one at the scale of the column
  whole_line          no letter of the line placed on this segment: from the left edge of the column and the lines above and below
Across the line the place comes from the centre line of the line (data/lines.json) plus the usual offset of that letter.

How wrong that is comes from the same method run on letters that ARE placed: one is hidden, or a run of them, or the end of
a line, or a whole line, and predicted from the rest; the error is the distance to the box that was drawn (which is itself a
drawing). It is counted along and across the line, in mm on the map (1 pixel = 2.399 um). error_mm is the 90th percentile of the
distance for letters in the same situation. Whole lines cannot be predicted to within half a letter, and those letters are
listed with the place left empty.

Blank windows. Squares of the size score_map.py reads every letter in (WINDOW_MM): at least 97% of their pixels carry labels 2
(between lines) or 3 (between columns), where the published text says nothing is written; the official map covers all of them;
they do not touch any letter box, drawn or predicted, of this or (through the scan, within 0.7 mm) of another segment; two of them overlap by
at most 10% of their area, and windows of two segments are at least 0.9 sides apart in the scan. As many as fit are
packed into each segment, and if more than 2,000 fit, 2,000 are drawn from them with a fixed seed, in proportion to the segments.
x, y, z is the centre of the window.

Needs numpy, scipy and Pillow.
"""
import argparse
import csv
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score_map import WINDOW_MM  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parent.parent
MM = 2.399e-3                                       # one map pixel, in mm
GREEK = set("ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ")
READ = ("certain", "uncertain", "above_line")       # what the papyrologists read
WHOLE_LINE_LIMIT = 1.5                              # mm, 90th percentile along the line: half a letter
BLANKS, SEED = 2000, 2027                           # most windows kept, random seed
CANVAS_SHARE = 0.97                                 # share of a blank window that must carry label 2 or 3
MOST_OVERLAP = 0.10                                 # share of its area a blank may have in common with another
CARRY = 300                                         # voxels (0.7 mm): how far a letter of another segment may lie from a
                                                    # surface and still count (two segments of one sheet do not coincide)
STEP = 2                                            # the windows are tried every STEP pixels of the labels
FIELDS = ("column line index letter state segment box_x0 box_y0 box_x1 box_y1 x y z x_791um y_791um z_791um "
          "from nearest_drawn_mm error_mm on_map").split()
BETWEEN = ((1, 1), (2, 2), (3, 3), (4, 7), (8, 99))                     # runs of missing letters, as hidden in the test
ENDS = ((1, 1), (2, 2), (3, 3), (4, 4), (5, 6), (7, 9), (10, 99))       # letters from the nearest placed one


def short(segment):
    return re.search(r"-(w\d+)_", segment)[1]


def lost_dots(text):
    """Unreadable places that the edition puts inside square brackets, counted before each letter of the line: {index: n}.
    Only these dots are not in the string of letters; the ones outside brackets are, as traces."""
    inside, n, out, chars = False, 0, defaultdict(int), list(text)
    for i, ch in enumerate(chars):
        if ch in "[]":
            inside = ch == "["
        elif ch == "\u0323":
            if i == 0 or chars[i - 1] in " []":
                if inside:
                    out[n] += 1
                else:
                    n += 1
        elif unicodedata.category(ch) in ("Ll", "Lu", "Lo"):
            n += 1
    return n, dict(out)


def load():
    """(edition, placed, lines, segments)

    edition[column, line]          letters, states, lost (dots in a lacuna before each index)
    placed[short, column, line]    {index: box (x0, y0, x1, y1) in map pixels}
    lines[short, column, line]     centre line, [(x, y)] in map pixels
    segments                       {short name: full name}
    """
    edition = {}
    for e in json.load(open(ROOT / "data/edition_lines.json", encoding="utf-8")):
        n, lost = lost_dots(e["text"])
        edition[e["column"], e["line"]] = {"letters": e["letters"], "states": e["states"],
                                           "lost": {k: v for k, v in lost.items() if k <= len(e["letters"])}}
    placed, segments = defaultdict(dict), {}
    for r in csv.DictReader(open(ROOT / "data/letters.csv", encoding="utf-8")):
        segments[short(r["segment"])] = r["segment"]
        box = tuple(float(r[k]) for k in ("box_x0", "box_y0", "box_x1", "box_y1"))
        placed[short(r["segment"]), int(r["column"]), int(r["line"])][int(r["index"])] = box
    lines = {}
    for r in json.load(open(ROOT / "data/lines.json")):
        segments[short(r["segment"])] = r["segment"]
        lines[short(r["segment"]), r["column"], r["line"]] = [(x * 8, y * 8) for x, y in r["points"]]
    return edition, dict(placed), lines, segments


def centre(box):
    return np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2])


def ruler(params, e):
    """Where the centre of every letter of a line lies on a ruler of half advances (pixels at scale 1)"""
    h, u, lost = params["h"], params["u"], e["lost"]
    half = [0. if (s == "above_line" and c == "·") else h[c] for c, s in zip(e["letters"], e["states"])]
    out, at = [], lost.get(0, 0) * u
    for i, w in enumerate(half):
        at += (half[i - 1] + lost.get(i, 0) * u if i else 0) + w
        out.append(at)
    return np.array(out)


def fit(placed, edition, rounds=6):
    """Half advances h per letter (and for a trace), the unit u of a lacuna dot, and the scale of every (segment, column).
    Returns the parameters, the scale, and for each pair of placed neighbours its ratio to the ruler, for leaving a line out."""
    letters = sorted(GREEK) + ["·"]
    col = {c: i for i, c in enumerate(letters)}
    width = defaultdict(list)
    for (s, c, n), boxes in placed.items():
        for i, b in boxes.items():
            width[edition[c, n]["letters"][i]].append(b[2] - b[0])
    prior = np.array([0.5 * np.median(width[c]) if width[c] else 800. for c in letters] + [900.])
    rows = []
    for (s, c, n), boxes in placed.items():
        idx = sorted(boxes)
        rows += [(s, c, n, i, j, centre(boxes[j])[0] - centre(boxes[i])[0]) for i, j in zip(idx, idx[1:])
                 if centre(boxes[j])[0] > centre(boxes[i])[0]]
    design = np.zeros((len(rows), len(letters) + 1))
    for r, (s, c, n, i, j, dx) in enumerate(rows):
        e = edition[c, n]
        for m in range(i, j + 1):
            if not (e["states"][m] == "above_line" and e["letters"][m] == "·"):
                design[r, col[e["letters"][m]]] += 1. if m in (i, j) else 2.
            if m > i:
                design[r, -1] += e["lost"].get(m, 0)
    dx, cs = np.array([r[5] for r in rows]), [(r[0], r[1]) for r in rows]
    scale, keep = {x: 1. for x in set(cs)}, np.ones(len(rows), bool)
    for _ in range(rounds):                                             # alternate: advances given scales, scales given advances
        k = np.array([scale[x] for x in cs])
        a = np.vstack([(design * k[:, None])[keep], 2 * np.eye(len(letters) + 1)])
        theta = np.linalg.lstsq(a, np.concatenate([dx[keep], 2 * prior]), rcond=None)[0]
        ratio = dx / np.maximum(design @ theta, 1e-9)
        for x in scale:
            sel = [t for t in range(len(rows)) if cs[t] == x and keep[t]]
            scale[x] = float(np.median(ratio[sel])) if sel else 1.
        mean = np.mean(list(scale.values()))
        scale = {x: v / mean for x, v in scale.items()}
        err = dx - (design @ theta) * np.array([scale[x] for x in cs])
        keep = np.abs(err) < 3.5 * 1.4826 * np.median(np.abs(err - np.median(err)))
    params = {"h": dict(zip(letters, map(float, theta[:-1]))), "u": float(theta[-1])}
    ratios = defaultdict(list)
    for t, (s, c, n, i, j, d) in enumerate(rows):
        ratios[s, c].append((n, float(ratio[t]) / float(np.mean(list(scale.values())))))
    return params, scale, ratios


class Model:
    """What the placed letters say: advances, scales, the size of each letter's box and where its centre lies on the line"""

    def __init__(self, placed, edition, lines):
        self.edition, self.placed, self.lines = edition, placed, lines
        self.params, self.scale, self.ratios = fit(placed, edition)
        self.rulers = {k: ruler(self.params, e) for k, e in edition.items()}
        size, off = defaultdict(list), defaultdict(list)
        for (s, c, n), boxes in placed.items():
            for i, b in boxes.items():
                ch = edition[c, n]["letters"][i]
                size[ch].append((b[2] - b[0], b[3] - b[1]))
                x, y = centre(b)
                off[ch].append(y - line_at(lines[s, c, n], x))
        self.size = {ch: np.median(v, 0) for ch, v in size.items()}
        self.off = {ch: float(np.median(v)) for ch, v in off.items()}
        self.off0 = float(np.median(np.concatenate(list(off.values()))))
        self.size0 = np.median(np.concatenate(list(size.values())), 0)

    def k(self, s, c, without=None):
        """Scale of a column on a segment, leaving one line out (for the test)"""
        v = [r for n, r in self.ratios[s, c] if n != without]
        return float(np.median(v)) if v else self.scale.get((s, c), 1.)


def line_at(points, x):
    """y of a centre line at x, continued along its first or last stretch beyond its ends"""
    p, x = np.asarray(points, float), np.asarray(x, float)
    y = np.interp(x, p[:, 0], p[:, 1])
    if len(p) > 1:
        lo, hi = (p[1, 1] - p[0, 1]) / (p[1, 0] - p[0, 0]), (p[-1, 1] - p[-2, 1]) / (p[-1, 0] - p[-2, 0])
        y = np.where(x < p[0, 0], p[0, 1] + lo * (x - p[0, 0]), y)
        y = np.where(x > p[-1, 0], p[-1, 1] + hi * (x - p[-1, 0]), y)
    return float(y) if y.ndim == 0 else y


def slope_at(points, x):
    p = np.asarray(points, float)
    i = int(np.clip(np.searchsorted(p[:, 0], x) - 1, 0, len(p) - 2))
    return (p[i + 1, 1] - p[i, 1]) / (p[i + 1, 0] - p[i, 0])


def along(model, s, c, n, boxes, m, k):
    """x of the centre of letter m of a line, from the placed boxes (a dict), and how it was found: (x, from, distance in letters)"""
    ruler_, idx = model.rulers[c, n], sorted(boxes)
    left, right = [i for i in idx if i < m], [i for i in idx if i > m]
    if left and right:
        a, b = left[-1], right[0]
        x0, x1 = centre(boxes[a])[0], centre(boxes[b])[0]
        return x0 + (x1 - x0) * (ruler_[m] - ruler_[a]) / (ruler_[b] - ruler_[a]), "between_neighbours", min(m - a, b - m)
    near = left[-1] if left else right[0]
    return centre(boxes[near])[0] + k * (ruler_[m] - ruler_[near]), "line_end", abs(m - near)


def left_edge(model, s, c, n, skip=True):
    """Where the ruler of line n starts on segment s, from the other lines of the column: a line fitted through them"""
    pts = []
    for (s2, c2, n2), boxes in model.placed.items():
        if (s2, c2) == (s, c) and not (skip and n2 == n):
            k = model.k(s, c, n2 if skip else None)
            pts.append((n2, np.median([centre(b)[0] - k * model.rulers[c, n2][i] for i, b in boxes.items()])))
    if not pts:
        return None
    if len(pts) < 3 or np.ptp([p[0] for p in pts]) < 2:
        return float(np.median([p[1] for p in pts]))
    nn, aa = np.array(pts).T
    slope = np.median([(aa[j] - aa[i]) / (nn[j] - nn[i]) for i in range(len(nn)) for j in range(i + 1, len(nn)) if nn[i] != nn[j]])
    return float(np.median(aa - slope * nn) + slope * n)


def across_whole_line(model, s, c, n, x, skip=True):
    """y of line n at x from the centre lines of the lines above and below on the same segment (its own one is not used)"""
    known = sorted(n2 for (s2, c2, n2) in model.lines if (s2, c2) == (s, c) and n2 != n)
    if not known:
        return None
    pitch = [np.median(line_at(model.lines[s, c, b], x) - line_at(model.lines[s, c, a], x)) / (b - a)
             for a, b in zip(known, known[1:]) if b - a == 1]
    pitch = float(np.median(pitch)) if pitch else 370.
    above, below = [m for m in known if m < n], [m for m in known if m > n]
    ya = line_at(model.lines[s, c, above[-1]], x) if above else None
    yb = line_at(model.lines[s, c, below[0]], x) if below else None
    if above and below:
        return ya + (yb - ya) * (n - above[-1]) / (below[0] - above[-1])
    return ya + (n - above[-1]) * pitch if above else yb - (below[0] - n) * pitch


def box_at(model, letter, x, y, k):
    w, h = model.size.get(letter, model.size0) * np.array([k, 1.])
    return x - w / 2, y - h / 2, x + w / 2, y + h / 2


def distance_errors(model, s, c, n, m, hidden_box, x, y, points):
    """(along, across) in pixels between a predicted centre and the drawn one"""
    cx, cy = centre(hidden_box)
    theta = np.arctan(slope_at(points, x))
    dx, dy = cx - x, cy - y
    return dx * np.cos(theta) + dy * np.sin(theta), -dx * np.sin(theta) + dy * np.cos(theta)


def test(model):
    """Hide letters that are placed and predict them the same way. Returns a list of (kind, run or distance, along, across) in mm,
    where kind is between_neighbours, line_end or whole_line"""
    out = []
    for (s, c, n), boxes in model.placed.items():
        e, idx, pts = model.edition[c, n], sorted(boxes), model.lines[s, c, n]
        k = model.k(s, c, n)

        def hide(hidden, kind, run):
            rest = {i: boxes[i] for i in idx if i not in hidden}
            if not rest:
                return
            for m in hidden:
                x, frm, d = along(model, s, c, n, rest, m, k)
                if frm != kind:
                    continue
                y = line_at(pts, x) + model.off.get(e["letters"][m], model.off0)
                a, b = distance_errors(model, s, c, n, m, boxes[m], x, y, pts)
                out.append((kind, run if kind == "between_neighbours" else d, a * MM, b * MM))

        for r in range(1, 11):                                          # a run of r placed letters, with placed ones on both sides
            for a in idx:
                w = set(range(a, a + r))
                if w <= set(idx) and idx[0] < a and a + r - 1 < idx[-1]:
                    hide(w, "between_neighbours", r)
        for r in range(1, 15):                                          # the last r, or the first r, placed letters
            hide(set(idx[-r:]), "line_end", r)
            hide(set(idx[:r]), "line_end", r)
        edge = left_edge(model, s, c, n)                                # the whole line, from the column and the lines around it
        if edge is not None and len([1 for key in model.lines if key[:2] == (s, c) and key[2] != n]):
            for m in idx:
                x = edge + k * model.rulers[c, n][m]
                y = across_whole_line(model, s, c, n, x)
                if y is not None:
                    y += model.off.get(e["letters"][m], model.off0)
                    a, b = distance_errors(model, s, c, n, m, boxes[m], x, y, model.lines[s, c, n])
                    out.append(("whole_line", 0, a * MM, b * MM))
    return out


def summarise(errors):
    """Median and 90th percentile, along, across and the distance, for each situation and each bucket of run or distance"""
    table = {}
    for kind, buckets in (("between_neighbours", BETWEEN), ("line_end", ENDS), ("whole_line", ((0, 0),))):
        for lo, hi in buckets:
            rows = np.array([(a, b) for k, d, a, b in errors if k == kind and lo <= d <= hi])
            if len(rows):
                dist = np.hypot(rows[:, 0], rows[:, 1])
                q = lambda v, p: round(float(np.percentile(np.abs(v), p)), 2)
                table[f"{kind}:{lo}-{hi}"] = {"n": len(rows), "along_median": q(rows[:, 0], 50), "along_p90": q(rows[:, 0], 90),
                                              "across_median": q(rows[:, 1], 50), "across_p90": q(rows[:, 1], 90),
                                              "distance_median": q(dist, 50), "distance_p90": q(dist, 90)}
    return table


def bucket(kind, d):
    for lo, hi in {"between_neighbours": BETWEEN, "line_end": ENDS}[kind]:
        if lo <= d <= hi:
            return f"{kind}:{lo}-{hi}"


def missing(edition, placed):
    """The letters read and not placed on any segment: [(column, line, index)]"""
    have = defaultdict(set)
    for (s, c, n), boxes in placed.items():
        have[c, n] |= set(boxes)
    return [(c, n, i) for (c, n), e in sorted(edition.items()) for i, (ch, st) in enumerate(zip(e["letters"], e["states"]))
            if st in READ and ch in GREEK and i not in have[c, n]]


def predict(model, table):
    """One record per missing letter and segment that shows its line (or, if no segment does, every segment of its column).
    The place of a whole line is kept in the record, but published only if the test allows it."""
    records = []
    for c, n, i in missing(model.edition, model.placed):
        e = model.edition[c, n]
        seen = {s for (s, c2, n2) in list(model.placed) + list(model.lines) if (c2, n2) == (c, n)}
        seen = seen or {s for (s, c2, n2) in model.placed if c2 == c}
        for s in sorted(seen):
            boxes, ch, k = model.placed.get((s, c, n)), e["letters"][i], model.k(s, c)
            rec = {"column": c, "line": n, "index": i, "letter": ch, "state": e["states"][i], "segment": s, "centre": None}
            if boxes:
                x, rec["from"], d = along(model, s, c, n, boxes, i, k)
                run = d if rec["from"] == "line_end" else next_run(boxes, i)
                rec["case"] = bucket(rec["from"], run)
                rec["error_mm"] = table[rec["case"]]["distance_p90"]
                y = line_at(model.lines[s, c, n], x) + model.off.get(ch, model.off0)
                rec["nearest_drawn_mm"] = round(min(np.hypot(*(centre(b) - (x, y))) for b in boxes.values()) * MM, 2)
            else:
                rec["from"], rec["case"], edge = "whole_line", "whole_line:0-0", left_edge(model, s, c, n, skip=False)
                x = None if edge is None else edge + k * model.rulers[c, n][i]
                y = None if x is None else across_whole_line(model, s, c, n, x, skip=False)
                y = None if y is None else y + model.off.get(ch, model.off0)
            if y is not None:
                rec["centre"], rec["box"] = (x, y), box_at(model, ch, x, y, k)
            records.append(rec)
    return records


def next_run(boxes, m):
    """How many letters of the line lie unplaced between the two placed ones that hold letter m"""
    idx = sorted(boxes)
    return min(j for j in idx if j > m) - max(j for j in idx if j < m) - 1


class Surface:
    """The official surface of one segment: a grid of x, y, z in the scan, and the map pixel of each grid point"""

    def __init__(self, folder, name, canvas):
        self.grid = np.stack([np.asarray(Image.open(Path(folder) / name / f"{c}.tif"), np.float32) for c in "xyz"])
        self.canvas, self.tree = canvas, None

    def at(self, points):
        """x, y, z of points (map pixels), None where there is no papyrus. Grid point k lies at k / scale, no half cell."""
        high, wide = self.grid.shape[1:]
        out = []
        for cx, cy in points:
            u, v = cx / self.canvas[1] * wide, cy / self.canvas[0] * high
            i, j = int(np.floor(v)), int(np.floor(u))
            cell = self.grid[:, i:i + 2, j:j + 2]
            if i >= 0 and j >= 0 and cell.shape == (3, 2, 2) and (cell > 0).all():
                weight = np.outer((1 - v + i, v - i), (1 - u + j, u - j))
                out.append([round(float((cell[k] * weight).sum()), 1) for k in range(3)])
            else:
                out.append(None)
        return out

    def find(self, points, reach=60.):
        """Map pixel under points given as x, y, z in the scan: the nearest grid point, None if none lies within reach voxels"""
        if self.tree is None:
            self.nodes = np.argwhere((self.grid > 0).all(0))
            self.tree = cKDTree(self.grid[:, self.nodes[:, 0], self.nodes[:, 1]].T)
        near, node = self.tree.query(points, distance_upper_bound=reach)
        high, wide = self.grid.shape[1:]
        return [None if not np.isfinite(d) else (self.nodes[k][1] * self.canvas[1] / wide, self.nodes[k][0] * self.canvas[0] / high)
                for d, k in zip(near, node)]


def read_map(folder, segment):
    return np.asarray(Image.open(next(Path(folder).glob(f"{segment}__*ds8.jpg"))).convert("L"))


def locate(records, segments, canvas, maps, surfaces, surfaces_791):
    """x, y, z (both scans) and on_map of every record that has a place. on_map: the official map has papyrus under half of the box"""
    for name in sorted({r["segment"] for r in records}):
        full, mine = segments[name], [r for r in records if r["segment"] == name and r["centre"]]
        ink_map, surface = read_map(maps, full), Surface(surfaces, name, canvas[full])
        old = Surface(surfaces_791, name, canvas[full]) if surfaces_791 else None
        ratio = np.array(ink_map.shape) / np.array(canvas[full])
        for r, p in zip(mine, surface.at([r["centre"] for r in mine])):
            (x0, y0, x1, y1), r["xyz"] = r["box"], p
            r["xyz791"] = old.at([r["centre"]])[0] if old else None
            a = np.clip(np.array([y0, x0]) * ratio, 0, ink_map.shape).astype(int)
            b = np.clip(np.array([y1, x1]) * ratio, 0, ink_map.shape).astype(int)
            patch = ink_map[a[0]:b[0], a[1]:b[1]]
            r["on_map"] = int(patch.size > 0 and (patch > 3).mean() >= 0.5)


def missing_rows(records, publish_whole, segments):
    """The rows of data/missing_letters.csv"""
    rows = []
    for r in records:
        row = {k: r.get(k, "") for k in ("column", "line", "index", "letter", "state", "from")} | {"segment": segments[r["segment"]]}
        if r["centre"] and (r["from"] != "whole_line" or publish_whole):
            row |= dict(zip(("box_x0", "box_y0", "box_x1", "box_y1"), (int(round(v)) for v in r["box"])))
            row |= dict(zip("xyz", r["xyz"] or [""] * 3)) | dict(zip(("x_791um", "y_791um", "z_791um"), r["xyz791"] or [""] * 3))
            row |= {k: r.get(k, "") for k in ("nearest_drawn_mm", "error_mm", "on_map")}
        rows.append(row)
    return sorted(rows, key=lambda r: (r["column"], r["line"], r["index"], r["segment"]))


def whole_line_fails(table):
    return table["whole_line:0-0"]["along_p90"] > WHOLE_LINE_LIMIT


def write_csv(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def letter_boxes(name, model, records, segments, canvas, surfaces):
    """Every letter box that a blank must not touch on segment `name`, in map pixels: the placed and the predicted ones on
    this segment, and those of the other segments, carried over through the scan"""
    out = [b for (s, c, n), boxes in model.placed.items() if s == name for b in boxes.values()]
    own = Surface(surfaces, name, canvas[segments[name]])
    others = [r for r in csv.DictReader(open(ROOT / "data/letters.csv", encoding="utf-8")) if r["segment"] != segments[name] and r["x"]]
    for r, spot in zip(others, own.find(np.array([[float(r[c]) for c in "xyz"] for r in others]), CARRY)):
        if spot:
            w, h = float(r["box_x1"]) - float(r["box_x0"]), float(r["box_y1"]) - float(r["box_y0"])
            out.append((spot[0] - w / 2, spot[1] - h / 2, spot[0] + w / 2, spot[1] + h / 2))
    for r in records:
        if not r["centre"]:
            continue
        if r["segment"] == name:
            out.append(r["box"])
        elif r["xyz"]:
            spot = own.find(np.array([r["xyz"]]), CARRY)[0]
            if spot:
                w, h = r["box"][2] - r["box"][0], r["box"][3] - r["box"][1]
                out.append((spot[0] - w / 2, spot[1] - h / 2, spot[0] + w / 2, spot[1] + h / 2))
    return out


def window_sums(mask, n):
    """Number of True pixels in the n x n square whose top left corner is each pixel (squares that fit in the mask)"""
    c = np.zeros((mask.shape[0] + 1, mask.shape[1] + 1), np.int64)
    np.cumsum(np.cumsum(mask, 0, dtype=np.int64), 1, out=c[1:, 1:])
    return c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]


def fit_blanks(lab, ink_map, boxes, surface, canvas, rng, taken):
    """As many blank windows as a greedy packing puts on one segment, going row by row or in random order, whichever fits more.
    `taken` holds the centres (x, y, z) of the windows of the segments already done: the same papyrus is not used twice."""
    ratio = np.array(lab.shape) / np.array(canvas)
    step = np.array([1 / ratio[0], 1 / ratio[1]])                       # map pixels in one pixel of the labels
    side = WINDOW_MM * 1000 / 2.399
    n = int(np.ceil(side * ratio[0]))
    if min(lab.shape) < n:
        return []
    letter = np.zeros(lab.shape, bool)
    for x0, y0, x1, y1 in boxes:
        a = np.floor(np.array([y0, x0]) * ratio).astype(int)
        b = np.ceil(np.array([y1, x1]) * ratio).astype(int)
        letter[max(a[0], 0):max(b[0], 0), max(a[1], 0):max(b[1], 0)] = True
    valid = ((window_sums((lab == 2) | (lab == 3), n) >= CANVAS_SHARE * n * n) & (window_sums(ink_map > 3, n) == n * n)
             & (window_sums(letter, n) == 0))
    spots = np.argwhere(valid[::STEP, ::STEP]) * STEP
    reach = int(np.ceil(side / step.min()))
    d = np.arange(-reach, reach + 1)
    close = (np.maximum(side - np.abs(d * step[0]), 0)[:, None] * np.maximum(side - np.abs(d * step[1]), 0)[None, :]
             > MOST_OVERLAP * side * side)

    def pack(order):
        blocked, found = np.zeros((lab.shape[0] + 2 * reach, lab.shape[1] + 2 * reach), bool), []
        for y, x in order:
            if blocked[y + reach, x + reach]:
                continue
            x0, y0 = int(round(x * step[1])), int(round(y * step[0]))
            x1, y1 = x0 + int(round(side)), y0 + int(round(side))
            xyz = surface.at([((x0 + x1) / 2, (y0 + y1) / 2)])[0]
            if xyz is None or (len(taken) and np.linalg.norm(taken - xyz, axis=1).min() < (1 - MOST_OVERLAP) * side):
                continue                                                # one voxel of the 2.399 um scan is one map pixel
            blocked[y:y + 2 * reach + 1, x:x + 2 * reach + 1] |= close
            z = np.s_[y:y + n, x:x + n]
            share = np.bincount(lab[z].ravel(), minlength=7)
            found.append({"kind": "between_lines" if share[2] >= share[3] else "between_columns",
                          "box_x0": x0, "box_y0": y0, "box_x1": x1, "box_y1": y1,
                          "x": xyz[0], "y": xyz[1], "z": xyz[2], "ink_share": round(float((ink_map[z] >= 128).mean()), 4)})
        return found

    return max(pack(spots), pack(rng.permutation(spots)), key=len)


def build_blanks(model, records, segments, canvas, maps, labels, surfaces):
    """(rows of data/blanks.csv, how many windows fit and were kept per segment)"""
    rng, fits = np.random.default_rng(SEED), {}
    for name, full in sorted(segments.items()):
        if not (Path(labels) / f"{full}.png").exists():
            continue
        lab = np.asarray(Image.open(Path(labels) / f"{full}.png"))
        boxes = letter_boxes(name, model, records, segments, canvas, surfaces)
        taken = np.array([[b["x"], b["y"], b["z"]] for v in fits.values() for b in v])
        fits[name] = fit_blanks(lab, read_map(maps, full), boxes, Surface(surfaces, name, canvas[full]), canvas[full], rng, taken)
        print(name, "fit", len(fits[name]), flush=True)
    total = sum(map(len, fits.values()))
    keep = min(total, BLANKS)
    share = {k: keep * len(v) / total for k, v in fits.items()}
    count = {k: int(v) for k, v in share.items()}
    for k in sorted(share, key=lambda k: share[k] - count[k], reverse=True)[:keep - sum(count.values())]:
        count[k] += 1
    rows = [{"segment": segments[k]} | fits[k][i] for k in sorted(fits) for i in sorted(rng.choice(len(fits[k]), count[k], replace=False))]
    return rows, {k: {"fit": len(v), "kept": count[k]} for k, v in fits.items()}


def contact_sheet(path, model, rows, blanks, segments, maps, canvas, seed=SEED):
    """48 random predicted places and 48 random blanks on the official map (dark is ink), for a look, not for the package"""
    from PIL import ImageDraw
    rng = np.random.default_rng(seed)
    placed = [r for r in rows if r.get("box_x0") not in ("", None)]
    pick = [("place", placed[i]) for i in rng.choice(len(placed), 48, replace=False)] + \
           [("blank", blanks[i]) for i in rng.choice(len(blanks), min(48, len(blanks)), replace=False)]
    full_name = {v: k for k, v in segments.items()}
    open_maps, cells = {}, []
    for kind, r in pick:
        name = full_name[r["segment"]]
        if name not in open_maps:
            open_maps[name] = read_map(maps, r["segment"])
        ink_map, ratio = open_maps[name], np.array(open_maps[name].shape) / np.array(canvas[r["segment"]])
        x0, y0, x1, y1 = (r[k] for k in ("box_x0", "box_y0", "box_x1", "box_y1"))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        half = np.array([270., 270.])                                   # map pixels of 1/8: 5.2 mm each side of the centre
        a = np.clip(np.array([cy * ratio[0], cx * ratio[1]]).astype(int) - half.astype(int), 0, None)
        crop = ink_map[a[0]:a[0] + 2 * int(half[1]), a[1]:a[1] + 2 * int(half[0])]
        img = Image.fromarray(255 - crop).convert("RGB")
        img = img.resize((2 * int(half[0]) // 2, 2 * int(half[1]) // 2))
        d = ImageDraw.Draw(img)
        bx = [(x0 * ratio[1] - a[1]) / 2, (y0 * ratio[0] - a[0]) / 2, (x1 * ratio[1] - a[1]) / 2, (y1 * ratio[0] - a[0]) / 2]
        d.rectangle(bx, outline=(220, 30, 30) if kind == "place" else (30, 90, 220), width=2)
        label = f"{r['letter']} {r['column']}.{r['line']}.{r['index']} {r['from']} {r.get('error_mm', '')}" if kind == "place" \
            else f"{r['kind']} ink {r['ink_share']}"
        d.text((3, 2), label, fill=(0, 0, 0))
        cells.append(img)
    w, h = cells[0].size
    sheet = Image.new("RGB", (8 * w, 12 * h), (255, 255, 255))
    for n, img in enumerate(cells):
        sheet.paste(img, ((n % 8) * w, (n // 8) * h))
    sheet.save(path)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=("validate", "build"))
    p.add_argument("--maps", type=Path)
    p.add_argument("--surfaces", type=Path)
    p.add_argument("--surfaces-791", type=Path)
    p.add_argument("--labels", type=Path, default=ROOT / "labels")
    p.add_argument("--sheet", type=Path, help="write a contact sheet of 48 predicted places and 48 blanks here")
    a = p.parse_args()
    edition, placed, lines, segments = load()
    model = Model(placed, edition, lines)
    table = summarise(test(model))
    for k, v in table.items():
        print(k, v)
    if a.command == "validate":
        return
    canvas = json.load(open(ROOT / "data/labels_summary.json"))["canvas_2399nm"]
    records = predict(model, table)
    locate(records, segments, canvas, a.maps, a.surfaces, a.surfaces_791)
    rows = missing_rows(records, not whole_line_fails(table), segments)
    write_csv(ROOT / "data/missing_letters.csv", rows, FIELDS)
    blanks, areas = build_blanks(model, records, segments, canvas, a.maps, a.labels, a.surfaces)
    write_csv(ROOT / "data/blanks.csv", blanks, "segment kind box_x0 box_y0 box_x1 box_y1 x y z ink_share".split())
    summary = {"letters_read": sum(1 for e in edition.values() for c, s in zip(e["letters"], e["states"]) if s in READ and c in GREEK),
               "missing_letters": len(missing(edition, placed)), "rows": len(rows), "errors_mm": table,
               "whole_line_place_published": not whole_line_fails(table), "window_mm": WINDOW_MM,
               "blanks_by_segment": areas, "blanks_fit": sum(v["fit"] for v in areas.values()), "blanks": len(blanks)}
    json.dump(summary, open(ROOT / "data/missing_summary.json", "w"), indent=1)
    if a.sheet:
        contact_sheet(a.sheet, model, rows, blanks, segments, a.maps, canvas)


if __name__ == "__main__":
    main()
