"""Build the PHerc. 1667 letter package from its source files.

    python build.py --letters PHerc1667.json --edition edizione.json --maps MAPS_FOLDER --surfaces SURFACES_FOLDER
                    [--surfaces-791 SURFACES_FOLDER] [--out .] [--font FONT.ttf]

--letters  the placed letters, one record per letter and segment
--edition  the published reading as data, one record per line
--maps     the official ink maps at 1/8 size, file names as downloaded (<segment>__<map>-ds8.jpg)
--surfaces the official surfaces, one folder per segment (w013/x.tif, y.tif, z.tif); used for letters without x, y, z
--surfaces-791  the same surfaces in the 7.91 um scan of 2023, for x_791um, y_791um, z_791um

Writes data/letters.csv, data/letters.json, data/edition_lines.json, data/summary.json, the figures, and README.md
from README.template.md, so that every number in the README is the current one.

Columns 16 and 18 were held out until the final test and are in since version 1.1.
"""
import argparse
import csv
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None
HELD_OUT = ()          # 16 and 18 until the final test of 24 Dec 2026; none since version 1.1
SCAN, UM = "20251217075048", 2.399          # scan volume; size of one voxel and of one map pixel, micrometres
SCAN_791 = "20231117161658"                 # the older scan of the same scroll, 7.91 um
STATE = {"s": "certain", "d": "uncertain", "r": "restored", "t": "trace", "i": "above_line", "e": "deleted"}
INK = {2: "clear", 1: "damaged", 0: "none"}
PLACED_BY = {"due": "two_agree", "arbitro": "third_decided", "fisico": "both_segments", "lettore": "reader_check"}
LINE_LIMIT_MM = 0.8                         # fixed before the check was applied: above this median, a line disagrees
FIGURES = (("w018", 18), ("w013", 20), ("w031", 11), ("w023", 15))
COLOUR = {"clear": (0, 84, 166), "damaged": (201, 92, 0), "none": (125, 125, 125)}
FIELDS = ("segment column line index letter state ink line_check box_x0 box_y0 box_x1 box_y1 x y z "
          "placed_by annotator_overlap ink_share other_segment_mm x_791um y_791um z_791um").split()
POINT, POINT_791 = ("x", "y", "z"), ("x_791um", "y_791um", "z_791um")

# Facts that are not in the data files. Each has its source next to it.
RECORDED = {
    "before_repair": {"letter_pairs": 82, "median_mm": 0.36, "within_half_mm": 49, "within_half_mm_percent": 60,
                      "worst_mm": 11.35, "line_pairs": 34, "line_pairs_disagree": 8, "lines_tested": 68,
                      "lines_off_at_least_percent": 12,
                      "source": "compare_segments() on the letters as they stood on 24 Dec 2026, 20:45, before any line "
                                "was decided again by looking at both segments"},
    "misnumbered_lines": {"lines": 3, "off_by_mm": "10 to 12", "segment": "w036", "column": 6,
                          "source": "log of deviations from the protocol, 24 Dec 2026, 20:49"},
    "prior_work": {"scrolls_boxes": 449, "stichos_letters": 161, "read_on": "24 December 2026",
                   "source": "docs/tools/selflabel.md in ChaseHendrick/Scrolls; EXPERIMENTS.md in lucaswiman/stichos"},
}


def load_maps(folder):
    """Official segment id, map name and full size for every 1/8 map, keyed by the short name (w013)."""
    maps = {}
    for path in sorted(Path(folder).glob("*-ds8.jpg")):
        segment, name = path.name.removesuffix("-ds8.jpg").split("__", 1)
        short = re.search(r"-(w\d+)_", segment)[1]
        ident, um, scan, tag = re.match(r"PHerc1667-(\d+)-([\d.]+um)-.*?volume-(\d{14})(-t2)?-", name).groups()
        assert scan == SCAN, f"{path.name} is not from scan {SCAN}"
        width, height = Image.open(path).size
        base = f"PHerc1667/segments/{segment}"
        maps[short] = {"segment": segment, "map": f"{base}/ink-detection/{name}.tif",
                       "surface": f"{base}/mesh/{ident}-on-{scan}-{um}{tag or ''}.tifxyz",
                       "width": width * 8, "height": height * 8, "file": path}
    return maps


def load_letters(path, maps):
    rows = []
    for r in json.load(open(path, encoding="utf-8")):
        if r["col"] in HELD_OUT:
            raise SystemExit(f"column {r['col']} is held out for the final test: nothing was written")
        x0, y0, x1, y1 = r["r_mappa"]
        x = y = z = None                                                    # always read off the surface, below
        rows.append({"short": r["segmento"], "segment": maps[r["segmento"]]["segment"], "column": r["col"],
                     "line": r["riga"], "index": r["i"], "letter": r["lettera"], "state": STATE[r["stato"]],
                     "ink": INK[r["vis"]], "line_check": "not_tested", "box_x0": x0, "box_y0": y0, "box_x1": x1,
                     "box_y1": y1, "x": x, "y": y, "z": z, "placed_by": PLACED_BY[r["via"]],
                     "annotator_overlap": r.get("iou"), "ink_share": r.get("nero"), "other_segment_mm": None})
    return sorted(rows, key=lambda r: (r["short"], r["column"], r["line"], r["index"]))


def fill_positions(rows, maps, folder, names=POINT):
    """x, y, z of the box centre, read off the official surface of the segment, for the letters that lack them."""
    for short in sorted({r["short"] for r in rows if r.get(names[0]) is None}):
        grid = np.stack([np.asarray(Image.open(Path(folder) / short / f"{c}.tif"), np.float32) for c in "xyz"])
        high, wide = grid.shape[1:]
        for r in rows:
            if r["short"] != short or r.get(names[0]) is not None:
                continue
            u = (r["box_x0"] + r["box_x1"]) / 2 / maps[short]["width"] * wide                 # grid point k lies at k / scale, no half cell
            v = (r["box_y0"] + r["box_y1"]) / 2 / maps[short]["height"] * high
            i, j = int(np.floor(v)), int(np.floor(u))
            cell = grid[:, i:i + 2, j:j + 2]
            if i >= 0 and j >= 0 and cell.shape == (3, 2, 2) and (cell > 0).all():      # 0 or less: no papyrus there
                weight = np.outer((1 - v + i, v - i), (1 - u + j, u - j))
                r.update(zip(names, (round(float(c), 1) for c in (cell * weight).sum((1, 2)))))


def drop_out_of_order(rows):
    """Letters of a line must run left to right. When two do not, at least one is wrong and we cannot tell which:
    both are left out. Returns the rows kept and the rows dropped."""
    keep, dropped = list(rows), []
    while True:
        bad = [(a, b) for a, b in zip(keep, keep[1:])
               if (a["short"], a["column"], a["line"]) == (b["short"], b["column"], b["line"])
               and b["box_x0"] + b["box_x1"] <= a["box_x0"] + a["box_x1"]]
        if not bad:
            return keep, dropped
        dropped += bad[0]
        keep = [r for r in keep if r is not bad[0][0] and r is not bad[0][1]]


def load_edition(path):
    lines = []
    for r in json.load(open(path, encoding="utf-8")):
        if r["col"] not in HELD_OUT:
            lines.append({"column": r["col"], "line": r["n"], "text": r["text"], "letters": r["letters"],
                          "states": [STATE[s] for s in r["state"]], "gap_before": r.get("gap") or []})
    return sorted(lines, key=lambda r: (r["column"], r["line"]))


def compare_segments(rows):
    """Distance in the scan between the two places of a letter that has ink on two segments.

    Fills other_segment_mm for each letter and line_check for each line. Returns the letter distances, the same by line, and the
    same by who placed the letter (third_decided: at least one of the two boxes)."""
    seen, lines, by_placement = defaultdict(list), defaultdict(list), {"two_agree": [], "third_decided": []}
    for r in rows:
        if r["ink"] != "none" and r["x"] is not None:
            seen[r["column"], r["line"], r["index"]].append(r)
    for same in seen.values():
        for a, b in combinations(same, 2):
            mm = float(np.linalg.norm([a[k] - b[k] for k in "xyz"])) * UM / 1000
            lines[a["column"], a["line"], a["short"], b["short"]].append(mm)
            placed = {a["placed_by"], b["placed_by"]}
            if "both_segments" not in placed:                # those were placed by looking at this very distance
                by_placement["third_decided" if "third_decided" in placed else "two_agree"].append(mm)
            for r in (a, b):
                r["other_segment_mm"] = round(max(mm, r["other_segment_mm"] or 0), 2)
    verdict = {}
    for (column, line, *pair), mm in lines.items():
        for short in pair:
            key = short, column, line
            if np.median(mm) > LINE_LIMIT_MM:
                verdict[key] = "disagrees"
            else:
                verdict.setdefault(key, "agrees")
    for r in rows:
        r["line_check"] = verdict.get((r["short"], r["column"], r["line"]), "not_tested")
    return [d for mm in lines.values() for d in mm], lines, by_placement


def neighbour_gaps(rows):
    """Step between neighbouring letters of a line, and between neighbouring lines, in mm on the map."""
    letters, lines, centre = [], [], defaultdict(list)
    for a, b in zip(rows, rows[1:]):
        if (a["short"], a["column"], a["line"], a["index"] + 1) == (b["short"], b["column"], b["line"], b["index"]):
            letters.append((b["box_x0"] + b["box_x1"] - a["box_x0"] - a["box_x1"]) / 2)
    for r in rows:
        centre[r["short"], r["column"], r["line"]].append((r["box_y0"] + r["box_y1"]) / 2)
    for (short, column, line), y in centre.items():
        if (short, column, line + 1) in centre:
            lines.append(np.median(centre[short, column, line + 1]) - np.median(y))
    return [round(float(np.median(v)) * UM / 1000, 1) for v in (letters, lines)]


def small_boxes(rows):
    """Letters with ink whose box is less than half as wide, or half as high, as usual for that letter."""
    size, small = defaultdict(list), 0
    for r in rows:
        if r["ink"] != "none" and r["state"] != "trace":
            size[r["letter"]].append((r["box_x1"] - r["box_x0"], r["box_y1"] - r["box_y0"]))
    for boxes in size.values():
        small += int((np.array(boxes) < np.median(boxes, axis=0) / 2).any(axis=1).sum())
    return small


def summarise(rows, dropped, edition, distances, lines, by_placement):
    count = lambda field: dict(Counter(r[field] for r in rows).most_common())
    read = {(e["column"], e["line"], i) for e in edition for i, s in enumerate(e["states"])
            if s in ("certain", "uncertain", "above_line")}
    key = lambda r: (r["column"], r["line"], r["index"])
    placed = {key(r) for r in rows}
    with_ink = {key(r) for r in rows if r["ink"] != "none"}
    bad = sorted((c, n, a, b, len(mm), round(float(np.median(mm)), 1)) for (c, n, a, b), mm in lines.items()
                 if np.median(mm) > LINE_LIMIT_MM)
    tested = {(s, c, n) for c, n, a, b in lines for s in (a, b)}
    letter_mm, line_mm = neighbour_gaps(rows)
    overlap = [r["annotator_overlap"] for r in rows if r["placed_by"] == "two_agree"]
    pct = lambda part, whole: round(100 * part / whole) if whole else None
    mm_or_none = lambda f, digits: round(float(f(distances)), digits) if distances else None      # no x, y, z yet
    return {
        "scan": SCAN, "voxel_um": UM, "held_out_columns": list(HELD_OUT),
        "rows": len(rows), "on_two_segments": len(rows) - len(placed),
        "left_out": {"letters": len(dropped), "reason": "boxes not in reading order", "which": [
            {k: r[k] for k in ("segment", "column", "line", "index", "letter", "placed_by")} for r in dropped]},
        "segments": len({r["segment"] for r in rows}), "columns": len({r["column"] for r in rows}),
        "lines": len({(r["column"], r["line"]) for r in rows}), "edition_lines": len(edition),
        "read_letters": {"in_edition": len(read), "placed_with_ink": len(read & with_ink),
                         "percent": pct(len(read & with_ink), len(read))},
        "without_xyz": sum(r["x"] is None for r in rows), "without_xyz_791um": sum(r.get(POINT_791[0]) is None for r in rows),
        "state": count("state"), "ink": count("ink"), "placed_by": count("placed_by"),
        "ink_percent": {k: pct(v, len(rows)) for k, v in count("ink").items()},
        "third_decided_percent": pct(count("placed_by").get("third_decided", 0), len(rows)),
        "small_boxes": small_boxes(rows), "annotator_overlap_median": round(float(np.median(overlap)), 2),
        "letter_step_mm": letter_mm, "line_step_mm": line_mm,
        "two_segments": {
            "letter_pairs": len(distances), "median_mm": mm_or_none(np.median, 2),
            "within_half_mm": sum(d <= .5 for d in distances),
            "within_half_mm_percent": pct(sum(d <= .5 for d in distances), len(distances)),
            "over_a_letter_step": sum(d > letter_mm for d in distances), "worst_mm": mm_or_none(max, 1),
            "line_limit_mm": LINE_LIMIT_MM, "line_pairs": len(lines), "line_pairs_agree": len(lines) - len(bad),
            "line_pairs_disagree": len(bad), "lines_tested": len(tested), "lines_off_at_least_percent": pct(len(bad), len(tested)),
            "by_placement": {k: {"letter_pairs": len(v), "within_half_mm_percent": pct(sum(d <= .5 for d in v), len(v)),
                                 "over_a_letter_step": sum(d > letter_mm for d in v)} for k, v in by_placement.items()},
            "disagreeing": [dict(zip(("column", "line", "segment_a", "segment_b", "letters", "median_mm"), b)) for b in bad]},
        "line_check": {k: count("line_check").get(k, 0) for k in ("agrees", "disagrees", "not_tested")},
        "line_check_percent": {k: pct(count("line_check").get(k, 0), len(rows)) for k in ("agrees", "disagrees", "not_tested")},
        "usable_letters": sum(r["state"] == "certain" and r["ink"] == "clear" and r["line_check"] != "disagrees" for r in rows),
        **RECORDED}


def write_data(out, rows, edition, summary, maps):
    dump = lambda name, value: (out / name).write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with open(out / "letters.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    grouped = []
    for short, m in maps.items():
        own = [r for r in rows if r["short"] == short]
        if own:
            keep = [k for k in FIELDS if k not in ("segment", *POINT, *POINT_791) and not k.startswith("box_")]
            grouped.append({k: m[k] for k in ("segment", "map", "surface", "width", "height")} | {"letters": [
                {k: r[k] for k in keep} | {"bbox": [r["box_x0"], r["box_y0"], r["box_x1"] - r["box_x0"], r["box_y1"] - r["box_y0"]],
                                           "xyz": None if r["x"] is None else [r["x"], r["y"], r["z"]],
                                           "xyz_791um": None if r.get(POINT_791[0]) is None else [r[k] for k in POINT_791]} for r in own]})
    dump("letters.json", {"scroll": "PHerc. 1667", "scan": SCAN, "voxel_um": UM, "scan_791um": SCAN_791,
                          "bbox": "x, y, width, height in map pixels",
                          "licence": "CC BY-NC 4.0", "bucket": "https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/",
                          "maps": grouped})
    dump("edition_lines.json", edition)
    dump("summary.json", summary)


def draw_column(rows, m, target, font_path, width=1500):
    """One column of the ink map, ink dark on light, every placed letter boxed with its name above."""
    box = np.array([[r[k] for k in ("box_x0", "box_y0", "box_x1", "box_y1")] for r in rows]) / 8
    full = Image.open(m["file"]).convert("L")
    x0, y0 = max(int(box[:, 0].min()) - 70, 0), max(int(box[:, 1].min()) - 120, 0)
    x1, y1 = min(int(box[:, 2].max()) + 70, full.width), min(int(box[:, 3].max()) + 60, full.height)
    a = np.asarray(full.crop((x0, y0, x1, y1)), np.float32)
    grey = np.where(a < 4, 226, 255 - a * .62).astype(np.uint8)              # 0 to 3: no papyrus in the map
    k, foot = width / (x1 - x0), 92
    height = round((y1 - y0) * k)
    im = Image.new("RGB", (width, height + foot), "white")
    im.paste(Image.fromarray(grey).resize((width, height), Image.LANCZOS), (0, 0))
    d, big, small = ImageDraw.Draw(im), ImageFont.truetype(font_path, round(64 * k)), ImageFont.truetype(font_path, 26)
    for r, b in zip(rows, box):
        bx0, by0, bx1, by1 = (b - (x0, y0, x0, y0)) * k
        colour = COLOUR[r["ink"]]
        d.rectangle((bx0, by0, bx1, by1), outline=colour, width=3)
        d.text(((bx0 + bx1) / 2, by0 - 4), r["letter"], fill=colour, font=big, anchor="mb")
    x, y = 20, height + foot // 2
    for ink, text in (("clear", "ink clear"), ("damaged", "ink damaged or merged"), ("none", "no visible ink, place inferred")):
        d.rectangle((x, y - 13, x + 26, y + 13), outline=COLOUR[ink], width=4)
        d.text((x + 38, y), text, fill=COLOUR[ink], font=small, anchor="lm")
        x += 38 + d.textlength(text, font=small) + 40
    cm = 10000 / (UM * 8) * k
    d.line((width - 20 - cm, y + 14, width - 20, y + 14), fill="black", width=5)
    d.text((width - 20 - cm / 2, y + 6), "1 cm", fill="black", font=small, anchor="mb")
    im.save(target, optimize=True)


def draw_sample(rows, maps, target, font_path, each=36, across=12):
    """Rows drawn at random with a fixed seed, clear ones first: nobody chose what the reader sees."""
    pick, rng = [], random.Random(1667)
    for ink in ("clear", "damaged"):
        pick += rng.sample([r for r in rows if r["ink"] == ink and r["state"] != "trace"], each)
    cell, head, font = 140, 30, ImageFont.truetype(font_path, 20)
    sheet = Image.new("RGB", (across * cell, -(-len(pick) // across) * (cell + head)), "white")
    d = ImageDraw.Draw(sheet)
    for short in sorted({r["short"] for r in pick}):
        full = Image.open(maps[short]["file"]).convert("L")
        for i, r in enumerate(pick):
            if r["short"] == short:
                x, y = i % across * cell + 4, i // across * (cell + head)
                x0, y0, x1, y1 = (round(r[k] / 8) for k in ("box_x0", "box_y0", "box_x1", "box_y1"))
                crop = full.crop((x0 - 25, y0 - 25, x1 + 25, y1 + 25)).point(lambda v: 255 - v)
                crop.thumbnail((cell - 10, cell - 10))
                sheet.paste(crop, (x, y + head))
                d.text((x, y + 2), f"{r['letter']}  {r['column']}.{r['line']}", fill=COLOUR[r["ink"]], font=font)
    sheet.save(target, optimize=True)


def fill(template, summary):
    """Replace {{a.b}} with summary["a"]["b"]. Anything in single braces is left alone."""
    def value(match):
        v = summary
        for part in match[1].split("."):
            v = v[part]
        if "training_3d" in match[1]:
            return f"{v:.3f}"
        if part == "auc" or part.endswith("_metres"):
            return f"{v:.2f}"
        return "n/a" if v is None else f"{v:,}" if isinstance(v, int) else str(v)
    return re.sub(r"\{\{([\w.]+)\}\}", value, template)


def main():
    p = argparse.ArgumentParser(description="Build the PHerc. 1667 letter package.")
    here = Path(__file__).resolve().parent
    p.add_argument("--letters", required=True)
    p.add_argument("--edition", required=True)
    p.add_argument("--maps", required=True)
    p.add_argument("--surfaces")
    p.add_argument("--surfaces-791")
    p.add_argument("--out", type=Path, default=here.parent)
    p.add_argument("--font", default="/System/Library/Fonts/Supplemental/Arial Unicode.ttf", help="any font with Greek")
    a = p.parse_args()
    maps, edition = load_maps(a.maps), load_edition(a.edition)
    rows, dropped = drop_out_of_order(load_letters(a.letters, maps))
    if a.surfaces:
        fill_positions(rows, maps, a.surfaces)
    if a.surfaces_791:
        fill_positions(rows, maps, a.surfaces_791, POINT_791)
    summary = summarise(rows, dropped, edition, *compare_segments(rows))
    summary["distinct_letters"] = summary["rows"] - summary["on_two_segments"]
    summary["state_other"] = sum(n for k, n in summary["state"].items() if k not in ("certain", "uncertain", "trace"))
    summary["source_sha256"] = {Path(f).name: hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in (a.letters, a.edition)}
    for folder in ("data", "figures"):
        (a.out / folder).mkdir(parents=True, exist_ok=True)
    write_data(a.out / "data", rows, edition, summary, maps)
    for short, column in FIGURES:
        draw_column([r for r in rows if (r["short"], r["column"]) == (short, column)], maps[short],
                    a.out / "figures" / f"column-{column}-{short}.png", a.font)
    draw_sample(rows, maps, a.out / "figures" / "random-sample.png", a.font)
    strokes = json.loads((here.parent / "data/strokes_summary.json").read_text(encoding="utf-8"))        # numbers of the 3D strokes
    numbers = summary | {"strokes": {k.replace(".", "_"): v for k, v in strokes.items()}}
    (a.out / "README.md").write_text(fill((here / "README.template.md").read_text(encoding="utf-8"), numbers), encoding="utf-8")
    print(f"{summary['rows']} letters on {summary['segments']} segments, {summary['without_xyz']} without x, y, z; "
          f"{summary['two_segments']['line_pairs_disagree']} lines disagree between two segments")
    for r in dropped:
        print(f"left out, not in reading order: {r['short']} column {r['column']} line {r['line']} letter {r['index']} {r['letter']}")


if __name__ == "__main__":
    main()
