"""How many wrong letters does the check of a reading find? Change letters of the published text on purpose, put the text on the maps
again, and count how many of them, and how many right ones, the program points at (docs/place-text.md, "Checking a reading").

    python tools/plant_errors.py --maps MAPS --finer MAPS-1129 --weights WEIGHTS [--plain] [--any] [--columns even] [--out FOLDER]

In every column one certain letter in twenty (at least two) becomes a similar one, in 20 rounds, always the same ones for the same
--seed. Only the maps are used where place_text.py puts that column in the right place (data/placed_letters.csv). For each letter the
program takes, as place_text.py does, how many times more the reader likes another letter there; a letter seen on more maps is judged
by the mean of the logarithms. Above the limit it is blamed.

The reader has studied the placed letters of all the other columns, never of the one it judges. --plain is the reader as it is, --any
changes letters into any other one instead of a similar one. --columns is even, odd, or numbers such as 12,14-16. The limits (11.7, and
27.8 with --plain) were chosen on the odd columns as those that blame 8% of the right letters; --choose does it again on the columns
given.

MAPS, MAPS-1129 and WEIGHTS are the folders of place_text.py. Reading the maps takes half an hour on a laptop (Apple M4) and 2 GB of
memory; what was read is kept in FOLDER (default plant_errors_out, about 250 MB) and used again the next time. FOLDER/planted.csv has
every judgement. Needs numpy, Pillow, torch and timm.
"""
import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import place_text as P  # noqa: E402
import read_letters as RL  # noqa: E402
import teach_reader as T  # noqa: E402

SIMILAR = dict(Α="ΛΔ", Β="ΡΕ", Γ="ΤΠ", Δ="ΑΛ", Ε="ΣΘ", Ζ="ΞΤ", Η="ΝΠ", Θ="ΟΕ", Ι="ΓΤ", Κ="ΧΗ", Λ="ΑΔ", Μ="ΛΝ", Ν="ΗΜ", Ξ="ΖΣ", Ο="ΘΣ", Π="ΗΤ",
               Ρ="ΥΒ", Σ="ΕΟ", Τ="ΓΥ", Υ="ΤΨ", Φ="ΨΡ", Χ="ΚΛ", Ψ="ΦΥ", Ω="ΟΜ")
LIMIT = {False: 11.7, True: 27.8}                                              # taught, plain
DATA = P.ROOT / "data"


def right_places():
    """{(scan, segment, column)} where place_text.py puts the published column in the right place: median under 2 mm from the drawn boxes"""
    far = defaultdict(list)
    for r in csv.DictReader(open(DATA / "placed_letters.csv", encoding="utf-8")):
        if r["drawn_mm"]:
            far[r["map_um"], r["segment"], int(r["column"])].append(float(r["drawn_mm"]))
    return {k for k, v in far.items() if np.median(v) < 2}


def kept(file, make):
    """What make() returns, a dictionary of arrays, from the file if it is there"""
    if not file.exists():
        new = make()
        file.parent.mkdir(parents=True, exist_ok=True)
        part = file.with_suffix(".part.npz")
        np.savez(part, **new)
        part.rename(file)
    return dict(np.load(file))


def read_map(path, weights):
    """The reader's answers along the lines of a map, as place_text.py takes them, with the numbers that the lesson needs"""
    image, k = P.open_map(path), P.pixel_size(path.name) / 1000 / P.PX
    image = image.resize((max(1, round(image.size[0] * k)), max(1, round(image.size[1] * k))), Image.BOX if k < 1 else Image.BILINEAR)
    pitch, _, x, y, _ = P.find_lines(np.asarray(image, np.float32))
    where, (plain, features) = P.read_lines(image, x, y, pitch, lambda crops: RL.ask(crops, weights, features=True))
    return dict(where=where, plain=plain.astype(np.float32), features=features.astype(np.float16), width=np.float64(image.size[0] * P.PX * P.DISTANCE / pitch))


def read_placed(maps, weights):
    """The examples of the lesson: the letters that place_text.py has placed on the 2.399 um maps"""
    rows = [r for r in T.placed(DATA / "placed_letters.csv", None) if r["good"]]
    crops = T.squares(rows, maps)
    have = np.array([c is not None for c in crops])
    spread = lambda v: np.repeat(v, len(T.MOVES))[have]
    plain, features = RL.ask([c for c in crops if c is not None], weights, features=True)
    return dict(plain=plain.astype(np.float32), features=features.astype(np.float16), letter=spread([RL.ALPHABET.index(r["letter"]) for r in rows]),
                column=spread([int(r["column"]) for r in rows]), weight=spread([1. if float(r["spread_mm"]) <= T.SURE else .5 for r in rows]))


def plant(lines, certain, rng, similar):
    """({line: letters} with some certain letters changed, {(line, index): the true letter})"""
    lines, true = {n: list(v) for n, v in lines.items()}, {}
    for n, i in [certain[j] for j in rng.choice(len(certain), max(2, round(.05 * len(certain))), replace=False)]:
        true[n, i] = a = lines[n][i]
        if similar:
            lines[n][i] = P.ALPHABET.index(str(rng.choice(list(SIMILAR[P.ALPHABET[a]]))))
        else:
            others = [k for k in range(24) if k != a]
            p = np.array([P.ALONE[k] for k in others])
            lines[n][i] = int(rng.choice(others, p=p / p.sum()))
    return lines, true


def judge(r, said, lines, c):
    """{(line, index): (the letter that the reader likes best instead, how many times more)}, or None if the column finds no place"""
    found, mean = P.place_columns(r, {c: lines}, (c,))
    if c not in found:
        return None
    _, shift, margins, _ = found[c]
    out = {}
    for n, letters in lines.items():
        if n + shift in r:
            for i, (step, _) in enumerate(P.spread(r[n + shift], mean[n + shift], letters, margins[n])):
                if letters[i] < 24:
                    prefers, times = P.other(said[n + shift], int(round(step)), letters[i])
                    if prefers:
                        out[n, i] = prefers, times
    return out


def main():
    a = argparse.ArgumentParser(description="Change letters of the published text on purpose and count how many the check of a reading finds.")
    a.add_argument("--maps", required=True, type=Path, help="folder with the 2.399 um maps")
    a.add_argument("--finer", type=Path, help="folder with the 1.129 um maps")
    a.add_argument("--weights", required=True, help="folder with letterclass-v1")
    a.add_argument("--columns", default="even", help="even, odd, or numbers such as 12,14-16 (default: even)")
    a.add_argument("--plain", action="store_true", help="the reader as it is, without the lesson of the other columns")
    a.add_argument("--any", action="store_true", help="change letters into any other one, not into a similar one")
    a.add_argument("--rounds", type=int, default=20)
    a.add_argument("--seed", type=int, default=36)
    a.add_argument("--limit", type=float, help="how many times more likely another letter must be (default 11.7; 27.8 with --plain)")
    a.add_argument("--choose", action="store_true", help="instead, find the limit that blames 8%% of the right letters")
    a.add_argument("--out", type=Path, default=Path("plant_errors_out"))
    a = a.parse_args()
    P.Reader(a.weights)
    RL.writable(a.out)
    written = P.entries(DATA / "edition_lines.json")
    text, state = P.load_text(written), {(e["column"], e["line"], i): s for e in written for i, s in enumerate(e["states"])}
    wanted = [c for c in sorted(text) if c % 2 == (a.columns == "odd")] if a.columns in ("even", "odd") else P.columns_asked(a.columns, text)
    good = right_places()
    folders = [("2.399", a.maps)] + ([("1.129", a.finer)] if a.finer else [])
    todo = [(um, s, sorted(c for u, q, c in good if (u, q) == (um, s) and c in wanted), T.find_map(f, s)) for um, f in folders for s in sorted({q for u, q, _ in good if u == um})]
    todo = [t for t in todo if t[2]]
    if not todo:
        raise SystemExit("none of these columns is in the right place on these maps")
    if not a.plain:
        study, lessons = kept(a.out / "readings/placed.npz", lambda: read_placed(a.maps, a.weights)), {}
        study["features"] = study["features"].astype(np.float32)

    def lesson(c):
        if c not in lessons:
            t = study["column"] != c
            lessons[c] = T.learn(study["features"][t], study["plain"][t], study["letter"][t], study["weight"][t])
        return lessons[c]

    judged, lost = defaultdict(list), 0
    for um, segment, columns, path in todo:
        m = kept(a.out / f"readings/{um}-{segment}.npz", lambda: read_map(path, a.weights))
        for c in columns:
            logp = m["plain"] if a.plain else RL.apply_taught(lesson(c), m["features"].astype(np.float32), m["plain"])
            r, said, _ = P.evidence(m["where"], logp, float(m["width"]))
            certain = [(n, i) for n, v in text[c].items() for i, k in enumerate(v) if k < 24 and state[c, n, i] == "certain"]
            for k in range(a.rounds):
                lines, true = plant(text[c], certain, np.random.default_rng([a.seed, c, k, int(a.any)]), not a.any)
                answers = judge(r, said, lines, c)
                if answers is None:
                    lost += 1
                    continue
                for (n, i), q in answers.items():
                    judged[c, n, i, k].append((*q, lines[n][i], true.get((n, i), lines[n][i])))
        print(f"{segment[15:19]}, {um} um: columns {', '.join(map(str, columns))}", flush=True)
    rows = []
    for (c, n, i, k), v in sorted(judged.items()):
        times = float(np.exp(np.mean([np.log(max(q[1], 1e-9)) for q in v])))
        rows.append(dict(round=k + 1, column=c, line=n, index=i, letter=P.ALPHABET[v[0][3]], state=state[c, n, i], written=P.ALPHABET[v[0][2]], prefers=max(v, key=lambda q: q[1])[0], times=times, maps=len(v)))
    wrong, right = [r for r in rows if r["written"] != r["letter"]], [r for r in rows if r["written"] == r["letter"] and r["state"] == "certain"]
    limit = a.limit or LIMIT[a.plain]
    if a.choose:
        limit = float(np.quantile([r["times"] for r in right], .92))
        print(f"limit that blames 8% of the right letters of columns {', '.join(map(str, wanted))}: {limit:.1f}")
    for r in rows:
        r["blamed"], r["times"] = int(r["times"] >= limit), f"{r['times']:.5g}"
    with open(a.out / "planted.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    name = lambda v: np.array([f"{r['column']}/{r['line']}" for r in v])
    for what, part in (("wrong letters found", wrong), ("right letters blamed", right)):
        s = RL.share(np.array([r["blamed"] for r in part], float), name(part))
        print(f"{what}: {s['right']} of {len(part)}, {s['share']:.1%} ({s['from']:.1%} to {s['to']:.1%})")
    found = [r for r in wrong if r["blamed"]]
    if found:
        print(f"the true letter proposed: {np.mean([r['prefers'] == r['letter'] for r in found]):.0%} of the times")
    print(f"limit {limit:.1f}, {a.rounds} rounds, {len({(r['column'], r['line'], r['index']) for r in wrong})} different letters changed" + (f"; {lost} times a column found no place" if lost else ""))
    (a.out / "summary.json").write_text(json.dumps({"columns": wanted, "plain": a.plain, "any": a.any, "limit": limit, "wrong": len(wrong), "found": len(found), "right": len(right), "blamed": sum(r["blamed"] for r in right)}) + "\n")
    print("written:", a.out / "planted.csv")


if __name__ == "__main__":
    main()
