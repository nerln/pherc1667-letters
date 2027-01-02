"""Learn what place_text.py has to know, from the letters of the odd columns only, and write data/place_text.json.

    python tools/learn_place_text.py --maps MAPS --weights WEIGHTS

MAPS are the official 2.399 um maps (read_letters.py maps), WEIGHTS is the folder of letterclass-v1. From columns 5, 7, ... 21 it takes:
  - how wide each letter is: half the width of a letter plus half that of the next is the distance between their boxes in letters.csv;
  - how often letterclass-v1 reads each letter as each other one, on squares of 4.6 mm centred on the boxes;
  - how often each letter comes, alone and after each other one, in data/edition_lines.json.
The even columns are left out, so that they can be used to test place_text.py."""
import argparse
import json

import numpy as np

import read_letters as RL
import score_map as S

WINDOW, DISTANCE, MM = 4.6, 6.6, 0.002399         # mm; mm between two lines in this scroll; mm in one pixel of the official map


def main():
    a = argparse.ArgumentParser(description="Learn letter widths, usual misreadings and letter frequencies from the odd columns.")
    a.add_argument("--maps", required=True)
    a.add_argument("--weights", required=True)
    a = a.parse_args()
    rows = [r for r in S.boxes(S.ROOT / "data/letters.csv", S.READ_STATES) if int(r["column"]) % 2 and r["ink"] in ("clear", "damaged")]
    number = {c: i for i, c in enumerate(RL.ALPHABET)}

    # widths: least squares on the distances between neighbours, drawn towards the common width; the spread is what is left
    at = {(r["segment"], r["column"], r["line"], int(r["index"])): ((r["box"][0] + r["box"][2]) / 2 * MM, number[r["letter"]]) for r in rows}
    pairs = [(at[k][1], at[k[:3] + (k[3] + 1,)][1], at[k[:3] + (k[3] + 1,)][0] - at[k][0]) for k in at if k[:3] + (k[3] + 1,) in at]
    pairs = [p for p in pairs if 0.8 < p[2] < 7.5]
    x, y = np.zeros((len(pairs), 24)), np.array([p[2] for p in pairs])
    for i, (first, second, _) in enumerate(pairs):
        x[i, first] += .5
        x[i, second] += .5
    common = float(np.median(y))
    width = common + np.linalg.solve(x.T @ x + 2 * np.eye(24), x.T @ (y - common))
    left = y - x @ width
    spread = 1.4826 * np.median(np.abs(left - np.median(left)))

    # misreadings: the mean answer for each true letter, with 20 letters' worth of right answers and 2 of the average answer added
    maps = S.open_folder(a.maps, {r["segment"] for r in rows})
    crops = [(number[r["letter"]], S.cut(maps[r["segment"]], S.window(r["box"], WINDOW))) for r in rows]
    crops = [c for c in crops if c[1] is not None]
    answer = np.exp(RL.ask([c for _, c in crops], a.weights).astype(float))
    read_as = np.zeros((24, 24))
    np.add.at(read_as, [n for n, _ in crops], answer)
    read_as += 20 * np.eye(24) + 2 * answer.mean(0)
    read_as /= read_as.sum(1, keepdims=True)

    # frequencies: one of each letter added, and half of each pair
    alone, after = np.ones(24), np.full((24, 24), .5)
    for e in json.loads((S.ROOT / "data/edition_lines.json").read_text(encoding="utf-8")):
        if e["column"] % 2:
            n = [number.get(c, -1) for c in e["letters"]]
            np.add.at(alone, [c for c in n if c >= 0], 1)
            for first, second in zip(n, n[1:]):
                if first >= 0 and second >= 0:
                    after[first, second] += 1
    alone /= alone.sum()
    after += 20 * alone
    after /= after.sum(1, keepdims=True)

    short = lambda v, n: [round(float(q), n) for q in v]
    out = {"note": "Learned by tools/learn_place_text.py from the odd columns (5 to 21) of PHerc. 1667. Widths in mm, for lines 6.6 mm apart. read_as: one row per true letter, how often "
                   "letterclass-v1 answers each of the 24. next_letter: one row per letter, how often each of the 24 comes after it.",
           "letters": len(crops), "alphabet": RL.ALPHABET, "line_distance_mm": DISTANCE, "letter_width_mm": dict(zip(RL.ALPHABET, short(width, 2))), "unknown_letter_width_mm": round(common, 2),
           "spread_mm": round(float(spread), 2), "letter_frequency": short(alone, 5), "read_as": [short(r, 5) for r in read_as], "next_letter": [short(r, 5) for r in after]}
    text = json.dumps(out, ensure_ascii=False, indent=1)
    text = "\n".join(text.splitlines()) + "\n"
    (S.ROOT / "data/place_text.json").write_text(compact(text), encoding="utf-8")
    print(f"{len(crops)} letters, {len(pairs)} distances; common width {common:.2f} mm, spread {spread:.2f} mm")
    worst = sorted(((read_as[c, k], RL.ALPHABET[c], RL.ALPHABET[k]) for c in range(24) for k in range(24) if c != k), reverse=True)[:8]
    print("usual misreadings:", ", ".join(f"{c} read as {k} {v:.0%}" for v, c, k in worst))


def compact(text):
    """One list of numbers per line"""
    import re
    return re.sub(r"\[\s*([-\d.,\s]+?)\s*\]", lambda m: "[" + re.sub(r"\s+", " ", m[1]) + "]", text)


if __name__ == "__main__":
    main()
