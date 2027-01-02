"""Read letters on an ink map of this scroll with the reader that teach_reader.py has taught. Nobody tells it where a letter is.

    python tools/read_map.py MAP [MAP ...] --weights WEIGHTS [--taught TAUGHT.npz] [--sure 0.585] [--check] [--out FOLDER]

It finds the lines of the map as place_text.py does, goes along each in steps of 0.7 mm, and writes down a letter where it is sure
enough; of answers less than 2.2 mm apart on a line it keeps the surest. It knows no text and no Greek words.

MAP      the picture of an ink map, ink bright (--invert if dark), upright, not mirrored. --um is the size of a pixel in
         micrometres, read from the name of the official maps.
TAUGHT   default: data/taught_reader.npz, taught on all the columns that place_text.py placed on the 2.399 um maps.
--sure   the probability from which an answer is kept. On columns 13 to 21, each left out of the lesson in turn, 80% of the answers
         above 0.585 were right; on columns 5 to 12, never studied, 63% (docs/teach.md). That was measured with the lesson of
         columns 13 to 21. For the default lesson, which has studied every column that was placed, it is not measured.

Every answer is a guess to be checked by someone who reads papyri. Writes, in FOLDER (default read_map_out), letters.csv (map, found
line, place in mm, letter, how sure, box in pixels of MAP) and a picture for each map. --check compares the answers with the boxes of
data/letters.csv, on the lines of data/lines.json (official maps of PHerc. 1667 only), apart for the columns that the reader has
studied. Needs numpy, Pillow, torch and timm.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import place_text as P  # noqa: E402
import read_letters as RL  # noqa: E402

APART, NEAR, PIXEL = 2.2, 1.85, .002399                                        # mm between two answers; from an answer to a drawn box; mm in a pixel of letters.csv


def answers(line, x, p, sure, use=None):
    """The squares whose best letter is sure enough, the surest first, at least APART mm from each other on a line"""
    top, out = p.max(1), []
    for f in np.unique(line):
        kept = []
        t = np.nonzero((line == f) & (top >= sure) & (True if use is None else use))[0]
        for j in t[np.argsort(-top[t])]:
            if all(abs(x[j] - x[q]) >= APART for q in kept):
                kept.append(j)
        out += sorted(kept, key=lambda j: x[j])
    return out


def drawn(segment):
    """Boxes of data/letters.csv on a segment: (x, y, number of the letter, column, line, index); and its lines: (column, line, points in mm)"""
    boxes = [((float(r["box_x0"]) + float(r["box_x1"])) / 2 * PIXEL, (float(r["box_y0"]) + float(r["box_y1"])) / 2 * PIXEL, RL.ALPHABET.index(r["letter"]), int(r["column"]), int(r["line"]), int(r["index"]))
             for r in csv.DictReader(open(P.ROOT / "data/letters.csv", encoding="utf-8")) if r["segment"] == segment and r["letter"] in RL.ALPHABET and r["state"] in ("certain", "uncertain", "above_line")]
    lines = [(int(r["column"]), int(r["line"]), np.array(r["points"], float) * 8 * PIXEL) for r in json.loads((P.ROOT / "data/lines.json").read_text()) if r["segment"] == segment]
    return np.array(boxes).reshape(-1, 6), lines


def compare(segment, line, x, y, p, sure):
    """[(column, line, right, index)] for the answers on the lines of the edition that were placed on this segment"""
    boxes, lines = drawn(segment)
    on = np.full(len(x), -1)
    for i, (_, _, q) in enumerate(lines):
        on[(x >= q[0, 0] - 1.5) & (x <= q[-1, 0] + 1.5) & (np.abs(y - np.interp(x, q[:, 0], q[:, 1])) <= 1.8)] = i
    out = []
    for group in ({i for i, q in enumerate(lines) if q[0] == c} for c in sorted({q[0] for q in lines})):
        for j in answers(line, x, p, sure, np.isin(on, list(group))):
            far = np.hypot(boxes[:, 0] - x[j], boxes[:, 1] - y[j])
            m = int(far.argmin())
            out.append((*lines[on[j]][:2], bool(far[m] <= NEAR and boxes[m, 2] == p[j].argmax()), tuple(boxes[m, 3:].astype(int))))
    return out


def main():
    a = argparse.ArgumentParser(description="Read letters on an ink map with a reader that has studied the columns already read.")
    a.add_argument("maps", nargs="+", type=Path)
    a.add_argument("--weights", required=True, help="folder with letterclass-v1")
    a.add_argument("--taught", type=Path, default=P.ROOT / "data/taught_reader.npz")
    a.add_argument("--sure", type=float, default=.585, help="keep the answers of at least this probability (default %(default)s)")
    a.add_argument("--um", type=float, help="micrometres in one pixel of the picture; read from the name of the official maps")
    a.add_argument("--invert", action="store_true", help="ink is dark on the picture")
    a.add_argument("--check", action="store_true", help="compare with the boxes of data/letters.csv")
    a.add_argument("--out", type=Path, default=Path("read_map_out"))
    a.add_argument("--font", default="/System/Library/Fonts/Supplemental/Arial Unicode.ttf", help="any font with Greek, for the pictures")
    a = a.parse_args()
    if missing := [str(m) for m in [*a.maps, a.taught] if not m.is_file()]:
        raise SystemExit(f"no such file: {', '.join(missing)}")
    if len({m.name for m in a.maps}) < len(a.maps):
        raise SystemExit("two of the maps have the same file name: run them one at a time, each with its own --out")
    if a.check and len({m.name.split("__")[0] for m in a.maps}) < len(a.maps):
        raise SystemExit("--check counts answers by segment: give one map per segment")
    if nameless := [m.name for m in a.maps if not (a.um or P.pixel_size(m.name))]:
        raise SystemExit(f"{', '.join(nameless)}: give --um, the size of one pixel in micrometres")
    reader, lesson, studied = P.Reader(a.weights), RL.lesson(a.taught, "finds"), {int(c) for c in RL.lesson(a.taught, "finds")["columns"]}
    RL.writable(a.out)
    everything, compared = [], []
    for path in a.maps:
        line, x, y, (plain, features) = P.windows(path, lambda crops: RL.ask(crops, reader.weights, features=True), a.um, a.invert)
        p, rows, um = np.exp(RL.apply_taught(lesson, features, plain))[:, :24], [], a.um or P.pixel_size(path.name)
        image = P.open_map(path, a.invert)
        m = np.asarray(image.resize((round(image.size[0] * um / 1000 / P.PX), round(image.size[1] * um / 1000 / P.PX)), Image.BOX if um / 1000 < P.PX else Image.BILINEAR), np.float32)
        for j in answers(line, x, p, a.sure):
            box, _ = P.box_of(m, x[j], y[j], 3.7)
            rows.append({"map": path.name, "line": int(line[j]) + 1, "x_mm": round(float(x[j]), 2), "y_mm": round(float(y[j]), 2), "letter": RL.ALPHABET[int(p[j].argmax())], "reader": round(float(p[j].max()), 3),
                         **{f"box_{q}": round(z * 1000 / um, 1) for q, z in zip(("x0", "y0", "x1", "y1"), box)}})
        everything += rows
        print(f"{path.name[:60]}: {len(rows)} letters on {len({r['line'] for r in rows})} lines", flush=True)
        try:
            short = path.name.split("__")[0] if "__" in path.name else path.stem
            P.draw(path, [r | {"on_map": 1} for r in rows], a.out / f"{short if sum((m.name.split('__')[0] if '__' in m.name else m.stem) == short for m in a.maps) == 1 else path.stem}.jpg", a.font, a.invert)
        except OSError as error:
            print("no picture:", error, file=sys.stderr)
        with open(a.out / "letters.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, ["map", "line", "x_mm", "y_mm", "letter", "reader", "box_x0", "box_y0", "box_x1", "box_y1"], lineterminator="\n")
            w.writeheader()
            w.writerows(everything)
        if a.check:
            compared += compare(path.name.split("__")[0], line, x, y, p, a.sure)
    print(len(everything), "letters in", a.out / "letters.csv")
    if a.check and not compared:
        print("check: nothing to compare. Are the file names those of the official maps?")
    if compared:
        print(f"check counts the answers on the lines of the edition only: {len(compared)} of {len(everything)}")
    for name, part in (("columns it has not studied", [c for c in compared if c[0] not in studied]), ("columns it has studied (not a test)", [c for c in compared if c[0] in studied])):
        if part:
            right = [c for c in part if c[2]]
            share = RL.share(np.array([c[2] for c in part], float), np.array([f"{c[0]}/{c[1]}" for c in part]))
            print(f"check, {name} ({', '.join(map(str, sorted({c[0] for c in part})))}): {len(part)} answers, {len(right)} right ({share['share']:.0%}, 95% interval {share['from']:.0%} to {share['to']:.0%}), {len({c[3] for c in right})} different letters")


if __name__ == "__main__":
    main()
