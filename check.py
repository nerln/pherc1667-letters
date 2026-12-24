"""Check the package using only its own files: python check.py

Standard library only. Prints a short report. Exits 1 if something is wrong."""
import csv
import json
import sys
from collections import defaultdict
from itertools import combinations
from math import dist
from pathlib import Path
from statistics import median

DATA = Path(__file__).resolve().parent / "data"
HELD_OUT = {16, 18}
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
name = lambda r: f"{r['segment'].split('_')[0]} column {r['column']} line {r['line']} letter {r['index']} {r['letter']}"

# 1. Held-out columns
found = {r["column"] for r in rows} | {e["column"] for e in edition} | {l["column"] for m in maps.values() for l in m["letters"]}
if found & HELD_OUT:
    error(f"held-out columns in the data: {sorted(found & HELD_OUT)}")
print(f"held-out columns 16 and 18: {'PRESENT' if found & HELD_OUT else 'absent'}")

# 2. The two letter files hold the same letters
key = lambda segment, r: (segment, r["column"], r["line"], r["index"])
a = {key(r["segment"], r): (r["letter"], r["box"], r["xyz"]) for r in rows}
b = {key(s, l): (l["letter"], [l["bbox"][0], l["bbox"][1], l["bbox"][0] + l["bbox"][2], l["bbox"][1] + l["bbox"][3]], l["xyz"])
     for s, m in maps.items() for l in m["letters"]}
if len(a) != len(rows):
    error(f"{len(rows) - len(a)} letters appear twice on the same segment")
if a != b:
    error("letters.csv and letters.json do not hold the same letters")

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
print(f"letters left out by build.py: {summary['left_out']['letters']} ({summary['left_out']['reason']})")
if summary["rows"] != len(rows):
    error("summary.json has another number of rows: run build.py again")

print("\n".join(["", f"{len(errors)} ERRORS"] + errors[:20]) if errors else "OK: no errors. Lines that disagree are marked in line_check.")
sys.exit(bool(errors))
