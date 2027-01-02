"""Teach the letter reader one scroll, from the text that papyrologists have already read.

    python tools/teach_reader.py --maps MAPS --weights WEIGHTS [--letters LETTERS.csv] [--columns 13-21] [--invert] [--out TAUGHT.npz]

place_text.py puts a published text on the ink maps. Every letter it places is an example with its name, and the stretch between
two letters is an example of a place without one. Nobody drew them. This program shows the examples to letterclass-v1, which knows
letters from photographs of papyri. The three networks stay as they are. What is learned is one layer on top, from the 2,560 numbers
that the networks compute just before their last layer, added to the answer that the reader gives already. Two layers, in fact:
  names  24 answers, for a square where a letter is known to be (score_map.py --taught);
  finds  the same and a 25th answer, "no letter in the middle", to read along the lines of a map (read_map.py).

MAPS     folder with the maps on which the letters were placed.
WEIGHTS  folder with letterclass-v1 (see read_letters.py).
LETTERS  what place_text.py wrote for those maps. Default: data/placed_letters.csv, the letters on the 2.399 um maps.
--columns  the columns to study, for example 13-21; the others can then be used as a test. Default: all.

The examples. A letter counts if it has papyrus under it and its place is sure enough (spread_mm up to 1.3; above 0.8 it counts
half). It is shown in five squares of 4.6 mm: centred, and moved by 0.35 mm sideways and by 0.3 mm up and down. For the second
layer the reader also goes along the lines, every 0.7 mm: within 0.5 mm of a letter that letter is the answer, and "no letter" more
than 1 mm away from both of two neighbours, or between two columns, at least 4 mm from the last letter of one and the first of the
other. The distances are for lines about 6.6 mm apart.

The layers are kept small, because the examples are few. How small (0.3) and how much the old answer counts (0.75) were chosen on
columns 13 to 21 of PHerc. 1667, leaving out one of them at a time; --choose does it again. TAUGHT.npz remembers the columns it
studied: a score on them is not a test. With fewer than two columns or 200 letters the reader may get worse. The lesson of columns
13 to 21 took six minutes on a laptop (Apple M4) and 2.3 GB of memory. Needs numpy, Pillow, torch and timm.
"""
import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import place_text as P  # noqa: E402
import read_letters as RL  # noqa: E402

MOVES = ((0, 0), (.35, 0), (-.35, 0), (0, .3), (0, -.3))                       # mm
SURE, ENOUGH = .8, 1.3                                                         # spread_mm
SMALL, TRUST, NOTHING = .3, .75, 24


def placed(file, wanted):
    """Rows of a letters.csv of place_text.py, or of data/placed_letters.csv (2.399 um maps only), for the wanted columns"""
    rows = [r for r in csv.DictReader(open(file, encoding="utf-8")) if r.get("map_um", "2.399") == "2.399" and (not wanted or int(r["column"]) in wanted)]
    return [r | {"where": r.get("map") or r["segment"], "good": r["letter"] in RL.ALPHABET and r.get("on_map", "1") == "1" and float(r["spread_mm"]) <= ENOUGH} for r in rows]


def find_map(maps, name):
    files = [f for f in sorted(Path(maps).iterdir()) if f.name == name or f.name.startswith(name + "__")]
    if len(files) != 1:
        raise SystemExit(f"{len(files)} maps called {name} in {maps}: one is needed")
    return files[0]


def squares(rows, maps, um=None, invert=False):
    """The five squares of every row, in the order of the rows; None where the map has nothing to cut"""
    out = [None] * (len(rows) * len(MOVES))
    for name in sorted({r["where"] for r in rows}):
        file = find_map(maps, name)
        image, k, half = P.open_map(file, invert), (um or P.pixel_size(file.name)) / 1000 / P.PX, P.WINDOW / 2
        ink = np.asarray(image.resize((round(image.size[0] * k), round(image.size[1] * k)), Image.BOX if k < 1 else Image.BILINEAR), np.float32) / 255
        for i, r in enumerate(rows):
            if r["where"] == name:
                for j, (dx, dy) in enumerate(MOVES):
                    x, y = float(r["x_mm"]) + dx, float(r["y_mm"]) + dy
                    c = RL.cut(ink, [q / P.PX * RL.GRID for q in (x - half, y - half, x + half, y + half)])
                    out[i * len(MOVES) + j] = None if c is None else c.astype(np.uint8)
    return out


def along_lines(rows, x, y):
    """What the squares along the lines of one map are examples of: (answer or -1, weight, column). rows: the letters placed there"""
    answer, weight, column, lines = np.full(len(x), -1), np.zeros(len(x)), np.zeros(len(x), int), defaultdict(list)
    for r in rows:
        lines[int(r["column"]), int(r["line"])].append((int(r["index"]), float(r["x_mm"]), float(r["y_mm"]), r))
    for (c, _), letters in lines.items():
        letters.sort(key=lambda q: q[0])
        at, height = np.array([q[1] for q in letters]), np.array([q[2] for q in letters])
        o = np.argsort(at)
        for j in np.nonzero((x > at.min() - 1) & (x < at.max() + 1) & (np.abs(y - np.interp(x, at[o], height[o])) <= 1.2))[0]:
            far = np.abs(at - x[j])
            r = letters[int(far.argmin())][3]
            if far.min() <= .5 and r["good"]:
                answer[j], weight[j], column[j] = RL.ALPHABET.index(r["letter"]), 1. if float(r["spread_mm"]) <= SURE else .5, c
            elif far.min() > 1.:
                before, after = [q for q in letters if q[1] < x[j]], [q for q in letters if q[1] > x[j]]
                if before and after:
                    a, b = max(before, key=lambda q: q[1]), min(after, key=lambda q: q[1])
                    if b[0] == a[0] + 1 and all(float(q[3]["spread_mm"]) <= ENOUGH and q[3].get("on_map", "1") == "1" for q in (a, b)):
                        answer[j], weight[j], column[j] = NOTHING, 1., c
    ends = {c: (min(q[1] for k, v in lines.items() if k[0] == c for q in v), max(q[1] for k, v in lines.items() if k[0] == c for q in v)) for c in {k[0] for k in lines}}
    for c in ends:
        if c + 1 in ends:
            t = (x > ends[c][1] + 4) & (x < ends[c + 1][0] - 4) & (answer < 0)
            answer[t], weight[t], column[t] = NOTHING, 1., c
    return answer, weight, column


def learn(features, plain, answer, weight, answers=24, small=SMALL, trust=TRUST, rounds=60):
    """The layer: a logistic regression on the standardised features, kept small, on top of the plain answer"""
    import torch
    torch.manual_seed(0)
    mean, spread = features.mean(0), features.std(0) + 1e-3
    base = np.zeros((len(plain), answers), np.float32)
    base[:, :24] = trust * plain
    x, base, y = torch.from_numpy((features - mean) / spread), torch.from_numpy(base), torch.from_numpy(answer.astype(np.int64))
    w = torch.from_numpy((weight / weight.sum()).astype(np.float32))
    layer, offset = torch.zeros(x.shape[1], answers, requires_grad=True), torch.zeros(answers, requires_grad=True)
    step = torch.optim.LBFGS([layer, offset], max_iter=rounds, history_size=10, line_search_fn="strong_wolfe")

    def loss():
        step.zero_grad()
        v = (w * torch.nn.functional.cross_entropy(base + x @ layer + offset, y, reduction="none")).sum() + small / 2 * (layer ** 2).sum() + 5e-5 * (offset ** 2).sum()
        v.backward()
        return v

    step.step(loss)
    return dict(layer=layer.detach().numpy(), offset=offset.detach().numpy(), mean=mean, spread=spread, trust=np.float32(trust))


def left_out(features, plain, letter, weight, column, **settings):
    """Log probabilities for every square, from a lesson without its column"""
    out = np.zeros_like(plain)
    for c in np.unique(column):
        t = column == c
        out[t] = RL.apply_taught(learn(features[~t], plain[~t], letter[~t], weight[~t], **settings), features[t], plain[t])
    return out


def main():
    a = argparse.ArgumentParser(description="Teach letterclass-v1 one scroll from the letters that place_text.py has placed.")
    a.add_argument("--maps", required=True)
    a.add_argument("--weights", required=True)
    a.add_argument("--letters", type=Path, default=P.ROOT / "data/placed_letters.csv")
    a.add_argument("--columns", default="", help="columns to study, for example 13-21 (default: all)")
    a.add_argument("--um", type=float, help="micrometres in one pixel of the maps; read from the name of the official ones")
    a.add_argument("--invert", action="store_true", help="ink is dark on the maps")
    a.add_argument("--choose", action="store_true", help="find the two settings again, leaving out one column at a time")
    a.add_argument("--out", type=Path, default=Path("taught.npz"))
    a = a.parse_args()
    if a.out.suffix != ".npz":
        a.out = a.out.with_name(a.out.name + ".npz")
    if missing := [str(f) for f in (a.letters, Path(a.maps)) if not f.exists()]:
        raise SystemExit(f"no such file or folder: {', '.join(missing)}")
    RL.writable(a.out.parent)
    P.Reader(a.weights)
    wanted = set(P.columns_asked(a.columns, {int(r["column"]): 0 for r in placed(a.letters, None)}))
    everything = placed(a.letters, wanted)
    rows = [r for r in everything if r["good"]]
    if len({r["column"] for r in rows}) < 2 or len(rows) < 200:
        raise SystemExit(f"{len(rows)} good letters in {len({r['column'] for r in rows})} columns: at least 200 in two columns are needed, or the reader gets worse")
    files = {name: find_map(a.maps, name) for name in {r["where"] for r in everything}}
    if nameless := [f.name for f in files.values() if not (a.um or P.pixel_size(f.name))]:
        raise SystemExit(f"{', '.join(nameless)}: give --um, the size of one pixel in micrometres")

    crops = squares(rows, a.maps, a.um, a.invert)
    have = np.array([c is not None for c in crops])
    spread = lambda v: np.repeat(v, len(MOVES))[have]
    letter, column = spread([RL.ALPHABET.index(r["letter"]) for r in rows]), spread([int(r["column"]) for r in rows])
    weight, centred = spread([1. if float(r["spread_mm"]) <= SURE else .5 for r in rows]), (np.arange(len(crops)) % len(MOVES) == 0)[have]
    print(f"{len(rows)} letters of columns {', '.join(map(str, sorted(set(column.tolist()))))}: reading {have.sum()} squares", flush=True)
    plain, features = RL.ask([c for c in crops if c is not None], a.weights, features=True)
    plain = plain.astype(np.float32)
    small, trust = SMALL, TRUST
    if a.choose:
        tried = {}
        for t in (.5, .75, 1.):
            for s in (.003, .01, .03, .1, .3, 1.):
                p = left_out(features, plain, letter, weight, column, small=s, trust=t, rounds=30)[centred]
                tried[s, t] = -float((weight[centred] * p[np.arange(len(p)), letter[centred]]).sum() / weight[centred].sum())
                print(f"  layer kept small by {s}, old answer times {t}: loss {tried[s, t]:.3f}", flush=True)
        small, trust = min(tried, key=tried.get)
        print(f"chosen: {small}, {trust}")
    p = left_out(features, plain, letter, weight, column, small=small, trust=trust)
    right = lambda q: float((q[centred].argmax(1) == letter[centred]).mean())
    print(f"placed letters named right, each with its column left out of the lesson: {right(p):.1%}; by the plain reader: {right(plain):.1%}", flush=True)
    names = learn(features, plain, letter, weight, small=small, trust=trust)

    F, L, A, W = [], [], [], []
    for name in dict.fromkeys(r["where"] for r in everything):
        _, x, y, (q, f) = P.windows(files[name], lambda c: RL.ask(c, a.weights, features=True), a.um, a.invert)
        answer, w, _ = along_lines([r for r in everything if r["where"] == name], x, y)
        t = answer >= 0
        print(f"{name[:40]}: {len(x)} squares along the lines, {int((answer[t] < NOTHING).sum())} on a letter, {int((answer[t] == NOTHING).sum())} without one", flush=True)
        F, L, A, W = F + [f[t]], L + [q[t].astype(np.float32)], A + [answer[t]], W + [w[t]]
    finds = learn(np.concatenate([*F, features]), np.concatenate([*L, plain]), np.concatenate([*A, letter]), np.concatenate([*W, weight / len(MOVES)]), NOTHING + 1, small, trust)

    small_numbers = {"layer": np.float16, "offset": np.float32, "mean": np.float32, "spread": np.float32}
    np.savez_compressed(a.out, **{f"{n}_{k}": v[k].astype(t) for n, v in (("names", names), ("finds", finds)) for k, t in small_numbers.items()},
                        trust=np.float32(trust), small=np.float32(small), columns=np.array(sorted(set(column.tolist()))), letters=np.int64(len(rows)))
    print("written:", a.out, f"({a.out.stat().st_size / 1000:.0f} kB)")


if __name__ == "__main__":
    main()
