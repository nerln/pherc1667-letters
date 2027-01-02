"""Does the lesson of one scroll help on others? Repeats the test of docs/teach.md#on-other-scrolls.

    python tools/other_scrolls.py --weights weights [--letters herculabels] [--taught data/taught_reader.npz] [--out other_scrolls.csv]

--weights  the folder of letterclass-v1, as for read_letters.py
--letters  where the letters go. What is missing is downloaded from HercuLabels by Dreamskid, version 2027.01.01.1, CC BY-NC 4.0: the index
           of its letters (5 MB) and a picture of 6 mm of ink map around each letter used (about 50 MB)
--taught   the lesson to try: any file written by teach_reader.py

The letters are those that HercuLabels marks as sure, with one candidate, on the scrolls that have at least 30 of them in at least 5 groups of
text lines. PHerc. 1667 is out, because the lesson comes from it, and so is PHerc. 1218 (14 letters, left out before the test). Each is read
in a square of 4.6 mm around its box, by the reader as it is and after the lesson. Prints the share named right on each scroll, the mean over
the scrolls and its 95% interval: text lines drawn again 5,000 times inside each scroll, and then the scrolls as well.

Needs numpy, Pillow, torch and timm. Two or three minutes on a laptop after the download.
"""
import argparse
import csv
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_letters as RL  # noqa: E402
from score_map import WINDOW_MM  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VERSION = "6ad182e7a1bb5aba684125ab285b80b825678411"
SOURCE = f"https://huggingface.co/datasets/Dreamskid/herculabels/resolve/{VERSION}/pictures/"
OUT, LEAST, GROUPS = ("PHerc1667", "PHerc1218", "PHercParis4"), 30, 5
PX = .038384                                                                     # mm in one pixel of the grid the reader works on


def fetch(path, target, tries=5):
    if target.exists() and target.stat().st_size:
        return
    for k in range(tries):
        try:
            data = urllib.request.urlopen(urllib.request.Request(SOURCE + path, headers={"User-Agent": "python-urllib"}), timeout=60).read()
            part = target.with_name(target.name + ".part")
            part.write_bytes(data)
            part.rename(target)
            return
        except OSError as error:
            if k == tries - 1:
                raise SystemExit(f"{SOURCE + path}: {error}. Run the command again: it goes on from here")
            time.sleep(3 * (k + 1))


def group(r):
    """The text line of a letter. Where the index gives no line, a band 7 mm high; columns are told apart every 60 mm"""
    box, size = r["box_yx"], r["size_mm"]
    mm = size[0] / (box[2] - box[0])
    y, x = (box[0] + box[2]) / 2 * mm, (box[1] + box[3]) / 2 * mm
    return f"{r['zone']}|{r['canvas']}|{'band ' + str(int(y // 7)) if r['line'] is None else 'line ' + str(r['line'])}|{int(x // 60)}"


def choose(index):
    """{scroll: [letters]}, in the order of their names"""
    found = {}
    for r in index:
        if not r["scroll"].startswith(OUT) and r["letter"] in RL.ALPHABET and r.get("rd") and not r.get("off_ink_map") and r.get("box_win") and r["certainty"] == "sure" and len(r["candidates"]) == 1:
            found.setdefault(r["scroll"], []).append(r | {"group": group(r)})
    return {s: v for s, v in sorted(found.items()) if len(v) >= LEAST and len({r["group"] for r in v}) >= GROUPS}


def square(file, r):
    """The square of 4.6 mm around the box, as read_letters.cut draws it. Ink is bright; box_win is y0, x0, y1, x1 in fiftieths of a millimetre"""
    image = Image.open(file).convert("L")
    wide, tall = round(r["win_mm"] / PX), round(r["win_mm"] * image.size[1] / image.size[0] / PX)
    ink = np.asarray(image.resize((wide, tall), Image.BOX if wide < image.size[0] else Image.BILINEAR), np.float32) / 255
    y0, x0, y1, x1 = r["box_win"]
    x, y, h = (x0 + x1) / 100 / PX, (y0 + y1) / 100 / PX, WINDOW_MM / 2 / PX
    return RL.cut(ink, [v * RL.GRID for v in (x - h, y - h, x + h, y + h)]).astype(np.uint8)


def gain(scrolls, before, after, draws=5000):
    """Mean over the scrolls of the points gained; interval over the text lines, and over lines and scrolls"""
    random, means, drawn = np.random.default_rng(41), [], []
    for s, rows in scrolls.items():
        _, k = np.unique([r["group"] for r in rows], return_inverse=True)
        points, letters = np.bincount(k, after[s].astype(float) - before[s]), np.bincount(k)
        again = random.integers(0, len(letters), (draws, len(letters)))
        means.append(100 * points.sum() / letters.sum())
        drawn.append(100 * points[again].sum(1) / letters[again].sum(1))
    drawn = np.stack(drawn, 1)
    lines = np.percentile(drawn.mean(1), [2.5, 97.5])
    both = np.percentile(np.take_along_axis(drawn, random.integers(0, drawn.shape[1], drawn.shape), 1).mean(1), [2.5, 97.5])
    return means, lines, both


def main():
    a = argparse.ArgumentParser(description="Name the letters of other scrolls, before and after a lesson.")
    a.add_argument("--weights", required=True)
    a.add_argument("--letters", type=Path, default=Path("herculabels"))
    a.add_argument("--taught", default=ROOT / "data/taught_reader.npz")
    a.add_argument("--out", type=Path, help="write one row per letter: right or wrong, before and after")
    a = a.parse_args()
    lesson = RL.lesson(a.taught, "names")
    (a.letters / "crops").mkdir(parents=True, exist_ok=True)
    fetch("letters/letters.json", a.letters / "letters.json")
    scrolls = choose(json.loads((a.letters / "letters.json").read_text(encoding="utf-8")))
    rows = [r for v in scrolls.values() for r in v]
    files = [a.letters / "crops" / "__".join(r["rd"].split("/")[-2:]) for r in rows]
    missing = [(r["rd"], f) for r, f in zip(rows, files) if not f.exists()]
    print(f"{len(rows)} sure letters on {len(scrolls)} scrolls, {len(missing)} pictures to download", flush=True)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda q: fetch(*q), missing))

    plain, features = RL.ask([square(f, r) for f, r in zip(files, rows)], a.weights, features=True)
    taught = RL.apply_taught(lesson, features, plain)
    true, at = np.array([RL.ALPHABET.index(r["letter"]) for r in rows]), np.array([r["scroll"] for r in rows])
    right = [p.argmax(1) == true for p in (plain, taught)]
    before, after = ({s: v[at == s] for s in scrolls} for v in right)
    means, lines, both = gain(scrolls, before, after)
    print(f"\n{'scroll':<14}{'letters':>8}{'as it is':>10}{'after the lesson':>18}")
    for s in sorted(scrolls, key=lambda s: -len(scrolls[s])):
        print(f"{s:<14}{len(scrolls[s]):>8}{before[s].mean():>10.1%}{after[s].mean():>18.1%}")
    print(f"{'mean':<14}{len(rows):>8}{np.mean([v.mean() for v in before.values()]):>10.1%}{np.mean([v.mean() for v in after.values()]):>18.1%}")
    print(f"\ngain: {np.mean(means):+.1f} points ({lines[0]:+.1f} to {lines[1]:+.1f}; with the scrolls drawn again too, {both[0]:+.1f} to {both[1]:+.1f}); {sum(m > 0 for m in means)} scrolls of {len(means)} go up")
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["id", "scroll", "plain", "taught"])
            w.writerows([r["id"], r["scroll"], int(b), int(t)] for r, b, t in zip(rows, *right))
        print("written:", a.out)


if __name__ == "__main__":
    main()
