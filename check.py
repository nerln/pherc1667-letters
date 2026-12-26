"""Check the package using only its own files: python check.py

Standard library only; the 3D strokes in stos/ are checked too if pyarrow is installed. Prints a short report. Exits 1 if
something is wrong."""
import csv
import json
import sys
from collections import defaultdict
from itertools import combinations
from math import dist
from pathlib import Path
from statistics import median

DATA = Path(__file__).resolve().parent / "data"
errors = []


def error(text):
    errors.append(text)


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def number(text):
    return float(text) if text else None


rows = list(csv.DictReader(open(DATA / "letters.csv", encoding="utf-8")))
grouped, edition, summary = load("letters.json"), load("edition_lines.json"), load("summary.json")
maps = {m["segment"]: m for m in grouped["maps"]}
um = grouped["voxel_um"]
for r in rows:
    r.update({k: int(r[k]) for k in ("column", "line", "index")})
    r["box"] = [int(r[k]) for k in ("box_x0", "box_y0", "box_x1", "box_y1")]
    r["xyz"] = [number(r[k]) for k in "xyz"] if r["x"] else None
    r["xyz_791um"] = [number(r[k]) for k in ("x_791um", "y_791um", "z_791um")] if r["x_791um"] else None
name = lambda r: f"{r['segment'].split('_')[0]} column {r['column']} line {r['line']} letter {r['index']} {r['letter']}"

# 2. The two letter files hold the same letters
key = lambda segment, r: (segment, r["column"], r["line"], r["index"])
a = {key(r["segment"], r): (r["letter"], r["box"], r["xyz"], r["xyz_791um"]) for r in rows}
b = {key(s, l): (l["letter"], [l["bbox"][0], l["bbox"][1], l["bbox"][0] + l["bbox"][2], l["bbox"][1] + l["bbox"][3]], l["xyz"], l["xyz_791um"])
     for s, m in maps.items() for l in m["letters"]}
if len(a) != len(rows):
    error(f"{len(rows) - len(a)} letters appear twice on the same segment")
if a != b:
    error("letters.csv and letters.json do not hold the same letters")

# 2b. The outside reader's answers and the boxes on the 38.4 um grid belong to these letters
seen = {(r["segment"], r["column"], r["line"], r["index"]): r for r in rows if r["state"] != "trace" and r["ink"] in ("clear", "damaged")}
answers = {(r["segment"], int(r["column"]), int(r["line"]), int(r["index"])): r for r in csv.DictReader(open(DATA / "reader.csv", encoding="utf-8"))}
if seen.keys() != answers.keys() or any(answers[k][f] != r[f] for k, r in seen.items() for f in ("letter", "ink")):
    error("reader.csv and letters.csv do not hold the same letters")
small = {(b["segment"], b["column"], b["line"], b["index"]): (b["letter"], b["box"]) for b in load("boxes_38um.json")["boxes"]}
if small != {(k[0].split("_")[0].split("-")[1], *k[1:]): (r["letter"], [round(r["box"][i] / 16) for i in (1, 3, 0, 2)]) for k, r in seen.items()}:
    error("boxes_38um.json and letters.csv do not hold the same boxes")
right = {ink: [r["reads"] == r["letter"] for r in answers.values() if r["ink"] == ink] for ink in ("clear", "damaged")}
print("an outside reader names the same letter in", ", ".join(f"{sum(v)} of {len(v)} {ink}" for ink, v in right.items()), "boxes")

# 3. Every letter is the one the edition has at that place
lines = {(e["column"], e["line"]): e for e in edition}
for r in rows:
    e = lines.get((r["column"], r["line"]))
    if not e or r["index"] >= len(e["letters"]) or (e["letters"][r["index"]], e["states"][r["index"]]) != (r["letter"], r["state"]):
        error(f"not in the edition: {name(r)}")
print(f"{len(rows)} letters, {len(maps)} maps, {len({(r['column'], r['line']) for r in rows})} lines, all compared with the edition")

# 4. Boxes inside their map
outside = 0
for r in rows:
    x0, y0, x1, y1 = r["box"]
    m = maps[r["segment"]]
    if not (0 <= x0 < x1 <= m["width"] and 0 <= y0 < y1 <= m["height"]):
        outside += 1
        error(f"box outside its map: {name(r)}")
print(f"boxes outside their map: {outside}")

# 5. Reading order: left to right along a line, top to bottom down a column; steps in the scan as long as on the map
order, steps, line_y = 0, [], defaultdict(list)
by_line = defaultdict(list)
for r in rows:
    by_line[r["segment"], r["column"], r["line"]].append(r)
centre = lambda r: ((r["box"][0] + r["box"][2]) / 2, (r["box"][1] + r["box"][3]) / 2)
for (segment, column, line), letters in by_line.items():
    letters.sort(key=lambda r: r["index"])
    line_y[segment, column].append((line, median(centre(r)[1] for r in letters)))
    for p, q in zip(letters, letters[1:]):
        if centre(q)[0] <= centre(p)[0]:
            order += 1
            error(f"out of order: {name(p)} and {name(q)}")
        if p["xyz"] and q["xyz"] and q["index"] == p["index"] + 1:
            steps.append(dist(p["xyz"], q["xyz"]) / dist(centre(p), centre(q)))
for (segment, column), ys in line_y.items():
    ys.sort()
    for (n, y), (n2, y2) in zip(ys, ys[1:]):
        if y2 <= y:
            order += 1
            error(f"line {n2} is not below line {n}: {segment} column {column}")
print(f"letters or lines out of reading order: {order}")
if steps:
    print(f"step between neighbours, scan / map: median {median(steps):.2f} (1 = x, y, z and boxes agree)")
    if not .85 < median(steps) < 1.05:
        error("x, y, z do not match the boxes")

# 6. The same letter on two segments: one point in the scan
same, pairs = defaultdict(list), defaultdict(list)
for r in rows:
    if r["ink"] != "none" and r["xyz"]:
        same[r["column"], r["line"], r["index"]].append(r)
for group in same.values():
    for p, q in combinations(group, 2):
        pairs[p["column"], p["line"], p["segment"], q["segment"]].append(dist(p["xyz"], q["xyz"]) * um / 1000)
mm = [d for v in pairs.values() for d in v]
missing = sum(r["xyz"] is None for r in rows)
print(f"letters without x, y, z: {missing}")
if mm:
    near, limit = sum(d <= .5 for d in mm), summary["two_segments"]["line_limit_mm"]
    print(f"same letter on two segments: {len(mm)} pairs, median {median(mm):.2f} mm, within 0.5 mm: {near} ({100 * near / len(mm):.0f}%)")
    bad = {k: v for k, v in pairs.items() if median(v) > limit}
    print(f"lines on two segments: {len(pairs)}, of which {len(bad)} disagree (median above {limit} mm):")
    for (column, line, s, t), v in sorted(bad.items()):
        print(f"  column {column} line {line}, {s.split('_')[0]} and {t.split('_')[0]}: {median(v):.1f} mm over {len(v)} letters")
        for segment in (s, t):
            if any(r["line_check"] != "disagrees" for r in by_line[segment, column, line]):
                error(f"line not marked as disagreeing: {segment} column {column} line {line}")
    if (len(mm), round(median(mm), 2), near) != tuple(summary["two_segments"][k] for k in ("letter_pairs", "median_mm", "within_half_mm")):
        error("summary.json has other two-segment numbers: run build.py again")


# 7. The two scans: one affine map must carry every letter from the first to the second
def solve(m, v):
    """Gauss elimination for a small square system"""
    a = [list(row) + [x] for row, x in zip(m, v)]
    for i in range(len(a)):
        p = max(range(i, len(a)), key=lambda k: abs(a[k][i]))
        a[i], a[p] = a[p], a[i]
        a[i] = [x / a[i][i] for x in a[i]]
        for k in range(len(a)):
            if k != i:
                a[k] = [x - a[k][i] * y for x, y in zip(a[k], a[i])]
    return [row[-1] for row in a]


both = [r for r in rows if r["xyz"] and r["xyz_791um"]]
first = [[c / 1e4 for c in r["xyz"]] + [1] for r in both]
square = [[sum(p[i] * p[j] for p in first) for j in range(4)] for i in range(4)]
fit = [solve(square, [sum(p[i] * r["xyz_791um"][c] for p, r in zip(first, both)) for i in range(4)]) for c in range(3)]
off = [dist([sum(w * x for w, x in zip(f, p)) for f in fit], r["xyz_791um"]) * 7.91 for p, r in zip(first, both)]
print(f"letters with a place in the 7.91 um scan: {len(both)}; one affine map between the scans fits them to {median(off):.0f} um, worst {max(off):.0f} um")
if max(off) > 50:
    error("x_791um, y_791um, z_791um do not follow from x, y, z")

# 8. The 3D strokes
try:
    import pyarrow.parquet as parquet
except ImportError:
    print("stos/ not checked: it needs pyarrow")
else:
    strokes, place = load("strokes_summary.json"), {(r["segment"], r["column"], r["line"], r["index"]): r for r in rows}
    for scan, size, field in (("2.399um", 2.399, "xyz"), ("7.91um", 7.91, "xyz_791um")):
        table = parquet.read_table(DATA.parent / "stos" / f"ink_strokes_{scan}.parquet").to_pylist()
        ink = [t for t in table if t["label"] == "ink"]
        if (len(ink), len(table) - len(ink)) != (strokes[scan]["ink_strokes"], strokes[scan]["no_ink_strokes"]):
            error(f"strokes_summary.json has other numbers of strokes for {scan}")
        if len({t["scribble_id"] for t in table}) != len(table):
            error(f"{scan}: two strokes share an id")
        far = 0
        for t in ink:
            if t["letter"] is None:
                continue
            r = place.get((t["segment"], t["column"], t["line"], t["index"]))
            if not r or r["letter"] != t["letter"]:
                error(f"{scan}: {t['scribble_id']} names a letter that is not in letters.csv")
                continue
            z, y, x = t["points_zyx"][len(t["points_zyx"]) // 2]
            far = max(far, dist((x, y, z), r[field]) * size / 1000)
        print(f"strokes in the {scan} scan: {len(ink)} with ink, {len(table) - len(ink)} without; farthest from the centre of its letter: {far:.1f} mm")
        if far > 6:
            error(f"{scan}: a stroke is too far from its letter")

print(f"letters left out by build.py: {summary['left_out']['letters']} ({summary['left_out']['reason']})")
if summary["rows"] != len(rows):
    error("summary.json has another number of rows: run build.py again")

print("\n".join(["", f"{len(errors)} ERRORS"] + errors[:20]) if errors else "OK: no errors. Lines that disagree are marked in line_check.")
sys.exit(bool(errors))
