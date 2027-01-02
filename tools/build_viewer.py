"""Make the page that shows a text next to the papyrus, letter by letter: its pictures and its data.

    python tools/build_viewer.py --maps MAPS [--finer MAPS-1129] [--out viewer]                          the page of this package
    python tools/build_viewer.py --placed FOLDER --maps MAPS [MAPS ...] [--title TITLE] --out PAGE          a page of your own

The first is the published text of PHerc. 1667 with the boxes of data/letters.csv. MAPS is the folder with the official 2.399 um ink
maps (python tools/read_letters.py maps --maps MAPS), --finer the one with the 1.129 um maps (the same command with --scan 1.129): the
page can then switch between the two scans.

The second shows what place_text.py has just done, to check a reading by eye. FOLDER is what it wrote, MAPS the folder (or folders) with
the maps it was given, --invert as for place_text.py. PAGE is a new folder: open its index.html, no network is needed.

One picture for each column on each map, at 38.4 um per pixel, dark where the map has ink, white where there is no papyrus; and
data.js, with the text and the boxes. Needs numpy and Pillow."""
import argparse
import csv
import json
import re
import shutil
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import place_text as P  # noqa: E402
import score_map as S  # noqa: E402

STATES = {"certain": "c", "uncertain": "u", "trace": "t", "restored": "r", "above_line": "a", "deleted": "d"}
INK = {"clear": 2, "damaged": 1, "none": 0}
LIMIT = {False: 28, True: 12}                                                  # how many times another letter must be likelier: reader as it is, taught (docs/place-text.md)
MARGIN = (3.5, 4.5)                                                            # mm around the boxes of a column, sideways and up and down
MM = S.UM / 1000

p = argparse.ArgumentParser(description="Make the pictures and the data of viewer/index.html.")
p.add_argument("--maps", required=True, type=Path, nargs="+")
p.add_argument("--finer", type=Path)
p.add_argument("--placed", type=Path, help="folder written by place_text.py: make a page of your own")
p.add_argument("--title", default="A text on the papyrus", help="with --placed: the title of the page")
p.add_argument("--invert", action="store_true", help="with --placed: ink is dark on the maps")
p.add_argument("--out", type=Path, default=S.ROOT / "viewer")
p.add_argument("--quality", type=int, default=62)
a = p.parse_args()
if a.placed and a.out.resolve() == (S.ROOT / "viewer").resolve():
    raise SystemExit("--placed needs --out with a new folder: viewer/ is the page of this package")
if a.placed and (missing := [n for n in ("letters.csv", "columns.json", "text.json") if not (a.placed / n).is_file()]):
    raise SystemExit(f"no {', '.join(missing)} in {a.placed}: --placed is the folder that place_text.py wrote")
(a.out / "maps").mkdir(parents=True, exist_ok=True)


def read(name):
    return list(csv.DictReader(open(S.ROOT / "data" / name, encoding="utf-8")))


def signs(line):
    """The line of the edition as signs: x for a letter or a trace, . for a letter lost in a gap, brackets where they are"""
    out, lost, chars = "", False, unicodedata.normalize("NFD", line)
    for i, ch in enumerate(chars):
        if ch in "[]":
            lost, out = ch == "[", out + ch
        elif ch in "{}()\u02cb\u02ca" or lost and ch in "0123456789-":
            out += ch
        elif ch == "\u0323":                                                     # the dot below: under a letter, or alone for a trace
            j = i - 1
            while j >= 0 and unicodedata.combining(chars[j]):
                j -= 1
            if j < 0 or not chars[j].isalpha():
                out += "." if lost else "x"
        elif ch.isalpha():
            out += "x"
    return out


def key(r):
    return int(r["line"]), int(r["index"])


def picture(part, name):
    """A piece of a map as a picture of the page: [file, share of papyrus]"""
    part = np.asarray(part, np.float32)
    Image.fromarray(np.where(part < 3, 255, 232 - np.clip((part - 30) / 200, 0, 1) * 200).astype(np.uint8)).save(a.out / f"maps/{name}.webp", quality=a.quality, method=6)
    return [f"maps/{name}.webp", round(float((part >= 3).mean()), 2)]


def published():
    """The columns of PHerc. 1667 with the boxes of data/letters.csv"""
    text, letters, guesses, answers, doubtful = defaultdict(list), defaultdict(list), defaultdict(list), {}, set()
    for e in json.loads((S.ROOT / "data/edition_lines.json").read_text(encoding="utf-8")):
        k = signs(e["text"])
        if k.count("x") != len(e["letters"]):
            raise SystemExit(f"column {e['column']}, line {e['line']}: {k} does not fit {e['letters']}")
        text[e["column"]].append({"n": e["line"], "t": e["text"], "l": e["letters"], "s": "".join(STATES[s] for s in e["states"]), "k": k})
    for r in read("letters.csv"):
        if r["box_x0"]:
            letters[int(r["column"]), r["segment"]].append(r)
    for r in read("missing_letters.csv"):
        if r["box_x0"] and r["on_map"] == "1":
            guesses[int(r["column"]), r["segment"]].append(r)
    for r in read("taught_reader.csv"):
        answers[r["segment"], int(r["column"]), *key(r)] = r
    for r in read("doubtful_lines.csv"):
        doubtful |= {(r["segment"], int(r["column"]), int(r["line"]), int(i)) for i in r["index"].split()}

    maps, columns = {}, []
    for c in sorted(text):
        views = []
        for (column, segment), rows in sorted(letters.items(), key=lambda q: -len(q[1])):
            if column != c:
                continue
            guess = guesses[c, segment]
            box = lambda r: [float(r[k]) / 16 for k in S.BOX]                      # boxes are in pixels of the full map (2.399 um), the pictures have 16 in one
            every = np.array([box(r) for r in rows + guess])
            size, short = S.grid_size(segment), segment[15:19]
            x0, y0 = (max(0, int(every[:, i].min() - MARGIN[i] / MM)) for i in (0, 1))
            x1, y1 = (min(size[i], int(every[:, i + 2].max() + MARGIN[i] / MM)) for i in (0, 1))
            pictures = []
            for name, folder in (("2.4", a.maps[0]), ("1.1", a.finer)):
                if folder is None:
                    continue
                if (name, segment) not in maps:
                    maps[name, segment] = S.load_map(S.find_map(folder, segment), size)
                pictures.append([name, *picture(maps[name, segment][y0:y1, x0:x1], f"{c:02d}-{short}-{name}")])

            def covered(r):
                """1 if the finer map has papyrus on at least half of the box"""
                if a.finer is None:
                    return 0
                b = [round(v) for v in box(r)]
                part = np.asarray(maps["1.1", segment], np.float32)[max(0, b[1]):b[3] + 1, max(0, b[0]):b[2] + 1]
                return int(part.size > 0 and (part >= 3).mean() >= .5)

            def place(r):
                return [round(v - o) for v, o in zip(box(r), (x0, y0, x0, y0))]
            views.append({"segment": segment, "w": x1 - x0, "h": y1 - y0, "maps": pictures,
                          "rows": [[*key(r), *place(r), INK[r["ink"]], *(round(float(r[k])) if r[k] else None for k in "xyz"), r["line_check"][:1] == "d", (segment, c, *key(r)) in doubtful,
                                    *((q["plain"], q["p_plain"], q["left_out"], q["p_left_out"]) if (q := answers.get((segment, c, *key(r)))) else ("", "", "", "")), covered(r)] for r in sorted(rows, key=key)],
                          "guess": [[*key(r), *place(r), round(float(r["error_mm"]), 1), covered(r)] for r in sorted(guess, key=key)]})
        columns.append({"n": c, "lines": text[c], "views": views})
        print(f"column {c}: {len(text[c])} lines,", ", ".join(f"{v['segment'][15:19]} {v['w']} x {v['h']} ({len(v['rows'])} boxes, {len(v['guess'])} predicted)" for v in views), flush=True)
    return columns


def short_name(name):
    """w018, 2.4 µm for an official map; the start of the file name for another"""
    piece, scan = re.search(r"-(w\d+)_", name), re.search(r"-(\d\.\d+)um-", name)
    return ", ".join(filter(None, (piece and piece[1], scan and f"{float(scan[1]):.1f} µm"))) or Path(name).stem[:24]


def placed():
    """The columns that place_text.py has put on the maps of the user"""
    known, summary = {(e["column"], e["line"]): e for e in json.loads((a.placed / "text.json").read_text(encoding="utf-8"))}, {m["map"]: m for m in json.loads((a.placed / "columns.json").read_text(encoding="utf-8"))}
    rows, columns = defaultdict(list), []
    for r in csv.DictReader(open(a.placed / "letters.csv", encoding="utf-8")):
        rows[int(r["column"]), r["map"]].append(r)
    if not rows:
        raise SystemExit("place_text.py has put no letter on these maps: there is nothing to show")
    for (c, _), part in rows.items():
        for r in part:
            if known.get((c, int(r["line"])), {"letters": ""})["letters"][int(r["index"]):][:1] != r["letter"]:
                raise SystemExit(f"letters.csv and text.json in {a.placed} do not belong together: run place_text.py again")
    images, times = {}, defaultdict(list)
    for (c, _), q in rows.items():
        for r in q:
            if r.get("times"):
                times[c, key(r)].append((max(float(r["times"]), 1e-9), r["prefers"]))

    def doubt(c, r):
        """The letter that the reader likes better, and how many times more: the mean on all the maps that show this letter. Letters that
        the text itself gives as lost are not judged"""
        t = times.get((c, key(r))) if known[c, int(r["line"])]["states"][int(r["index"])] != "restored" else None
        return (max(t)[1], float(f"{np.exp(np.mean([np.log(v) for v, _ in t])):.3g}")) if t else ("", 0)
    for name in {m for _, m in rows}:
        file = next((f / name for f in a.maps if (f / name).is_file()), None)
        if file is None:
            raise SystemExit(f"{name} is not in {' or '.join(map(str, a.maps))}")
        image, k = P.open_map(file, a.invert), summary[name]["um_per_pixel"] / S.UM
        images[name] = np.asarray(image.resize((round(image.size[0] * k), round(image.size[1] * k)), Image.BOX if k < 1 else Image.BILINEAR), np.float32), k
    for c in sorted({c for c, _ in rows}):
        lines, views = [], []
        for n in sorted(l for d, l in known if d == c and known[d, l]["letters"]):
            e = known[c, n]
            as_edited = signs(e["text"])                                       # in a published text the letters lost in a gap are not counted
            lines.append({"n": n, "t": e["text"] if e["text"] != e["letters"] else "", "l": e["letters"], "s": "".join(STATES.get(s, "c") for s in e["states"]), "k": as_edited if as_edited.count("x") == len(e["letters"]) else e["signs"]})
        for number, (_, name) in enumerate(sorted((q for q in rows if q[0] == c), key=lambda q: -len(rows[q]))):
            image, k = images[name]
            box = lambda r: [float(r[q]) * k for q in S.BOX]
            every = np.array([box(r) for r in rows[c, name]])
            x0, y0 = (int(max(0, every[:, i].min() - MARGIN[i] / MM)) for i in (0, 1))
            x1, y1 = (int(min(image.shape[1 - i], every[:, i + 2].max() + MARGIN[i] / MM)) for i in (0, 1))
            views.append({"segment": name, "short": short_name(name), "w": x1 - x0, "h": y1 - y0, "maps": [["", *picture(image[y0:y1, x0:x1], f"{c:02d}-{number + 1}")]], "guess": [],
                          "score": summary[name]["columns"][str(c)]["score"],
                          "rows": [[*key(r), *(round(v - o) for v, o in zip(box(r), (x0, y0, x0, y0))), 0 if r["on_map"] != "1" else 2 if float(r["reader"]) >= .5 else 1, None, None, None, False, False, "", "", "", "", 0,
                                    round(float(r["reader"]), 3), round(float(r["spread_mm"]), 1), *doubt(c, r)] for r in sorted(rows[c, name], key=key)]})
        columns.append({"n": c, "lines": lines, "views": views})
        print(f"column {c}: {len(lines)} lines, on {len(views)} {'map' if len(views) == 1 else 'maps'}", flush=True)
    return columns


data = {"um": S.UM, "columns": placed() if a.placed else published()}
if a.placed:
    data["page"] = {"title": a.title, "limit": LIMIT[any(m.get("taught") for m in json.loads((a.placed / "columns.json").read_text(encoding="utf-8")))]}
    shutil.copyfile(S.ROOT / "viewer/index.html", a.out / "index.html")
(a.out / "data.js").write_text("window.DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
print(f"{len(list((a.out / 'maps').iterdir()))} pictures, {sum(f.stat().st_size for f in a.out.rglob('*') if f.is_file()) / 1e6:.1f} MB in {a.out}")
