"""How many of the letters that papyrologists read can be recognised on an ink map of PHerc. 1667, letter by letter, without the text?

    python tools/score_map.py MAPS --weights WEIGHTS [--out FOLDER]
    python tools/score_map.py MAPS --against MAPS2 --weights WEIGHTS [--out FOLDER]

Example 1, the official 2.399 um maps (as downloaded by `read_letters.py maps`):
    python tools/score_map.py ~/maps/official --weights ~/weights/letterclass-v1 --out score-official
Example 2, your own map against the official one, same letters, same windows:
    python tools/score_map.py ~/maps/mine --against ~/maps/official --weights ~/weights/letterclass-v1

MAPS     a folder with one image per segment (JPG, PNG or TIF, any size). The image must cover the same flattened canvas as the
         official map, so a position is found by scaling with the width and the height. The file name starts with the segment name
         or contains its w number (w018). Ink is bright on the map, as on the official one; --invert if yours is dark.
WEIGHTS  letterclass-v1 (see read_letters.py). The reader is the one of read_letters.py: we import its cut, ask, share, score_lines.

The denominator is every letter the edition reads (state certain, uncertain or above_line, one of the 24 letters) in the columns
that your maps cover. A letter with no box in data/letters.csv, or whose segments you did not give, counts as not recognised. A
letter on two segments counts once, and is recognised if the first guess is right on at least one. A box that letters.csv marks
as ink "none" (no ink visible there) is not read: that letter counts as not recognised, as in reader.csv. If data/missing_letters.csv
exists (same columns as letters.csv, for letters with a predicted box) those boxes are read too and reported apart. Per column and
in total it writes: letters read by the edition, placed, recognised, share with a 95% interval (whole text lines drawn again 5,000
times, seed 0), the same for the letters the edition calls certain, the share with letters shuffled (chance), and how many columns
reach 70%, the share the 2027 Grand Prize asks for in every column. If data/blanks.csv exists (boxes on blank papyrus, columns
segment, box_x0, box_y0, box_x1, box_y1) it also tells how often the reader is sure of a letter on a blank, next to real letters.

The window. Every letter is read in the same square window of --window-mm millimetres (default 4.6) centred on its box, so that
the size and the shape of a box drawn around a known letter tell the reader nothing. The size was chosen among 3.4, 3.8, 4.2,
4.6 and 5.0 mm on the odd columns only. --tight reads the tight boxes of data/letters.csv instead, as our published figures did
(730 of 1,764 on the official maps).

--against compares two maps on the same certain letters, on the windows that both maps cover whole (the map of MAPS2 is first
moved by the block shift that fits it best on MAPS). It counts rows (a letter on two segments twice), as our published comparison
of the 2.399 and 1.129 um maps does, and with --tight reproduces it: 487 letters, 262 and 272 right, +2.1 points (-2.2 to +6.6).
The result depends on the framing: with the default window (MAPS = 2.399 um, MAPS2 = 1.129 um) it is 455 letters, 259 and 288
right, +6.4 points (+2.1 to +11.0). The output counts MAPS as "first" and MAPS2 as "second".

--floor reads real papyrus where the letter is not: the same windows moved half a line down (as read_letters.py does), and the
blank windows of data/blanks.csv (each letter gets a blank of its segment, or of any segment if its own has none, drawn at
random, mean of 100 draws; all the blanks lie between columns, on w013, w018 and w023). Both are printed
next to chance (letters shuffled): that is what a map has to beat.

--taught FILE reads with the reader that teach_reader.py has taught on some columns of this scroll, and says apart how it does on the
columns that it has not studied: only those are a test.

Output in FOLDER (default score_map_out): summary.json and letters.csv, one row per letter of the edition. Needs numpy, Pillow,
torch and timm only; the reader runs on MPS, CUDA or CPU.
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_letters as RL  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parent.parent
ALPHABET, READ_STATES, PRIZE = RL.ALPHABET, ("certain", "uncertain", "above_line"), 0.70
UM = 38.384                            # micrometres in one pixel of the grid the reader works on
MAP_UM = 2.399                         # micrometres in one pixel of the official map, the unit of the boxes
WINDOW_MM = 4.6                        # side of the square window each letter is read in (chosen on the odd columns)
BOX = ("box_x0", "box_y0", "box_x1", "box_y1")


# ---------------------------------------------------------------- maps

def canvas(segment):
    """Size of the official 1/8 map of a segment: the labels of this package lie on the same canvas"""
    return Image.open(ROOT / "labels" / f"{segment}.png").size


def grid_size(segment):
    w, h = canvas(segment)
    return w // 2, h // 2


def find_map(folder, segment):
    """The image of a segment in a folder: name starts with the segment name, or holds its w number"""
    files = sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".tif", ".tiff") and not p.name.startswith("."))
    hit = [p for p in files if p.name.startswith(segment)]
    number = int(re.search(r"w(\d+)", segment).group(1))
    hit = hit or [p for p in files if (m := re.search(r"(?<![0-9A-Za-z])w(\d{2,3})(?!\d)", p.name)) and int(m.group(1)) == number]
    if len(hit) > 1:
        raise SystemExit(f"{len(hit)} images for {segment[15:19]} in {folder}: keep one map per segment in a folder ({', '.join(p.name for p in hit[:3])})")
    return hit[0] if hit else None


def load_map(path, size, invert=False):
    """The image as grey levels 0..255 on the grid of the reader (half the 1/8 canvas), same resizing as read_letters.open_maps"""
    im = Image.open(path)
    if im.mode != "L":
        a = np.asarray(im)
        if a.ndim == 2 and a.dtype != np.uint8:
            high = float(a.max())
            full = 1 if high <= 1.5 else next((t for t in (255, 1023, 4095, 65535) if high <= t), high)
            a = np.clip(a.astype(np.float64) * 255 / full, 0, 255).round().astype(np.uint8)
            im = Image.fromarray(a, "L")
        else:
            im = im.convert("L")
    if invert:
        im = Image.fromarray(255 - np.asarray(im))
    if im.size != size:
        im = im.resize(size, Image.BOX if im.size[0] >= size[0] and im.size[1] >= size[1] else Image.BILINEAR)
    return np.asarray(im, np.float32)


def open_folder(folder, segments, invert=False):
    maps = {}
    for s in sorted(segments):
        p = find_map(folder, s)
        if p is None:
            print(f"  no image for {s[15:19]} in {folder}", file=sys.stderr)
        else:
            maps[s] = load_map(p, grid_size(s), invert)
    return maps


# ---------------------------------------------------------------- data

def edition(data):
    """Every letter the edition reads: {(column, line, index): (letter, state)}"""
    out = {}
    for e in json.loads((data / "edition_lines.json").read_text(encoding="utf-8")):
        for i, (c, s) in enumerate(zip(e["letters"], e["states"])):
            if s in READ_STATES and c in ALPHABET:
                out[str(e["column"]), str(e["line"]), i] = (c, s)
    return out


def boxes(file, wanted):
    """Rows of a csv with a box, for the wanted states (None: any state), letters of the 24"""
    rows = [r for r in csv.DictReader(open(file, encoding="utf-8")) if r["letter"] in ALPHABET and r["box_x0"] and (wanted is None or r["state"] in wanted)]
    rows = [r | {"ink": r.get("ink") or "damaged"} for r in rows]
    return [r | {"box": [float(r[k]) for k in BOX]} for r in rows]


def window(box, mm):
    """The square of mm millimetres centred on a box, in the same map pixels"""
    x, y, h = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, mm * 1000 / MAP_UM / 2
    return [x - h, y - h, x + h, y + h]


def read(rows, maps, weights, down=None, taught=None):
    """Log probabilities of the 24 letters for every row whose segment has a map and whose box can be cut; the other rows get None"""
    crops = [cut(maps[r["segment"]], r["box"], down[k] if down else 0) if r["segment"] in maps else None for k, r in enumerate(rows)]
    have = [k for k, c in enumerate(crops) if c is not None]
    out = [None] * len(rows)
    if have:
        for k, v in zip(have, RL.ask([crops[k] for k in have], weights, taught)):
            out[k] = v
    return out


def cut(ink, box, down=0):
    return RL.cut(ink / 255, box, down)


# ---------------------------------------------------------------- the score

def per_letter(ed, rows, logp):
    """One entry per letter of the edition: the best reading among its rows"""
    at = {key: k for k, key in enumerate(ed)}
    n = len(at)
    truth = np.array([ALPHABET.index(ed[k][0]) for k in at])
    placed, right = np.zeros(n, bool), np.zeros(n, bool)
    best = [(-1.0, None)] * n
    row_letter, row_guess = [], []
    for r, v in zip(rows, logp):
        k = at.get((r["column"], r["line"], int(r["index"])))
        if k is None:
            continue
        placed[k] = True
        if v is None:
            continue
        g = int(v.argmax())
        right[k] |= g == truth[k]
        row_letter.append(k)
        row_guess.append(g)
        mine = float(np.exp(v[truth[k]]))
        if mine > best[k][0]:
            best[k] = (mine, (r["segment"], ALPHABET[g], float(np.exp(v.max())), mine))
    return dict(keys=list(at), truth=truth, placed=placed, right=right, best=best, row_letter=np.array(row_letter, int), row_guess=np.array(row_guess, int))


def chance(L, draws=100):
    """Share recognised if the letters were shuffled among the placed ones: per letter, 0..1"""
    rng, n, p = np.random.default_rng(0), len(L["truth"]), np.flatnonzero(L["placed"])
    hit = np.zeros(n)
    for _ in range(draws):
        t = L["truth"].copy()
        t[p] = t[rng.permutation(p)]
        ok = np.bincount(L["row_letter"], L["row_guess"] == t[L["row_letter"]], n) > 0
        hit += ok
    return hit / draws


def table(ed, L, ok_keys):
    """Numbers for the whole set and for each column, for all letters and for the certain ones"""
    cols = np.array([k[0] for k in L["keys"]])
    line = np.array([f"{k[0]}/{k[1]}" for k in L["keys"]])
    certain = np.array([ed[k][1] == "certain" for k in L["keys"]])
    rate = chance(L)

    def one(m):
        if not m.any():
            return None
        s = RL.share(L["right"][m].astype(float), line[m])
        return {"read": int(m.sum()), "placed": int(L["placed"][m].sum()), "recognised": s["right"], "share": s["share"], "from": s["from"], "to": s["to"],
                "chance": round(float(rate[m].mean()), 4)}

    covered = np.isin(cols, sorted(ok_keys, key=int))
    out = {"all": one(covered), "certain": one(covered & certain), "columns": {}}
    for c in sorted(set(cols[covered]), key=int):
        out["columns"][c] = {"all": one(cols == c), "certain": one((cols == c) & certain)}
    out["columns_at_70"] = sum(v["all"]["share"] >= PRIZE for v in out["columns"].values())
    out["columns_covered"] = len(out["columns"])
    return out


def show(t, title):
    print(f"\n{title}\n")
    print("column  read placed right  share (95% interval)     | certain: read right  share  | chance")
    for c, v in [*t["columns"].items(), ("all", {"all": t["all"], "certain": t["certain"]})]:
        a, b = v["all"], v["certain"]
        cert = f"{b['read']:5d} {b['recognised']:5d} {b['share']:6.1%}" if b else "    -     -      -"
        print(f"{c:>6} {a['read']:5d} {a['placed']:6d} {a['recognised']:5d} {a['share']:6.1%} ({a['from']:5.1%} to {a['to']:5.1%})  | {cert}   | {a['chance']:5.1%}")
    print(f"columns at {PRIZE:.0%} or more: {t['columns_at_70']} of {t['columns_covered']}")


# ---------------------------------------------------------------- blanks

def blank_rows(file):
    return [r | {"box": [float(r[k]) for k in BOX]} for r in csv.DictReader(open(file, encoding="utf-8")) if r["box_x0"]]


def blank_sureness(blank_logp, real):
    """How often the best letter has probability of at least 0.5 and 0.9: on blank windows, and on the real letters read above"""
    p = [np.exp(v.max()) for v in blank_logp if v is not None]
    q = [np.exp(v.max()) for v in real if v is not None]
    f = lambda a, t: round(float(np.mean(np.array(a) >= t)), 4) if len(a) else None
    return {"blank_windows": len(p), "blank_p_at_least_0.5": f(p, .5), "blank_p_at_least_0.9": f(p, .9),
            "real_letters": len(q), "real_p_at_least_0.5": f(q, .5), "real_p_at_least_0.9": f(q, .9)}


def blank_floor(ed, rows, blanks, blank_logp, draws=100):
    """Share of the edition recognised if every letter were read on a blank window of its segment instead, mean of `draws` draws"""
    rng, by = np.random.default_rng(0), {}
    have = [(b["segment"], v) for b, v in zip(blanks, blank_logp) if v is not None]
    for s, v in have:
        by.setdefault(s, []).append(v)
    pools = [by.get(r["segment"]) or [v for _, v in have] for r in rows]
    shares = [per_letter(ed, rows, [q[rng.integers(len(q))] for q in pools])["right"] for _ in range(draws)]
    return np.mean(shares, 0)


# ---------------------------------------------------------------- two maps

def large_blobs(mask, least):
    """Pixels of the 4-connected blobs of True that hold at least `least` pixels (as scipy.ndimage.label would give, in numpy)"""
    h, w = mask.shape
    pad = np.zeros((h, 1), np.int8)
    d = np.diff(np.concatenate([pad, mask.astype(np.int8), pad], 1), axis=1)
    (row, a), (_, b) = np.nonzero(d == 1), np.nonzero(d == -1)
    b = b - 1                                                  # first and last pixel of every run
    if not len(row):
        return np.zeros_like(mask)
    big = w + 2
    start, end = row * big + a, row * big + b
    lo = np.searchsorted(end, (row - 1) * big + a, "left")     # runs of the row above that touch this run
    hi = np.searchsorted(start, (row - 1) * big + b, "right")
    n = np.maximum(hi - lo, 0)
    u = np.repeat(np.arange(len(row)), n)
    v = np.repeat(lo, n) + np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
    parent = np.arange(len(row))
    while True:
        pu, pv = parent[u], parent[v]
        m = np.minimum(pu, pv)
        new = parent.copy()
        np.minimum.at(new, pu, m)
        np.minimum.at(new, pv, m)
        while not (new[new] == new).all():
            new = new[new]
        if (new == parent).all():
            break
        parent = new
    keep = np.bincount(parent, b - a + 1, len(row))[parent] >= least
    edge = np.zeros(h * (w + 1), np.int32)
    edge[row[keep] * (w + 1) + a[keep]] += 1
    edge[row[keep] * (w + 1) + b[keep] + 1] -= 1
    return np.cumsum(edge.reshape(h, w + 1), 1)[:, :w] > 0


def no_data(m, level=2, mm2=4.0):
    """Where the map holds nothing: blobs of pixels at or under `level`, at least 4 mm2 in all"""
    return large_blobs(m <= level, mm2 / (UM / 1000) ** 2)


def blur(a, sigma=2.0):
    r = int(4 * sigma + .5)
    k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * sigma ** 2))
    k /= k.sum()
    for axis in (0, 1):
        p = np.pad(a.astype(np.float64), [(r, r) if i == axis else (0, 0) for i in range(2)], "symmetric")
        a = sum(w * p[(slice(i, i + a.shape[0]) if axis == 0 else slice(None), slice(i, i + a.shape[1]) if axis == 1 else slice(None))] for i, w in enumerate(k))
    return a


def shifts(a, b, va, vb, side=256, r=12):
    """Block by block: where does the block of a fit best in b, within r pixels? rows of (dy, dx, peak, value at zero)"""
    A, B, out = blur(a), blur(b), []
    for y in range(r, a.shape[0] - side - r, side):
        for x in range(r, a.shape[1] - side - r, side):
            if va[y:y + side, x:x + side].mean() > .1 or vb[y - r:y + side + r, x - r:x + side + r].mean() > .1:
                continue
            t = A[y:y + side, x:x + side]
            t = t - t.mean()
            W, n = B[y - r:y + side + r, x - r:x + side + r], t.size
            num = np.fft.irfft2(np.fft.rfft2(W) * np.conj(np.fft.rfft2(t, W.shape)), W.shape)[:2 * r + 1, :2 * r + 1]

            def window(z):                                     # sum of z over every side x side window, by cumulative sums
                c = np.pad(z, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
                return (c[side:side + 2 * r + 1, side:side + 2 * r + 1] - c[:2 * r + 1, side:side + 2 * r + 1]
                        - c[side:side + 2 * r + 1, :2 * r + 1] + c[:2 * r + 1, :2 * r + 1])
            s1, s2 = window(W), window(W * W)
            c = num / np.sqrt(np.maximum(s2 - s1 ** 2 / n, 1e-6) * (t ** 2).sum() + 1e-9)
            i, j = np.unravel_index(c.argmax(), c.shape)
            out.append((i - r, j - r, float(c.max()), float(c[r, r])))
    return np.array(out).reshape(-1, 4)


def align(a, b, va, vb):
    """Whole-pixel shift (dy, dx) of b on a: median of the good blocks, left at 0 when under one pixel"""
    q = shifts(a, b, va, vb)
    k = q[q[:, 2] >= .4] if len(q) else q
    med = np.median(k[:, :2], 0) if len(k) else np.zeros(2)
    return tuple(int(round(v)) if abs(v) >= 1 else 0 for v in med)


def move(m, dy, dx, fill):
    """m moved so that m[y + dy, x + dx] lands on (y, x)"""
    out, (h, w) = np.full_like(m, fill), m.shape
    out[max(0, -dy):min(h, h - dy), max(0, -dx):min(w, w - dx)] = m[max(0, dy):min(h, h + dy), max(0, dx):min(w, w + dx)]
    return out


def interval(v, line):
    """Mean of v with a 95% interval, drawing whole text lines again 5,000 times"""
    s = RL.share(np.asarray(v, float), line)
    return {"mean": s["share"], "from": s["from"], "to": s["to"]}


def compare(rows, maps_a, maps_b, weights, taught=None):
    """The same certain letters on two maps, on windows that both maps cover whole"""
    both, shift, prep = [s for s in maps_a if s in maps_b], {}, {}
    for s in both:
        va = no_data(maps_a[s])
        vb = no_data(maps_b[s])
        dy, dx = shift[s] = align(maps_a[s], maps_b[s], va, vb)
        print(f"  {s[15:19]} second map moved by {dy},{dx}", flush=True)
        if dy or dx:
            maps_b[s], vb = move(maps_b[s], dy, dx, 0.), move(vb, dy, dx, True)
        prep[s] = (va, vb)
    keep, crops = [], []
    for r in rows:
        s = r["segment"]
        if s not in prep:
            continue
        x0, y0, x1, y1 = (int(round(v / RL.GRID)) for v in r["box"])
        h, w = int(round(.75 * RL.LETTER)), int(round(RL.LETTER))
        Y, X = slice(max(0, y0 - h), y1 + h), slice(max(0, x0 - w), x1 + w)
        ca, cb = cut(maps_a[s], r["box"]), cut(maps_b[s], r["box"])
        if ca is not None and cb is not None and not prep[s][0][Y, X].any() and not prep[s][1][Y, X].any():
            keep.append(r)
            crops.append((ca, cb))
    if not keep:
        return {"rows": 0}
    pa, pb = RL.ask([c[0] for c in crops], weights, taught), RL.ask([c[1] for c in crops], weights, taught)
    truth = np.array([ALPHABET.index(r["letter"]) for r in keep])
    line = np.array([f"{r['column']}/{r['line']}" for r in keep])
    ga, gb = pa.argmax(1) == truth, pb.argmax(1) == truth
    return {"rows": len(keep), "text_lines": len(set(line)), "shifts_second_map": {s[15:19]: list(v) for s, v in shift.items()},
            "right_first": int(ga.sum()), "right_second": int(gb.sum()), "share_first": interval(ga, line), "share_second": interval(gb, line),
            "difference_second_minus_first": interval(gb.astype(float) - ga, line), "only_first": int((ga & ~gb).sum()), "only_second": int((gb & ~ga).sum()),
            "both": int((ga & gb).sum()), "at_least_one": int((ga | gb).sum())}


# ---------------------------------------------------------------- main

def main():
    a = argparse.ArgumentParser(description="How many of the letters read by the papyrologists can be recognised on an ink map.")
    a.add_argument("maps", help="folder with one image per segment")
    a.add_argument("--against", help="a second folder of maps, for a paired comparison")
    a.add_argument("--weights", required=True, help="folder with letterclass-v1 weights")
    a.add_argument("--out", type=Path, default=Path("score_map_out"))
    a.add_argument("--data", type=Path, default=ROOT / "data", help="folder with letters.csv and edition_lines.json")
    a.add_argument("--window-mm", type=float, default=WINDOW_MM, help="side of the square window each letter is read in (default %(default)s)")
    a.add_argument("--tight", action="store_true", help="read the tight boxes of letters.csv instead of one window for all")
    a.add_argument("--floor", action="store_true", help="also read real papyrus: the windows half a line down, and the blank windows")
    a.add_argument("--invert", action="store_true", help="ink is dark on your maps")
    a.add_argument("--taught", type=Path, help="what teach_reader.py wrote: the reader after studying some columns of this scroll")
    a = a.parse_args()
    import place_text as P
    P.Reader(a.weights)                                        # everything that can go wrong early goes wrong here
    if a.taught:
        RL.lesson(a.taught, "names")
    RL.writable(a.out)
    ed = edition(a.data)
    rows = boxes(a.data / "letters.csv", READ_STATES)
    every = {(r["segment"], r["column"]) for r in csv.DictReader(open(a.data / "letters.csv", encoding="utf-8"))}
    missing_file, blanks_file = a.data / "missing_letters.csv", a.data / "blanks.csv"
    extra = boxes(missing_file, READ_STATES) if missing_file.exists() else []
    if not a.tight:
        rows, extra = ([r | {"box": window(r["box"], a.window_mm)} for r in x] for x in (rows, extra))
    maps = open_folder(a.maps, {s for s, _ in every}, a.invert)
    print(len(maps), "maps found;", len(ed), "letters read by the edition")
    covered = {c for s, c in every if s in maps}
    if not covered:
        raise SystemExit("no column is covered by these maps: are the file names those of the segments?")
    seen = [r for r in rows if r["ink"] != "none"]              # a box on no visible ink is not read: the letter counts as not recognised
    logp = read(seen, maps, a.weights, taught=a.taught)
    L = per_letter(ed, seen, logp)
    t = table(ed, L, covered)
    summary = {"maps": sorted(s[15:19] for s in maps), "window_mm": None if a.tight else a.window_mm, "letters": t}
    show(t, "Letters of the edition recognised on these maps (first guess right)")
    if a.taught:
        studied = {str(c) for c in RL.lesson(a.taught, "names")["columns"]}
        new = covered - studied
        print(f"\nThe reader has studied columns {', '.join(sorted(studied, key=int))}: where one of them is in the table above, its score is not a test.")
        if new:
            summary["columns_not_studied"] = u = table(ed, L, new)["all"] | {"columns": sorted(new, key=int)}
            print(f"Columns it has not studied ({', '.join(u['columns'])}): {u['recognised']} of {u['read']} ({u['share']:.1%}, 95% interval {u['from']:.1%} to {u['to']:.1%})")
    if extra:
        L2 = per_letter(ed, seen + [r for r in extra if (r["column"], r["line"], int(r["index"])) in ed], logp + read([r for r in extra if (r["column"], r["line"], int(r["index"])) in ed], maps, a.weights, taught=a.taught))
        summary["with_predicted_boxes"] = table(ed, L2, covered)
        show(summary["with_predicted_boxes"], "The same, with the predicted boxes of data/missing_letters.csv (apart)")
    blanks, blank_logp = [], []
    if blanks_file.exists():
        blanks = blank_rows(blanks_file)                        # already windows (the size is in missing_summary.json)
        blank_logp = read(blanks, maps, a.weights, taught=a.taught)
        if any(v is not None for v in blank_logp):
            summary["blanks"] = blank_sureness(blank_logp, logp)
            print("\nSure of a letter on a blank (p of the best letter):", json.dumps(summary["blanks"]))
    if a.floor:
        half = RL.load(a.data / "letters.csv")[1]
        down = [int(round(half.get((r["segment"], r["column"]), 87.5))) for r in seen]
        F = per_letter(ed, seen, read(seen, maps, a.weights, down, a.taught))
        f = table(ed, F, covered)["all"]
        summary["floor_half_line_down"] = f
        print(f"\nFloor, the same windows moved half a line down: {f['recognised']} of {f['read']} ({f['share']:.1%}); chance {f['chance']:.1%}")
        if any(v is not None for v in blank_logp):
            hit = blank_floor(ed, seen, blanks, blank_logp)
            m = np.array([k[0] in covered for k in ed])
            summary["floor_blank_windows"] = g = {"read": int(m.sum()), "recognised": round(float(hit[m].sum()), 1),
                                                  "share": round(float(hit[m].mean()), 4), "chance": t["all"]["chance"]}
            print(f"Floor, blank windows instead of the letters: {g['recognised']} of {g['read']} ({g['share']:.1%}); chance {g['chance']:.1%}")
    if a.against:
        other = open_folder(a.against, {s for s, _ in every}, a.invert)
        print("\nPaired comparison on the certain letters, windows covered whole by both maps")
        summary["against"] = c = compare([r for r in rows if r["state"] == "certain"], maps, other, a.weights, a.taught)
        print(json.dumps(c, ensure_ascii=False, indent=1))
    (a.out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with open(a.out / "letters.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["column", "line", "index", "letter", "state", "covered", "placed", "recognised", "segment", "reads", "p_reads", "p_letter"])
        for k, key in enumerate(L["keys"]):
            b = L["best"][k][1] or ("", "", 0, 0)
            w.writerow([*key, ed[key][0], ed[key][1], int(key[0] in covered), int(L["placed"][k]), int(L["right"][k]), b[0][15:19], b[1], f"{b[2]:.4f}", f"{b[3]:.4f}"])
    print("\nwritten:", a.out / "summary.json", a.out / "letters.csv")


if __name__ == "__main__":
    main()
