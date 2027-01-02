"""Cut every letter of this package out of the official ink maps, and have an outside letter reader name it.

    python tools/read_letters.py maps  --maps MAPS [--scan 1.129]              download the maps, once
    python tools/read_letters.py crops --maps MAPS --out CROPS                 one picture per letter, dark ink on light
    python tools/read_letters.py boxes                                         data/boxes_38um.json
    python tools/read_letters.py read  --maps MAPS --weights WEIGHTS [--letters FILE.csv] [--out FOLDER]
    python tools/read_letters.py figure --maps MAPS --segment w018 --column 18 --out PICTURE.png

MAPS     the official ink maps at 1/8 size, file names <segment>__<map>-ds8.jpg, as for build.py
WEIGHTS  letterclass-v1-{cs128s0,cs128s1,cb128}-{model.pt,config.json} from
         https://github.com/ChaseHendrick/Scrolls/releases/tag/letterclass-v1 (CC BY 4.0, 750 MB)

letterclass-v1 is ChaseHendrick's: three ConvNeXt networks trained on 13,014 letters cut from photographs of 144 papyri
(Hell-Char). It never saw an ink map or a Herculaneum scroll. This file is our own code. It follows the description in that
project: the map is read at 38.4 um per pixel, each box is stretched between the 2nd and 98th percentile of its surroundings and
drawn dark on light, and the three networks' log probabilities are averaged.

read writes reader.csv (what the reader says for every letter) and reader_summary.json: how often it is right, the same with
the letters shuffled, the same with the boxes moved half a line down, and how each line compares with every line of the edition.
crops and read need numpy and Pillow; read also needs torch and timm.
"""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent.parent / "data"
ALPHABET = "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ"
GRID = 16                              # map pixels (2.399 um) in one pixel of the 38.4 um grid
LETTER = 86.0                          # height of a letter on that grid
PAPYRUS, INK = 151.5, 65.0             # grey levels of the drawn crop
RUNS = ("cs128s0", "cs128s1", "cb128")
FINER = "-1.129um-0.22m-59keV-volume-20260323082859-L1-t2-20260709123958-mrg20736-1um-s1z2-tile256-stride128-ds8.jpg"   # end of the names of the finer maps
SHIFTS, LEAST = range(-3, 4), 6        # letters a line may be moved by; smallest number of letters in a tested line


def load(file):
    """The rows that hold one of the 24 letters on visible ink, and half the distance between lines for each column"""
    rows = [r for r in csv.DictReader(open(file, encoding="utf-8")) if r["state"] != "trace" and r["ink"] in ("clear", "damaged")]
    rows = [r | {"box": [float(r[k]) for k in ("box_x0", "box_y0", "box_x1", "box_y1")]} for r in rows if r["letter"] in ALPHABET]
    centres = defaultdict(lambda: defaultdict(list))
    for r in rows:
        centres[r["segment"], r["column"]][int(r["line"])].append((r["box"][1] + r["box"][3]) / 2)
    half = {}
    for k, lines in centres.items():
        c = sorted((n, np.median(y)) for n, y in lines.items())
        d = [(b - a) / (j - i) for (i, a), (j, b) in zip(c, c[1:])]
        half[k] = np.median(d) / 2 / GRID if d else 87.5
    return rows, half


def open_maps(folder, segments):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    maps = {}
    for s in sorted(segments):
        found = sorted(Path(folder).glob(f"{s}__*-ds8.jpg"))
        if len(found) != 1:
            raise SystemExit(f"{len(found)} maps of {s} in {folder}: one is needed (keep the maps of the two scans in two folders)")
        im = Image.open(found[0]).convert("L")
        maps[s] = np.asarray(im.resize((im.size[0] // 2, im.size[1] // 2), Image.BOX), np.float32) / 255
    return maps


def cut(ink, box, down=0):
    x0, y0, x1, y1 = (int(round(v / GRID)) for v in box)
    y0, y1, high, wide = y0 + down, y1 + down, int(round(0.75 * LETTER)), int(round(LETTER))
    top, bottom = max(0, y0 - high), min(ink.shape[0], y1 + high)
    left, right = max(0, x0 - wide), min(ink.shape[1], x1 + wide)
    y0, y1, x0, x1 = max(top, y0), min(bottom, y1), max(left, x0), min(right, x1)
    if y1 - y0 < 10 or x1 - x0 < 4:
        return None
    lo, hi = np.percentile(ink[top:bottom, left:right], [2, 98])
    v = np.clip((ink[y0:y1, x0:x1] - lo) / (hi - lo), 0, 1) if hi > lo else np.zeros((y1 - y0, x1 - x0))
    return np.round(PAPYRUS - (PAPYRUS - INK) * v)


def square(a, side):
    """The crop on a square of papyrus tone, as the networks saw letters in training"""
    from PIL import Image
    light, dark = np.percentile(a, [80, 2])
    a = np.clip((a - dark) / max(light - dark, 8.0), -0.5, 1.5).astype(np.float32)
    k = side / max(a.shape)
    h, w = max(1, round(a.shape[0] * k)), max(1, round(a.shape[1] * k))
    y, x, out = (side - h) // 2, (side - w) // 2, np.ones((side, side), np.float32)
    out[y:y + h, x:x + w] = np.asarray(Image.fromarray(a, "F").resize((w, h), Image.BOX if k < 1 else Image.BILINEAR))
    return (out - 0.5) / 0.5


def writable(folder):
    """Stop now, and not after minutes of work, if nothing can be written in the folder"""
    import tempfile
    try:
        Path(folder).mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=folder):
            pass
    except OSError as error:
        raise SystemExit(f"cannot write in {folder}: {error.strerror}")


def ask(crops, weights, taught=None, features=False, batch=64):
    """Log probability of each of the 24 letters for each crop. The three networks are loaded one after the other.
    taught: the file of teach_reader.py, a last layer that has studied one scroll.
    features=True returns also the 2,560 numbers per crop that the networks compute before their last layer"""
    import timm
    import torch
    device, total, parts = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu", np.zeros((len(crops), 24)), []
    for run in RUNS:
        config = json.loads((Path(weights) / f"letterclass-v1-{run}-config.json").read_text())
        assert "".join(config["classes"]) == ALPHABET and not config.get("tta")
        net = timm.create_model(config["arch"], pretrained=False, num_classes=24)
        net.load_state_dict(torch.load(Path(weights) / f"letterclass-v1-{run}-model.pt", map_location="cpu", weights_only=True))
        net.eval().to(device)
        part = np.zeros((len(crops), net.num_features), np.float32)
        with torch.inference_mode():
            for i in range(0, len(crops), batch):
                x = np.stack([square(c, config["size"]) for c in crops[i:i + batch]])[:, None].repeat(3, 1)
                before = net.forward_head(net.forward_features(torch.from_numpy(x).to(device)), pre_logits=True)
                part[i:i + batch] = before.float().cpu().numpy()
                total[i:i + batch] += torch.log_softmax(net.head.fc(before).float(), 1).cpu().numpy()
        parts.append(part)
        del net
        if device != "cpu":
            getattr(torch, device).empty_cache()
    total /= len(RUNS)
    total -= np.logaddexp.reduce(total, 1, keepdims=True)
    if taught is not None:
        total = apply_taught(lesson(taught, "names"), np.concatenate(parts, 1), total)
    return (total, np.concatenate(parts, 1)) if features else total


def apply_taught(lesson, features, plain):
    """Log probabilities of a reader that teach_reader.py has taught: the plain answer, weighed, plus a linear layer on the features.
    24 letters, and a 25th answer, "no letter in the middle", if the layer has it"""
    z = (features - lesson["mean"]) / lesson["spread"] @ lesson["layer"].astype(np.float32) + lesson["offset"]
    z[:, :24] += float(lesson["trust"]) * plain
    return z - np.logaddexp.reduce(z, 1, keepdims=True)


def lesson(file, which):
    """One of the two layers in a file of teach_reader.py: "names" for a square where a letter is known to be, "finds" for any place"""
    if not Path(file).is_file():
        raise SystemExit(f"no such file: {file}")
    try:
        t = np.load(file)
        return {k: t[f"{which}_{k}"] for k in ("layer", "offset", "mean", "spread")} | {"trust": t["trust"], "columns": t["columns"]}
    except Exception:
        raise SystemExit(f"{file}: not a file written by teach_reader.py")


def share(right, line):
    """Share of right answers with its 95% interval, drawing whole lines again 5,000 times"""
    names, k = np.unique(line, return_inverse=True)
    n, d = np.bincount(k, right), np.bincount(k)
    draw = np.random.default_rng(0).integers(0, len(names), (5000, len(names)))
    lo, hi = np.percentile(n[draw].sum(1) / d[draw].sum(1), [2.5, 97.5])
    return {"right": int(right.sum()), "share": round(float(right.mean()), 4), "from": round(float(lo), 4), "to": round(float(hi), 4)}


def score(rows, p, moved):
    truth, line = np.array([ALPHABET.index(r["letter"]) for r in rows]), np.array([f"{r['column']}/{r['line']}" for r in rows])
    ink, rng, out = np.array([r["ink"] for r in rows]), np.random.default_rng(0), {}
    for kind in ("clear", "damaged"):
        k = ink == kind
        best, three = p[k].argmax(1), np.argsort(-p[k], 1)[:, :3]
        out[kind] = {"rows": int(k.sum()), "first_guess": share((best == truth[k]).astype(float), line[k]),
                     "first_three": share((three == truth[k][:, None]).any(1).astype(float), line[k]),
                     "letters_shuffled": round(float(np.mean([(best == rng.permutation(truth[k])).mean() for _ in range(100)])), 4),
                     "boxes_half_a_line_down": share((moved[k].argmax(1) == truth[k]).astype(float), line[k])}
    return out


def score_lines(rows, p, edition):
    """Does what the reader sees on a line look most like our line, among all lines of the edition moved by up to three letters?"""
    text, groups, out = {(str(e["column"]), str(e["line"])): e["letters"] for e in edition}, defaultdict(list), []
    for k, r in enumerate(rows):
        groups[r["segment"], r["column"], r["line"]].append((k, int(r["index"])))

    def fit(own, letters, shift):
        found = [p[k, ALPHABET.index(letters[i + shift])] for k, i in own if 0 <= i + shift < len(letters) and letters[i + shift] in ALPHABET]
        return float(np.mean(found)) if len(found) >= 0.7 * len(own) else None

    for (segment, column, line), own in sorted(groups.items(), key=lambda g: (g[0][0], int(g[0][1]), int(g[0][2]))):
        if len(own) < LEAST:
            continue
        ours, here = fit(own, text[column, line], 0), (column, line)
        others = [(f, place, s) for place, t in text.items() for s in SHIFTS if (place, s) != (here, 0) and (f := fit(own, t, s)) is not None]
        out.append({"segment": segment, "column": int(column), "line": int(line), "letters": len(own), "fit": round(ours, 3),
                    "rank": 1 + sum(f > ours for f, *_ in others), "of": 1 + len(others),
                    "before_its_own_shifts": all(ours > f for f, place, _ in others if place == here)})
    return out


def download(folder, scan="2.399"):
    """The official maps at 1/8 size, from the public bucket: made from the 2.399 um scan, or from the 1.129 um one"""
    import urllib.request
    index = json.loads((DATA / "letters.json").read_text(encoding="utf-8"))
    Path(folder).mkdir(parents=True, exist_ok=True)
    for m in index["maps"]:
        place = m["map"].replace("/ink-detection/", "/ink-detection/downsampled/").replace(".tif", "-ds8.jpg")
        if scan == "1.129":
            place = place.split("-2.399um-")[0] + FINER
        file = Path(folder) / f"{m['segment']}__{place.split('/')[-1]}"
        if not file.exists():
            data = urllib.request.urlopen(index["bucket"] + place, timeout=120).read()
            file.write_bytes(data)
        print(file.name[:46], f"{file.stat().st_size / 1e6:.1f} MB")


def boxes(file):
    """The boxes on the 38.4 um grid, in the format that ChaseHendrick's selflabel reads (docs/tools/selflabel.md there)"""
    rows, half = load(file)
    text = {(str(e["column"]), str(e["line"])): e["letters"] for e in json.loads((DATA / "edition_lines.json").read_text(encoding="utf-8"))}
    beside = lambda t, i: t[i] if 0 <= i < len(t) and t[i] in ALPHABET else "?"
    out = []
    for r in rows:
        name, t, i, (x0, y0, x1, y1) = r["segment"].split("_")[0].split("-")[1], text[r["column"], r["line"]], int(r["index"]), (int(round(v / GRID)) for v in r["box"])
        out.append({"id": f"{name}:c{r['column']}:l{r['line']}:{i}", "segment": name, "column": int(r["column"]), "line": int(r["line"]), "index": i, "letter": r["letter"],
                    "box": [y0, y1, x0, x1], "line_pitch": round(float(2 * half[r["segment"], r["column"]]), 1), "prev": beside(t, i - 1), "next": beside(t, i + 1), "ink": r["ink"]})
    (DATA / "boxes_38um.json").write_text('{"boxes": [\n' + ",\n".join(json.dumps(b, ensure_ascii=False) for b in out) + "\n]}\n", encoding="utf-8")
    print(len(out), "boxes")


def figure(maps, short, column, target, font, width=1500):
    """One column with the reader's answers from data/reader.csv: green where it names our letter, orange with its own letter below"""
    from PIL import Image, ImageDraw, ImageFont
    Image.MAX_IMAGE_PIXELS = None
    said = {(r["segment"], r["column"], r["line"], r["index"]): r["reads"] for r in csv.DictReader(open(DATA / "reader.csv", encoding="utf-8"))}
    rows = [r for r in load(DATA / "letters.csv")[0] if f"-{short}_" in r["segment"] and r["column"] == column]
    b = np.array([r["box"] for r in rows]) / 8
    full = Image.open(next(Path(maps).glob(f"{rows[0]['segment']}__*-ds8.jpg"))).convert("L")
    x0, y0, x1, y1 = int(b[:, 0].min()) - 70, int(b[:, 1].min()) - 120, int(b[:, 2].max()) + 70, int(b[:, 3].max()) + 110
    a, k, foot = np.asarray(full.crop((x0, y0, x1, y1)), np.float32), width / (x1 - x0), 70
    im = Image.new("RGB", (width, round((y1 - y0) * k) + foot), "white")
    im.paste(Image.fromarray(np.where(a < 4, 226, 255 - a * .62).astype(np.uint8)).resize((width, im.height - foot), Image.LANCZOS), (0, 0))
    d, big, small, right, wrong = ImageDraw.Draw(im), ImageFont.truetype(font, round(60 * k)), ImageFont.truetype(font, 26), (0, 122, 61), (201, 92, 0)
    for r, box in zip(rows, b):
        (u0, v0, u1, v1), read = (box - (x0, y0, x0, y0)) * k, said[r["segment"], r["column"], r["line"], r["index"]]
        colour = right if read == r["letter"] else wrong
        d.rectangle((u0, v0, u1, v1), outline=colour, width=3)
        d.text(((u0 + u1) / 2, v0 - 4), r["letter"], fill=colour, font=big, anchor="mb")
        if colour == wrong:
            d.text(((u0 + u1) / 2, v1 + 4), read, fill=wrong, font=small, anchor="mt")
    y, n = im.height - foot // 2, sum(said[r["segment"], r["column"], r["line"], r["index"]] == r["letter"] for r in rows)
    for x, colour, text in ((20, right, f"the outside reader names the same letter ({n} of {len(rows)})"), (820, wrong, "it names the small letter below the box")):
        d.rectangle((x, y - 13, x + 26, y + 13), outline=colour, width=4)
        d.text((x + 38, y), text, fill=colour, font=small, anchor="lm")
    im.save(target, optimize=True)
    print(target, im.size, n, "of", len(rows))


def main():
    a = argparse.ArgumentParser(description="Cut the letters out of the ink maps and have an outside reader name them.")
    a.add_argument("step", choices=("maps", "crops", "boxes", "read", "figure"))
    a.add_argument("--maps")
    a.add_argument("--scan", choices=("2.399", "1.129"), default="2.399", help="maps only: the scan, in um, that the ink maps were made from")
    a.add_argument("--weights")
    a.add_argument("--letters", default=DATA / "letters.csv")
    a.add_argument("--out", type=Path, default=DATA)
    a.add_argument("--segment", default="w018")
    a.add_argument("--column", default="18")
    a.add_argument("--font", default="/System/Library/Fonts/Supplemental/Arial Unicode.ttf", help="any font with Greek")
    a = a.parse_args()
    if a.step == "maps":
        return download(a.maps, a.scan)
    if a.step == "boxes":
        return boxes(a.letters)
    if a.step == "figure":
        return figure(a.maps, a.segment, a.column, a.out, a.font)
    rows, half = load(a.letters)
    maps = open_maps(a.maps, {r["segment"] for r in rows})
    down = [int(round(half[r["segment"], r["column"]])) for r in rows]
    crops = [cut(maps[r["segment"]], r["box"]) for r in rows]
    a.out.mkdir(parents=True, exist_ok=True)
    if a.step == "crops":
        from PIL import Image
        for r, c in zip(rows, crops):
            folder = a.out / r["segment"].split("_")[0].split("-")[1]
            folder.mkdir(exist_ok=True)
            Image.fromarray(c.astype(np.uint8)).save(folder / f"{r['column']}-{r['line']}-{r['index']}-{r['letter']}.png")
        return print(len(crops), "crops")
    moved = [cut(maps[r["segment"]], r["box"], d) for r, d in zip(rows, down)]
    keep = [k for k in range(len(rows)) if crops[k] is not None and moved[k] is not None]
    rows = [rows[k] for k in keep]
    p, q = ask([crops[k] for k in keep], a.weights), ask([moved[k] for k in keep], a.weights)
    lines = score_lines(rows, p, json.loads((DATA / "edition_lines.json").read_text(encoding="utf-8")))
    out = {"letters": score(rows, p, q), "lines": {"tested": len(lines), "possibilities_each": int(np.median([l["of"] for l in lines])),
                                                "ours_first": sum(l["rank"] == 1 for l in lines), "before_its_own_shifts": sum(l["before_its_own_shifts"] for l in lines), "each": lines}}
    (a.out / "reader_summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with open(a.out / "reader.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["segment", "column", "line", "index", "letter", "ink", "reads", "p_reads", "p_letter"])
        for r, v in zip(rows, p):
            w.writerow([r[k] for k in ("segment", "column", "line", "index", "letter", "ink")] + [ALPHABET[int(v.argmax())], f"{np.exp(v.max()):.4f}", f"{np.exp(v[ALPHABET.index(r['letter'])]):.4f}"])
    print(json.dumps(out["letters"], ensure_ascii=False, indent=1), {k: v for k, v in out["lines"].items() if k != "each"})


if __name__ == "__main__":
    main()
