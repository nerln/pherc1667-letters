"""Two judges, letter by letter: which letters of PHerc. 1667 can be recognised on the official ink map without the text?

    python tools/score_map.py MAPS --weights WEIGHTS --out SCORE
    python tools/legibility.py SCORE/letters.csv KEY.csv ANSWERS

Judge 1 is letterclass-v1 as run by score_map.py (one window for every letter). Judge 2 is a model that saw each drawn box (with
a 12% margin) as a single picture, in random order and without text, and named a letter or '-'.
KEY.csv   one row per picture: sheet, cell, kind (letter or blank), column, line, index, letter
ANSWERS   folder with sheet-NN.txt, one line per cell: number,letter,confidence
KEY.csv and ANSWERS are not part of this package: their result is the judge2 columns of data/legibility.csv.

Writes data/legibility.csv (one row per letter of the edition) and data/legibility_summary.json. Intervals are 95%, whole text
lines drawn again 5,000 times, seed 0. Needs numpy.
"""
import argparse
import csv
import json
import re
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent.parent / "data"
ALPHABET = "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ"
READ = ("certain", "uncertain", "above_line")
JUDGE2 = "GPT-6 Astra"


def rows(file):
    return list(csv.DictReader(open(file, encoding="utf-8")))


def key(r):
    return int(r["column"]), int(r["line"]), int(r["index"])


def answers(folder):
    """{(sheet, cell): (letter, confidence)}; C and the lunate sigma count as sigma"""
    out = {}
    for f in sorted(Path(folder).glob("sheet-*.txt")):
        sheet = int(re.search(r"sheet-(\d+)", f.name)[1])
        for line in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^(\d+),\s*([^,]+),\s*(\d+)", line.strip())
            if m:
                name = m[2].strip()
                out[sheet, int(m[1])] = ({"Ϲ": "Σ", "C": "Σ"}.get(name, name), int(m[3]))
    return out


def figures(right, line, column):
    """Share with its interval, per column shares and the columns at 70% or more"""
    names, k = np.unique(line, return_inverse=True)
    s, c = np.bincount(k, right), np.bincount(k)
    draw = np.random.default_rng(0).integers(0, len(names), (5000, len(names)))
    lo, hi = np.percentile(s[draw].sum(1) / c[draw].sum(1), [2.5, 97.5])
    per = {int(x): round(float(right[column == x].mean()), 4) for x in np.unique(column)}
    return {"letters": len(right), "recognised": int(right.sum()), "share": round(float(right.mean()), 4),
            "from": round(float(lo), 4), "to": round(float(hi), 4), "columns_at_70": [x for x, v in per.items() if v >= 0.70],
            "per_column": per}


def main():
    a = argparse.ArgumentParser(description="Join the two judges into data/legibility.csv.")
    a.add_argument("score", help="letters.csv written by score_map.py")
    a.add_argument("key", help="key of the pictures shown to judge 2")
    a.add_argument("answers", help="folder with the answers of judge 2")
    a = a.parse_args()
    edition = {(e["column"], e["line"], i): (c, s) for e in json.loads((DATA / "edition_lines.json").read_text(encoding="utf-8"))
               for i, (c, s) in enumerate(zip(e["letters"], e["states"])) if s in READ and c in ALPHABET}
    one = {key(r): r for r in rows(a.score)}
    segments, drawn, predicted = {}, set(), set()
    for name, found in (("letters.csv", drawn), ("missing_letters.csv", predicted)):
        for r in rows(DATA / name):
            if r["box_x0"]:
                found.add(key(r))
                segments.setdefault(key(r), set()).add(r["segment"].split("_")[0].split("-")[1])
    said, two, blanks = answers(a.answers), {}, []
    if missing := sum((int(r["sheet"]), int(r["cell"])) not in said for r in rows(a.key)):
        raise SystemExit(f"{missing} pictures of {a.key} have no answer (sheet-NN.txt) in {a.answers}: nothing written")
    for r in rows(a.key):
        answer = said.get((int(r["sheet"]), int(r["cell"])), ("-", 0))
        if r["kind"] == "blank":
            blanks.append(answer[0])
        else:
            two.setdefault(key(r), []).append(answer)
    out = []
    for k in sorted(edition):
        letter, state = edition[k]
        mine, seen = one[k], two.get(k, [])
        ok1 = mine["recognised"] == "1"
        ok2 = any(g == letter for g, _ in seen)
        named = [x for x in seen if x[0] == letter] or [x for x in seen if x[0] != "-"] or seen
        guess, sure = max(named, key=lambda x: x[1]) if named else ("", "")
        out.append({"column": k[0], "line": k[1], "index": k[2], "letter": letter, "state": state,
                    "where": "drawn" if k in drawn else "predicted" if k in predicted else "none",
                    "segments": ";".join(sorted(segments.get(k, ()))),
                    "letterclass_reads": letter if ok1 else mine["reads"], "letterclass_p_letter": mine["p_letter"] if mine["reads"] else "",
                    "letterclass_recognised": "yes" if ok1 else "no",
                    "judge2_reads": guess, "judge2_confidence": sure, "judge2_recognised": "yes" if ok2 else "no"})
    with open(DATA / "legibility.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    v1 = np.array([r["letterclass_recognised"] == "yes" for r in out])
    v2 = np.array([r["judge2_recognised"] == "yes" for r in out])
    line = np.array([f"{r['column']}/{r['line']}" for r in out])
    column = np.array([r["column"] for r in out])
    certain = np.array([r["state"] == "certain" for r in out])
    summary = {"letters": len(out), "certain": int(certain.sum()), "judge2_name": JUDGE2,
               "where": {w: sum(r["where"] == w for r in out) for w in ("drawn", "predicted", "none")},
               "letters_per_column": {int(x): int((column == x).sum()) for x in np.unique(column)},
               "judge2_blanks": {"shown": len(blanks), "named": sum(g != "-" for g in blanks)}}
    for name, v in (("letterclass", v1), ("judge2", v2), ("at_least_one", v1 | v2), ("both", v1 & v2)):
        summary[name] = {"all": figures(v, line, column), "certain": figures(v[certain], line[certain], column[certain])}
    (DATA / "legibility_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for name in ("letterclass", "judge2", "at_least_one", "both"):
        for kind, s in summary[name].items():
            print(name, kind, {k: v for k, v in s.items() if k != "per_column"})
    print({k: summary[k] for k in ("letters", "certain", "where", "judge2_blanks")})


if __name__ == "__main__":
    main()
